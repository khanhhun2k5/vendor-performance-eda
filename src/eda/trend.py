"""5. Phân tích khuynh hướng và mùa vụ.

Tối ưu: quét mỗi CSV một lần, tổng hợp cửa hàng × ngày cho mọi thước đo bằng DuckDB;
mọi chuỗi và hồ sơ sau đó lấy từ bảng nhỏ này (≈ 80 × 366 dòng).

Kỹ thuật (đều gọi thư viện):
- MSTL (``statsmodels``) tách nhiều mùa vụ cùng lúc: tuần (7) và tháng (30); STL bền vững.
- Độ mạnh xu hướng/mùa vụ F_T, F_S (Wang, Smith & Hyndman, 2006).
- Mann–Kendall hiệu chỉnh tự tương quan Hamed–Rao + độ dốc Sen (``pymannkendall``).
- Điểm gãy cấu trúc PELT (``ruptures``), phạt theo BIC.
- Phổ Lomb–Scargle (``scipy.signal.lombscargle``) — dùng được khi có ngày trống, không cần nội suy.
- Kiểm định tính dừng ADF + KPSS (``statsmodels``) — hai giả thuyết ngược nhau, đọc cùng nhau.
- Hiệu ứng thứ trong tuần: Friedman theo khối tuần (``scipy.stats.friedmanchisquare``),
  chỉ số mùa vụ theo cửa hàng để xem mùa vụ có đồng nhất giữa các cửa hàng.

Diễn giải: một năm quan sát → chưa đủ xác nhận mùa vụ năm. Ngày trống giữ NaN; chỉ
nội suy tạm khi thuật toán bắt buộc chuỗi liền (cột ``imputed`` đánh dấu).
"""
from __future__ import annotations

from collections.abc import Sequence

import duckdb
import numpy as np
import pandas as pd
import pymannkendall as mk
import ruptures as rpt
from scipy import signal, stats
from statsmodels.tsa.seasonal import MSTL, STL
from statsmodels.tsa.stattools import acf, adfuller, kpss

from .io import lit, q

WEEKDAYS_VI = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]


# --------------------------------------------------------------------------
# Dữ liệu
# --------------------------------------------------------------------------
def daily_store_frame(con: duckdb.DuckDBPyConnection, table: str, date_col: str,
                      measures: Sequence[str], start: str, end: str) -> pd.DataFrame:
    """Một lần quét: tổng từng thước đo theo cửa hàng × ngày trong kỳ."""
    sums = ", ".join(f"CAST(SUM({q(m)}) AS DOUBLE) AS {q(m)}" for m in measures)
    df = con.execute(
        f"SELECT Store, {q(date_col)} AS day, {sums}, COUNT(*) AS n_rows FROM {q(table)} "
        f"WHERE {q(date_col)} BETWEEN {lit(start)}::DATE AND {lit(end)}::DATE GROUP BY ALL"
    ).df()
    df["day"] = pd.to_datetime(df["day"])
    return df


def daily_series(frame: pd.DataFrame, measure: str, start: str, end: str) -> pd.Series:
    """Tổng toàn chuỗi theo ngày trên lịch đầy đủ; ngày không có bản ghi = NaN."""
    idx = pd.date_range(start, end, freq="D", name="day")
    s = frame.groupby("day")[measure].sum(min_count=1).reindex(idx)
    s.name = measure
    return s


def store_day_matrix(frame: pd.DataFrame, measure: str, start: str, end: str) -> pd.DataFrame:
    idx = pd.date_range(start, end, freq="D", name="day")
    return frame.pivot_table(index="day", columns="Store", values=measure, aggfunc="sum").reindex(idx)


