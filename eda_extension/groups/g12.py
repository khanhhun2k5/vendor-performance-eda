"""Nhóm 12 · Giá bán, cơ cấu và thuế (E221–E240)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lib.common import WORK, fmt
from lib.figstyle import PALETTE, create_subplots
from lib.size import parse_size

M0, M1 = 9, 10  # hai tháng đủ quan sát (không ngày vắng, cùng tập Store)


def run(ctx):
    q, one = ctx.q, ctx.one
    # ---------- E221 / E222 ----------
    d221 = q("""SELECT Brand, sum(SalesDollars)/sum(SalesQuantity) realized, avg(SalesPrice) simple_mean, sum(SalesQuantity) qty, sum(SalesDollars) usd,
                       count(DISTINCT SalesPrice) n_price FROM sales GROUP BY 1""", "E221")
    d221["rel_diff"] = d221.simple_mean / d221.realized - 1
    ctx.add("E221", "DONE", input="sales", method="ΣSalesDollars/ΣSalesQuantity theo Brand", expected="1 dòng/SKU",
            observed=f"{len(d221)} Brand; trung vị đơn giá thực thu={d221.realized.median():.2f} USD", delta="—", evidence=ctx.save(d221, "E221_E222_unit_price.csv"))
    ctx.add("E222", "DONE", input="E221", method="TB đơn giản SalesPrice so với đơn giá thực thu (gia quyền lượng)", expected="lệch khi giá thay đổi",
            observed=f"Brand lệch >1%: {int((d221.rel_diff.abs()>0.01).sum())}; lệch lớn nhất {d221.rel_diff.abs().max():.2%}; Brand có >1 mức giá: {int((d221.n_price>1).sum())}",
            delta="—", evidence="evidence/12/E221_E222_unit_price.csv")
    # ---------- E223–E226 ----------
    d223 = q("""SELECT (pp.Price=0) cat_zero,
                       count(*) n, count(*) FILTER (WHERE round(s.SalesPrice*100)<>round(pp.Price*100)) n_diff,
                       sum(s.SalesQuantity) FILTER (WHERE round(s.SalesPrice*100)<round(pp.Price*100)) q_below,
                       sum(s.SalesQuantity) FILTER (WHERE round(s.SalesPrice*100)=round(pp.Price*100)) q_eq,
                       sum(s.SalesQuantity) FILTER (WHERE round(s.SalesPrice*100)>round(pp.Price*100)) q_above,
                       sum(s.SalesDollars) usd, sum(s.SalesQuantity*pp.Price) usd_at_catalog,
                       sum(abs(s.SalesPrice/NULLIF(pp.Price,0)-1)*s.SalesQuantity)/sum(s.SalesQuantity) FILTER (WHERE pp.Price>0) wavg_abs_pct
                FROM sales s JOIN purchase_prices pp USING(Brand) GROUP BY 1""", "E223")
    allr = d223.sum(numeric_only=True)
    ctx.add("E223", "DONE", input="sales, purchase_prices", method="dòng có SalesPrice ≠ Price danh mục (so cent)", expected="≈46%",
            observed=f"{fmt(int(allr.n_diff))}/{fmt(int(allr.n))} = {allr.n_diff/allr.n:.2%}", delta=f"{(allr.n_diff/allr.n-0.46)*100:+.2f} điểm %",
            evidence=ctx.save(d223, "E223_E226_price_vs_catalog.csv"))
    qt = allr.q_below + allr.q_eq + allr.q_above
    ctx.add("E224", "DONE", input="E223", method="tỷ trọng lượng bán dưới/bằng/trên giá tham chiếu", expected="3 tỷ lệ cộng 100%",
            observed=f"dưới={allr.q_below/qt:.2%}, bằng={allr.q_eq/qt:.2%}, trên={allr.q_above/qt:.2%}", delta="0", evidence="evidence/12/E223_E226_price_vs_catalog.csv")
    z = d223[d223.cat_zero == True]  # noqa: E712
    nz = d223[d223.cat_zero == False].iloc[0]  # noqa: E712
    ctx.add("E225", "DONE", input="E223", method="loại Brand danh mục Price=0 khỏi % lệch giá (mẫu số 0)", expected="tách",
            observed=f"dòng bị loại={int(z.n.sum()) if len(z) else 0}; % lệch tuyệt đối gia quyền lượng (Price>0)={nz.wavg_abs_pct:.2%}", delta="—",
            evidence="evidence/12/E223_E226_price_vs_catalog.csv")
    ctx.add("E226", "DONE", input="E223", method="Σdoanh thu − Σ(lượng × Price danh mục) trên tập Price>0", expected="đo USD",
            observed=f"{nz.usd:,.2f} − {nz.usd_at_catalog:,.2f} = {nz.usd-nz.usd_at_catalog:,.2f} USD ({nz.usd/nz.usd_at_catalog-1:+.2%})", delta="—",
            evidence="evidence/12/E223_E226_price_vs_catalog.csv")
    # ---------- E227–E229 ----------
    d227 = q("""SELECT n_levels, count(*) n_brand_days FROM (SELECT Brand, SalesDate, count(DISTINCT SalesPrice) n_levels FROM sales GROUP BY ALL HAVING count(DISTINCT Store)>1)
                GROUP BY 1 ORDER BY 1""", "E227")
    ctx.add("E227", "DONE", input="sales", method="Brand × ngày bán ở ≥2 Store: số mức giá giữa Store", expected="phân bố",
            observed="; ".join(f"{r.n_levels} mức: {fmt(r.n_brand_days)}" for r in d227.itertuples()), delta="—", evidence=ctx.save(d227, "E227_price_levels_across_stores.csv"))
    pc = q("""WITH x AS (SELECT Store, Brand, SalesDate, SalesPrice, lag(SalesPrice) OVER w pp, lag(SalesDate) OVER w pd FROM sales
                         WINDOW w AS (PARTITION BY Store, Brand ORDER BY SalesDate)),
                   ch AS (SELECT * FROM x WHERE pp IS NOT NULL AND round(pp*100)<>round(SalesPrice*100))
              SELECT count(*) n_changes, count(DISTINCT (Store, Brand)) n_pairs_changed,
                     (SELECT count(DISTINCT (Store, Brand)) FROM sales) n_pairs,
                     quantile_cont(date_diff('day', pd, SalesDate), 0.5) p50_days_since_prev_sale,
                     count(*) FILTER (WHERE SalesPrice<pp) n_down, count(*) FILTER (WHERE SalesPrice>pp) n_up FROM ch""", "E228").iloc[0]
    ctx.add("E228", "DONE", input="sales", method="lần đổi giá quan sát kế tiếp trong Store×Brand (lag theo ngày có bán)", expected="đếm",
            observed=f"{fmt(pc.n_changes)} lần đổi ở {fmt(pc.n_pairs_changed)}/{fmt(pc.n_pairs)} cặp; giảm={fmt(pc.n_down)}, tăng={fmt(pc.n_up)}", delta="—",
            evidence=ctx.save(pc.to_frame().T, "E228_price_changes.csv"))
    runs = q("""WITH l AS (SELECT Store, Brand, SalesDate, SalesPrice, lag(SalesPrice) OVER (PARTITION BY Store, Brand ORDER BY SalesDate) pp FROM sales),
                     x AS (SELECT Store, Brand, SalesDate, SalesPrice,
                           sum(CASE WHEN pp IS NULL OR round(SalesPrice*100) <> round(pp*100) THEN 1 ELSE 0 END)
                               OVER (PARTITION BY Store, Brand ORDER BY SalesDate ROWS UNBOUNDED PRECEDING) run_id FROM l),
                     r AS (SELECT Store, Brand, run_id, count(*) sale_days, date_diff('day', min(SalesDate), max(SalesDate))+1 cal_days FROM x GROUP BY ALL)
                SELECT quantile_cont(sale_days,[0.5,0.9]) sale_days_q, quantile_cont(cal_days,[0.5,0.9]) cal_days_q, count(*) n_runs,
                       avg(cal_days - sale_days) avg_calendar_gap_days FROM r""", "E229").iloc[0]
    ctx.add("E229", "DONE", input="sales", method="chuỗi giữ giá = các ngày có bán liên tiếp cùng giá; đo theo ngày có bán và theo ngày lịch (khoảng trống lịch)",
            expected="phân bố", observed=f"{fmt(runs.n_runs)} chuỗi; p50/p90 ngày có bán={[round(x) for x in runs.sale_days_q]}, ngày lịch={[round(x) for x in runs.cal_days_q]}; TB khoảng trống lịch/chuỗi={runs.avg_calendar_gap_days:.1f} ngày",
            delta="—", evidence=ctx.save(runs.to_frame().T, "E229_price_runs.csv"))
    # ---------- E230 / E231 ----------
    d230 = q("""SELECT 'begin' snap, count(*) n, count(*) FILTER (WHERE round(b.Price*100)<>round(pp.Price*100)) n_diff FROM begin_inventory b JOIN purchase_prices pp USING(Brand)
                UNION ALL SELECT 'end', count(*), count(*) FILTER (WHERE round(e.Price*100)<>round(pp.Price*100)) FROM end_inventory e JOIN purchase_prices pp USING(Brand)""", "E230")
    d230["share"] = d230.n_diff / d230.n
    ctx.add("E230", "DONE", input="begin/end_inventory, purchase_prices", method="Price ảnh tồn ≠ Price danh mục (cent)", expected="43–50%",
            observed="; ".join(f"{r.snap}: {r.share:.2%}" for r in d230.itertuples()), delta="trong khoảng" if d230.share.between(.43, .50).all() else "ngoài khoảng",
            evidence=ctx.save(d230, "E230_snapshot_price_vs_catalog.csv"))
    d231 = q("""WITH fb AS (SELECT Store, Brand, arg_min(SalesPrice, SalesDate) p, min(SalesDate) d FROM sales GROUP BY ALL),
                     le AS (SELECT Store, Brand, arg_max(SalesPrice, SalesDate) p, max(SalesDate) d FROM sales GROUP BY ALL)
                SELECT 'begin' snap, count(*) n, count(*) FILTER (WHERE round(fb.p*100)=round(b.Price*100)) n_eq, quantile_cont(date_diff('day', DATE '2024-01-01', fb.d), [0.5,0.9]) dist_q
                FROM begin_inventory b JOIN fb USING(Store, Brand)
                UNION ALL SELECT 'end', count(*), count(*) FILTER (WHERE round(le.p*100)=round(e.Price*100)), quantile_cont(date_diff('day', le.d, DATE '2024-12-31'), [0.5,0.9])
                FROM end_inventory e JOIN le USING(Store, Brand)""", "E231")
    d231["share_eq"] = d231.n_eq / d231.n
    ctx.add("E231", "DONE", input="sales, inventory", method="giá bán gần ngày chụp nhất (lần bán đầu sau 01/01, lần cuối trước 31/12) vs Price ảnh; kèm khoảng cách ngày",
            expected="đo", observed="; ".join(f"{r.snap}: trùng giá {r.share_eq:.2%} trên {fmt(r.n)} mã, cách ngày p50/p90={[round(x) for x in r.dist_q]}" for r in d231.itertuples()),
            delta="—", evidence=ctx.save(d231, "E231_nearest_sale_vs_snapshot.csv"))
    # ---------- E232–E235 phân rã ----------
    mm = q(f"""SELECT month(SalesDate) m, Store, Brand, sum(SalesQuantity) qty, sum(SalesDollars) usd FROM sales WHERE month(SalesDate) IN ({M0},{M1}) GROUP BY ALL""", "E232")
    a = mm[mm.m == M0].set_index(["Store", "Brand"])
    b = mm[mm.m == M1].set_index(["Store", "Brand"])
    common = a.index.intersection(b.index)
    stores0, stores1 = set(a.index.get_level_values(0)), set(b.index.get_level_values(0))
    ctx.add("E232", "DONE", input="sales", method=f"tháng {M0} và {M1}: không có ngày vắng (E090), tập Store giống nhau; cố định tập Store×Brand chung",
            expected="tập chung", observed=f"Store T{M0}={len(stores0)}, T{M1}={len(stores1)}, giống nhau={stores0==stores1}; cặp chung={fmt(len(common))}, chỉ T{M0}={fmt(len(a.index.difference(b.index)))}, chỉ T{M1}={fmt(len(b.index.difference(a.index)))}",
            delta="—", evidence=ctx.save(pd.DataFrame({"month0": [M0], "month1": [M1], "n_common": [len(common)]}), "E232_common_set.csv"))
    p0 = a.loc[common].usd / a.loc[common].qty
    p1 = b.loc[common].usd / b.loc[common].qty
    q0, q1 = a.loc[common].qty, b.loc[common].qty
    price_eff = float((q0 * (p1 - p0)).sum())
    vol_eff = float((p1 * (q1 - q0)).sum())
    enter = float(b.loc[b.index.difference(a.index)].usd.sum())
    leave = -float(a.loc[a.index.difference(b.index)].usd.sum())
    total = float(b.usd.sum() - a.usd.sum())
    resid = total - (price_eff + vol_eff + enter + leave)
    d235 = pd.DataFrame([{"component": k, "usd": v} for k, v in [("tác động giá q0·Δp", price_eff), ("tác động lượng p1·Δq", vol_eff),
                                                                    ("cặp gia nhập", enter), ("cặp rời", leave), ("tổng biến động", total), ("phần dư", resid)]])
    ev235 = ctx.save(d235, "E233_E235_revenue_bridge.csv")
    ctx.add("E233", "DONE", input="E232", method="Σ q0 × (p1 − p0), p = đơn giá thực thu", expected="USD", observed=f"{price_eff:,.2f} USD", delta="—", evidence=ev235)
    ctx.add("E234", "DONE", input="E232", method="Σ p1 × (q1 − q0)", expected="USD", observed=f"{vol_eff:,.2f} USD", delta="—", evidence=ev235)
    ctx.add("E235", "DONE" if abs(resid) < 0.05 else "BLOCKED", input="E233–E234", method="giá + lượng + gia nhập + rời = Δ doanh thu", expected="phần dư ≈ 0",
            observed=f"{price_eff:,.2f} + {vol_eff:,.2f} + {enter:,.2f} + {leave:,.2f} = {total:,.2f}", delta=f"{resid:.4f} USD", evidence=ev235)
    # ---------- E236–E239 thuế ----------
    sz = q("SELECT Size, Classification cls, month(SalesDate) m, Volume, sum(SalesQuantity) qty, sum(ExciseTax) tax, sum(SalesDollars) usd, count(*) n FROM sales GROUP BY ALL", "E236")
    pz = {s: parse_size(s) for s in sz.Size.unique()}
    sz["pack"] = sz.Size.map(lambda s: pz[s].pack)
    sz["conf"] = sz.Size.map(lambda s: pz[s].confidence)
    sz["ml_bottle_size"] = sz.Size.map(lambda s: pz[s].ml_per_bottle)
    d236 = sz.groupby(["cls", "Volume"]).agg(qty=("qty", "sum"), tax=("tax", "sum")).reset_index()
    d236["tax_per_unit"] = d236.tax / d236.qty
    d236 = d236[d236.qty >= 1000]
    ctx.add("E236", "DONE", input="sales", method="ΣExciseTax/ΣSalesQuantity theo Class × Volume (ô ≥1 000 đv)", expected="bảng",
            observed="; ".join(f"C{int(r.cls)} {r.Volume:.0f}mL: {r.tax_per_unit:.3f}" for r in d236[d236.Volume.isin([750, 1750, 1000, 375])].itertuples()),
            delta="—", evidence=ctx.save(d236, "E236_tax_per_unit.csv"))
    sure = sz[sz.conf.isin(["ok", "special"]) & sz.pack.notna()].copy()
    sure["liters"] = sure.qty * sure.Volume * sure.pack / 1000
    sure["kind"] = np.where(sure.pack > 1, "lốc", "chai lẻ")
    d237 = sure.groupby(["cls", "kind"]).agg(liters=("liters", "sum"), tax=("tax", "sum")).reset_index()
    d237["tax_per_liter"] = d237.tax / d237.liters
    # thử giả thuyết thuế lốc tính theo 1 chai
    alt = sure[sure.pack > 1].copy()
    alt["liters_one_bottle"] = alt.qty * alt.Volume / 1000
    alt_tpl = alt.groupby("cls").apply(lambda g: g.tax.sum() / g.liters_one_bottle.sum(), include_groups=False)
    ctx.add("E237", "DONE", input="sales", method="thuế/lít = ΣExciseTax / Σ(lượng × Volume × số chai) trên Size chắc chắn; tách lốc và chai lẻ",
            expected="bảng", observed="; ".join(f"C{int(r.cls)} {r.kind}: {r.tax_per_liter:.3f} USD/L" for r in d237.itertuples()) + "; lốc nếu tính 1 chai: " + ", ".join(f"C{k}={v:.3f}" for k, v in alt_tpl.items()),
            delta="—", evidence=ctx.save(d237, "E237_tax_per_liter.csv"))
    single = sure[sure.pack == 1]
    train, test = single[single.m <= 9], single[single.m >= 10]
    rate = train.groupby("cls").apply(lambda g: g.tax.sum() / g.liters.sum(), include_groups=False)
    tg = test.groupby(["cls", "m"]).agg(tax=("tax", "sum"), liters=("liters", "sum")).reset_index()
    tg["pred"] = tg.cls.map(rate) * tg.liters
    tg["ape"] = (tg.pred / tg.tax - 1).abs()
    ctx.add("E238", "DONE", input="sales (chai lẻ, Size chắc chắn)", method="mức thuế/lít ước từ tháng 1–9; kiểm sai số dự báo Σthuế từng tháng 10–12 theo Class",
            expected="sai số nhỏ nếu thuế tuyến tính theo lít", observed=f"mức: " + ", ".join(f"C{k}={v:.4f} USD/L" for k, v in rate.items()) + f"; APE tháng giữ lại max={tg.ape.max():.3%}, TB={tg.ape.mean():.3%}",
            delta="—", evidence=ctx.save(tg.assign(rate=tg.cls.map(rate)), "E238_tax_rate_holdout.csv"))
    d239 = q("SELECT row_no, SalesDate, Brand, SalesQuantity, SalesDollars, ExciseTax FROM sales WHERE SalesDollars=0 AND ExciseTax>0", "E239")
    ctx.add("E239", "DONE", input="sales", method="SalesDollars=0 & ExciseTax>0", expected="truy vết",
            observed=f"{len(d239)} dòng, Σthuế={d239.ExciseTax.sum():.2f} USD, {d239.Brand.nunique()} Brand", delta="—", evidence=ctx.save(d239, "E239_tax_without_revenue.csv"))
    tot = q("SELECT sum(SalesDollars) rev, sum(ExciseTax) tax FROM sales").iloc[0]
    pur = one("SELECT sum(Dollars) FROM purchases")
    d240 = pd.DataFrame([
        ("A: SalesDollars ĐÃ gồm thuế", "doanh thu thuần = SalesDollars − ExciseTax", tot.rev - tot.tax, tot.rev - tot.tax - pur),
        ("B: SalesDollars CHƯA gồm thuế", "doanh thu thuần = SalesDollars; thuế thu hộ ngoài", tot.rev, tot.rev - pur),
    ], columns=["kich_ban", "quy_tac", "net_revenue_usd", "net_minus_purchases_usd"])
    ctx.add("E240", "DONE", input="sales, purchases", method="hai kịch bản; chỉ trừ thuế ở kịch bản A để tránh trừ hai lần", expected="ghi rõ",
            observed=f"A: {d240.net_minus_purchases_usd[0]:,.0f} USD; B: {d240.net_minus_purchases_usd[1]:,.0f} USD; chênh = Σthuế {tot.tax:,.0f} USD ({tot.tax/tot.rev:.2%} doanh thu). Dữ liệu không xác định kịch bản nào đúng",
            delta="—", evidence=ctx.save(d240, "E240_tax_scenarios.csv"))
    fig, axs = create_subplots(1, 1, figsize=(9, 5))
    ax = axs[0]
    labels = ["giá", "lượng", "gia nhập", "rời"]
    vals = [price_eff, vol_eff, enter, leave]
    cum = 0
    for i, (lab, v) in enumerate(zip(labels, vals)):
        ax.bar(i, v / 1e3, bottom=cum / 1e3, color=PALETTE["green_3"] if v >= 0 else PALETTE["red_strong"], edgecolor="black", lw=1.2)
        cum += v
    ax.bar(len(vals), total / 1e3, color=PALETTE["blue_main"], edgecolor="black", lw=1.2)
    ax.set_xticks(range(len(vals) + 1), labels + ["tổng Δ"])
    ax.axhline(0, color="black", lw=1)
    ax.set_ylabel("nghìn USD")
    ax.set_title(f"Cầu nối doanh thu T{M0} → T{M1}/2024")
    ctx.fig(fig, "E235_revenue_bridge.png", unit="nghìn USD", period=f"T{M0}–T{M1}/2024", scope="tập Store×Brand cố định + gia nhập/rời", source="sales.csv")
