"""CSV -> staging.db: kiểm tiêu đề, chuyển kiểu chính xác, nạp theo khối, ghép PO với hóa đơn.

Dòng sai số cột hoặc tệp hỏng cấu trúc thì chặn (SourceError). Dòng sai giá trị thì cách ly
vào rejected_row cùng mọi lý do, không bao giờ thay lỗi bằng 0.
"""
from __future__ import annotations

import csv
import hashlib
import json
import logging
import re
import sqlite3
from contextlib import closing
from datetime import date, datetime, timezone
from decimal import Decimal
from itertools import islice
from pathlib import Path

from .config import MAX_YEAR, MIN_YEAR, SOURCES, SQLITE_TYPE, Column, Kind, RunConfig, Source
from .db import (SourceError, build_guard, check_target_writable, connect, log, publish, remove_stale,
                 run_sql, step, temp_path)
from .quality import load_reference, run_checks

_ID = re.compile(r"[0-9]{1,15}")
_QTY = re.compile(r"[0-9]{1,15}(\.0+)?")
_MONEY = re.compile(r"[0-9]{1,13}(\.[0-9]+)?")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")   # dùng [0-9], không dùng \d (khớp cả chữ số Unicode)


def convert(value: str, column: Column) -> int | float | str | None:
    """Chuyển một ô CSV sang giá trị lưu; ném ValueError(lý do) nếu không hợp lệ."""
    text = value.strip()
    if not text:
        if column.nullable:
            return None
        raise ValueError("thiếu giá trị")
    kind = column.kind
    if kind is Kind.TEXT:
        return value                      # giữ chuỗi gốc chưa cắt để truy vết
    if kind is Kind.ID:
        if not _ID.fullmatch(text) or int(text) == 0:
            raise ValueError("mã số không hợp lệ")
        return int(text)
    if kind is Kind.QTY:
        if not _QTY.fullmatch(text):
            raise ValueError("số lượng không hợp lệ")
        return int(text.split(".")[0])
    if kind is Kind.MONEY:
        if not _MONEY.fullmatch(text):
            raise ValueError("số tiền không hợp lệ")
        cents = Decimal(text) * 100
        if cents != cents.to_integral_value():
            raise ValueError("số tiền có hơn 2 chữ số thập phân")
        return int(cents)
    if kind is Kind.DATE:
        if not _DATE.fullmatch(text):
            raise ValueError("ngày không hợp lệ")
        try:
            ok = MIN_YEAR <= date.fromisoformat(text).year <= MAX_YEAR
        except ValueError:
            ok = False
        if not ok:
            raise ValueError(f"ngày không hợp lệ (hợp lệ: năm {MIN_YEAR}..{MAX_YEAR})")
        return text
    try:                                  # Kind.REAL
        num = float(text)
    except ValueError:
        raise ValueError("số thực không hợp lệ") from None
    return num if num - num == 0 else None   # inf, nan thành NULL


def table_ddl(source: Source) -> str:
    """DDL bảng staging sinh từ config; row_no là số thứ tự bản ghi từ 1, không tính tiêu đề."""
    cols = ["row_no INTEGER PRIMARY KEY"]
    cols += [f"{c.name} {SQLITE_TYPE[c.kind]}" + ("" if c.nullable else " NOT NULL") for c in source.columns]
    return f"CREATE TABLE {source.name} ({', '.join(cols)})"


def _open(path: Path):
    return open(path, encoding="utf-8-sig", newline="")


def check_header(source: Source, raw_dir: Path) -> None:
    path = raw_dir / source.file
    if not path.is_file():
        raise SourceError(f"thiếu tệp nguồn {path}")
    try:
        with _open(path) as f:
            reader = csv.reader(f, strict=True)
            header = next(reader, [])
    except (csv.Error, UnicodeDecodeError) as e:
        raise SourceError(f"{source.file} dòng 1: không đọc được tiêu đề ({e})") from e
    want = [c.header for c in source.columns]
    if header == want:
        return
    missing = [h for h in want if h not in header]
    extra = [h for h in header if h not in want]
    msg = f"{source.file}: tiêu đề không khớp."
    if missing:
        msg += f" Thiếu cột: {missing}."
    if extra:
        msg += f" Thừa cột: {extra}."
    if not missing and not extra:
        msg += " Sai thứ tự cột: " + ", ".join(
            f"vị trí {i + 1} là {h!r}, cần {w!r}" for i, (h, w) in enumerate(zip(header, want)) if h != w)
    raise SourceError(msg)


def _records(reader, source: Source):
    """Sinh từng bản ghi; bỏ dòng trống, chặn dòng sai số cột."""
    width = len(source.columns)
    for rec in reader:
        if not rec:
            continue
        if len(rec) != width:
            raise SourceError(f"{source.file} dòng {reader.line_num}: có {len(rec)} cột, cần {width}")
        yield rec


