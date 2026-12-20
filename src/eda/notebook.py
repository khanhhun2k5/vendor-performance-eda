"""Hàm gọn cho ``notebooks/EDA.ipynb``: mỗi hàm ứng với một mục của quy trình.

Mỗi hàm tính trên CSV gốc qua phiên ``Run`` (DuckDB in-memory), hiện các bảng chính và lưu
kết quả vào ``R.tables`` để các mục sau dùng lại. Mỗi mục lớn chỉ có một hình gộp nhiều panel,
vẽ ở hàm cuối cùng của mục đó.
"""
from __future__ import annotations

from collections.abc import Callable
import logging
import time
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import correlation, distribution, features, figures, preprocess, trend
from .config import Kind, RunConfig, Source
from .io import raw_view
from .pipeline import GROUP_COMPARE, MEASURES, OUTLIER_SETS, SERIES, Run
from .quality import formats, linkage, missing, outliers, rules, screens, types

try:
    from IPython.display import display as _display
except ImportError:  # pragma: no cover
    _display = print

CONCENTRATION_SPECS = (("sales", "VendorNo", "SalesDollars", "nhà cung cấp"),
                       ("sales", "Brand", "SalesDollars", "mặt hàng"),
                       ("sales", "Store", "SalesDollars", "cửa hàng"),
                       ("purchases", "VendorNumber", "Dollars", "nhà cung cấp"))
FREQUENCY_SPECS = (("sales", "Size"), ("sales", "Classification"), ("sales", "Store"),
                   ("purchases", "Classification"))
CHECK_LABELS = {"khoang_trang_dau_cuoi": "khoảng trắng đầu cuối",
                "nhieu_khoang_trang_lien_tiep": "nhiều khoảng trắng liền nhau"}
WITHIN_PAIRS = (("avg_price", "sales_qty"), ("sales_qty", "purchase_qty"), ("volume_ml", "avg_price"))


# ---------------------------------------------------------------- tiện ích
def _fmt(sec: float) -> str:
    return f"{sec:.2f} s" if sec < 60 else f"{int(sec // 60)} phút {sec % 60:04.1f} s"


def _start_timer(R: Run, t0: float) -> None:
    """Đo thời gian mọi ô code sau ``start`` bằng sự kiện IPython; in ở cuối mỗi ô và lưu vào bảng."""
    try:
        ip = get_ipython()  # type: ignore[name-defined]  # noqa: F821
    except NameError:
        return
    for ev, fn in getattr(ip, "_eda_timer", ()):
        ip.events.unregister(ev, fn)
    clock = {"t": t0}

    def pre(info) -> None:
        clock["t"] = time.perf_counter()

    def post(result) -> None:
        dt = time.perf_counter() - clock["t"]
        cell = (result.info.raw_cell or "").strip().splitlines()
        R.state.setdefault("timing", []).append({"cell": cell[-1] if cell else "", "seconds": round(dt, 2)})
        print(f"Thời gian chạy ô: {_fmt(dt)}")

    ip.events.register("pre_run_cell", pre)
    ip.events.register("post_run_cell", post)
    ip._eda_timer = [("pre_run_cell", pre), ("post_run_cell", post)]


def _quiet() -> None:
    """Tắt nhiễu đã biết, không ảnh hưởng kết quả: cảnh báo số học của MinCovDet trên dữ liệu
    nhiều giá trị trùng, báo trước đổi API của statsmodels 0.16, log fontTools khi nhúng font CMU vào PDF."""
    warnings.filterwarnings("ignore", message="Determinant has increased", category=RuntimeWarning)
    warnings.filterwarnings("ignore", message=r"(adfuller|kpss|acf) currently returns", category=FutureWarning)
    logging.getLogger("fontTools").setLevel(logging.ERROR)


def start(max_rows: int | None = None, sample_rows: int = 100_000, **kw) -> Run:
    """Mở phiên trên ``data/raw``: chỉ tạo VIEW, không xây CSDL, không sửa file raw; bật đo thời gian từng ô."""
    t0 = time.perf_counter()
    _quiet()
    R = Run(RunConfig(max_rows=max_rows, sample_rows=sample_rows, **kw), log=lambda _: None)
    R.register()
    R.state = {"timing": [], "t0": t0}
    _start_timer(R, t0)
    print(f"{len(R.cfg.sources)} nguồn, kỳ {R.cfg.period[0]} → {R.cfg.period[1]}, "
          f"{'toàn bộ CSV' if max_rows is None else f'{max_rows:,} dòng/nguồn'}, mẫu {sample_rows:,} dòng")
    return R


