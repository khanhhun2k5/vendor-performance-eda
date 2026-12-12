"""Nhóm 11 · Bán hàng và nhịp tiêu thụ (E201–E220)."""
from __future__ import annotations

import pandas as pd

from lib.common import WORK, fmt
from lib.figstyle import PALETTE, create_subplots

DSB = (WORK / "sales_dsb.parquet").as_posix()
MISSING = ("2024-03-27", "2024-11-24")


def run(ctx):
    q, one = ctx.q, ctx.one
    # ---------- E201 / E202 ----------
    sql = """SELECT SalesDate d, Store, Brand, sum(SalesQuantity) qty, sum(round(SalesDollars*100)::BIGINT) cents, sum(ExciseTax) tax,
                    count(*) n_src_rows, list(DISTINCT VendorNo) vendors, any_value(Classification) cls
             FROM sales GROUP BY ALL"""
    ctx.queries.append(("E201", sql))
    ctx.con.execute(f"COPY ({sql}) TO '{DSB}' (FORMAT parquet)")
    S = f"read_parquet('{DSB}')"
    r = q(f"SELECT count(*) n, sum(n_src_rows) src_rows, count(*) FILTER (WHERE n_src_rows>1) merged, count(*) FILTER (WHERE len(vendors)>1) multi_vendor, sum(cents) cents FROM {S}").iloc[0]
    ctx.add("E201", "DONE", input="sales", method="GROUP BY ngày×Store×Brand; giữ danh sách VendorNo", expected="≤ số dòng nguồn",
            observed=f"{fmt(r.n)} ô từ {fmt(r.src_rows)} dòng; ô gộp >1 dòng={fmt(r.merged)} (hai dạng InventoryId của Store 46/81 không trùng ngày); ô >1 NCC={r.multi_vendor}",
            delta=str(int(r.src_rows - r.n)), evidence=ctx.save(r.to_frame().T, "E201_daily_agg_summary.csv"))
    tot = int(one("SELECT sum(round(SalesDollars*100)::BIGINT) FROM sales"))
    ctx.add("E202", "DONE", input="E201", method="Σcent sau gộp vs Σcent nguồn", expected="bằng", observed=f"{fmt(int(r.cents))} vs {fmt(tot)}",
            delta=str(int(r.cents) - tot), evidence="evidence/11/E201_daily_agg_summary.csv")
    # ---------- E203 / E204 ----------
    d203 = q(f"SELECT Store, month(d) m, count(DISTINCT Brand) n_brand FROM {S} GROUP BY ALL ORDER BY ALL", "E203")
    ctx.add("E203", "DONE", input="E201", method="số Brand có bán mỗi Store × tháng", expected="bảng",
            observed=f"{len(d203)} ô; p50={d203.n_brand.median():.0f}, min={d203.n_brand.min()}, max={d203.n_brand.max()}", delta="—",
            evidence=ctx.save(d203, "E203_brands_per_store_month.csv"))
    d204 = q(f"SELECT Brand, quarter(d) qtr, count(DISTINCT Store) n_store FROM {S} GROUP BY ALL", "E204")
    ctx.add("E204", "DONE", input="E201", method="số Store có bán mỗi Brand × quý", expected="bảng",
            observed=f"{len(d204)} ô; trung vị Store/Brand theo quý: " + ", ".join(f"Q{k}={v:.0f}" for k, v in d204.groupby('qtr').n_store.median().items()),
            delta="—", evidence=ctx.save(d204, "E204_stores_per_brand_quarter.csv"))
    # ---------- E205–E207 ----------
    day = q(f"SELECT d, count(DISTINCT Store) n_store, sum(cents)/100.0 usd FROM {S} GROUP BY 1 ORDER BY 1", "E205")
    day["usd_per_store"] = day.usd / day.n_store
    ctx.add("E205", "DONE", input="E201", method="doanh thu ngày / số Store có bán ngày đó", expected="kèm số Store",
            observed=f"{len(day)} ngày; p50={day.usd_per_store.median():,.0f} USD/Store/ngày; số Store p50={day.n_store.median():.0f}, min={day.n_store.min()}",
            delta="—", evidence=ctx.save(day, "E205_rev_per_active_store.csv"))
    sm = q(f"SELECT Store, month(d) m, sum(cents)/100.0 usd FROM {S} GROUP BY ALL", "E206")
    rows = []
    for mth in range(2, 13):
        a, b = sm[sm.m == mth - 1].set_index("Store").usd, sm[sm.m == mth].set_index("Store").usd
        common = a.index.intersection(b.index)
        new, gone = b.index.difference(a.index), a.index.difference(b.index)
        rows.append({"month": mth, "n_common": len(common), "common_prev": a[common].sum(), "common_cur": b[common].sum(),
                     "growth_common_pct": (b[common].sum() / a[common].sum() - 1) * 100, "growth_all_pct": (b.sum() / a.sum() - 1) * 100,
                     "delta_total": b.sum() - a.sum(), "delta_common": b[common].sum() - a[common].sum(),
                     "delta_entering": b[new].sum(), "delta_leaving": -a[gone].sum(), "entering": list(new), "leaving": list(gone)})
    d206 = pd.DataFrame(rows)
    d206["check"] = (d206.delta_common + d206.delta_entering + d206.delta_leaving - d206.delta_total).abs() < 0.01
    ctx.add("E206", "DONE", input="E201", method="tăng trưởng doanh thu trên tập Store chung của hai tháng liên tiếp", expected="bảng",
            observed=f"tháng có tăng trưởng chung ≠ toàn bộ >0,5 điểm %: {d206[(d206.growth_common_pct-d206.growth_all_pct).abs()>0.5].month.tolist()}",
            delta="—", evidence=ctx.save(d206, "E206_E207_common_store_growth.csv"))
    ctx.add("E207", "DONE" if d206.check.all() else "BLOCKED", input="E206", method="Δ tổng = Δ tập chung + Store gia nhập − Store rời; kiểm cộng đúng",
            expected="cộng khớp 11/11 tháng", observed=f"khớp {int(d206.check.sum())}/11; tháng có gia nhập/rời: " + "; ".join(f"T{r.month}: +{r.entering} −{r.leaving} ({r.delta_entering+r.delta_leaving:,.0f} USD)" for r in d206.itertuples() if r.entering or r.leaving),
            delta="0", evidence="evidence/11/E206_E207_common_store_growth.csv")
    # ---------- E208 / E209 / E210 ----------
    d208 = q(f"""SELECT quarter(d) qtr, cls, sum(qty) qty, sum(cents)/100.0 usd FROM {S} GROUP BY ALL ORDER BY ALL""", "E208")
    d208["qty_share"] = d208.qty / d208.groupby("qtr").qty.transform("sum")
    d208["usd_share"] = d208.usd / d208.groupby("qtr").usd.transform("sum")
    ctx.add("E208", "DONE", input="E201", method="tỷ trọng lượng/doanh thu Class 1–2 theo quý", expected="bảng",
            observed="; ".join(f"Q{r.qtr} C{r.cls}: lượng {r.qty_share:.1%}, tiền {r.usd_share:.1%}" for r in d208[d208.cls == 1].itertuples()),
            delta="—", evidence=ctx.save(d208, "E208_class_share_quarter.csv"))
    d209 = q("""SELECT CASE WHEN Size LIKE '%Pk%' OR Size LIKE '%/%' OR Size LIKE '%+%' THEN 'lốc/bộ' ELSE 'chai lẻ' END kind,
                       count(*) n, quantile_cont(SalesQuantity,[0.5,0.9,0.99]) q, max(SalesQuantity) mx, avg(SalesQuantity) mean FROM sales GROUP BY 1""", "E209")
    ctx.add("E209", "DONE", input="sales", method="phân bố SalesQuantity cấp dòng: chai lẻ vs lốc/bộ", expected="bảng",
            observed="; ".join(f"{r.kind}: n={fmt(r.n)}, p50/p90/p99={[round(x) for x in r.q]}, max={r.mx}" for r in d209.itertuples()), delta="—",
            evidence=ctx.save(d209, "E209_qty_by_pack.csv"))
    d210 = q("""WITH dt AS (SELECT SalesDate, sum(SalesQuantity) dq, sum(SalesDollars) du FROM sales GROUP BY 1)
                SELECT s.row_no, s.InventoryId, s.SalesDate, s.SalesQuantity, s.SalesDollars, s.Size, dt.dq, s.SalesQuantity/dt.dq qty_share_of_day,
                       s.SalesDollars/dt.du usd_share_of_day FROM sales s JOIN dt USING(SalesDate) WHERE s.SalesQuantity >= 1000 ORDER BY s.SalesQuantity DESC""", "E210")
    ctx.add("E210", "DONE", input="sales", method="dòng có lượng ≥1 000 (gần cực đại 1 231) và tỷ trọng trong tổng ngày", expected="truy vết",
            observed=f"{len(d210)} dòng; max={d210.SalesQuantity.max() if len(d210) else None}; tỷ trọng lượng trong ngày lớn nhất={d210.qty_share_of_day.max() if len(d210) else 0:.2%}",
            delta="—", evidence=ctx.save(d210, "E210_near_max_rows.csv"))
    # ---------- E211–E214 ----------
    cal = pd.DataFrame({"d": pd.date_range("2024-01-01", "2024-12-31")})
    cal = cal.merge(day.assign(d=pd.to_datetime(day.d)), on="d", how="left")
    cal["iso_w"] = cal.d.dt.isocalendar().week.values
    cal["iso_y"] = cal.d.dt.isocalendar().year.values
    full = cal.groupby(["iso_y", "iso_w"]).usd.transform(lambda x: x.notna().sum() == 7 and len(x) == 7)
    cal["wd"] = cal.d.dt.dayofweek + 1
    d211 = cal[full.astype(bool)].groupby("wd").usd.agg(["median", "count"]).reset_index()
    ctx.add("E211", "DONE", input="E205", method="trung vị doanh thu theo thứ chỉ trên tuần ISO đủ 7 ngày có dữ liệu", expected="bảng",
            observed="; ".join(f"T{int(r.wd)}: {r['median']:,.0f} (n={int(r['count'])})" for _, r in d211.iterrows()), delta="—", evidence=ctx.save(d211, "E211_weekday_median.csv"))
    cal["roll7"] = cal.usd.rolling(7, min_periods=1).mean()
    cal["roll7_nobs"] = cal.usd.rolling(7, min_periods=1).count()
    ctx.add("E212", "DONE", input="E205", method="TB trượt 7 ngày lịch (bỏ qua ngày vắng, không coi là 0) + số ngày quan sát", expected="kèm nobs",
            observed=f"cửa sổ thiếu ngày (nobs<7 sau tuần đầu)={int((cal.roll7_nobs.iloc[6:]<7).sum())}", delta="—",
            evidence=ctx.save(cal[["d", "usd", "roll7", "roll7_nobs"]], "E212_rolling7.csv"))
    cal["lag28"] = cal.usd.shift(28)
    cal["ratio_vs_4w"] = cal.usd / cal.lag28
    peaks = cal[cal.ratio_vs_4w >= 1.5].copy()
    ctx.add("E213", "DONE", input="E205", method="ngày đỉnh: doanh thu / cùng thứ 4 tuần trước ≥ 1,5 (ngưỡng thử nghiệm)", expected="danh sách",
            observed=f"{len(peaks)} ngày: " + ", ".join(f"{r.d.date()}×{r.ratio_vs_4w:.2f}" for r in peaks.itertuples()), delta="—",
            evidence=ctx.save(peaks[["d", "usd", "lag28", "ratio_vs_4w"]], "E213_peaks.csv"))
    dec = []
    for pdte in peaks.d.head(5):
        ds = pdte.strftime("%Y-%m-%d")
        tot_d = one(f"SELECT sum(cents) FROM {S} WHERE d='{ds}'")
        for dim in ("Store", "Brand"):
            t = q(f"SELECT {dim} k, sum(cents) c FROM {S} WHERE d='{ds}' GROUP BY 1 ORDER BY c DESC LIMIT 5")
            dec += [{"day": ds, "dim": dim, "key": r.k, "cents": r.c, "share": r.c / tot_d} for r in t.itertuples()]
            dec.append({"day": ds, "dim": dim, "key": "phần còn lại", "cents": tot_d - t.c.sum(), "share": 1 - t.c.sum() / tot_d})
    d214 = pd.DataFrame(dec)
    if len(d214):
        chk = d214.groupby(["day", "dim"]).share.sum().round(9).eq(1).all()
    else:
        chk = True
    ctx.add("E214", "DONE", input="E213", method="ngày đỉnh: top-5 Store và top-5 Brand + phần còn lại (cộng = 100%)", expected="phân rã",
            observed=f"{peaks.d.head(5).dt.date.astype(str).tolist()}; tổng 100% mỗi phân rã={chk}; top-5 Store chiếm {d214[(d214.dim=='Store')&(d214.key!='phần còn lại')].groupby('day').share.sum().round(3).to_dict() if len(d214) else {}}",
            delta="0", evidence=ctx.save(d214, "E214_peak_decomposition.csv"))
    # ---------- E215–E218 ----------
    gp = q(f"""WITH x AS (SELECT Store, Brand, d, lag(d) OVER (PARTITION BY Store, Brand ORDER BY d) pd FROM {S})
               SELECT Store, Brand, count(*) n_days, min(d) first_d, max(d) last_d,
                      quantile_cont(date_diff('day', pd, d), 0.5) gap_p50, max(date_diff('day', pd, d)) gap_max,
                      count(*) FILTER (WHERE pd IS NOT NULL) n_gaps,
                      count(*) FILTER (WHERE pd < DATE '{MISSING[0]}' AND d > DATE '{MISSING[0]}' OR pd < DATE '{MISSING[1]}' AND d > DATE '{MISSING[1]}') gaps_spanning_missing
               FROM x GROUP BY ALL""", "E215")
    gp.to_parquet(WORK / "sb_gaps.parquet", index=False)
    multi = gp[gp.n_days > 1]
    ctx.add("E215", "DONE", input="E201", method="khoảng cách ngày giữa hai ngày bán liên tiếp theo Store×Brand", expected="phân bố",
            observed=f"{fmt(len(multi))} cặp có ≥2 ngày bán; trung vị của gap_p50={multi.gap_p50.median():.1f} ngày; p90={multi.gap_p50.quantile(.9):.1f}",
            delta="—", evidence=ctx.save(multi.gap_p50.describe(percentiles=[.1, .5, .9]).reset_index(), "E215_gap_distribution.csv"))
    ctx.add("E216", "DONE", input="E215", method="tách cặp chỉ bán 1 ngày khỏi phân bố tái bán", expected="đếm",
            observed=f"{fmt(int((gp.n_days==1).sum()))} cặp chỉ bán 1 ngày ({(gp.n_days==1).mean():.2%}) — loại khỏi E215", delta="—",
            evidence=ctx.save(gp[gp.n_days == 1][["Store", "Brand", "first_d"]], "E216_single_day_pairs.csv"))
    gp["window_days"] = (gp.last_d - gp.first_d).dt.days + 1
    gp["miss_in_window"] = sum(((gp.first_d <= pd.Timestamp(m_)) & (gp.last_d >= pd.Timestamp(m_))).astype(int) for m_ in MISSING)
    gp["sell_day_ratio"] = gp.n_days / (gp.window_days - gp.miss_in_window)
    ctx.add("E217", "DONE", input="E215", method="số ngày có bán / (số ngày cửa sổ đầu–cuối − ngày vắng hệ thống trong cửa sổ)", expected="phân bố",
            observed=f"trung vị={gp[gp.n_days>1].sell_day_ratio.median():.3f}; p10={gp[gp.n_days>1].sell_day_ratio.quantile(.1):.3f}; p90={gp[gp.n_days>1].sell_day_ratio.quantile(.9):.3f}",
            delta="—", evidence=ctx.save(gp[gp.n_days > 1].sell_day_ratio.describe(percentiles=[.1, .5, .9]).reset_index(), "E217_sell_day_ratio.csv"))
    tg = int(multi.n_gaps.sum())
    sg = int(multi.gaps_spanning_missing.sum())
    ctx.add("E218", "DONE", input="E215", method="tỷ lệ khoảng gián đoạn bán chứa ngày vắng toàn hệ thống (27/03, 24/11)", expected="đo",
            observed=f"{fmt(sg)} / {fmt(tg)} khoảng ({sg/tg:.2%}) chứa ngày vắng toàn hệ thống — khoảng gián đoạn này có thể dài hơn thực tế do thiếu dữ liệu; không kết luận là không bán", delta="—",
            evidence=ctx.save(pd.DataFrame([{"gaps_total": tg, "gaps_spanning_missing": sg}]), "E218_gaps_vs_missing.csv"))
    # ---------- E219 / E220 ----------
    d219 = q(f"""WITH bm AS (SELECT Brand, month(d) m, sum(cents) c FROM {S} GROUP BY ALL)
                 SELECT Brand, count(*) n_months, max(c)/sum(c) top_month_share, arg_max(m, c) top_month, sum(c)/100.0 usd FROM bm GROUP BY 1""", "E219")
    conc = d219[(d219.top_month_share >= 0.8) & (d219.n_months >= 1)]
    ctx.add("E219", "DONE", input="E201", method="Brand có ≥80% doanh thu trong 1 tháng (ngưỡng thử nghiệm) + số tháng có bán", expected="danh sách",
            observed=f"{len(conc)} Brand ({conc.usd.sum():,.0f} USD); trong đó chỉ bán 1 tháng: {int((conc.n_months==1).sum())}; tháng đỉnh phổ biến: {conc.top_month.value_counts().head(3).to_dict()}",
            delta="—", evidence=ctx.save(d219.sort_values("top_month_share", ascending=False), "E219_month_concentration.csv"))
    d220 = q(f"""WITH sb AS (SELECT Store, Brand, any_value(cls) cls, sum(qty)/364.0 qty_per_obs_day FROM {S} GROUP BY ALL)
                 SELECT Store, cls, count(*) n_sku, quantile_cont(qty_per_obs_day, [0.25,0.5,0.75,0.9]) q FROM sb GROUP BY ALL ORDER BY ALL""", "E220")
    d220[["p25", "p50", "p75", "p90"]] = pd.DataFrame(d220.q.tolist(), index=d220.index)
    ctx.add("E220", "DONE", input="E201", method="tốc độ = Σlượng / 364 ngày quan sát (cửa sổ chung cả năm, kể cả Store mở giữa kỳ — ghi chú); phân vị theo Store × Class",
            expected="bảng", observed=f"{len(d220)} ô; trung vị p50 Class1={d220[d220.cls==1].p50.median():.3f}, Class2={d220[d220.cls==2].p50.median():.3f} đv/ngày",
            delta="—", evidence=ctx.save(d220.drop(columns="q"), "E220_velocity_quantiles.csv"), next_action="Store 81 (mở 29/08) có tốc độ bị hạ do mẫu số 364")
    fig, axs = create_subplots(1, 1, figsize=(13, 4.8))
    ax = axs[0]
    ax.plot(cal.d, cal.usd / 1e6, color=PALETTE["neutral"], lw=1, label="doanh thu ngày")
    ax.plot(cal.d, cal.roll7 / 1e6, color=PALETTE["blue_main"], lw=2.2, label="TB trượt 7 ngày")
    ax.scatter(peaks.d, peaks.usd / 1e6, color=PALETTE["red_strong"], s=30, zorder=3, label="đỉnh (≥1,5× cùng thứ 4 tuần trước)")
    for m_ in MISSING:
        ax.axvline(pd.Timestamp(m_), color=PALETTE["red_strong"], ls=":", lw=1.2)
    ax.set_ylabel("triệu USD")
    ax.legend(loc="upper left")
    ctx.fig(fig, "E212_daily_revenue.png", unit="triệu USD", scope="toàn chuỗi; ngày vắng để trống (chấm đỏ dọc)", source="sales.csv")
