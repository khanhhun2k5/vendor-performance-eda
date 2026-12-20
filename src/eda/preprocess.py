"""Tiền xử lý tối thiểu, chỉ khi cần cho phân tích — không sửa tệp raw.

Hai tầng dữ liệu:
- ``raw_<nguồn>``: CSV raw dạng chuỗi. Mục 1 (chất lượng) soi trực tiếp tầng này để thấy
  đúng hiện trạng nguồn.
- ``<nguồn>``: view tiền xử lý dùng cho mục 1.4–1.7 và 2–5. Chỉ gồm các phép bắt buộc để
  tính toán được, mỗi phép đều được đếm trong :func:`preprocess_log`:

  ====================  ============================================================
  Loại cột              Phép tiền xử lý
  ====================  ============================================================
  văn bản, mã nhóm      bỏ khoảng trắng đầu/cuối, gộp khoảng trắng liên tiếp;
                        chuỗi rỗng và token thiếu ẩn (Unknown, N/A…) → NULL
  mã chuỗi (InventoryId) chỉ bỏ khoảng trắng đầu/cuối; giữ nguyên số 0 đầu
  số, tiền, ngày        bỏ khoảng trắng rồi ép kiểu an toàn; thất bại → NULL
  ====================  ============================================================

Không điền khuyết, không loại ngoại lệ, không loại trùng ở tầng này: các quyết định đó cần
xác minh với nguồn (Hình 1.1, 1.7) và được ghi trong bảng quyết định, không tự động áp dụng.
"""
from __future__ import annotations

import duckdb
import pandas as pd

from .config import DATE_FORMAT, DUCKDB_TYPE, MISSING_TOKENS, Kind, Source


def _q(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _lit(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


TOKENS_SQL = ", ".join(_lit(t) for t in MISSING_TOKENS)


def clean_expr(col_sql: str, kind: Kind) -> str:
    """Biểu thức SQL tiền xử lý một cột chuỗi raw về kiểu cần dùng.

    ``TRIM`` trước khi ép kiểu còn để DuckDB ≥ 2.0 không đẩy phép ép xuống trình đọc CSV
    (đẩy xuống thì giá trị như ``Unknown`` làm hỏng cả truy vấn thay vì thành NULL).
    """
    trimmed = f"TRIM({col_sql})"
    if kind is Kind.ID_TEXT:
        return f"CASE WHEN {trimmed} = '' OR LOWER({trimmed}) IN ({TOKENS_SQL}) THEN NULL ELSE {trimmed} END"
    if kind in (Kind.TEXT, Kind.CATEGORY):
        norm = f"regexp_replace({trimmed}, '\\s+', ' ', 'g')"
        return f"CASE WHEN {trimmed} = '' OR LOWER({trimmed}) IN ({TOKENS_SQL}) THEN NULL ELSE {norm} END"
    if kind is Kind.DATE:
        return f"TRY_STRPTIME({trimmed}, {_lit(DATE_FORMAT)})::DATE"
    return f"TRY_CAST({trimmed} AS {DUCKDB_TYPE[kind]})"


def preprocess_log(con: duckdb.DuckDBPyConnection, source: Source, raw_view: str) -> pd.DataFrame:
    """Đếm số ô bị thay đổi bởi từng phép tiền xử lý (một lần quét)."""
    parts = ["COUNT(*) AS n_rows"]
    for c in source.columns:
        col = _q(c.name)
        t = f"TRIM({col})"
        parts += [
            f"COUNT(*) FILTER (WHERE {col} <> {t}) AS {_q(c.name + '|trimmed')}",
            f"COUNT(*) FILTER (WHERE {col} IS NOT NULL AND {t} = '') AS {_q(c.name + '|blank_to_null')}",
        ]
        if c.kind in (Kind.TEXT, Kind.CATEGORY, Kind.ID_TEXT):
            parts.append(
                f"COUNT(*) FILTER (WHERE LOWER({t}) IN ({TOKENS_SQL})) AS {_q(c.name + '|token_to_null')}")
        if c.kind in (Kind.TEXT, Kind.CATEGORY):
            parts.append(
                f"COUNT(*) FILTER (WHERE regexp_matches({t}, '\\s{{2,}}')) AS {_q(c.name + '|spaces_collapsed')}")
        elif c.kind is not Kind.ID_TEXT:
            parts.append(f"COUNT(*) FILTER (WHERE {t} <> '' AND {clean_expr(col, c.kind)} IS NULL) "
                         f"AS {_q(c.name + '|cast_to_null')}")
    row = con.execute(f"SELECT {', '.join(parts)} FROM {_q(raw_view)}").df().iloc[0]
    recs = []
    for c in source.columns:
        for op in ("trimmed", "blank_to_null", "token_to_null", "spaces_collapsed", "cast_to_null"):
            key = f"{c.name}|{op}"
            if key in row.index and int(row[key]) > 0:
                recs.append({"source": source.name, "column": c.name, "kind": c.kind.value,
                             "operation": op, "n_cells": int(row[key]),
                             "share": int(row[key]) / int(row["n_rows"])})
    return pd.DataFrame(recs, columns=["source", "column", "kind", "operation", "n_cells", "share"])