def timing(R: Run) -> pd.DataFrame:
    """Bảng thời gian chạy từng ô và tổng thời gian từ lúc ``start``."""
    t = pd.DataFrame(R.state.get("timing", []))
    if len(t):
        t["share"] = (t["seconds"] / t["seconds"].sum()).round(3)
        _set(R, "nb_timing", t)
        _show(t.sort_values("seconds", ascending=False).head(10))
    print(f"Tổng thời gian các ô: {_fmt(t['seconds'].sum() if len(t) else 0.0)}; "
          f"tính từ lúc start: {_fmt(time.perf_counter() - R.state.get('t0', time.perf_counter()))}")
    return t


def _save(R: Run, fig: plt.Figure, name: str) -> plt.Figure:
    """Lưu hình gộp của notebook (PNG 300 dpi + PDF) vào thư mục hình báo cáo, giữ hình để hiển thị."""
    figures.save_figure(fig, R.cfg.figure_dir / name, close=False)
    return fig


def _show(*frames: pd.DataFrame) -> None:
    for f in frames:
        if f is not None and len(f):
            _display(f)


def _set(R: Run, name: str, df: pd.DataFrame | dict | list) -> pd.DataFrame:
    R.tables.pop(name, None)
    if isinstance(df, list) and df and isinstance(df[0], pd.DataFrame):
        df = pd.concat(df, ignore_index=True)
    return R.add(name, df)


def _each(R: Run, fn: Callable[[Source], pd.DataFrame], names: set[str] | None = None) -> pd.DataFrame:
    parts = [fn(s) for s in R.sources() if names is None or s.name in names]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def _has(R: Run, *names: str) -> bool:
    return R.has(*names)


# ---------------------------------------------------------------- 1. chất lượng
def preprocessing(R: Run) -> None:
    _show(_set(R, "0_preprocess_log", _each(R, lambda s: preprocess.preprocess_log(R.con, s, raw_view(s)))))


def missing_data(R: Run) -> None:
    th = R.cfg.thresholds
    prof = _set(R, "1_1_missing_profile", _each(R, lambda s: missing.missing_profile(R.con, s)))
    rows = []
    for s in R.sources():
        num = s.names(Kind.QUANTITY, Kind.MONEY, Kind.MEASURE)
        for _, r in prof[(prof["source"] == s.name) & (prof["n_missing"] > 0)].iterrows():
            p = [missing.missing_by_group(R.con, s, r["column"], g)[1]["p_value"]
                 for g in s.group_by if g != r["column"]]
            if r["column"] in num and len(num) >= 2:
                p.append(missing.little_mcar(R.sample(s.name)[num]))
            p = [x for x in p if pd.notna(x)]
            d = missing.decide_missing(r["column"], r["missing_rate"], ignorable=bool(r["allowed_by_dictionary"]),
                                       randomness_p=min(p) if p else None, th=th)
            rows.append({"source": s.name, **d.as_dict()})
    dec = _set(R, "1_1_missing_decision", pd.DataFrame(rows))
    _show(prof[prof["n_missing"] > 0][["source", "column", "n_null", "n_blank", "n_token", "missing_rate"]], dec)


def data_types(R: Run) -> None:
    t = _set(R, "1_2_types", _each(R, lambda s: types.type_check(R.con, s, types.sniffed_types(R.con, s, R.cfg.raw_dir))))
    _show(t)


def _screen(R: Run, stage: str, sql: Callable[[Source], str], schema: Callable[[Source], object]) -> pd.DataFrame:
    out = [screens.run_schema(R.con, sql(s), schema(s), source=s.name, stage=stage, batch_rows=R.cfg.batch_rows)
           for s in R.sources()]
    summary = pd.concat([o[0] for o in out], ignore_index=True)
    events = pd.concat([o[1] for o in out], ignore_index=True)
    R.state[stage] = events
    return summary


def format_checks(R: Run) -> None:
    summ = _set(R, "1_3_format_screen", _screen(R, "1.3 định dạng", formats.format_sql, formats.format_schema))
    conv = _set(R, "1_3_date_conventions", _each(R, lambda s: formats.date_conventions(R.con, s)))
    var = _set(R, "1_3_text_variants", _each(R, lambda s: formats.text_variants(R.con, s)))
    _show(summ, conv, var.head(20))


