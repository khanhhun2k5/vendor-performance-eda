"""1.7 Sàng lọc giá trị bất thường — Hình 1.7 và nhánh "Sàng lọc ngoại lệ" của Hình 1.

Đơn biến: rào IQR (Tukey), điểm chuẩn (Hair RoT 2-3), modified z theo MAD
(Iglewicz & Hoaglin). Hai biến và đa biến: khoảng cách Mahalanobis D² so với
χ²(p) (Hair RoT 2-3: D²/df ở mức .001; Johnson & Wichern §4.6–4.7).
Hiệp phương sai ước lượng bằng scikit-learn — mặc định ``MinCovDet`` (bền vững,
tránh hiện tượng ngoại lệ che lẫn nhau), ``EmpiricalCovariance`` khi ``robust=False``.

Gắn cờ không có nghĩa là lỗi: "đơn 500 sản phẩm có thể là đơn bán sỉ hoặc lỗi nhập
liệu" → luôn xác minh trước khi xử lý.
"""
from __future__ import annotations

from collections.abc import Sequence

import duckdb
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.covariance import EmpiricalCovariance, MinCovDet

from ..config import THRESHOLDS, Thresholds
from ..io import q


def z_threshold(n: int, th: Thresholds = THRESHOLDS) -> float:
    """Hair RoT 2-3: 2,5 với mẫu ≤ 80, mẫu lớn hơn dùng tới 4."""
    return th.z_small_sample if n <= th.small_sample_n else th.z_large_sample


def univariate_flags(s: pd.Series, th: Thresholds = THRESHOLDS) -> pd.DataFrame:
    """Cờ ngoại lệ đơn biến cho một cột số (NaN được bỏ qua, không gắn cờ)."""
    x = pd.to_numeric(s, errors="coerce")
    valid = x.dropna()
    q1, q3 = valid.quantile([0.25, 0.75]) if len(valid) else (np.nan, np.nan)
    iqr = q3 - q1
    lo, hi = q1 - th.iqr_k * iqr, q3 + th.iqr_k * iqr
    z = pd.Series(stats.zscore(valid, ddof=1, nan_policy="omit"), index=valid.index) if len(valid) > 1 \
        else pd.Series(np.nan, index=valid.index)
    mad = stats.median_abs_deviation(valid, scale="normal") if len(valid) else np.nan
    rz = (valid - valid.median()) / mad if mad and np.isfinite(mad) and mad > 0 \
        else pd.Series(np.nan, index=valid.index)
    out = pd.DataFrame(index=x.index)
    out["value"] = x
    out["z"] = z.reindex(x.index)
    out["robust_z"] = rz.reindex(x.index)
    zt = z_threshold(len(valid), th)
    out["flag_iqr"] = (x < lo) | (x > hi)
    out["flag_z"] = out["z"].abs() >= zt
    out["flag_robust_z"] = out["robust_z"].abs() > th.robust_z
    out.attrs.update(q1=q1, q3=q3, lower_fence=lo, upper_fence=hi, z_threshold=zt, mad=mad)
    return out


def iqr_fences_sql(con: duckdb.DuckDBPyConnection, table: str, column: str,
                   k: float = THRESHOLDS.iqr_k) -> dict:
    """Rào IQR và số điểm ngoài rào trên toàn bộ nguồn (DuckDB ``quantile_cont``)."""
    col = q(column)
    r = con.execute(f"""
        WITH f AS (SELECT quantile_cont({col}, 0.25) AS q1, quantile_cont({col}, 0.75) AS q3,
                          COUNT({col}) AS n FROM {q(table)})
        SELECT f.q1, f.q3, f.q1 - {k} * (f.q3 - f.q1) AS lower_fence, f.q3 + {k} * (f.q3 - f.q1) AS upper_fence,
               f.n,
               (SELECT COUNT(*) FROM {q(table)} WHERE {col} < f.q1 - {k} * (f.q3 - f.q1)) AS n_below,
               (SELECT COUNT(*) FROM {q(table)} WHERE {col} > f.q3 + {k} * (f.q3 - f.q1)) AS n_above
        FROM f""").df().iloc[0]
    out = {"table": table, "column": column, **{c: (float(r[c]) if c in ("q1", "q3", "lower_fence",
                                                                           "upper_fence") else int(r[c]))
                                                 for c in r.index}}
    out["outlier_rate"] = (out["n_below"] + out["n_above"]) / out["n"] if out["n"] else float("nan")
    return out


def mahalanobis_flags(frame: pd.DataFrame, columns: Sequence[str], *, robust: bool = True,
                      alpha: float = THRESHOLDS.mahalanobis_alpha, log: bool = False,
                      random_state: int = 2024) -> pd.DataFrame:
    """D² từng quan sát trên ``columns`` (≥ 2 cột → hai biến hoặc đa biến).

    ``log=True``: dùng log1p cho biến tiền/số lượng lệch phải mạnh trước khi đo khoảng
    cách (giữ giá trị gốc khi diễn giải — Hair RoT 2-5).
    Trả về D², D²/df, p-value theo χ²(df) và cờ ``p < alpha``. Dòng thiếu bị bỏ qua.
    """
    cols = list(columns)
    data = frame[cols].apply(pd.to_numeric, errors="coerce").dropna()
    if log:
        data = np.log1p(data.clip(lower=0))
    p = len(cols)
    out = pd.DataFrame(index=frame.index, columns=["d2", "d2_df", "p_value", "flag"], dtype="float64")
    if len(data) <= p + 1:
        out["flag"] = False
        return out
    est = (MinCovDet(random_state=random_state) if robust else EmpiricalCovariance()).fit(data.to_numpy())
    d2 = est.mahalanobis(data.to_numpy())
    out.loc[data.index, "d2"] = d2
    out.loc[data.index, "d2_df"] = d2 / p
    out.loc[data.index, "p_value"] = stats.chi2.sf(d2, df=p)
    out["flag"] = (out["p_value"] < alpha).fillna(False).astype(bool)
    out.attrs.update(columns=cols, df=p, alpha=alpha, robust=robust, log=log,
                     critical_d2=float(stats.chi2.ppf(1 - alpha, df=p)),
                     location=est.location_, covariance=est.covariance_)
    return out


def outlier_summary(frame: pd.DataFrame, columns: Sequence[str],
                    th: Thresholds = THRESHOLDS) -> pd.DataFrame:
    """Tóm tắt số cờ đơn biến theo từng cột của mẫu."""
    rows = []
    for c in columns:
        f = univariate_flags(frame[c], th)
        rows.append({"column": c, "n": int(f["value"].notna().sum()),
                     "lower_fence": f.attrs["lower_fence"], "upper_fence": f.attrs["upper_fence"],
                     "n_iqr": int(f["flag_iqr"].sum()), "z_threshold": f.attrs["z_threshold"],
                     "n_z": int(f["flag_z"].sum()), "n_robust_z": int(f["flag_robust_z"].sum()),
                     "max": float(f["value"].max()) if f["value"].notna().any() else np.nan})
    return pd.DataFrame(rows)
