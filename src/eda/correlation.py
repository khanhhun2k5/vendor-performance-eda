"""4. Phân tích tương quan.

Mức tổng hợp: cửa hàng × mặt hàng × tháng (docs/Chất lượng dữ liệu, D4), tính một lần
trên toàn bộ CSV bằng DuckDB rồi dùng lại.

Kỹ thuật (đều gọi thư viện):
- Pearson / Spearman / Kendall + khoảng tin cậy 95 % và hiệu chỉnh nhiều phép thử
  Benjamini–Hochberg (``pingouin.pairwise_corr(padjust="fdr_bh")``).
- Distance correlation (``dcor``, thuật toán AVL O(n log n)) — bằng 0 khi và chỉ khi độc lập,
  bắt được quan hệ phi tuyến/không đơn điệu mà Pearson bỏ sót (Székely et al., 2007).
- Tương quan riêng phần (``pingouin.partial_corr``) — loại ảnh hưởng của biến gây nhiễu.
- Tương quan lặp lại theo cửa hàng (``pingouin.rm_corr``) — so với tương quan gộp để phát hiện
  nghịch lý Simpson (quan hệ trong cửa hàng khác quan hệ giữa các cửa hàng).
- Tương quan chéo có độ trễ và kiểm định Granger (``statsmodels``) giữa chuỗi ngày bán và nhận
  hàng — chỉ là "đi trước có ích cho dự báo", không phải nhân quả.

Quan hệ tiền–lượng bị chi phối bởi công thức giá × lượng; tương quan không suy ra nhân quả.
"""
from __future__ import annotations

from collections.abc import Sequence

import dcor
import duckdb
import numpy as np
import pandas as pd
import pingouin as pg
from statsmodels.tools.sm_exceptions import InfeasibleTestError
from statsmodels.tsa.stattools import adfuller, ccf, grangercausalitytests

from .io import lit

ITEM_MONTH_SQL = """
    WITH s AS (SELECT Store, Brand, date_trunc('month', SalesDate) AS month,
                      SUM(SalesQuantity) AS sales_qty, CAST(SUM(SalesDollars) AS DOUBLE) AS sales_usd,
                      CAST(SUM(SalesDollars) AS DOUBLE) / NULLIF(SUM(SalesQuantity), 0) AS avg_price,
                      CAST(SUM(ExciseTax) AS DOUBLE) AS excise_tax, AVG(Volume) AS volume_ml,
                      COUNT(DISTINCT SalesDate) AS selling_days
               FROM sales WHERE SalesDate BETWEEN {start} AND {end} GROUP BY ALL),
         p AS (SELECT Store, Brand, date_trunc('month', ReceivingDate) AS month,
                      SUM(Quantity) AS purchase_qty, CAST(SUM(Dollars) AS DOUBLE) AS purchase_usd
               FROM purchases WHERE ReceivingDate BETWEEN {start} AND {end} GROUP BY ALL)
    SELECT s.*, COALESCE(p.purchase_qty, 0) AS purchase_qty, COALESCE(p.purchase_usd, 0) AS purchase_usd
    FROM s LEFT JOIN p USING (Store, Brand, month)"""

CORR_COLUMNS = ("sales_qty", "sales_usd", "avg_price", "excise_tax", "volume_ml",
                "selling_days", "purchase_qty", "purchase_usd")
LABELS_VI = {"sales_qty": "Lượng bán", "sales_usd": "Doanh thu", "avg_price": "Giá bình quân",
             "excise_tax": "Thuế TTĐB", "volume_ml": "Dung tích", "selling_days": "Số ngày bán",
             "purchase_qty": "Lượng nhập", "purchase_usd": "Tiền nhập"}

# Cặp cần kiểm soát biến nhiễu: (x, y, các biến kiểm soát, lý do)
PARTIAL_SPECS = (
    ("excise_tax", "sales_usd", ["sales_qty"], "thuế và doanh thu cùng tăng theo lượng"),
    ("avg_price", "sales_qty", ["volume_ml"], "giá phụ thuộc dung tích chai"),
    ("purchase_qty", "sales_qty", ["selling_days"], "cả hai tăng theo độ phủ ngày bán"),
)


def item_month_frame(con: duckdb.DuckDBPyConnection, start: str, end: str) -> pd.DataFrame:
    """Bảng cửa hàng × mặt hàng × tháng (một lần quét mỗi nguồn).

    DuckDB gộp song song nên thứ tự dòng đổi giữa các lần chạy; sắp theo khóa để mẫu theo ``seed`` tái lập được.
    """
    frame = con.execute(ITEM_MONTH_SQL.format(start=f"{lit(start)}::DATE", end=f"{lit(end)}::DATE")).df()
    return frame.sort_values(["Store", "Brand", "month"], kind="stable", ignore_index=True)