def validity(R: Run) -> None:
    summ = _set(R, "1_4_rule_screen", _screen(R, "1.4 hợp lệ", rules.typed_sql,
                                              lambda s: rules.validity_schema(s, R.cfg.period)))
    _show(summ, R.state["1.4 hợp lệ"].head(10))
    if not len(summ):
        print(f"Không có dòng nào vi phạm quy tắc hợp lệ ở {len(R.cfg.sources)} nguồn")


def consistency(R: Run) -> None:
    summ = _set(R, "1_5_rule_screen", _screen(R, "1.5 nhất quán", rules.typed_sql, rules.consistency_schema))
    _show(summ, R.state["1.5 nhất quán"].head(10))
    if not len(summ):
        print(f"Không có dòng nào vi phạm quy tắc nhất quán ở {len(R.cfg.sources)} nguồn")


def linkage_checks(R: Run) -> None:
    con, (start_, end) = R.con, R.cfg.period
    keys = _set(R, "1_6_keys", [linkage.key_profile(con, s.name, s.key) for s in R.sources() if s.key])
    dups = _set(R, "1_6_duplicate_rows", [linkage.duplicate_rows(con, s.name) for s in R.sources()])
    pairs = [("sales", ["Brand"], "purchase_prices", ["Brand"]), ("purchases", ["Brand"], "purchase_prices", ["Brand"]),
             ("begin_inventory", ["InventoryId"], "end_inventory", ["InventoryId"]),
             ("end_inventory", ["InventoryId"], "begin_inventory", ["InventoryId"])]
    orph = _set(R, "1_6_orphans", [linkage.orphan_check(con, *p) for p in pairs if _has(R, p[0], p[2])])
    fan = _set(R, "1_6_fanout", [linkage.join_fanout(con, "sales", ["Brand"], "purchase_prices", ["Brand"])]
               if _has(R, "sales", "purchase_prices") else [])
    rec = None
    if _has(R, "purchases", "vendor_invoice"):
        ms = ["Quantity", "Dollars"]
        full = linkage.reconcile(con, linkage.INVOICE_VS_PURCHASES_LEFT, linkage.INVOICE_VS_PURCHASES_RIGHT,
                                 ["VendorNumber", "PONumber"], ms)
        rec = _set(R, "1_6_invoice_vs_purchases_summary", linkage.reconcile_summary(full, ms))
    gaps = _set(R, "1_6_calendar_gaps", _each(
        R, lambda s: linkage.calendar_gaps(con, s.name, {"sales": "SalesDate", "purchases": "ReceivingDate"}[s.name],
                                           start_, end).assign(table=s.name), {"sales", "purchases"}))
    bal = None
    if _has(R, "begin_inventory", "end_inventory", "purchases", "sales"):
        b = linkage.inventory_balance(con, start_, end)
        b["Store"] = b["InventoryId"].str.split("_").str[0]
        bal = _set(R, "1_6_inventory_balance_by_store", linkage.locate_differences(b, "unexplained_qty", ["Store"]))
    _show(keys, dups, orph, fan, rec, gaps, bal)


def outlier_checks(R: Run) -> None:
    th = R.cfg.thresholds
    R.state["flags"] = {}
    summary, mahal = [], []
    for name, cols in OUTLIER_SETS.items():
        if not _has(R, name):
            continue
        smp = R.sample(name)
        summary.append(outliers.outlier_summary(smp, list(cols), th).assign(source=name))
        f = outliers.mahalanobis_flags(smp, list(cols), log=True, alpha=th.mahalanobis_alpha, random_state=R.cfg.seed)
        mahal.append({"source": name, "columns": "+".join(cols), "n": int(f["d2"].notna().sum()),
                      "n_flag": int(f["flag"].sum()), "critical_d2": f.attrs.get("critical_d2")})
        if f["d2"].notna().sum() > len(cols) + 1:
            R.state["flags"][name] = f
    _show(_set(R, "1_7_univariate_sample", pd.concat(summary, ignore_index=True) if summary else pd.DataFrame()),
          _set(R, "1_7_mahalanobis", mahal))
    quality_figure(R)


