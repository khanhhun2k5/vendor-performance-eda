"""Kiểm định mùa vụ, tính dừng, tự tương quan và hiệu ứng ARCH trên doanh thu ngày (log). Dùng statsmodels và arch."""
from __future__ import annotations

import itertools
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from arch import arch_model
from scipy import stats
from statsmodels.stats.diagnostic import acorr_breusch_godfrey, acorr_ljungbox, het_arch
from statsmodels.stats.stattools import durbin_watson
from statsmodels.tsa.stattools import acf as sm_acf, adfuller, kpss, pacf as sm_pacf

from .style import ACCENT, BLUE, AutoTicks, GRAY, INK, NAVY, figure, math, pv, save, table

ALPHA = 0.05
# statsmodels báo trước việc đổi kiểu trả về từ tuple sang đối tượng; kết quả không đổi
warnings.filterwarnings("ignore", category=FutureWarning, message="acorr_.* currently returns")
# Ngày lễ Mỹ và ngày sát lễ, theo lịch 2016 (hai ngày đóng cửa của dữ liệu trùng Phục Sinh và Lễ Tạ ơn 2016).
# Chọn trước từ lịch, không chọn theo phần dư lớn.
HOLIDAYS = {"01-01": "new_year", "05-30": "memorial", "07-04": "july4", "09-05": "labor", "11-23": "thanksgiving_eve",
            "12-24": "christmas_eve", "12-25": "christmas", "12-31": "new_year_eve"}
BURN = 8          # bỏ phần dư đầu chuỗi do khởi tạo bộ lọc Kalman


def _series(s) -> pd.DataFrame:
    d = s.day.set_index("date").asfreq("D")
    d["y"] = np.log(d["revenue"].where(d["revenue"] > 0)).interpolate()                   # hai ngày không bán: nội suy
    d["t"] = np.arange(len(d)) / 30.0
    return d


def _holidays(index: pd.DatetimeIndex) -> pd.DataFrame:
    md = index.strftime("%m-%d")
    h = pd.DataFrame({v: (md == k).astype(float) for k, v in HOLIDAYS.items()}, index=index)
    h["pre_christmas"] = ((md >= "12-19") & (md <= "12-23")).astype(float)
    return h


def _exog(d: pd.DataFrame) -> pd.DataFrame:
    return pd.get_dummies(d["weekday"], prefix="w", drop_first=True).astype(float).join(_holidays(d.index))


def fit_arima(s):
    """ARIMA với biến giả thứ và ngày lễ: d = 1 (theo ADF, KPSS), p, q từ 0 đến 2, chọn theo AIC. Lưu lại cho lần gọi sau."""
    if getattr(s, "_arima", None) is None:
        d = _series(s)
        X = _exog(d)
        fits = {}
        for p, q in sorted(itertools.product(range(3), repeat=2), key=sum):
            m = sm.tsa.SARIMAX(d["y"], exog=X, order=(p, 1, q))
            # chạy thêm từ nghiệm của mô hình con: tránh dừng ở cực trị địa phương, nơi mô hình lớn có likelihood thấp hơn mô hình con
            nested = [fits[o].params for o in ((p - 1, 1, q), (p, 1, q - 1)) if o in fits]
            starts = [None, *(v.reindex(m.param_names, fill_value=0.0) for v in nested)]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tries = [m.fit(v, disp=0, maxiter=500) for v in starts]
            tries = [r for r in tries if r.mle_retvals["converged"]]
            if tries:
                fits[p, 1, q] = max(tries, key=lambda r: r.llf)
        best = min(fits, key=lambda o: fits[o].aic)
        s._arima = (d, fits, best)
    return s._arima


