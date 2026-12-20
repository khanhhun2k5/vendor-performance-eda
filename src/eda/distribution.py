"""2. Phân phối — Hình 3 (đơn biến), Hình 4 (theo nhóm, từng cặp), Hình 5 (tính chuẩn).

Thống kê mô tả toàn nguồn: DuckDB ``SUMMARIZE`` (phân vị xấp xỉ) và ``skewness``/``kurtosis``.
Trên mẫu: ``scipy.stats`` (skewtest/kurtosistest = z độ lệch/độ nhọn của Hair, Shapiro,
D'Agostino K², probplot cho hệ số tương quan Q-Q r_Q của Johnson & Wichern §4.6,
Box-Cox §4.8, Yeo-Johnson, Levene, Kruskal), ``statsmodels`` (Lilliefors),
``pingouin`` (ma trận tương quan từng cặp).
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import duckdb
import numpy as np
import pandas as pd
import pingouin as pg
from scipy import stats
from statsmodels.stats.diagnostic import lilliefors

from .config import THRESHOLDS, Thresholds
from .io import q


# --------------------------------------------------------------------------
# Hình 3 — đơn biến
# --------------------------------------------------------------------------
def summarize_sql(con: duckdb.DuckDBPyConnection, table: str, columns: Sequence[str]) -> pd.DataFrame:
    """Hồ sơ cột trên toàn nguồn bằng DuckDB ``SUMMARIZE`` + độ lệch, độ nhọn (excess)."""
    cols = ", ".join(q(c) for c in columns)
    prof = con.execute(f"SUMMARIZE SELECT {cols} FROM {q(table)}").df()
    shape = con.execute("SELECT " + ", ".join(
        f"skewness(CAST({q(c)} AS DOUBLE)) AS {q(c + '|skew')}, "
        f"kurtosis(CAST({q(c)} AS DOUBLE)) AS {q(c + '|kurt')}" for c in columns)
        + f" FROM {q(table)}").df().iloc[0]
    prof["skewness"] = [shape[f"{c}|skew"] for c in prof["column_name"]]
    prof["excess_kurtosis"] = [shape[f"{c}|kurt"] for c in prof["column_name"]]
    prof.insert(0, "table", table)
    return prof


def describe(s: pd.Series) -> dict:
    """Vị trí, phân tán, hình dạng của một biến định lượng (bỏ NaN)."""
    x = pd.to_numeric(s, errors="coerce").dropna().to_numpy(dtype=float)
    if len(x) == 0:
        return {"n": 0}
    d = stats.describe(x)
    q1, med, q3 = np.quantile(x, [0.25, 0.5, 0.75])
    sd = float(np.sqrt(d.variance)) if len(x) > 1 else np.nan
    return {
        "n": int(d.nobs), "mean": float(d.mean), "sd": sd, "min": float(d.minmax[0]),
        "q1": float(q1), "median": float(med), "q3": float(q3), "max": float(d.minmax[1]),
        "iqr": float(q3 - q1), "skewness": float(d.skewness), "excess_kurtosis": float(d.kurtosis),
        "cv": sd / float(d.mean) if d.mean else np.nan,
        # Hair RoT 2-5: mean/sd < 4 → biến đổi có tác dụng rõ
        "mean_sd_ratio": float(d.mean) / sd if sd else np.nan,
        "share_zero": float(np.mean(x == 0)),
        "fd_bins": len(np.histogram_bin_edges(x, bins="fd")) - 1,
    }


# --------------------------------------------------------------------------
# Hình 5 — tính chuẩn
# --------------------------------------------------------------------------
def normality(s: pd.Series, th: Thresholds = THRESHOLDS) -> dict:
    """Các chỉ số sai lệch so với phân phối chuẩn và kết luận "đáng kể?".

    Đáng kể khi kiểm định bác bỏ ở mức alpha VÀ (n < 200 hoặc vượt ngưỡng thực hành
    về độ lệch/độ nhọn) — vì với n lớn kiểm định bác bỏ cả sai lệch rất nhỏ (Hair ch. 2).
    """
    x = pd.to_numeric(s, errors="coerce").dropna().to_numpy(dtype=float)
    n = len(x)
    res: dict = {"n": n}
    if n < 8 or np.ptp(x) == 0:
        res["material"] = None
        res["note"] = "không đủ dữ liệu hoặc hằng số"
        return res
    skew, kurt = float(stats.skew(x)), float(stats.kurtosis(x))
    zs, ps = stats.skewtest(x)
    zk, pk = (stats.kurtosistest(x) if n >= 20 else (np.nan, np.nan))
    k2, pk2 = stats.normaltest(x) if n >= 20 else (np.nan, np.nan)
    sw, psw = stats.shapiro(x) if n <= th.shapiro_max_n else (np.nan, np.nan)
    ks, pks = lilliefors(x, dist="norm", pvalmethod="table")
    (_, _), (_, _, r_q) = stats.probplot(x, dist="norm")
    res.update(skewness=skew, excess_kurtosis=kurt, z_skewness=float(zs), p_skewness=float(ps),
               z_kurtosis=float(zk), p_kurtosis=float(pk), dagostino_k2=float(k2), p_dagostino=float(pk2),
               shapiro_w=float(sw), p_shapiro=float(psw), lilliefors_d=float(ks), p_lilliefors=float(pks),
               qq_r=float(r_q))
    pvals = [p for p in (ps, pk, pk2, psw, pks) if np.isfinite(p)]
    rejected = any(p < th.alpha for p in pvals)
    practical = abs(skew) > th.practical_skew or abs(kurt) > th.practical_kurtosis
    res["tests_reject"] = rejected
    res["material"] = bool(rejected and (n < th.normality_large_n or practical))
    return res


def transforms(x: np.ndarray) -> dict[str, tuple[np.ndarray, str]]:
    """Phép biến đổi phù hợp với miền giá trị và chiều lệch (Hair ch. 2; J&W §4.8)."""
    out: dict[str, tuple[np.ndarray, str]] = {}
    skew = stats.skew(x)
    mn = x.min()
    if skew > 0:
        if mn > 0:
            out["log"] = (np.log(x), "log(x)")
            bc, lam = stats.boxcox(x)
            out["boxcox"] = (bc, f"Box-Cox λ={lam:.3f}")
        if mn >= 0:
            out["log1p"] = (np.log1p(x), "log(1+x)")
            out["sqrt"] = (np.sqrt(x), "√x")
    else:
        out["square"] = (np.square(x - mn), "(x − min)²")
    yj, lam = stats.yeojohnson(x)
    out["yeojohnson"] = (yj, f"Yeo-Johnson λ={lam:.3f}")
    return out


@dataclass
class NormalityAssessment:
    column: str
    original: dict
    tried: list[dict] = field(default_factory=list)
    chosen: str = "giữ nguyên"
    conclusion: str = ""

    def table(self) -> pd.DataFrame:
        rows = [{"column": self.column, "transform": "gốc", **self.original}]
        rows += [{"column": self.column, **t} for t in self.tried]
        return pd.DataFrame(rows)


def assess_normality(s: pd.Series, column: str = "", th: Thresholds = THRESHOLDS,
                     max_rounds: int = 1) -> NormalityAssessment:
    """Vòng của Hình 5: đánh giá → sai lệch đáng kể? → biến đổi → kiểm tra lại.

    Chọn phép biến đổi đưa |độ lệch| về gần 0 nhất, ưu tiên phép dễ diễn giải
    (log, √) khi chênh lệch không lớn. Giữ biến gốc khi diễn giải (Hair RoT 2-5).
    """
    x = pd.to_numeric(s, errors="coerce").dropna().to_numpy(dtype=float)
    a = NormalityAssessment(column, normality(pd.Series(x), th))
    a.original["mean_sd_ratio"] = describe(pd.Series(x)).get("mean_sd_ratio", np.nan)
    if not a.original.get("material"):
        a.conclusion = "sai lệch không đáng kể theo yêu cầu phương pháp → tiếp tục phân tích"
        return a
    if not np.isnan(a.original["mean_sd_ratio"]) and a.original["mean_sd_ratio"] >= th.transform_mean_sd_ratio:
        a.conclusion = ("sai lệch đáng kể nhưng mean/sd ≥ 4 → biến đổi ít tác dụng (Hair RoT 2-5); "
                        "cân nhắc phương pháp bền vững")
        return a
    interpretable = ("log", "log1p", "sqrt")
    for _ in range(max_rounds):
        for name, (tx, label) in transforms(x).items():
            r = normality(pd.Series(tx), th)
            a.tried.append({"transform": label, "key": name, **r})
        if not a.tried:
            break
        best = min(a.tried, key=lambda t: abs(t.get("skewness", np.inf)))
        easy = [t for t in a.tried if t["key"] in interpretable]
        if easy:
            best_easy = min(easy, key=lambda t: abs(t.get("skewness", np.inf)))
            if abs(best_easy["skewness"]) - abs(best["skewness"]) < 0.25:
                best = best_easy
        a.chosen = best["transform"]
        a.conclusion = (f"chọn {best['transform']}: |skew| {abs(a.original['skewness']):.2f} → "
                        f"{abs(best['skewness']):.2f}; "
                        + ("hết sai lệch đáng kể" if not best.get("material")
                           else "vẫn còn sai lệch → dùng phương pháp phi tham số/bền vững"))
    return a


# --------------------------------------------------------------------------
# Hình 4 — theo nhóm và từng cặp
# --------------------------------------------------------------------------
def group_compare(frame: pd.DataFrame, value: str, group: str, min_n: int = 30,
                  th: Thresholds = THRESHOLDS) -> tuple[pd.DataFrame, dict]:
    """Trung vị, IQR, số điểm ngoài râu theo nhóm + Levene (phương sai đồng nhất) + Kruskal."""
    f = frame[[value, group]].dropna()

    def _stats(x: pd.Series) -> pd.Series:
        q1, med, q3 = x.quantile([0.25, 0.5, 0.75])
        iqr = q3 - q1
        out = ((x < q1 - th.iqr_k * iqr) | (x > q3 + th.iqr_k * iqr)).sum()
        return pd.Series({"n": len(x), "median": med, "q1": q1, "q3": q3, "iqr": iqr,
                          "n_outside_whiskers": int(out), "mean": x.mean(), "sd": x.std()})

    table = f.groupby(group, observed=True)[value].apply(_stats).unstack().reset_index()
    groups = [g[value].to_numpy(float) for _, g in f.groupby(group, observed=True) if len(g) >= min_n]
    test = {"value": value, "group": group, "n_groups_tested": len(groups),
            "levene_W": np.nan, "p_levene": np.nan, "kruskal_H": np.nan, "p_kruskal": np.nan}
    if len(groups) >= 2:
        w, pw = stats.levene(*groups, center="median")   # Brown–Forsythe, bền với phi chuẩn
        h, ph = stats.kruskal(*groups)
        test.update(levene_W=float(w), p_levene=float(pw), kruskal_H=float(h), p_kruskal=float(ph))
    return table, test


def pairwise_structure(frame: pd.DataFrame, columns: Sequence[str]) -> pd.DataFrame:
    """Pearson và Spearman từng cặp (pingouin). Chênh lệch lớn gợi ý phi tuyến/ngoại lệ."""
    from .correlation import pg_columns, varying
    data = varying(frame[list(columns)].apply(pd.to_numeric, errors="coerce"))
    if data.shape[1] < 2:
        return pd.DataFrame(columns=["X", "Y", "n", "r_pearson", "p_unc_pearson", "r_spearman",
                                     "p_unc_spearman", "gap"])
    pear = pg_columns(pg.pairwise_corr(data, method="pearson"))[["X", "Y", "n", "r", "p_unc"]]
    spear = pg_columns(pg.pairwise_corr(data, method="spearman"))[["X", "Y", "r", "p_unc"]]
    out = pear.merge(spear, on=["X", "Y"], suffixes=("_pearson", "_spearman"))
    out["gap"] = out["r_spearman"] - out["r_pearson"]
    return out.sort_values("gap", key=np.abs, ascending=False, ignore_index=True)