def quality_figure(R: Run) -> plt.Figure:
    """Hình gộp mục 1: thiếu, vi phạm quy tắc, đối soát, cân đối tồn, ngoại lệ đa biến."""
    fig, axd = plt.subplot_mosaic([["a", "b", "c"], ["d", "e", "f"]], figsize=(19, 11))
    prof = R.table("1_1_missing_profile")
    p = prof[prof["n_missing"] > 0]
    figures.rank_bar(p["source"] + "." + p["column"], p["missing_rate"], "Tỷ lệ ô thiếu", "% ô thiếu",
                     threshold=R.cfg.thresholds.missing_ignorable, pct=True, ax=axd["a"])
    scr = pd.concat([R.table(n) for n in ("1_3_format_screen", "1_4_rule_screen", "1_5_rule_screen")],
                    ignore_index=True)
    scr = scr[scr.get("n_fail", pd.Series(dtype=float)) > 0] if len(scr) else scr
    figures.rank_bar(scr["source"] + "." + scr["column"] + ": " + scr["check"].astype(str).map(lambda c: CHECK_LABELS.get(c, c.replace("_", " "))), scr["n_fail"],
                     "Vi phạm định dạng và quy tắc", "Số dòng vi phạm", ax=axd["b"]) if len(scr) else axd["b"].set_axis_off()
    rec = R.table("1_6_invoice_vs_purchases_summary")
    figures.rank_bar(rec["status"], rec["n_keys"], "Hóa đơn ↔ đơn mua", "Số cặp nhà cung cấp × PO",
                     ax=axd["c"]) if len(rec) else axd["c"].set_axis_off()
    bal = R.table("1_6_inventory_balance_by_store")
    figures.rank_bar("Cửa hàng " + bal["Store"].astype(str), bal["abs_diff"], "Tồn không giải thích được",
                     "Tổng |đầu + nhập − bán − cuối|", ax=axd["d"],
                     empty_text="Đầu + nhập − bán − cuối = 0\nở mọi cửa hàng") if len(bal) else axd["d"].set_axis_off()
    flags = R.state.get("flags", {})
    name = "sales" if "sales" in flags else next(iter(flags), None)
    if name:
        cols = OUTLIER_SETS[name]
        figures.outlier_scatter(R.sample(name), cols[0], cols[1], flags[name]["flag"],
                                f"{name}: điểm cần xác minh", ax=axd["e"])
        figures.chi2_plot(flags[name]["d2"], len(cols), f"{name}: D² so với χ²({len(cols)})", ax=axd["f"])
    else:
        axd["e"].set_axis_off()
        axd["f"].set_axis_off()
    return _save(R, figures.finish_grid(fig, axd, "Chất lượng dữ liệu nguồn: những điểm cần xác minh trước khi nạp"),
                 "nb_1_chat_luong")


# ---------------------------------------------------------------- 2. phân phối
def univariate(R: Run, name: str = "sales") -> None:
    ms = list(MEASURES[name])
    smp = R.sample(name)
    _show(_set(R, "2_summary_full", distribution.summarize_sql(R.con, name, ms)),
          _set(R, "2_describe_sample", [{"column": m, **distribution.describe(smp[m])} for m in ms]))


def groups_and_pairs(R: Run, name: str = "sales") -> None:
    smp, ms = R.sample(name), list(MEASURES[name])
    if name in GROUP_COMPARE:
        v, g = GROUP_COMPARE[name]
        _show(_set(R, "2_group_tests", {"source": name, **distribution.group_compare(smp, v, g)[1]}))
    _show(_set(R, "2_pairwise", distribution.pairwise_structure(smp, ms)))


def normality(R: Run, name: str = "sales") -> plt.Figure:
    smp = R.sample(name)
    a = {m: distribution.assess_normality(smp[m], m, R.cfg.thresholds) for m in MEASURES[name]}
    _show(_set(R, "2_normality", pd.concat([x.table().assign(chosen=x.chosen, conclusion=x.conclusion)
                                            for x in a.values()], ignore_index=True)))
    k = sum(bool(x.original.get("material")) for x in a.values())
    return _save(R, figures.normality_grid(smp, a, f"{name}: {k}/{len(a)} biến lệch khỏi chuẩn đáng kể; "
                                                   "phép biến đổi đề xuất ở tiêu đề cột"), f"nb_2_phan_phoi_{name}")