def season_tests(s) -> None:
    """Hồi quy log doanh thu theo xu hướng, thứ, tháng, ngày lễ: từng khối hệ số và toàn mô hình, sai số chuẩn HAC."""
    d = _series(s)
    d = d.join(_holidays(d.index))
    hol = " + ".join([*HOLIDAYS.values(), "pre_christmas"])
    ols = smf.ols(f"y ~ t + C(weekday) + C(month) + {hol}", d).fit()
    hac = smf.ols(f"y ~ t + C(weekday) + C(month) + {hol}", d).fit(cov_type="HAC", cov_kwds={"maxlags": 14}, use_t=True)
    names = list(ols.params.index)
    blocks = {"Thứ trong tuần": [n for n in names if "weekday" in n],
              "Tháng": [n for n in names if "month" in n], "Ngày lễ": [*HOLIDAYS.values(), "pre_christmas"], "Toàn mô hình": names[1:]}
    # có đủ biến giả tháng thì hệ số của t chỉ đo độ dốc trong từng tháng, nên xu hướng cả năm kiểm ở mô hình không có tháng
    f = f"y ~ t + C(weekday) + {hol}"
    t0, t1 = smf.ols(f, d).fit(), smf.ols(f, d).fit(cov_type="HAC", cov_kwds={"maxlags": 14}, use_t=True)
    rows = [("Xu hướng tuyến tính cả năm (mô hình không có tháng)", 1, t0.tvalues["t"] ** 2, pv(t0.pvalues["t"]), t1.tvalues["t"] ** 2,
             pv(t1.pvalues["t"]), "Bác bỏ" if t1.pvalues["t"] < ALPHA else "Không bác bỏ")]
    for b, terms in blocks.items():
        R = np.eye(len(names))[[names.index(t) for t in terms]]
        f0 = ols.f_test(R)
        # biến giả một ngày có phần dư bằng 0 nên ma trận HAC suy biến: khối chứa ngày lễ chỉ dùng F của OLS
        f1 = None if "christmas" in terms else hac.f_test(R)
        p = float((f1 or f0).pvalue)
        rows.append((b, len(terms), float(np.squeeze(f0.fvalue)), pv(float(f0.pvalue)), float(np.squeeze(f1.fvalue)) if f1 else np.nan,
                     pv(p) if f1 else "", "Bác bỏ" if p < ALPHA else "Không bác bỏ"))
    table(pd.DataFrame(rows, columns=["Khối hệ số", "Số hệ số", "F (OLS)", "p (OLS)", "F (HAC)", "p (HAC)", "H0: mọi hệ số bằng 0"]),
          "4_6_kiem_dinh_mua_vu")

    # phi tham số trên phần còn lại sau khi trừ trung bình trượt 7 ngày (mùa tuần)
    r = (d["y"] - d["y"].rolling(7, center=True).mean()).dropna()
    kw = stats.kruskal(*[v for _, v in r.groupby(d["weekday"])])
    n_week = len(d) // 7
    fr = stats.friedmanchisquare(*d["y"].to_numpy()[:n_week * 7].reshape(n_week, 7).T)
    bg = acorr_breusch_godfrey(ols, nlags=7)
    lb = acorr_ljungbox(ols.resid, [7, 14])
    table(pd.DataFrame([
        ("Kruskal-Wallis theo thứ, sau khi khử xu hướng", kw.statistic, pv(kw.pvalue)), ("Friedman: 7 thứ trong 52 tuần", fr.statistic, pv(fr.pvalue)),
        ("Durbin-Watson của phần dư OLS", durbin_watson(ols.resid), ""), ("Breusch-Godfrey bậc 7 trên phần dư OLS", bg[0], pv(bg[1])),
        ("Ljung-Box bậc 14 trên phần dư OLS", lb["lb_stat"].iloc[1], pv(lb["lb_pvalue"].iloc[1])), ("R2 của OLS", ols.rsquared, "")],
        columns=["Kiểm định", "Thống kê", "p"]), "4_7_kiem_dinh_mua_phi_tham_so")


