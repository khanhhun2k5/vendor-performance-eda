"""3. Phân tích đặc trưng — mức độ tập trung và tần suất (docs/Chất lượng dữ liệu, D1–D2).

Tổng hợp trên toàn bộ CSV bằng DuckDB; chỉ số tập trung HHI và Gini tính trên bảng
tổng hợp nhỏ (Gini lấy từ đường Lorenz bằng ``numpy.trapezoid``).
"""
from __future__ import annotations

import duckdb
import numpy as np
import pandas as pd

from .io import q


def concentration(con: duckdb.DuckDBPyConnection, table: str, by: str, measure: str) -> pd.DataFrame:
    """Xếp hạng ``by`` theo tổng ``measure``, tỷ trọng và tỷ trọng tích lũy (Pareto)."""
    df = con.execute(
        f"SELECT {q(by)} AS key, CAST(SUM({q(measure)}) AS DOUBLE) AS total, COUNT(*) AS n_rows "
        f"FROM {q(table)} WHERE {q(by)} IS NOT NULL GROUP BY 1 ORDER BY total DESC"
    ).df()
    tot = df["total"].sum()
    df["share"] = df["total"] / tot if tot else np.nan
    df["cum_share"] = df["share"].cumsum()
    df["rank"] = np.arange(1, len(df) + 1)
    df["cum_key_share"] = df["rank"] / len(df)
    df.insert(0, "measure", measure)
    df.insert(0, "by", by)
    df.insert(0, "table", table)
    return df


def concentration_indices(pareto: pd.DataFrame) -> dict:
    """HHI (tổng bình phương tỷ trọng), Gini, số khóa chiếm 80 % tổng."""
    s = pareto["share"].clip(lower=0).to_numpy()
    asc = np.sort(s)
    lorenz = np.concatenate([[0], np.cumsum(asc)]) / asc.sum() if asc.sum() else np.zeros(len(asc) + 1)
    x = np.linspace(0, 1, len(lorenz))
    gini = 1 - 2 * np.trapezoid(lorenz, x)
    n80 = int((pareto["cum_share"] < 0.8).sum() + 1) if len(pareto) else 0
    return {"table": pareto["table"].iat[0] if len(pareto) else "", "by": pareto["by"].iat[0] if len(pareto) else "",
            "measure": pareto["measure"].iat[0] if len(pareto) else "", "n_keys": len(pareto),
            "hhi": float(np.sum(s ** 2)), "gini": float(gini),
            "n_keys_80pct": n80, "share_keys_80pct": n80 / len(pareto) if len(pareto) else np.nan}


def frequency(con: duckdb.DuckDBPyConnection, table: str, column: str, top: int = 30) -> pd.DataFrame:
    """Tần suất một biến phân loại (Store, Size, Classification…)."""
    df = con.execute(
        f"SELECT {q(column)} AS value, COUNT(*) AS n FROM {q(table)} GROUP BY 1 ORDER BY n DESC"
    ).df()
    df["share"] = df["n"] / df["n"].sum()
    df.insert(0, "column", column)
    df.insert(0, "table", table)
    return df.head(top)