def _convert_chunk(source: Source, rows: list[list[str]], first_no: int):
    """Chuyển một khối. Trả (dòng tốt, dòng lỗi); chỉ chuyển giá trị phân biệt của từng cột."""
    cols = list(zip(*rows))
    converted: list[list] = []
    bad_rows: dict[int, dict[str, str]] = {}
    for column, values in zip(source.columns, cols):
        mapping: dict[str, object] = {}
        bad: dict[str, str] = {}
        for v in set(values):
            try:
                mapping[v] = convert(v, column)
            except ValueError as e:
                bad[v] = str(e)
        if bad:
            for i, v in enumerate(values):
                if v in bad:
                    bad_rows.setdefault(i, {})[column.header] = bad[v]
        converted.append([mapping.get(v) for v in values])
    numbers = range(first_no, first_no + len(rows))
    if not bad_rows:
        return list(zip(numbers, *converted)), []
    good = [(n, *vals) for i, (n, *vals) in enumerate(zip(numbers, *converted)) if i not in bad_rows]
    rejected = [(source.name, first_no + i, json.dumps(reasons, ensure_ascii=False),
                 json.dumps(rows[i], ensure_ascii=False)) for i, reasons in sorted(bad_rows.items())]
    return good, rejected


def load_source(con: sqlite3.Connection, source: Source, raw_dir: Path, chunk_rows: int) -> None:
    path = raw_dir / source.file
    insert = (f"INSERT INTO {source.name} (row_no, {', '.join(c.name for c in source.columns)}) "
              f"VALUES ({', '.join('?' * (len(source.columns) + 1))})")
    rows_read = 0
    line = "đầu tệp"
    con.execute("BEGIN")
    try:
        with _open(path) as f:
            reader = csv.reader(f, strict=True)
            line = lambda: reader.line_num                # noqa: E731  (lấy số dòng lúc lỗi)
            next(reader, None)                         # bỏ tiêu đề
            records = _records(reader, source)
            while chunk := list(islice(records, chunk_rows)):
                good, rejected = _convert_chunk(source, chunk, rows_read + 1)
                con.executemany(insert, good)
                if rejected:
                    con.executemany("INSERT INTO rejected_row VALUES (?, ?, ?, ?)", rejected)
                rows_read += len(chunk)
    except (csv.Error, UnicodeDecodeError) as e:
        raise SourceError(f"{source.file} dòng {line() if callable(line) else line}: tệp hỏng cấu trúc ({e})") from e
    con.execute("COMMIT")
    with path.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    loaded = con.execute(f"SELECT COUNT(*) FROM {source.name}").fetchone()[0]
    rejected_n = con.execute("SELECT COUNT(*) FROM rejected_row WHERE source = ?", (source.name,)).fetchone()[0]
    con.execute("INSERT INTO load_audit VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (source.name, source.file, path.stat().st_size, sha, rows_read, loaded, rejected_n,
                 int(source.reference_only)))
    log.info("  %s: đọc %s, nạp %s, cách ly %s", source.name, f"{rows_read:,}", f"{loaded:,}", f"{rejected_n:,}")


def match_purchase_orders(con: sqlite3.Connection, max_day_gap: int) -> None:
    con.execute("CREATE TEMP TABLE param AS SELECT ? AS max_day_gap", (max_day_gap,))
    run_sql(con, "match")
    con.execute("DROP TABLE temp.param")


def build_staging(cfg: RunConfig) -> Path:
    load_reference(cfg.reference)            # tệp tham chiếu hỏng thì báo ngay, trước khi nạp
    for source in SOURCES.values():
        check_header(source, cfg.raw_dir)
    cfg.staging_db.parent.mkdir(parents=True, exist_ok=True)
    check_target_writable(cfg.staging_db)
    tmp = temp_path(cfg.staging_db)
    remove_stale(tmp)
    with build_guard(tmp):
        with closing(connect(tmp)) as con:
            run_sql(con, "staging")
            for source in SOURCES.values():
                con.execute(table_ddl(source))
            now = datetime.now(timezone.utc)
            con.execute("INSERT INTO etl_run VALUES (?, ?)", (now.isoformat(), now.isoformat(timespec="seconds")))
            for source in SOURCES.values():
                with step(f"nạp {source.name}"):
                    load_source(con, source, cfg.raw_dir, cfg.chunk_rows)
            with step("kiểm tra stage load"):
                run_checks(con, "load", cfg.reference)
            with step("ghép PO với hóa đơn"):
                match_purchase_orders(con, cfg.max_day_gap)
            with step("kiểm tra stage match"):
                run_checks(con, "match", cfg.reference)
    publish(tmp, cfg.staging_db)
    return cfg.staging_db