# --------------------------------------------------------------------------
# Tách thành phần
# --------------------------------------------------------------------------
def decompose(s: pd.Series, periods: Sequence[int] = (7, 30)) -> pd.DataFrame:
    """MSTL với các chu kỳ đủ ≥ 2 vòng; một chu kỳ → STL bền vững."""
    filled = s.interpolate(limit_direction="both")
    ok = [p for p in periods if len(filled) >= 2 * p + 1]
    out = pd.DataFrame({"observed": s, "imputed": s.isna()})
    if len(ok) >= 2:
        res = MSTL(filled, periods=ok, stl_kwargs={"robust": True}).fit()
        seas = res.seasonal if isinstance(res.seasonal, pd.DataFrame) else pd.DataFrame(res.seasonal)
        for p, col in zip(ok, seas.columns, strict=True):
            out[f"seasonal_{p}"] = seas[col].to_numpy()
    else:
        res = STL(filled, period=ok[0] if ok else 7, robust=True).fit()
        out[f"seasonal_{ok[0] if ok else 7}"] = res.seasonal
    out["trend"], out["resid"] = res.trend, res.resid
    return out


def seasonal_columns(dec: pd.DataFrame) -> list[str]:
    return [c for c in dec.columns if c.startswith("seasonal_")]


def strength(dec: pd.DataFrame) -> dict:
    """F_T = max(0, 1 − Var(R)/Var(T+R)); F_S,p = max(0, 1 − Var(R)/Var(S_p+R))."""
    r = dec["resid"]
    out = {"trend_strength": float(max(0.0, 1 - r.var() / (dec["trend"] + r).var()))}
    for c in seasonal_columns(dec):
        out[f"strength_{c}"] = float(max(0.0, 1 - r.var() / (dec[c] + r).var()))
    return out


# --------------------------------------------------------------------------
# Xu hướng, điểm gãy, tính dừng
# --------------------------------------------------------------------------
def trend_test(s: pd.Series) -> dict:
    """Mann–Kendall hiệu chỉnh Hamed–Rao (tự tương quan) + độ dốc Sen, bỏ ngày trống."""
    v = s.dropna().to_numpy()
    r = mk.hamed_rao_modification_test(v)
    return {"n_days": int(len(v)), "mk_trend": r.trend, "mk_tau": float(r.Tau), "mk_p": float(r.p),
            "mk_z": float(r.z), "sen_slope_per_day": float(r.slope),
            "sen_change_pct_year": float(r.slope * len(v) / np.mean(v) * 100) if np.mean(v) else np.nan}


def change_points(s: pd.Series, model: str = "rbf", min_size: int = 14) -> pd.DataFrame:
    """PELT trên chuỗi đã chuẩn hóa; phạt BIC ≈ log(n) × σ² × số tham số."""
    v = s.interpolate(limit_direction="both").to_numpy(float)
    z = (v - v.mean()) / (v.std() or 1.0)
    pen = np.log(len(z)) * 2
    bkps = rpt.Pelt(model=model, min_size=min_size).fit(z.reshape(-1, 1)).predict(pen=pen)
    edges = [0, *bkps]
    rows = []
    for a, b in zip(edges[:-1], edges[1:], strict=True):
        seg = s.iloc[a:b]
        rows.append({"start": s.index[a].date(), "end": s.index[b - 1].date(), "n_days": b - a,
                     "mean": float(seg.mean()), "median": float(seg.median())})
    out = pd.DataFrame(rows)
    out["change_vs_prev_pct"] = out["mean"].pct_change() * 100
    return out


def stationarity(s: pd.Series) -> dict:
    """ADF (H0: có nghiệm đơn vị) và KPSS (H0: dừng quanh xu hướng)."""
    v = s.interpolate(limit_direction="both").to_numpy(float)
    adf_stat, adf_p, *_ = adfuller(v, autolag="AIC")
    kp_stat, kp_p, *_ = kpss(v, regression="ct", nlags="auto")
    verdict = ("dừng quanh xu hướng" if adf_p < 0.05 and kp_p >= 0.05 else
               "không dừng" if adf_p >= 0.05 and kp_p < 0.05 else "mâu thuẫn — cần sai phân/xem điểm gãy")
    return {"adf_stat": float(adf_stat), "adf_p": float(adf_p), "kpss_stat": float(kp_stat),
            "kpss_p": float(kp_p), "stationarity": verdict}


