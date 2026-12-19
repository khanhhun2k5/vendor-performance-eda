"""1.1 Dữ liệu thiếu — Hình 1.1 (bốn bước, Hair 2019 ch. 2).

Phần tính toán dùng thư viện: DuckDB (đếm trên toàn bộ CSV), ``scipy.stats.chi2_contingency``
(thiếu có phụ thuộc nhóm quan sát được?), ``pyampute`` (Little's MCAR test, t-test từng cặp).
Mã ở đây chỉ ghép nối và áp các bước quyết định của quy trình.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

from ..config import MISSING_TOKENS, THRESHOLDS, Source, Thresholds
from ..io import lit, q, raw_view


# --------------------------------------------------------------------------
# Bước 2 — mức độ thiếu
# --------------------------------------------------------------------------
def missing_profile(con: duckdb.DuckDBPyConnection, source: Source) -> pd.DataFrame:
    """Đếm NULL, chuỗi trắng và chuỗi thiếu ẩn cho từng cột, một lần quét CSV.

    Tách ba loại vì chúng khác bản chất: NULL là ô rỗng thật; chuỗi trắng là lỗi định dạng
    bị đọc thành giá trị; token như ``Unknown`` là thiếu ẩn (disguised missing).
    """
    tokens = ", ".join(lit(t) for t in MISSING_TOKENS)
    parts = ["COUNT(*) AS n_rows"]
    for c in source.columns:
        col = q(c.name)
        parts += [
            f"COUNT(*) - COUNT({col}) AS {q(c.name + '|null')}",
            f"COUNT(*) FILTER (WHERE {col} IS NOT NULL AND TRIM({col}) = '') AS {q(c.name + '|blank')}",
            f"COUNT(*) FILTER (WHERE LOWER(TRIM({col})) IN ({tokens})) AS {q(c.name + '|token')}",
        ]
    row = con.execute(f"SELECT {', '.join(parts)} FROM {q(raw_view(source))}").df().iloc[0]
    n = int(row["n_rows"])
    records = []
    for c in source.columns:
        null, blank, token = (int(row[f"{c.name}|{k}"]) for k in ("null", "blank", "token"))
        total = null + blank + token
        records.append({
            "source": source.name, "column": c.name, "n_rows": n,
            "n_null": null, "n_blank": blank, "n_token": token, "n_missing": total,
            "missing_rate": total / n if n else np.nan,
            "allowed_by_dictionary": c.nullable,
        })
    return pd.DataFrame.from_records(records)


def missing_expr(column: str) -> str:
    """Biểu thức SQL: ô bị coi là thiếu (NULL, trắng hoặc token)."""
    tokens = ", ".join(lit(t) for t in MISSING_TOKENS)
    col = q(column)
    return f"({col} IS NULL OR TRIM({col}) = '' OR LOWER(TRIM({col})) IN ({tokens}))"


def row_missing_distribution(con: duckdb.DuckDBPyConnection, source: Source) -> pd.DataFrame:
    """Số dòng theo số ô thiếu trên dòng (Hair RoT 2-1 xét cả theo quan sát)."""
    count = " + ".join(f"CAST({missing_expr(c.name)} AS INTEGER)" for c in source.columns)
    df = con.execute(
        f"SELECT {count} AS n_missing_cells, COUNT(*) AS n_rows "
        f"FROM {q(raw_view(source))} GROUP BY ALL ORDER BY 1"
    ).df()
    df["row_missing_rate"] = df["n_missing_cells"] / len(source.columns)
    df.insert(0, "source", source.name)
    return df


def missing_patterns(con: duckdb.DuckDBPyConnection, source: Source, top: int = 20) -> pd.DataFrame:
    """Các tổ hợp cột cùng thiếu, xếp theo tần suất (khuôn mẫu thiếu)."""
    flags = ", ".join(f"{missing_expr(c.name)} AS {q(c.name)}" for c in source.columns)
    df = con.execute(
        f"SELECT *, COUNT(*) AS n_rows FROM (SELECT {flags} FROM {q(raw_view(source))}) "
        f"GROUP BY ALL ORDER BY n_rows DESC LIMIT {int(top)}"
    ).df()
    names = [c.name for c in source.columns]
    df.insert(0, "pattern", df[names].apply(lambda r: "+".join(r.index[r.astype(bool)]) or "(đủ)", axis=1))
    df.insert(0, "source", source.name)
    return df[["source", "pattern", "n_rows"]]


# --------------------------------------------------------------------------
# Bước 3 — chẩn đoán tính ngẫu nhiên
# --------------------------------------------------------------------------
def missing_by_group(con: duckdb.DuckDBPyConnection, source: Source, column: str,
                     group: str) -> tuple[pd.DataFrame, dict]:
    """Tỷ lệ thiếu của ``column`` theo nhóm ``group`` + kiểm định χ² độc lập.

    Thiếu phụ thuộc biến quan sát được (nhóm) là dấu hiệu MAR, bác bỏ MCAR
    (Hair ch. 2, đánh giá tính ngẫu nhiên bằng so sánh nhóm).
    """
    table = con.execute(
        f"SELECT {q(group)} AS grp, COUNT(*) FILTER (WHERE {missing_expr(column)}) AS n_missing, "
        f"COUNT(*) AS n_rows FROM {q(raw_view(source))} GROUP BY 1 ORDER BY 1"
    ).df()
    table["missing_rate"] = table["n_missing"] / table["n_rows"]
    table.insert(0, "column", column)
    table.insert(0, "source", source.name)
    result = {"source": source.name, "column": column, "group": group,
              "chi2": np.nan, "dof": np.nan, "p_value": np.nan, "cramers_v": np.nan,
              "n_groups_with_missing": int((table["n_missing"] > 0).sum())}
    obs = np.column_stack([table["n_missing"], table["n_rows"] - table["n_missing"]])
    obs = obs[obs.sum(axis=1) > 0]
    if obs.shape[0] >= 2 and obs[:, 0].sum() > 0 and obs[:, 1].sum() > 0:
        res = stats.chi2_contingency(obs)
        result.update(chi2=float(res.statistic), dof=int(res.dof), p_value=float(res.pvalue),
                      cramers_v=float(stats.contingency.association(obs, method="cramer")))
    return table, result


def little_mcar(frame: pd.DataFrame) -> float:
    """p-value của Little's MCAR test (pyampute) trên các cột số có thiếu.

    H0: thiếu hoàn toàn ngẫu nhiên. Cần ≥ 2 cột số và có ít nhất một ô thiếu.
    """
    from pyampute.exploration.mcar_statistical_tests import MCARTest

    num = frame.select_dtypes("number").astype(float)
    num = num.loc[:, num.nunique(dropna=True) > 1]          # cột hằng làm ma trận hiệp phương sai suy biến
    if num.shape[1] < 2 or not num.isna().any().any():
        return float("nan")
    try:
        return float(MCARTest(method="little").little_mcar_test(num))
    except np.linalg.LinAlgError:
        return float("nan")                                  # → decide_missing: "chẩn đoán lại"


def mcar_t_tests(frame: pd.DataFrame) -> pd.DataFrame:
    """Ma trận p-value t-test: giá trị cột B có khác giữa nhóm thiếu/không thiếu cột A (pyampute)."""
    from pyampute.exploration.mcar_statistical_tests import MCARTest

    num = frame.select_dtypes("number").astype(float)
    return MCARTest(method="ttest").mcar_t_tests(num)


# --------------------------------------------------------------------------
# Bốn bước của Hình 1.1
# --------------------------------------------------------------------------
@dataclass
class MissingDecision:
    column: str
    missing_rate: float
    steps: list[str] = field(default_factory=list)
    mechanism: str = "chưa xác định"
    action: str = ""

    def as_dict(self) -> dict:
        return {"column": self.column, "missing_rate": self.missing_rate,
                "mechanism": self.mechanism, "action": self.action, "steps": " → ".join(self.steps)}


def decide_missing(column: str, missing_rate: float, *, ignorable: bool = False,
                   randomness_p: float | None = None, want_impute: bool = False,
                   complete_cases_sufficient: bool = True,
                   th: Thresholds = THRESHOLDS) -> MissingDecision:
    """Đi qua bốn bước nhận diện và xử lý dữ liệu thiếu (Hình 1.1).

    ``ignorable``: thiếu do thiết kế/nghiệp vụ (ví dụ trường chỉ ghi khi vượt ngưỡng) —
    xác nhận với chủ dữ liệu, không suy từ số liệu.
    ``randomness_p``: p-value nhỏ nhất trong các chẩn đoán (Little's MCAR, χ² theo nhóm).
    Không bác bỏ được H0 chưa chứng minh MCAR; MNAR không kiểm định được từ dữ liệu.
    """
    d = MissingDecision(column, float(missing_rate))
    if missing_rate == 0:
        d.steps.append("B2: không thiếu")
        d.mechanism, d.action = "không có", "không cần xử lý"
        return d
    # Bước 1
    if ignorable:
        d.steps.append("B1: cơ chế thiếu có thể bỏ qua")
        d.mechanism = "bỏ qua được (theo thiết kế)"
        d.action = "áp dụng kỹ thuật chuyên biệt cho cơ chế thiếu có thể bỏ qua; ghi rõ quy tắc nghiệp vụ"
        return d
    d.steps.append("B1: không bỏ qua được")
    # Bước 2 — mức độ (Hair RoT 2-1)
    if missing_rate < th.missing_ignorable:
        d.steps.append(f"B2: {missing_rate:.1%} < {th.missing_ignorable:.0%}, chưa đáng kể")
    else:
        d.steps.append(f"B2: {missing_rate:.1%} ≥ {th.missing_ignorable:.0%}, đáng kể")
        if missing_rate >= th.missing_drop_candidate:
            d.steps.append(f"phân tích biến: ≥ {th.missing_drop_candidate:.0%} → ứng viên loại biến, "
                           "chỉ loại nếu có biến thay thế và so kết quả có/không loại")
    # Bước 3 — tính ngẫu nhiên
    if randomness_p is None or np.isnan(randomness_p):
        d.steps.append("B3: chưa đủ dữ kiện chẩn đoán")
        d.mechanism = "chưa xác định"
        d.action = "chẩn đoán lại (χ² theo nhóm, Little's MCAR) trước khi chọn cách xử lý"
        return d
    if randomness_p < th.alpha:
        d.steps.append(f"B3: p = {randomness_p:.3g} < {th.alpha} → không MCAR")
        d.mechanism = "MAR (hoặc MNAR — không kiểm định được)"
        d.action = "phương pháp dựa trên mô hình: hợp lý cực đại/EM hoặc điền khuyết đa lần"
        return d
    d.steps.append(f"B3: p = {randomness_p:.3g} ≥ {th.alpha} → chưa bác bỏ MCAR")
    d.mechanism = "MCAR (chưa bác bỏ)"
    # Bước 4 — chọn phương pháp (Hair RoT 2-2)
    if not want_impute:
        if complete_cases_sufficient and missing_rate < th.missing_ignorable:
            d.action = "phân tích các quan sát đầy đủ"
        else:
            d.action = "phân tích các tập con sẵn có (all-available)"
    elif missing_rate > th.missing_high:
        d.action = "điền khuyết dựa trên hồi quy (> 20 % với MCAR — Hair RoT 2-2)"
    else:
        d.action = ("giá trị đã biết: thay thế quan sát / hot-deck, cold-deck; "
                    "giá trị tính toán: trung bình hoặc hồi quy")
    d.steps.append("B4: " + d.action)
    return d
