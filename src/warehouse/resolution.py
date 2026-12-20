"""Nạp ``po_resolution.csv``: quyết định chọn phía cho các cặp PO và hóa đơn đang tranh chấp.

Tệp do người duyệt điền; chỉ có dòng tiêu đề nghĩa là chưa có quyết định nào. Tệp thiếu hoặc có dòng sai thì dừng
(SourceError), không bỏ qua dòng nào. Đổi tệp này chỉ cần chạy lại ``--steps warehouse``.
"""
from __future__ import annotations

import csv
import sqlite3
from datetime import date
from pathlib import Path

from .config import PO_RESOLUTION
from .db import SourceError
from .staging import check_header, convert

ALLOWED = {"status": ("da_xac_minh", "suy_ra_tu_mau"), "chosen_side": ("nhan_hang", "hoa_don")}


def read_resolution(path: Path) -> list[tuple]:
    """Đọc và kiểm từng dòng; trả các bộ giá trị theo thứ tự cột của bảng po_resolution."""
    check_header(PO_RESOLUTION, path)
    width = len(PO_RESOLUTION.columns)
    rows: list[tuple] = []
    seen: set[tuple] = set()
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, strict=True)
            next(reader)
            for rec in reader:
                if not rec:
                    continue
                where = f"{path.name} dòng {reader.line_num}"
                if len(rec) != width:
                    raise SourceError(f"{where}: có {len(rec)} cột, cần {width}")
                row = []
                for column, text in zip(PO_RESOLUTION.columns, rec):
                    try:
                        value = convert(text.strip(), column)
                    except ValueError as e:
                        raise SourceError(f"{where}, cột {column.header}: {e}") from e
                    if column.name in ALLOWED and value not in ALLOWED[column.name]:
                        raise SourceError(f"{where}, cột {column.header}: {value!r} không thuộc {ALLOWED[column.name]}")
                    row.append(value)
                if row[-1] > date.today().isoformat():
                    raise SourceError(f"{where}, cột decided_on: {row[-1]} là ngày trong tương lai")
                pair = tuple(row[:2])
                if pair in seen:
                    raise SourceError(f"{where}: cặp {pair} đã có ở dòng trước")
                seen.add(pair)
                rows.append(tuple(row))
    except (csv.Error, UnicodeDecodeError) as e:
        raise SourceError(f"{path.name}: tệp hỏng cấu trúc ({e})") from e
    return rows


def load_resolution(con: sqlite3.Connection, rows: list[tuple]) -> None:
    con.executemany(f"INSERT INTO po_resolution VALUES ({', '.join('?' * len(PO_RESOLUTION.columns))})", rows)
