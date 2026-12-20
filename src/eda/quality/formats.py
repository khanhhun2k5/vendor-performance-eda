"""1.3 Định dạng — Hình 1.3.

Xác định quy ước nguồn → nhận diện sai khác → xác nhận quy ước → chuẩn hóa cách ghi →
kiểm tra sau chuẩn hóa. Screen định dạng chạy bằng pandera trên chuỗi thô.
"""
from __future__ import annotations

import duckdb
import pandas as pd
import pandera.pandas as pa

from ..config import FORMAT_PATTERN, SLASH_DATE_PATTERN, Kind, Source
from ..io import lit, q, raw_view

_TEXTUAL = (Kind.ID_TEXT, Kind.TEXT, Kind.CATEGORY)


def format_schema(source: Source) -> pa.DataFrameSchema:
    """Schema pandera cho chuỗi thô: mẫu theo kiểu + không có khoảng trắng thừa."""
    cols = {}
    for c in source.columns:
        checks = []
        if c.kind in FORMAT_PATTERN:
            checks.append(pa.Check.str_matches(FORMAT_PATTERN[c.kind],
                                               name=f"dinh_dang_{c.kind.value}"))
        if c.kind in _TEXTUAL:
            checks.append(pa.Check(lambda s: s == s.str.strip(), name="khoang_trang_dau_cuoi"))
            checks.append(pa.Check(lambda s: ~s.str.contains(r"\s{2,}", regex=True),
                                   name="nhieu_khoang_trang_lien_tiep"))
        cols[c.name] = pa.Column(checks=checks, nullable=True, required=True)
    return pa.DataFrameSchema(cols, strict=True, name=f"format_{source.name}")


def format_sql(source: Source) -> str:
    return f"SELECT {', '.join(q(c.name) for c in source.columns)} FROM {q(raw_view(source))}"


def date_conventions(con: duckdb.DuckDBPyConnection, source: Source) -> pd.DataFrame:
    """Phân loại cách ghi ngày: ISO, có "/" mơ hồ (cả hai phần ≤ 12), có "/" rõ, khác.

    "03/04/2026" mơ hồ: chỉ xác nhận được khi biết quy ước nguồn.
    """
    rows = []
    for c in source.columns:
        if c.kind is not Kind.DATE:
            continue
        col = q(c.name)
        p = lit(SLASH_DATE_PATTERN)
        a = f"TRY_CAST(regexp_extract({col}, {p}, 1) AS INTEGER)"
        b = f"TRY_CAST(regexp_extract({col}, {p}, 2) AS INTEGER)"
        r = con.execute(f"""
            SELECT COUNT(*) FILTER (WHERE regexp_matches({col}, {lit(FORMAT_PATTERN[Kind.DATE])})) AS iso,
                   COUNT(*) FILTER (WHERE regexp_matches({col}, {p}) AND {a} <= 12 AND {b} <= 12) AS slash_ambiguous,
                   COUNT(*) FILTER (WHERE regexp_matches({col}, {p}) AND NOT ({a} <= 12 AND {b} <= 12)) AS slash_clear,
                   COUNT({col}) AS n_nonnull,
                   MIN({col}) FILTER (WHERE regexp_matches({col}, {lit(FORMAT_PATTERN[Kind.DATE])})) AS min_iso,
                   MAX({col}) FILTER (WHERE regexp_matches({col}, {lit(FORMAT_PATTERN[Kind.DATE])})) AS max_iso
            FROM {q(raw_view(source))}""").df().iloc[0]
        other = int(r.n_nonnull) - int(r.iso) - int(r.slash_ambiguous) - int(r.slash_clear)
        rows.append({"source": source.name, "column": c.name, "n_nonnull": int(r.n_nonnull),
                     "iso_yyyy_mm_dd": int(r.iso), "slash_ambiguous": int(r.slash_ambiguous),
                     "slash_clear": int(r.slash_clear), "other": other,
                     "min_iso": r.min_iso, "max_iso": r.max_iso,
                     "convention": "ISO 8601" if other == 0 and r.iso == r.n_nonnull else "cần xác nhận"})
    return pd.DataFrame(rows)


def normalize_sql(col_sql: str) -> str:
    """Chuẩn hóa cách ghi văn bản: bỏ khoảng trắng đầu/cuối, gộp khoảng trắng, chữ hoa."""
    return f"UPPER(regexp_replace(TRIM({col_sql}), '\\s+', ' ', 'g'))"


def text_variants(con: duckdb.DuckDBPyConnection, source: Source) -> pd.DataFrame:
    """Kiểm tra sau chuẩn hóa: số giá trị đổi khi chuẩn hóa và số biến thể gộp lại."""
    rows = []
    for c in source.columns:
        if c.kind not in _TEXTUAL:
            continue
        col = q(c.name)
        r = con.execute(f"""
            SELECT COUNT(DISTINCT {col}) AS n_distinct_raw,
                   COUNT(DISTINCT {normalize_sql(col)}) AS n_distinct_normalized,
                   COUNT(*) FILTER (WHERE {col} <> TRIM({col})) AS n_changed_by_trim
            FROM {q(raw_view(source))}""").df().iloc[0]
        rows.append({"source": source.name, "column": c.name,
                     "n_distinct_raw": int(r.n_distinct_raw),
                     "n_distinct_normalized": int(r.n_distinct_normalized),
                     "n_variants_merged": int(r.n_distinct_raw) - int(r.n_distinct_normalized),
                     "n_changed_by_trim": int(r.n_changed_by_trim)})
    return pd.DataFrame(rows)


def variant_examples(con: duckdb.DuckDBPyConnection, source: Source, column: str,
                     top: int = 10) -> pd.DataFrame:
    """Các nhóm cách ghi khác nhau quy về cùng một giá trị chuẩn hóa (để xác minh)."""
    col = q(column)
    return con.execute(f"""
        SELECT {normalize_sql(col)} AS normalized, list(DISTINCT {col}) AS raw_variants,
               COUNT(DISTINCT {col}) AS n_variants, COUNT(*) AS n_rows
        FROM {q(raw_view(source))} WHERE {col} IS NOT NULL
        GROUP BY 1 HAVING COUNT(DISTINCT {col}) > 1 ORDER BY n_rows DESC LIMIT {int(top)}""").df()