# --------------------------------------------------------------------------
# Chu kỳ
# --------------------------------------------------------------------------
def periodogram(s: pd.Series, min_period: float = 2.1, max_period: float = 120.0,
                n_freq: int = 2000) -> pd.DataFrame:
    """Phổ Lomb–Scargle chuẩn hóa trên các ngày có dữ liệu (không nội suy)."""
    v = s.dropna()
    t = ((v.index - v.index[0]).days).to_numpy(float)
    y = v.to_numpy(float) - v.mean()
    periods = np.geomspace(min_period, max_period, n_freq)
    ang = 2 * np.pi / periods
    power = signal.lombscargle(t, y, ang, normalize=True)
    out = pd.DataFrame({"period_days": periods, "power": power})
    peaks, _ = signal.find_peaks(power, prominence=0.02)
    out["is_peak"] = False
    out.loc[peaks, "is_peak"] = True
    return out


def weekday_profile(s: pd.Series) -> pd.DataFrame:
    """Trung bình, trung vị, chỉ số so với trung bình theo thứ (ngày có dữ liệu)."""
    v = s.dropna()
    g = v.groupby(v.index.dayofweek)
    out = pd.DataFrame({"weekday": [WEEKDAYS_VI[i] for i in g.mean().index],
                        "mean": g.mean().to_numpy(), "median": g.median().to_numpy(),
                        "n_days": g.size().to_numpy()})
    out["index_vs_mean"] = out["mean"] / v.mean()
    return out


def weekday_test(s: pd.Series) -> dict:
    """Friedman theo khối tuần (mỗi tuần một khối, chỉ tuần đủ 7 ngày): loại xu hướng giữa các tuần."""
    v = s.dropna()
    wk = pd.DataFrame({"week": v.index.to_period("W-SUN"), "dow": v.index.dayofweek, "v": v.to_numpy()})
    tab = wk.pivot_table(index="week", columns="dow", values="v").dropna()
    if tab.shape[0] < 3 or tab.shape[1] < 7:
        return {"friedman_chi2": np.nan, "friedman_p": np.nan, "n_full_weeks": int(tab.shape[0])}
    chi2, p = stats.friedmanchisquare(*[tab[c].to_numpy() for c in tab.columns])
    kendall_w = chi2 / (tab.shape[0] * (tab.shape[1] - 1))
    return {"friedman_chi2": float(chi2), "friedman_p": float(p), "kendall_w": float(kendall_w),
            "n_full_weeks": int(tab.shape[0])}


def store_weekday_index(matrix: pd.DataFrame, min_days: int = 100) -> pd.DataFrame:
    """Chỉ số thứ-trong-tuần của từng cửa hàng (trung bình thứ / trung bình tuần)."""
    m = matrix.loc[:, matrix.notna().sum() >= min_days]
    prof = m.groupby(m.index.dayofweek).mean()
    idx = prof / prof.mean()
    idx.index = [WEEKDAYS_VI[i] for i in idx.index]
    return idx.T


def monthly_profile(s: pd.Series) -> pd.DataFrame:
    """Tổng, số ngày có dữ liệu và trung bình/ngày theo tháng."""
    g = s.groupby(s.index.to_period("M"))
    out = pd.DataFrame({"month": g.sum().index.astype(str), "total": g.sum().to_numpy(),
                        "days_with_data": g.count().to_numpy(), "days_in_month": g.size().to_numpy()})
    out["mean_per_day"] = out["total"] / out["days_with_data"].replace(0, np.nan)
    return out


def autocorrelation(s: pd.Series, nlags: int = 35) -> pd.DataFrame:
    v = s.interpolate(limit_direction="both").to_numpy()
    vals, conf = acf(v, nlags=nlags, alpha=0.05)
    return pd.DataFrame({"lag": np.arange(len(vals)), "acf": vals,
                         "ci_low": conf[:, 0] - vals, "ci_high": conf[:, 1] - vals})