_PG_RENAME = {"p-unc": "p_unc", "p-corr": "p_corr", "p-val": "p_val", "CI95%": "CI95", "p-adjust": "p_adjust"}


def pg_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Chuẩn hóa tên cột kết quả pingouin (0.5 dùng ``p-unc``, 0.7 dùng ``p_unc``)."""
    return df.rename(columns=_PG_RENAME)


def _num(frame: pd.DataFrame, columns: Sequence[str]) -> pd.DataFrame:
    return frame[list(columns)].apply(pd.to_numeric, errors="coerce")


def varying(data: pd.DataFrame) -> pd.DataFrame:
    """Bỏ cột hằng (tương quan không xác định khi phương sai bằng 0)."""
    return data.loc[:, data.nunique(dropna=True) > 1]


def correlation_matrices(frame: pd.DataFrame, columns: Sequence[str] = CORR_COLUMNS
                         ) -> dict[str, pd.DataFrame]:
    data = varying(_num(frame, columns))
    return {m: data.corr(method=m) for m in ("pearson", "spearman", "kendall")}


def correlation_table(frame: pd.DataFrame, columns: Sequence[str] = CORR_COLUMNS,
                      methods: Sequence[str] = ("pearson", "spearman")) -> pd.DataFrame:
    """Từng cặp: r, CI95 %, p chưa và đã hiệu chỉnh FDR (Benjamini–Hochberg)."""
    data = varying(_num(frame, columns))
    if data.shape[1] < 2:
        return pd.DataFrame(columns=["X", "Y", "n", "r", "CI95", "p_unc", "p_corr", "method"])
    out = []
    for m in methods:
        t = pg_columns(pg.pairwise_corr(data, method=m, padjust="fdr_bh"))
        keep = [c for c in ("X", "Y", "n", "r", "CI95", "p_unc", "p_corr") if c in t.columns]
        out.append(t[keep].assign(method=m))
    return pd.concat(out, ignore_index=True)


def distance_correlation_matrix(frame: pd.DataFrame, columns: Sequence[str] = CORR_COLUMNS,
                                n: int = 20_000, seed: int = 2024) -> pd.DataFrame:
    """Ma trận distance correlation (dcor, AVL O(n log n)) trên mẫu con ``n`` dòng đủ dữ liệu."""
    data = varying(_num(frame, columns).dropna())
    if len(data) > n:
        data = data.sample(n, random_state=seed)
    cols = list(data.columns)
    m = pd.DataFrame(np.eye(len(cols)), index=cols, columns=cols)
    arr = {c: np.ascontiguousarray(data[c].to_numpy(float)) for c in cols}
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            v = dcor.distance_correlation(arr[a], arr[b], method="avl")
            m.loc[a, b] = m.loc[b, a] = float(v)
    m.attrs["n"] = len(data)
    return m


def nonlinearity_table(matrices: dict[str, pd.DataFrame], dcor_m: pd.DataFrame) -> pd.DataFrame:
    """So |Pearson|, |Spearman| và dCor từng cặp: dCor ≫ |Pearson| gợi ý quan hệ phi tuyến."""
    cols = list(dcor_m.columns)
    rows = []
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            p, s, d = (matrices["pearson"].loc[a, b], matrices["spearman"].loc[a, b], dcor_m.loc[a, b])
            rows.append({"X": a, "Y": b, "pearson": p, "spearman": s, "dcor": d,
                         "dcor_minus_abs_pearson": d - abs(p)})
    return pd.DataFrame(rows).sort_values("dcor_minus_abs_pearson", ascending=False, ignore_index=True)


def partial_correlations(frame: pd.DataFrame, specs=PARTIAL_SPECS, method: str = "spearman") -> pd.DataFrame:
    """Tương quan thô so với riêng phần sau khi kiểm soát biến nhiễu."""
    rows = []
    for x, y, covar, why in specs:
        data = _num(frame, [x, y, *covar]).dropna()
        if len(data) < 10:
            continue
        raw = pg.corr(data[x], data[y], method=method)
        part = pg_columns(pg.partial_corr(data=data, x=x, y=y, covar=list(covar), method=method))
        rows.append({"X": x, "Y": y, "controls": "+".join(covar), "reason": why, "n": len(data),
                     "r_raw": float(raw["r"].iat[0]), "r_partial": float(part["r"].iat[0]),
                     "p_partial": float(part["p_val"].iat[0])})
    return pd.DataFrame(rows)


def within_store_correlation(frame: pd.DataFrame, x: str, y: str, subject: str = "Store",
                             log: bool = True) -> dict:
    """Repeated-measures correlation (Bakdash & Marusich, 2017) so với tương quan gộp."""
    data = frame[[subject, x, y]].dropna().copy()
    if log:
        data[[x, y]] = np.log1p(data[[x, y]].clip(lower=0))
    data = data[data.groupby(subject)[x].transform("size") >= 3]
    base = {"X": x, "Y": y, "subject": subject, "log1p": log, "n": len(data),
            "n_subjects": int(data[subject].nunique())}
    if base["n_subjects"] < 3:
        return {**base, "r_pooled": np.nan, "r_within": np.nan, "p_within": np.nan, "r_between_means": np.nan}
    rm = pg.rm_corr(data=data, x=x, y=y, subject=subject)
    pooled = pg.corr(data[x], data[y])
    between = data.groupby(subject)[[x, y]].mean()
    r_between = float(between[x].corr(between[y])) if len(between) > 2 else np.nan
    return {**base, "r_pooled": float(pooled["r"].iat[0]),
            "r_within": float(rm["r"].iat[0]), "p_within": float(rm["pval"].iat[0]),
            "r_between_means": r_between}


# --------------------------------------------------------------------------
# Quan hệ theo thời gian: dẫn–trễ giữa chuỗi ngày
# --------------------------------------------------------------------------
def _stationary(x: pd.Series, y: pd.Series) -> tuple[pd.Series, pd.Series, str]:
    """Đưa cặp chuỗi về dạng dừng bằng **cùng** một phép biến đổi.

    Nếu ADF không bác bỏ nghiệm đơn vị ở ít nhất một chuỗi thì sai phân bậc 1 cả hai, để
    tương quan chéo và Granger luôn so Δx với Δy (hoặc x với y), không trộn mức với sai phân.
    """
    xv, yv = (s.interpolate(limit_direction="both") for s in (x, y))
    unit_root = any(adfuller(v.to_numpy(), autolag="AIC")[1] >= 0.05 for v in (xv, yv))
    if unit_root:
        xv, yv = xv.diff().dropna(), yv.diff().dropna()
    xv, yv = xv.align(yv, join="inner")
    return xv, yv, "sai phân bậc 1" if unit_root else "gốc"


def lead_lag(x: pd.Series, y: pd.Series, max_lag: int = 21) -> pd.DataFrame:
    """Tương quan chéo corr(x_t, y_{t+k}), k = −max_lag…max_lag, trên chuỗi đã dừng.

    k > 0: x đi trước y k ngày. Dải ±1,96/√n là vùng không khác 0.
    """
    xs, ys, tr = _stationary(x, y)
    xv, yv = xs.to_numpy(), ys.to_numpy()
    fwd = ccf(xv, yv, adjusted=False, nlags=max_lag + 1)      # corr(x_{t+k}, y_t)
    bwd = ccf(yv, xv, adjusted=False, nlags=max_lag + 1)      # corr(y_{t+k}, x_t)
    lags = np.arange(-max_lag, max_lag + 1)
    vals = np.concatenate([fwd[1:max_lag + 1][::-1], [fwd[0]], bwd[1:max_lag + 1]])
    out = pd.DataFrame({"lag": lags, "ccf": vals})
    out.attrs.update(bound=1.96 / np.sqrt(len(xv)), transform=tr, n=len(xv))
    return out


def granger(x: pd.Series, y: pd.Series, max_lag: int = 14) -> pd.DataFrame:
    """Kiểm định Granger "x giúp dự báo y" (F-test SSR) cho từng độ trễ, trên chuỗi đã dừng."""
    xs, ys, _ = _stationary(x, y)
    data = np.column_stack([ys.to_numpy(), xs.to_numpy()])   # cột 2 → cột 1
    try:
        res = grangercausalitytests(data, maxlag=max_lag, verbose=False) if _supports_verbose() \
            else grangercausalitytests(data, maxlag=max_lag)
    except InfeasibleTestError:
        return pd.DataFrame(columns=["lag", "F", "p_value"])
    return pd.DataFrame([{"lag": k, "F": v[0]["ssr_ftest"][0], "p_value": v[0]["ssr_ftest"][1]}
                         for k, v in res.items()])


def _supports_verbose() -> bool:
    import inspect
    return "verbose" in inspect.signature(grangercausalitytests).parameters