# ---------------------------------------------------------------- 3. đặc trưng
def concentration(R: Run) -> None:
    R.state["pareto"] = {s: features.concentration(R.con, *s[:3]) for s in CONCENTRATION_SPECS if _has(R, s[0])}
    _show(_set(R, "3_concentration_index", [{"table": t, "by": by, "measure": m, **features.concentration_indices(p)}
                                            for (t, by, m, _), p in R.state["pareto"].items()]))


def pareto_top(R: Run, top: int = 10) -> None:
    _show(*[p.head(top)[["table", "by", "key", "total", "share", "cum_share"]] for p in R.state["pareto"].values()])


def frequencies(R: Run) -> plt.Figure:
    freq = _set(R, "3_frequency", [features.frequency(R.con, t, c) for t, c in FREQUENCY_SPECS if _has(R, t)])
    _show(freq)
    fig, axd = plt.subplot_mosaic([["a", "b"]], figsize=(15, 6))
    figures.pareto_overlay({f"{t}.{by}": p for (t, by, _, _), p in R.state["pareto"].items()},
                           "Đường Pareto theo khóa", ax=axd["a"])
    size = freq[(freq["table"] == "sales") & (freq["column"] == "Size")]
    figures.rank_bar(size["value"].astype(str), size["share"], "Quy cách bán nhiều nhất", "% dòng bán",
                     pct=True, ax=axd["b"])
    idx = R.table("3_concentration_index").assign(k=lambda d: d["n_keys_80pct"] / d["n_keys"]).nsmallest(1, "k").iloc[0]
    top = size.iloc[0] if len(size) else None
    msg = f"{idx['k']:.0%} {idx['by']} tạo 80 % {idx['measure']} ({idx['table']})"
    msg += f"; quy cách {top['value']} chiếm {top['share']:.0%} dòng bán" if top is not None else ""
    return _save(R, figures.finish_grid(fig, axd, msg), "nb_3_dac_trung")


# ---------------------------------------------------------------- 4. tương quan
def item_month(R: Run) -> None:
    frame = correlation.item_month_frame(R.con, *R.cfg.period)
    R.state["im"] = frame.sample(min(len(frame), R.cfg.sample_rows), random_state=R.cfg.seed)
    print(f"{len(frame):,} dòng cửa hàng × mặt hàng × tháng, mẫu {len(R.state['im']):,} dòng")


def item_month_summary(R: Run) -> None:
    _show(R.state["im"].head(), R.state["im"][list(correlation.CORR_COLUMNS)].describe().T)


def coefficients(R: Run) -> None:
    smp = R.state["im"]
    R.state["mats"] = correlation.correlation_matrices(smp)
    R.state["dcor"] = correlation.distance_correlation_matrix(smp, n=min(20_000, R.cfg.sample_rows), seed=R.cfg.seed)
    pairs = _set(R, "4_correlation_pairs", correlation.correlation_table(smp))
    _show(pairs[pairs["method"] == "spearman"],
          _set(R, "4_nonlinearity", correlation.nonlinearity_table(R.state["mats"], R.state["dcor"])))


def confounding(R: Run) -> None:
    smp = R.state["im"]
    _show(_set(R, "4_partial", correlation.partial_correlations(smp)),
          _set(R, "4_within_store", pd.DataFrame([correlation.within_store_correlation(smp, x, y)
                                                  for x, y in WITHIN_PAIRS]).dropna(subset=["r_within"])))


