"""staging.db -> warehouse.db: dim_date, 5 dim, 4 fact, bảng agg, 4 view mart, lớp chỉ số, kiểm tra stage warehouse."""
from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

from .config import SOURCES, Kind, RunConfig
from .db import (SourceError, WarehouseError, attach_readonly, build_guard, check_target_writable, connect,
                 publish, remove_stale, run_sql, step, temp_path)
from .quality import load_reference, run_checks
from .resolution import load_resolution, read_resolution

MONTH_NAMES = [f"Tháng {m}" for m in range(1, 13)]
WEEKDAY_NAMES = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
_DATE_SOURCES = ("begin_inventory", "end_inventory", "purchases", "sales", "vendor_invoice")


def date_rows(first: date, last: date) -> Iterator[tuple]:
    """Một dòng dim_date cho mỗi ngày từ first đến last (gồm cả hai đầu)."""
    d = first
    while d <= last:
        weekday = d.isoweekday()
        yield (d.year * 10000 + d.month * 100 + d.day, d.isoformat(), d.year, (d.month - 1) // 3 + 1, d.month,
               MONTH_NAMES[d.month - 1], f"{d.year}-{d.month:02d}", d.day, weekday, WEEKDAY_NAMES[weekday - 1],
               int(weekday >= 6))
        d += timedelta(days=1)


def _date_range(con) -> tuple[date, date]:
    """Trọn năm nhỏ nhất đến trọn năm lớn nhất của mọi cột DATE (để DAX time intelligence dùng được)."""
    parts = []
    for name in _DATE_SOURCES:
        for c in SOURCES[name].columns:
            if c.kind is Kind.DATE:
                parts.append(f"SELECT MIN({c.name}) AS lo, MAX({c.name}) AS hi FROM stg.{name}")
    lo, hi = con.execute(f"SELECT MIN(lo), MAX(hi) FROM ({' UNION ALL '.join(parts)})").fetchone()
    if lo is None:
        raise WarehouseError("staging không có ngày nào để dựng dim_date")
    return date(int(lo[:4]), 1, 1), date(int(hi[:4]), 12, 31)


def build_warehouse(cfg: RunConfig) -> Path:
    load_reference(cfg.reference)
    resolution = read_resolution(cfg.po_resolution)   # tệp hỏng thì báo ngay, trước khi dựng
    if not cfg.staging_db.is_file():
        raise SourceError(f"chưa có {cfg.staging_db}: chạy bước staging trước")
    cfg.warehouse_db.parent.mkdir(parents=True, exist_ok=True)
    check_target_writable(cfg.warehouse_db)
    tmp = temp_path(cfg.warehouse_db)
    remove_stale(tmp)
    with build_guard(tmp):
        with closing(connect(tmp)) as con:
            attach_readonly(con, cfg.staging_db, "stg")
            run_sql(con, "schema")
            staging_run = con.execute("SELECT run_id FROM stg.etl_run").fetchone()[0]
            now = datetime.now(timezone.utc)
            con.execute("INSERT INTO etl_run VALUES (?, ?, ?)",
                        (now.isoformat(), staging_run, now.isoformat(timespec="seconds")))
            con.execute("INSERT INTO audit_po_match SELECT * FROM stg.audit_po_match")
            con.execute("INSERT INTO dq_result SELECT * FROM stg.dq_result")
            load_resolution(con, resolution)
            with step("dim_date"):
                first, last = _date_range(con)
                con.execute("BEGIN")
                con.executemany("INSERT INTO dim_date VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                                date_rows(first, last))
                con.execute("COMMIT")
            with step("nạp dim và fact"):
                run_sql(con, "load")
            with step("agg và mart"):
                run_sql(con, "marts")
            with step("lớp chỉ số"):
                run_sql(con, "kpi")
            with step("kiểm tra stage warehouse"):
                run_checks(con, "warehouse", cfg.reference)
    publish(tmp, cfg.warehouse_db)
    return cfg.warehouse_db