def _stationarity(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    cases = [("log doanh thu", d["y"], "c"), ("log doanh thu, có xu hướng", d["y"], "ct")]
    if "weekday" in d:
        X = sm.add_constant(_exog(d))
        cases.append(("Đã khử thứ và ngày lễ, có xu hướng", sm.OLS(d["y"], X).fit().resid, "ct"))
    cases += [("Sai phân bậc 1", d["y"].diff().dropna(), "c"), ("Sai phân 7 ngày", d["y"].diff(7).dropna(), "c")]
    for name, v, reg in cases:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")               # KPSS báo khi p nằm ngoài bảng tra [0,01; 0,1]
            a, k = adfuller(v, regression=reg, autolag="AIC"), kpss(v, regression=reg, nlags="auto")
        dung_a, dung_k = a[1] < ALPHA, k[1] >= ALPHA
        rows.append((name, a[0], pv(a[1]), k[0], "≤0,01" if k[1] <= 0.01 else "≥0,1" if k[1] >= 0.1 else pv(k[1]),
                     "Dừng" if dung_a and dung_k else "Không dừng" if not dung_a and not dung_k else "Hai kiểm định trái nhau"))
    return pd.DataFrame(rows, columns=["Chuỗi", "ADF", "p ADF (H0: có nghiệm đơn vị)", "KPSS", "p KPSS (H0: dừng)", "Nhận định"])


def _stem(ax, v: np.ndarray, n: int, title: str) -> None:
    lags = np.arange(1, len(v) + 1)
    band = stats.norm.ppf(0.975) / np.sqrt(n)
    ax.axhspan(-band, band, color=GRAY, alpha=0.35, lw=0)
    ax.vlines(lags, 0, v, color=[ACCENT if k % 7 == 0 else BLUE for k in lags], lw=3)
    ax.axhline(0, color=INK, lw=1.2)
    ax.set_xticks(range(7, len(v) + 1, 7))
    ax.set_title(title, fontsize=15)
    ax.yaxis.set_major_formatter(AutoTicks())


def acf(s, lags: int = 35) -> None:
    """Tính dừng (ADF, KPSS) và hàm tự tương quan của log doanh thu trước, sau sai phân bậc 1."""
    d = _series(s)
    table(_stationarity(d), "4_8_tinh_dung")
    fig, axes = figure("Biểu đồ ACF và PACF: log doanh thu ngày trước và sau sai phân bậc 1", 2, 2, size=(15, 7.6), sharex=True)
    for row, (name, v) in zip(axes, (("log doanh thu", d["y"]), ("sai phân bậc 1", d["y"].diff().dropna()))):
        _stem(row[0], sm_acf(v, nlags=lags)[1:], len(v), f"ACF, {name}")
        _stem(row[1], sm_pacf(v, nlags=lags)[1:], len(v), f"PACF, {name}")
        row[0].set_ylabel("Hệ số tương quan")
    for ax in axes[1]:
        ax.set_xlabel("Độ trễ (ngày)")
    save(fig, "4_5_acf_pacf")


def arima_diagnostics(s) -> None:
    """Chọn bậc ARIMA theo AIC rồi kiểm định phần dư: Ljung-Box, Ljung-Box trên bình phương, ARCH-LM, Jarque-Bera."""
    _, fits, best = fit_arima(s)
    e = {o: f.resid.iloc[BURN:] for o, f in fits.items()}
    rows = [(str(o).replace(" ", ""), f.aic, f.bic, pv(acorr_ljungbox(e[o], [14], model_df=o[0] + o[2])["lb_pvalue"].iloc[0]), "x" if o == best else "")
            for o, f in sorted(fits.items(), key=lambda kv: kv[1].aic)]
    table(pd.DataFrame(rows, columns=["ARIMA (p,d,q)", "AIC", "BIC", "p Ljung-Box bậc 14", "Chọn"]), "4_9_chon_bac_arima")
    f, r = fits[best], e[best]
    coef = [n for n in f.params.index if n.startswith(("ar.", "ma."))]
    table(pd.DataFrame({"Hệ số": coef, "Ước lượng": f.params[coef].to_numpy(), "SE": f.bse[coef].to_numpy(), "p": f.pvalues[coef].map(pv).to_numpy()}),
          "4_10_he_so_arima")
    df = best[0] + best[2]
    z = r / r.std()
    rows = [(f"Ljung-Box bậc {k}", "Phần dư không tự tương quan", *acorr_ljungbox(r, [k], model_df=df).iloc[0]) for k in (7, 14, 21)]
    rows += [(f"Ljung-Box trên bình phương, bậc {k}", "Phương sai không tự tương quan", *acorr_ljungbox(r ** 2, [k]).iloc[0]) for k in (7, 14)]
    rows += [(f"ARCH-LM bậc {k}", "Không có hiệu ứng ARCH", *het_arch(r, nlags=k)[:2]) for k in (1, 7, 14)]
    rows += [("Jarque-Bera", "Phần dư chuẩn", *stats.jarque_bera(r)), ("Shapiro-Wilk", "Phần dư chuẩn", *stats.shapiro(r))]
    table(pd.DataFrame([(a, h, float(v), pv(p), "Bác bỏ" if p < ALPHA else "Không bác bỏ") for a, h, v, p in rows],
                       columns=["Kiểm định", "H0", "Thống kê", "p", "Kết quả ở mức 5%"]), "4_11_kiem_dinh_phan_du")

    fig, axes = figure(f"Đồ thị chẩn đoán phần dư: mô hình ARIMA({best[0]},{best[1]},{best[2]}) của log doanh thu ngày", 2, 2, size=(15, 8))
    ax = axes[0, 0]
    ax.axhline(0, color=INK, lw=1.2)
    ax.plot(z.index, z, color=BLUE, lw=1.3)
    starts = pd.date_range("2024-01-01", periods=12, freq="MS")
    ax.set_xticks(starts, [str(m.month) for m in starts])
    ax.set(xlabel="Tháng năm 2024", ylabel="Phần dư chuẩn hóa")
    ax.set_title("Phần dư theo thời gian", fontsize=15)
    ax.yaxis.set_major_formatter(AutoTicks())
    (q, y), _ = stats.probplot(z)
    axes[0, 1].axline((0, 0), slope=1, color=INK, lw=1.4)
    axes[0, 1].scatter(q, y, s=18, color=NAVY, lw=0)
    axes[0, 1].set(xlabel="Phân vị chuẩn lý thuyết", ylabel="Phần dư chuẩn hóa")
    axes[0, 1].set_title("Q-Q phần dư", fontsize=15)
    for a in (axes[0, 1].xaxis, axes[0, 1].yaxis):
        a.set_major_formatter(AutoTicks())
    for a, v, t in ((axes[1, 0], r, "ACF của phần dư"), (axes[1, 1], r ** 2, "ACF của bình phương phần dư")):
        _stem(a, sm_acf(v, nlags=28)[1:], len(v), t)
        a.set(xlabel="Độ trễ (ngày)", ylabel="Hệ số tương quan", ylim=(-0.3, 0.3))
    save(fig, "4_6_chan_doan_arima")


def garch(s) -> None:
    """So phương sai hằng, ARCH(1), GARCH(1,1) với sai số chuẩn và Student t trên phần dư ARIMA; vẽ biến động có điều kiện."""
    _, fits, best = fit_arima(s)
    r = fits[best].resid.iloc[BURN:] * 100                        # nhân 100 để bộ tối ưu hội tụ; đơn vị: xấp xỉ %
    specs = {"Phương sai hằng": dict(vol="Constant"), "ARCH(1)": dict(vol="ARCH", p=1), "GARCH(1,1)": dict(vol="GARCH", p=1, q=1)}
    rows, res = [], {}
    for (n, kw), (dist, dn) in itertools.product(specs.items(), (("normal", "Chuẩn"), ("t", "Student t"))):
        f = arch_model(r, mean="Zero", dist=dist, **kw).fit(disp="off")
        res[n, dn] = f
        z = f.std_resid.dropna()
        get = lambda k: (f.params.get(k, np.nan), pv(f.pvalues.get(k, np.nan)))        # noqa: E731
        (a, pa), (b, pb) = get("alpha[1]"), get("beta[1]")
        rows.append((n, dn, f.aic, f.bic, a, pa, b, pb, np.nansum([a, b]) if n != "Phương sai hằng" else np.nan, f.params.get("nu", np.nan),
                     pv(het_arch(z, nlags=7)[1]), "x" if f.convergence_flag == 0 else ""))
    t = pd.DataFrame(rows, columns=["Mô hình", "Phân phối sai số", "AIC", "BIC", "alpha", "p alpha", "beta", "p beta", "alpha + beta", "nu",
                                    "p ARCH-LM còn lại", "Hội tụ"]).sort_values("BIC")
    table(t, "4_12_garch")
    # tham số kiểm định nằm trên biên của miền (không âm) nên phân phối giới hạn là hỗn hợp nửa chi bình phương bậc 1
    lr = []
    for small, big in (("Phương sai hằng", "ARCH(1)"), ("ARCH(1)", "GARCH(1,1)")):
        v = 2 * (res[big, "Student t"].loglikelihood - res[small, "Student t"].loglikelihood)
        p = stats.chi2.sf(v, 1) / 2
        lr.append((f"{small} so với {big}", v, pv(p), "Bác bỏ" if p < ALPHA else "Không bác bỏ"))
    table(pd.DataFrame(lr, columns=["H0: mô hình nhỏ là đủ (sai số Student t)", "LR", "p", "Kết quả ở mức 5%"]), "4_13_lr_garch")
    f = res["GARCH(1,1)", "Student t"]
    fig, ax = figure("Biểu đồ đường: độ lệch chuẩn có điều kiện của phần dư doanh thu ngày, GARCH(1,1)", size=(14, 6))
    ax.vlines(r.index, 0, r.abs(), color=GRAY, lw=1.6, label=math(r"|\varepsilon_t|"))
    ax.plot(r.index, f.conditional_volatility, color=ACCENT, lw=2.2, label=math(r"\hat{\sigma}_t") + " GARCH(1,1), sai số Student t")
    const = res["Phương sai hằng", "Chuẩn"].conditional_volatility.iloc[0]
    ax.axhline(const, color=NAVY, lw=1.8, ls="--", label=math(r"\hat{\sigma}") + " phương sai hằng")
    starts = pd.date_range("2024-01-01", periods=12, freq="MS")
    ax.set_xticks(starts, [str(m.month) for m in starts])
    ax.set(xlabel="Tháng năm 2024", ylabel=r"Điểm log $\times$ 100", ylim=(0, None))
    ax.yaxis.set_major_formatter(AutoTicks())
    ax.legend(ncols=3, loc="upper center")
    save(fig, "4_7_garch")
