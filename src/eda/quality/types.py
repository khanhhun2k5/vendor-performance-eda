"""1.2 Kiểu dữ liệu — Hình 1.2.

Xác định kiểu cần dùng theo vai trò (``config.Kind``), lấy kiểu thực tế mà trình đọc
DuckDB tự nhận (``sniff_csv``), rồi đối chiếu: đếm giá trị ép kiểu thất bại bằng
``TRY_CAST`` và lưu mẫu giá trị thất bại để kiểm tra lại.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from ..config import Kind, Source
from ..io import cast_expr, lit, q, raw_view

_TEXT_KINDS = (Kind.TEXT, Kind.ID_TEXT, Kind.CATEGORY)


def sniffed_types(con: duckdb.DuckDBPyConnection, source: Source, raw_dir: Path) -> dict[str, str]:
    """Kiểu DuckDB tự nhận khi đọc CSV (kiểu "thực tế" nếu không khai báo)."""
    path = (Path(raw_dir) / source.file).as_posix()
    cols = con.execute(f"SELECT Columns FROM sniff_csv({lit(path)}, sample_size = -1)").fetchone()[0]
    return {c["name"]: c["type"] for c in cols}


def type_check(con: duckdb.DuckDBPyConnection, source: Source,
               detected: dict[str, str] | None = None, examples: int = 5) -> pd.DataFrame:
    """Một dòng mỗi cột: kiểu cần dùng, kiểu tự nhận, số ép kiểu thất bại, mẫu lỗi."""
    parts = []
    for c in source.columns:
        col = q(c.name)
        # văn bản không ép kiểu: không có "ép kiểu thất bại" (token thiếu ẩn đếm ở 1.1)
        fail = ("FALSE" if c.kind in _TEXT_KINDS
                else f"{col} IS NOT NULL AND TRIM({col}) <> '' AND {cast_expr(col, c.kind)} IS NULL")
        parts += [f"COUNT({col}) AS {q(c.name + '|nonnull')}",
                  f"COUNT(*) FILTER (WHERE {fail}) AS {q(c.name + '|fail')}"]
        if c.kind in (Kind.ID_TEXT, Kind.ID_INT):
            # số 0 đầu: ép sang số sẽ làm mất (ví dụ 00125 → 125)
            parts.append(f"COUNT(*) FILTER (WHERE regexp_matches({col}, '^0\\d')) "
                         f"AS {q(c.name + '|lead0')}")
    row = con.execute(f"SELECT {', '.join(parts)} FROM {q(raw_view(source))}").df().iloc[0]
    records = []
    for c in source.columns:
        n_fail = int(row[f"{c.name}|fail"])
        sample_vals = ""
        if n_fail:
            col = q(c.name)
            vals = con.execute(
                f"SELECT {col} AS v, COUNT(*) AS n FROM {q(raw_view(source))} "
                f"WHERE {col} IS NOT NULL AND TRIM({col}) <> '' AND {cast_expr(col, c.kind)} IS NULL "
                f"GROUP BY 1 ORDER BY n DESC LIMIT {int(examples)}"
            ).fetchall()
            sample_vals = "; ".join(f"{v!r}×{n}" for v, n in vals)
        lead0 = int(row.get(f"{c.name}|lead0", 0) or 0)
        records.append({
            "source": source.name, "column": c.name, "kind": c.kind.value,
            "expected_type": c.duckdb_type,
            "detected_type": (detected or {}).get(c.name, ""),
            "n_nonnull": int(row[f"{c.name}|nonnull"]), "n_cast_fail": n_fail,
            "n_leading_zero": lead0,
            "cast_fail_examples": sample_vals,
            "note": _note(c.kind, c.duckdb_type, (detected or {}).get(c.name, ""), lead0),
        })
    return pd.DataFrame.from_records(records)


def _note(kind: Kind, expected: str, detected: str, lead0: int) -> str:
    notes = []
    if kind is Kind.ID_TEXT and lead0:
        notes.append("giữ chuỗi để bảo toàn số 0 đầu")
    if kind is Kind.ID_INT and lead0:
        notes.append("có số 0 đầu → cân nhắc giữ dạng chuỗi")
    if detected and kind is Kind.MONEY and detected.upper() == "DOUBLE":
        notes.append("trình đọc nhận DOUBLE; tiền dùng DECIMAL để tránh sai số làm tròn")
    if detected and kind is Kind.QUANTITY and detected.upper() not in ("BIGINT", "INTEGER", "SMALLINT"):
        notes.append(f"số lượng nhận {detected}, cần số nguyên")
    if detected and kind is Kind.CATEGORY and detected.upper() in ("BIGINT", "INTEGER", "DOUBLE"):
        notes.append("mã nhóm bị nhận là số; giữ chuỗi, không tính toán trên mã")
    return "; ".join(notes)