def lead_lag(R: Run) -> plt.Figure:
    s_sales = trend.daily_series(R.daily("sales", "SalesDate"), "SalesQuantity", *R.cfg.period)
    s_recv = trend.daily_series(R.daily("purchases", "ReceivingDate"), "Quantity", *R.cfg.period)
    ok = min(s_sales.notna().sum(), s_recv.notna().sum()) > 60
    ll = _set(R, "4_lead_lag", correlation.lead_lag(s_recv, s_sales)) if ok else pd.DataFrame()
    if ok:
        _show(_set(R, "4_granger", pd.concat({"nhận → bán": correlation.granger(s_recv, s_sales),
                                              "bán → nhận": correlation.granger(s_sales, s_recv)},
                                             names=["direction"]).reset_index(level=0)))
    lab, part = correlation.LABELS_VI, R.table("4_partial")
    fig, axd = plt.subplot_mosaic([["a", "b"], ["c", "d"]], figsize=(16, 14),
                                  gridspec_kw={"height_ratios": [1.25, 1]})
    figures.corr_heatmap({"Spearman": R.state["mats"]["spearman"]}, "", lab, axes=[axd["a"]])
    figures.corr_heatmap({"Distance correlation": R.state["dcor"]}, "", lab, axes=[axd["b"]])
    if len(part):
        figures.partial_vs_raw(part, "Thô → riêng phần", lab, ax=axd["c"])
    else:
        axd["c"].set_axis_off()
    if len(ll) and ll["ccf"].notna().any():
        best = int(ll.loc[ll["ccf"].abs().idxmax(), "lag"])
        figures.lead_lag_plot(ll, f"Nhận hàng ↔ bán: mạnh nhất ở trễ {best} ngày",
                              "Trễ k (k > 0: nhận đi trước bán)", ax=axd["d"])
    else:
        axd["d"].set_axis_off()
    sp = R.state["mats"]["spearman"].where(~np.eye(len(R.state["mats"]["spearman"]), dtype=bool)).stack()
    (x, y), r = sp.abs().idxmax(), sp[sp.abs().idxmax()]
    return _save(R, figures.finish_grid(fig, axd, f"Quan hệ mạnh nhất: {lab.get(x, x)} – {lab.get(y, y)} "
                                                  f"(Spearman ρ = {r:.2f})"), "nb_4_tuong_quan")


# ---------------------------------------------------------------- 5. khuynh hướng và mùa vụ
def choose_series(R: Run, i: int = 0) -> None:
    R.state["series"] = SERIES[i]
    t, d, m, unit = SERIES[i]
    print(f"{t}.{m} theo {d} ({unit}), kỳ {R.cfg.period[0]} → {R.cfg.period[1]}")


def build_series(R: Run) -> None:
    t, d, m, _ = R.state["series"]
    s = trend.daily_series(R.daily(t, d), m, *R.cfg.period)
    R.state["s"] = s
    print(f"{int(s.notna().sum())} ngày có dữ liệu, {int(s.isna().sum())} ngày trống")
    _show(s.describe().to_frame(m).T)


def decomposition(R: Run) -> None:
    R.state["dec"] = trend.decompose(R.state["s"])
    _show(pd.DataFrame([trend.strength(R.state["dec"])]))


def trend_tests(R: Run) -> None:
    s = R.state["s"]
    R.state["seg"] = trend.change_points(s)
    _show(_set(R, "5_trend_tests", {**trend.trend_test(s), **trend.stationarity(s)}), R.state["seg"])


def cycles(R: Run) -> plt.Figure:
    t, d, m, unit = R.state["series"]
    s, dec, seg = R.state["s"], R.state["dec"], R.state["seg"]
    pgm, wk, mo, ac = trend.periodogram(s), trend.weekday_profile(s), trend.monthly_profile(s), trend.autocorrelation(s)
    wt = trend.weekday_test(s)
    _show(pd.DataFrame([wt]), pgm[pgm["is_peak"]].nlargest(5, "power"))
    fig, axd = plt.subplot_mosaic([["a", "a"], ["b", "c"], ["d", "e"]], figsize=(16, 13.5))
    figures.daily_trend(s, dec, f"Theo ngày, xu hướng MSTL và {len(seg) - 1} điểm gãy PELT", unit, seg, ax=axd["a"])
    figures.weekday_bars(wk, f"Thứ trong tuần (Friedman p = {wt['friedman_p']:.2g})", unit, ax=axd["b"])
    figures.monthly_bars(mo, "Trung bình mỗi ngày theo tháng", unit, ax=axd["c"])
    figures.periodogram_plot(pgm, "Phổ Lomb–Scargle", ax=axd["d"])
    figures.acf_plot(ac, "Tự tương quan", ax=axd["e"])
    mk = trend.trend_test(s)
    weekly = "có mùa vụ tuần" if wt["friedman_p"] < R.cfg.thresholds.alpha else "chưa thấy mùa vụ tuần"
    direction = {"increasing": "tăng", "decreasing": "giảm"}.get(mk["mk_trend"], "không rõ")
    return _save(R, figures.finish_grid(fig, axd, f"{t}.{m}: {weekly}, xu hướng năm {direction} "
                                                  f"(Sen {mk['sen_change_pct_year']:+.1f} %/năm)"),
                 f"nb_5_khuynh_huong_{t}_{m}")
