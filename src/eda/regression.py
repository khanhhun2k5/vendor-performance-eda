"""Kiểm định phân phối, so nhóm, tương quan và hồi quy cắt ngang cho EDA. Phép tính lấy từ SciPy, statsmodels, pingouin."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pingouin as pg
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats import diagnostic as dg
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson

from .style import ACCENT, BLUE, AutoTicks, GRAY, INK, LIGHT, NAVY, figure, math, pv, save, table, vn

ALPHA = 0.05
SKU_VARS = {"price": "Giá bán", "sold": "Lượng bán", "revenue": "Doanh thu", "cover": "Số ngày tồn"}


def _verdict(p: float) -> str:
    return "Bác bỏ" if p < ALPHA else "Không bác bỏ"


def _positive(x: pd.Series) -> pd.Series:
    return x[np.isfinite(x) & x.gt(0)]


# ---------------------------------------------------------------- phân phối và nhóm
def normality(s) -> None:
    """Kiểm định phân phối chuẩn ở thang gốc và thang log cho chỉ tiêu cấp mặt hàng, kèm đồ thị QQ."""
    rows = []
    fig, axes = figure("Đồ thị Q-Q chuẩn: bốn chỉ tiêu của mặt hàng ở thang log", 1, 4, size=(17, 5))
    for ax, (c, name) in zip(axes, SKU_VARS.items()):
        x = _positive(s.sku[c])
        for scale, v in (("Gốc", x), ("log10", np.log10(x))):
            D, p_l = dg.lilliefors(v, dist="norm", pvalmethod="table")
            jb, dk = stats.jarque_bera(v), stats.normaltest(v)
            rows.append((name, scale, len(v), stats.skew(v), stats.kurtosis(v), D, pv(p_l), jb.statistic, pv(jb.pvalue),
                         dk.statistic, pv(dk.pvalue), _verdict(max(p_l, jb.pvalue, dk.pvalue))))
        (q, y), (a, b, _) = stats.probplot(np.log10(x))
        ax.plot(q, b + a * q, color=INK, lw=1.6)
        ax.scatter(q, y, s=8, color=BLUE, lw=0, rasterized=True)
        ax.set(title=name, xlabel="Phân vị chuẩn lý thuyết")
        ax.yaxis.set_major_formatter(AutoTicks())
        ax.xaxis.set_major_formatter(AutoTicks())
    axes[0].set_ylabel(r"Phân vị mẫu ($\log_{10}$)")
    table(pd.DataFrame(rows, columns=["Chỉ tiêu", "Thang", "n", "Skew", "Kurtosis dư", "Lilliefors D", "p (Lilliefors)", "Jarque-Bera",
                                      "p (JB)", "D'Agostino K2", "p (K2)", "H0: phân phối chuẩn"]), "2_4_kiem_dinh_chuan")
    save(fig, "2_4_qq_mat_hang")


def group_tests(s) -> None:
    """So số ngày tồn giữa các nhóm mặt hàng: Levene, Kruskal-Wallis kèm epsilon bình phương, rồi so từng cặp hạng ABC."""
    k = s.sku.assign(cover=_positive(s.sku["cover"])).dropna(subset=["cover"])
    k["lc"] = np.log10(k["cover"])
    rows = []
    for c, name in (("abc", "Hạng ABC"), ("category", "Nhóm hàng"), ("price_band", "Dải giá"), ("size", "Quy cách"), ("vendor", "Nhà cung cấp")):
        g = [v for _, v in k.groupby(c)["lc"] if len(v) >= 5]          # nhóm dưới 5 mặt hàng: xấp xỉ chi bình phương không tốt
        n = sum(map(len, g))
        lev, kw = stats.levene(*g, center="median"), stats.kruskal(*g)
        rows.append((name, len(g), n, lev.statistic, pv(lev.pvalue), kw.statistic, pv(kw.pvalue), kw.statistic / (n - 1), _verdict(kw.pvalue)))
    table(pd.DataFrame(rows, columns=["Nhóm theo", "Số nhóm", "n", "Levene W", "p (Levene)", "Kruskal-Wallis H", "p (KW)",
                                      "Epsilon bình phương", "H0: cùng phân phối"]), "3_14_kiem_dinh_nhom")
    post = pg.pairwise_tests(k, dv="cover", between="abc", parametric=False, padjust="holm", effsize="CLES")
    pcol = "p_corr" if "p_corr" in post else "p-corr"
    med = k.groupby("abc")["cover"].median()
    table(pd.DataFrame({"Hạng 1": post["A"], "Hạng 2": post["B"], "Trung vị 1": post["A"].map(med), "Trung vị 2": post["B"].map(med),
                        "p (Holm)": post[pcol].map(pv), "P(hạng 1 > hạng 2)": post["CLES"]}), "3_15_so_cap_abc")


def correlation_tests(s) -> None:
    """Spearman kèm khoảng tin cậy và p hiệu chỉnh Holm; cột cuối là tương quan riêng khi giữ cố định lượng bán."""
    names = {"price": "Giá bán", "margin": "Biên đơn vị", "begin_qty": "Tồn đầu", "received": "Nhập", "sold": "Bán",
             "end_qty": "Tồn cuối", "cover": "Số ngày tồn"}
    x = s.sku[list(names)].replace([np.inf, 0], np.nan).rename(columns=names)
    x[["Tồn đầu", "Nhập", "Bán"]] = s.sku[["begin_qty", "received", "sold"]]           # 0 là giá trị thật của ba cột này
    x = x.dropna()
    raw = pg.pairwise_corr(x, method="spearman", padjust="holm")
    part = pg.pairwise_corr(x, method="spearman", covar="Bán", padjust="holm")
    pcol = "p_corr" if "p_corr" in raw else "p-corr"
    ci = next(c for c in raw if c.startswith("CI95"))
    d = pd.DataFrame({"Chỉ tiêu 1": raw["X"], "Chỉ tiêu 2": raw["Y"], "n": raw["n"], "Spearman": raw["r"],
                      "KTC 95% dưới": [v[0] for v in raw[ci]], "KTC 95% trên": [v[1] for v in raw[ci]], "p (Holm)": raw[pcol].map(pv)})
    key = {frozenset((a, b)): (r, p) for a, b, r, p in zip(part["X"], part["Y"], part["r"], part[pcol])}
    got = [key.get(frozenset(k), (np.nan, np.nan)) for k in zip(d["Chỉ tiêu 1"], d["Chỉ tiêu 2"])]
    d["Tương quan riêng, giữ Bán"] = [r for r, _ in got]
    d["p riêng (Holm)"] = [pv(p) for _, p in got]
    table(d.sort_values("Spearman", key=abs, ascending=False), "3_16_kiem_dinh_tuong_quan")


# ---------------------------------------------------------------- hồi quy cửa hàng
def _store_data(s) -> pd.DataFrame:
    d = s.store[s.store["end_qty"] > 0].reset_index(drop=True)                          # bỏ cửa hàng 46 đã đóng
    return d.assign(l_end=np.log(d["end_qty"]), l_sold=np.log(d["daily_sold"]), l_sku=np.log(d["sku_sold"]))


MODELS = {
    "M1: tồn ~ bán": "end_qty ~ daily_sold",
    "M2: tồn ~ bán + số mặt hàng": "end_qty ~ daily_sold + sku_sold",
    "M3: log tồn ~ log bán": "l_end ~ l_sold",
    "M4: log tồn ~ log bán + log số mặt hàng": "l_end ~ l_sold + l_sku",
}
TERMS = {"Intercept": "Hệ số chặn", "daily_sold": "Bán bình quân ngày", "sku_sold": "Số mặt hàng có bán", "l_sold": "log bán bình quân ngày",
         "l_sku": "log số mặt hàng có bán"}


def residual_tests(fit) -> dict[str, float]:
    """p-value của các kiểm định giả thiết trên một mô hình OLS cắt ngang."""
    e, X = fit.resid, fit.model.exog
    # RESET dùng lũy thừa của giá trị ước lượng: đưa y và X về cỡ 1, nếu không ma trận thiết kế suy biến số học ở thang gốc
    unit = sm.OLS(fit.model.endog / np.abs(fit.model.endog).max(), X / np.abs(X).max(axis=0)).fit()
    return {"Shapiro-Wilk (phần dư chuẩn)": stats.shapiro(e).pvalue, "Jarque-Bera (phần dư chuẩn)": stats.jarque_bera(e).pvalue,
            "Breusch-Pagan (phương sai đều)": dg.het_breuschpagan(e, X)[1], "White (phương sai đều)": dg.het_white(e, X)[1],
            "Ramsey RESET (đúng dạng hàm)": float(dg.linear_reset(unit, power=3, use_f=True).pvalue),
            "Breusch-Godfrey bậc 1 (không tự tương quan)": dg.acorr_breusch_godfrey(fit, nlags=1)[1]}


def influence(fit, labels: pd.Series) -> pd.DataFrame:
    """Leverage, phần dư student hóa ngoại, Cook, DFFITS và p Bonferroni của từng quan sát."""
    i, n, k = fit.get_influence(), int(fit.nobs), len(fit.params)
    t = i.resid_studentized_external
    d = pd.DataFrame({"store": labels.to_numpy(), "leverage": i.hat_matrix_diag, "t": t, "cook": i.cooks_distance[0], "dffits": i.dffits[0],
                      "p_bonf": np.minimum(1, 2 * n * stats.t.sf(np.abs(t), fit.df_resid - 1))})
    return d.assign(high_leverage=d["leverage"] > 2 * k / n, high_cook=d["cook"] > 4 / n)


def store_models(s) -> None:
    """Số mặt hàng lấy theo hàng có bán trong năm, không lấy theo hàng còn tồn cuối kỳ vì số đó dính cơ học với tồn cuối.

    Bốn mô hình tồn cuối của cửa hàng: hệ số riêng (t, HC3), kiểm định chung (F), giả thiết phần dư và điểm ảnh hưởng."""
    d = _store_data(s)
    coef, test, infl = [], {}, []
    for name, f in MODELS.items():
        fit = smf.ols(f, d).fit()
        rob = fit.get_robustcov_results("HC3")
        p = fit.params.index
        F_rob = float(np.squeeze(rob.f_test(np.eye(len(p))[1:]).pvalue))
        for j, term in enumerate(p):
            t = fit.tvalues.iloc[j]
            lo, hi = rob.conf_int()[j]
            coef.append((name, TERMS[term], fit.params.iloc[j], fit.bse.iloc[j], pv(fit.pvalues.iloc[j]), rob.bse[j], pv(rob.pvalues[j]), lo, hi,
                         np.nan if j == 0 else t ** 2 / (t ** 2 + fit.df_resid),
                         np.nan if j == 0 or len(p) < 3 else variance_inflation_factor(fit.model.exog, j)))
        test[name] = ({"R2": vn(fit.rsquared, 3), "R2 hiệu chỉnh": vn(fit.rsquared_adj, 3), "F chung": vn(fit.fvalue, 1),
                       "p của F chung": pv(fit.f_pvalue), "p của F chung (HC3)": pv(F_rob), "AICc (chỉ so M1 với M2, M3 với M4)": vn(sm.tools.eval_measures.aicc(fit.llf, fit.nobs, len(p) + 1), 1)}
                      | {f"p {k}": pv(v) for k, v in residual_tests(fit).items()} | {"Durbin-Watson": vn(durbin_watson(fit.resid), 2)})
        z = influence(fit, d["store"])
        infl.append(z[z["high_leverage"] | z["high_cook"] | z["p_bonf"].lt(ALPHA)].assign(model=name))
    table(pd.DataFrame(coef, columns=["Mô hình", "Biến", "Hệ số", "SE (OLS)", "p (OLS)", "SE (HC3)", "p (HC3)", "KTC 95% dưới", "KTC 95% trên",
                                      "R2 riêng phần", "VIF"]), "3_17_he_so_hoi_quy")
    table(pd.DataFrame(test).rename_axis("Kiểm định").reset_index(), "3_18_kiem_dinh_hoi_quy")
    z = pd.concat(infl).sort_values(["model", "cook"], ascending=[True, False])
    table(z[["model", "store", "leverage", "t", "p_bonf", "cook", "dffits", "high_leverage", "high_cook"]].assign(
        p_bonf=z["p_bonf"].map(pv), high_leverage=z["high_leverage"].map({True: "x", False: ""}), high_cook=z["high_cook"].map({True: "x", False: ""})
    ).set_axis(["Mô hình", "Cửa hàng", "Leverage", "Phần dư student hóa", "p Bonferroni", "Cook D", "DFFITS", "Leverage > 2k/n", "Cook > 4/n"],
               axis=1), "3_19_diem_anh_huong", show=False)


def diagnostics(s) -> None:
    """Bốn đồ thị phần dư cho M1 (thang gốc, một biến) và M4 (thang log, hai biến)."""
    d = _store_data(s)
    fig, axes = figure("Đồ thị chẩn đoán phần dư: hai mô hình hồi quy tồn cuối của cửa hàng", 2, 4, size=(19, 9.6))
    for row, name in zip(axes, ("M1: tồn ~ bán", "M4: log tồn ~ log bán + log số mặt hàng")):
        fit = smf.ols(MODELS[name], d).fit()
        z = influence(fit, d["store"])
        raw = name.startswith("M1")
        fitted, r = fit.fittedvalues / (1e3 if raw else 1), fit.get_influence().resid_studentized_internal
        top = z.nlargest(3, "cook").index
        panels = (("Phần dư và giá trị ước lượng", fitted, r, "Giá trị ước lượng" + (" (nghìn)" if raw else " (log)"), "Phần dư chuẩn hóa"),
                  ("Q-Q phần dư", None, None, "Phân vị chuẩn lý thuyết", "Phần dư chuẩn hóa"),
                  ("Scale-location", fitted, np.sqrt(np.abs(r)), "Giá trị ước lượng" + (" (nghìn)" if raw else " (log)"), r"$|r_i|^{1/2}$"),
                  ("Phần dư và leverage", z["leverage"], r, r"Leverage $h_{ii}$", "Phần dư chuẩn hóa"))
        for ax, (title, x, y, xl, yl) in zip(row, panels):
            if x is None:
                order = np.argsort(r)
                q = stats.norm.ppf((np.arange(1, len(r) + 1) - 0.5) / len(r))
                x, y = pd.Series(q[np.argsort(order)]), r
                ax.axline((0, 0), slope=1, color=INK, lw=1.4)
            elif title.startswith("Phần dư"):
                ax.axhline(0, color=INK, lw=1.4)
            if title in ("Phần dư và giá trị ước lượng", "Scale-location"):
                low = sm.nonparametric.lowess(y, x, frac=0.7)
                ax.plot(low[:, 0], low[:, 1], color=ACCENT, lw=2)
            if "leverage" in title:
                k = len(fit.params)
                h = np.linspace(1e-3, z["leverage"].max() * 1.15, 200)
                for D in (0.5, 1):
                    for sign in (1, -1):
                        ax.plot(h, sign * np.sqrt(D * k * (1 - h) / h), color=GRAY, lw=1.3, ls="--")
                ax.axvline(2 * k / fit.nobs, color=LIGHT, lw=1.4)
                ax.set(ylim=(min(-3, y.min() * 1.2), y.max() * 1.25), xlim=(0, h[-1]))
                ax.text(2 * k / fit.nobs, ax.get_ylim()[0] * 0.97, r" $2k/n$", color=BLUE, fontsize=12, va="bottom")
            x, y = np.asarray(x), np.asarray(y)
            ax.scatter(x, y, s=34, color=NAVY, lw=0)
            ax.scatter(x[top], y[top], s=60, color=ACCENT, lw=0)
            ax.margins(x=0.08, y=0.12)
            span = np.ptp(x)
            for i in top:
                near = [j for j in top if j != i and abs(x[j] - x[i]) < 0.15 * span]        # hai điểm sát nhau: mỗi nhãn một phía
                right = x[i] < x[near[0]] if near else x[i] > np.mean(ax.get_xlim())
                shift = (-7 if right else 7, 3)
                if "Q-Q" in title:                                                             # xen kẽ hai phía của đường chéo theo thứ tự x
                    shift = (8, -13) if x[i] < 0 or sorted(top, key=lambda j: x[j]).index(i) % 2 else (-8, 5)
                ax.annotate(str(int(z.loc[i, "store"])), (x[i], y[i]), xytext=shift, textcoords="offset points",
                            ha="right" if shift[0] < 0 else "left", color=ACCENT, fontsize=13, fontweight="bold")
            ax.set_title(title, fontsize=14)
            ax.set(xlabel=xl, ylabel=yl)
            for a in (ax.xaxis, ax.yaxis):
                a.set_major_formatter(AutoTicks())
    for row, t in zip(axes, ("M1: thang gốc", "M4: thang log")):
        row[0].annotate(t, (0, 1.16), xycoords="axes fraction", fontsize=16, fontweight="bold", color=NAVY)
    save(fig, "3_9_chan_doan_phan_du")


def coefficients(s) -> None:
    """Độ co giãn của tồn cuối: hồi quy riêng từng biến và hồi quy chung; hồi quy riêng từng nhóm hàng và gộp chung."""
    d = _store_data(s)
    one = [(v, smf.ols(f"l_end ~ {v}", d).fit(cov_type="HC3")) for v in ("l_sold", "l_sku")]
    both = smf.ols(MODELS["M4: log tồn ~ log bán + log số mặt hàng"], d)
    ols = both.fit()
    keep = ~influence(ols, d["store"])["high_cook"]
    multi = {"Chung (OLS, HC3)": both.fit(cov_type="HC3"), "Chung (Huber)": sm.RLM(both.endog, both.exog).fit(),
             "Chung (bỏ điểm Cook > 4/n)": smf.ols(both.formula, d[keep]).fit(cov_type="HC3")}
    rows = []
    for j, v in enumerate(("l_sold", "l_sku"), 1):
        fit = one[j - 1][1]
        rows.append((TERMS[v], "Riêng (một biến)", fit.params.iloc[1], *fit.conf_int().iloc[1], fit.pvalues.iloc[1]))
        for n, fit in multi.items():
            rows.append((TERMS[v], n, np.asarray(fit.params)[j], *np.asarray(fit.conf_int())[j], np.asarray(fit.pvalues)[j]))
    a = pd.DataFrame(rows, columns=["Biến", "Cách ước lượng", "Hệ số", "KTC 95% dưới", "KTC 95% trên", "p"])

    k = s.sku[(s.sku["sold"] > 0) & (s.sku["end_qty"] > 0) & s.sku["category"].notna()]
    k = pd.DataFrame({"y": np.log(k["end_qty"]), "x": np.log(k["daily_sold"]), "g": k["category"].astype(str)})
    k = k[k["g"].map(k["g"].value_counts()) >= 100]
    pooled, full = smf.ols("y ~ x", k).fit(), smf.ols("y ~ x * C(g)", k).fit()
    chow, slope = sm.stats.anova_lm(pooled, full).iloc[1], sm.stats.anova_lm(smf.ols("y ~ x + C(g)", k).fit(), full).iloc[1]
    rows = [(f"Riêng: {g}", smf.ols("y ~ x", v).fit(cov_type="HC3")) for g, v in k.groupby("g")] + [("Gộp chung", smf.ols("y ~ x", k).fit(cov_type="HC3"))]
    b = pd.DataFrame([(n, int(f.nobs), f.params["x"], *f.conf_int().loc["x"], f.rsquared) for n, f in rows],
                     columns=["Mẫu", "n", "Hệ số", "KTC 95% dưới", "KTC 95% trên", "R2"])
    table(a.assign(p=a["p"].map(pv)), "3_20_he_so_rieng_chung")
    table(b, "3_21_he_so_theo_nhom_hang")
    table(pd.DataFrame([("Chow: chặn và độ dốc bằng nhau giữa các nhóm hàng", chow["F"], pv(chow["Pr(>F)"]), _verdict(chow["Pr(>F)"])),
                        ("Độ dốc bằng nhau giữa các nhóm hàng", slope["F"], pv(slope["Pr(>F)"]), _verdict(slope["Pr(>F)"]))],
                       columns=["H0", "F", "p", "Kết quả ở mức 5%"]), "3_22_kiem_dinh_chow")

    fig, axes = figure("Biểu đồ hệ số hồi quy và khoảng tin cậy 95%: độ co giãn của tồn cuối", 1, 2, size=(16, 6.4), width_ratios=[3, 2])
    y, names = 0, []
    for v, color in ((TERMS["l_sold"], ACCENT), (TERMS["l_sku"], NAVY)):
        for r in a[a["Biến"] == v].itertuples(index=False):
            axes[0].plot([r[3], r[4]], [y, y], color=color, lw=2.5)
            axes[0].plot(r[2], y, "o", color=color, ms=9)
            axes[0].text(r[4] + 0.03, y, vn(r[2], 2), va="center", fontsize=13)
            names.append((y, r[1]))
            y += 1
        axes[0].text(1.0, y - 4.6, v, color=color, fontweight="bold", transform=axes[0].get_yaxis_transform(), ha="right", fontsize=14)
        y += 1
    axes[0].set_yticks(*zip(*names))
    axes[0].set(title="Cửa hàng", xlabel=math(r"\hat{\beta}") + " (thang log, log)", xlim=(-0.15, 1.75), ylim=(-0.9, y - 1.5))
    for i, r in enumerate(b.itertuples(index=False)):
        axes[1].plot([r[3], r[4]], [i, i], color=INK if r[0].startswith("Gộp") else BLUE, lw=2.5)
        axes[1].plot(r[2], i, "o", color=INK if r[0].startswith("Gộp") else BLUE, ms=9)
        axes[1].annotate(vn(r[2], 3), (r[2], i), xytext=(0, 12), textcoords="offset points", ha="center", fontsize=13)
    axes[1].set_yticks(range(len(b)), [f"{m}\n({vn(n)} mặt hàng)" for m, n in zip(b["Mẫu"], b["n"])])
    axes[1].set(title="Mặt hàng: log tồn cuối theo log bán ngày", xlabel=math(r"\hat{\beta}"), ylim=(-0.5, len(b) - 0.3))
    axes[0].axvline(0, color=GRAY, lw=1.4)
    axes[0].invert_yaxis()
    axes[1].invert_yaxis()
    for ax in axes:
        ax.xaxis.set_major_formatter(AutoTicks())
    save(fig, "3_10_he_so_hoi_quy")
