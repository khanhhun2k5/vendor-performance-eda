"""Nhóm 15 · Giá trị tồn và hiệu quả sử dụng vốn (E281–E300).

Mọi giá vốn ở đây là ƯỚC TÍNH (không có sổ giá vốn kế toán). Hai cơ sở:
  cat  = purchase_prices.PurchasePrice (danh mục)
  wavg = Σ Dollars / Σ Quantity của purchases trong kỳ (theo Brand), chỉ có khi Brand được mua.
"""
from __future__ import annotations

import pandas as pd

from lib.common import WORK, fmt
from lib.figstyle import PALETTE, create_subplots

BAL = (WORK / "balance_id.parquet").as_posix()
AVG = (WORK / "avg_inv_id.parquet").as_posix()
ALLOC = (WORK / "alloc_dollars.parquet").as_posix()
SKU = (WORK / "sku_value.parquet").as_posix()


def run(ctx):
    q, one, con = ctx.q, ctx.one, ctx.con
    # bảng giá
    con.execute("""CREATE OR REPLACE TEMP TABLE px AS
        SELECT p.Brand, p.Price cat_price, p.PurchasePrice cat_cost, p.Classification,
               w.usd / NULLIF(w.qty,0) wavg_cost, w.qty p_qty, w.usd p_usd
        FROM purchase_prices p LEFT JOIN (SELECT Brand, sum(Quantity) qty, sum(Dollars) usd FROM purchases GROUP BY 1) w USING(Brand)""")
    ctx.queries.append(("px", "purchase_prices LEFT JOIN (purchases Σqty, ΣDollars theo Brand)"))
    con.execute(f"""CREATE OR REPLACE TEMP TABLE snap AS
        SELECT coalesce(b.InventoryId, e.InventoryId) id, coalesce(b.Store, e.Store) Store, coalesce(b.Brand, e.Brand) Brand,
               b.onHand q0, b.Price p0, e.onHand q1, e.Price p1
        FROM begin_inventory b FULL JOIN end_inventory e USING(InventoryId)""")
    # ---------- E281 / E282 ----------
    r = q("""SELECT sum(onHand*Price) v, sum(onHand) qty, count(*) FILTER (WHERE Price IS NULL OR Price=0) n_nopx,
                    sum(onHand) FILTER (WHERE Price IS NULL OR Price=0) q_nopx FROM begin_inventory""", "E281").iloc[0]
    ctx.add("E281", "DONE", input="begin_inventory", method="Σ onHand × Price (giá cùng ảnh)", expected="USD",
            observed=f"{r.v:,.2f} USD trên {fmt(int(r.qty))} chai; dòng Price=0/NULL={int(r.n_nopx)} ({int(r.q_nopx or 0)} chai)", delta="—",
            evidence=ctx.save(r.to_frame().T, "E281_begin_value.csv"))
    r2 = q("""SELECT sum(onHand*Price) v, sum(onHand) qty, count(*) FILTER (WHERE Price IS NULL OR Price=0) n_nopx,
                     coalesce(sum(onHand) FILTER (WHERE Price IS NULL OR Price=0),0) q_nopx FROM end_inventory""", "E282").iloc[0]
    ctx.add("E282", "DONE", input="end_inventory", method="Σ onHand × Price niêm yết; phần thiếu giá báo riêng", expected="USD",
            observed=f"{r2.v:,.2f} USD trên {fmt(int(r2.qty))} chai; thiếu giá: {int(r2.n_nopx)} dòng / {int(r2.q_nopx)} chai", delta="—",
            evidence=ctx.save(r2.to_frame().T, "E282_end_value.csv"))
    # ---------- E283 ----------
    r3 = q("""SELECT sum(q0*cat_price) v0_cat, sum(q1*cat_price) v1_cat, sum(q0*p0) v0_snap, sum(q1*p1) v1_snap FROM snap JOIN px USING(Brand)""", "E283").iloc[0]
    ctx.add("E283", "DONE", input="snap + purchase_prices", method="định giá lại hai ảnh theo cùng Price danh mục", expected="Δ chỉ do lượng",
            observed=f"đầu {r3.v0_cat:,.0f} → cuối {r3.v1_cat:,.0f} USD (Δ lượng {r3.v1_cat-r3.v0_cat:+,.0f}); theo giá ảnh: {r3.v0_snap:,.0f} → {r3.v1_snap:,.0f} (Δ {r3.v1_snap-r3.v0_snap:+,.0f})",
            delta=f"{(r3.v1_snap-r3.v0_snap)-(r3.v1_cat-r3.v0_cat):+,.2f} USD do giá", evidence=ctx.save(r3.to_frame().T, "E283_revalue_catalog.csv"))
    # ---------- E284 / E285 ----------
    d = q("""SELECT
               sum((q1-q0)*p0) FILTER (WHERE q0 IS NOT NULL AND q1 IS NOT NULL) qty_effect,
               sum(q1*(p1-p0)) FILTER (WHERE q0 IS NOT NULL AND q1 IS NOT NULL) price_effect,
               sum(q1*p1) FILTER (WHERE q0 IS NULL) end_only, -sum(q0*p0) FILTER (WHERE q1 IS NULL) begin_only,
               count(*) FILTER (WHERE q0 IS NOT NULL AND q1 IS NOT NULL AND p0<>p1) n_price_changed,
               count(*) FILTER (WHERE q0 IS NOT NULL AND q1 IS NOT NULL) n_both,
               sum(coalesce(q1*p1,0)) - sum(coalesce(q0*p0,0)) total_delta FROM snap""", "E284").iloc[0]
    resid = d.qty_effect + d.price_effect + d.end_only + d.begin_only - d.total_delta
    ev284 = ctx.save(d.to_frame().T.assign(residual=resid), "E284_E285_value_bridge.csv")
    ctx.add("E284", "DONE", input="snap (mã đủ hai ảnh)", method="ΔV = Σ(q1−q0)·p0 [lượng] + Σq1·(p1−p0) [giá]", expected="tách",
            observed=f"{fmt(int(d.n_both))} mã; lượng {d.qty_effect:+,.0f}, giá {d.price_effect:+,.0f} USD; mã đổi giá={fmt(int(d.n_price_changed))}",
            delta=f"{resid:.4f}", evidence=ev284)
    ctx.add("E285", "DONE", input="snap", method="đóng góp mã chỉ ở ảnh cuối (+) và chỉ ở ảnh đầu (−)", expected="cộng đủ ΔV",
            observed=f"chỉ cuối {d.end_only:+,.0f}; chỉ đầu {d.begin_only:+,.0f}; ΔV={d.total_delta:+,.0f} USD; phần dư cầu nối={resid:.4f}",
            delta=f"{resid:.4f}", evidence=ev284)
    fig, axs = create_subplots(1, 1, figsize=(9, 4.8))
    ax = axs[0]
    parts = [("Δ lượng", d.qty_effect), ("Δ giá", d.price_effect), ("mã mới\n(chỉ ảnh cuối)", d.end_only), ("mã rời\n(chỉ ảnh đầu)", d.begin_only), ("ΔV tổng", d.total_delta)]
    cum = 0
    for i, (lab, v) in enumerate(parts):
        if i == len(parts) - 1:
            ax.bar(i, v / 1e6, color=PALETTE["blue_main"], edgecolor="black", lw=1)
        else:
            ax.bar(i, v / 1e6, bottom=cum / 1e6, color=PALETTE["teal"] if v >= 0 else PALETTE["red_strong"], edgecolor="black", lw=1)
            cum += v
    ax.set_xticks(range(len(parts)), [p[0] for p in parts], fontsize=11)
    ax.axhline(0, color="black", lw=1)
    ax.set_ylabel("triệu USD")
    ctx.fig(fig, "E284_value_bridge.png", unit="triệu USD (giá bán niêm yết trên ảnh)", scope="ảnh tồn 31/12/2023 → 31/12/2024", source="begin_inventory, end_inventory")
    # ---------- E286–E289 ----------
    c0 = q("""SELECT sum(q0*cat_cost) cost0, count(*) FILTER (WHERE q0 IS NOT NULL AND (cat_cost IS NULL OR cat_cost=0)) n_nocost FROM snap JOIN px USING(Brand)""", "E286").iloc[0]
    ctx.add("E286", "DONE", input="snap + purchase_prices", method="giá vốn tồn đầu ≈ onHand × PurchasePrice danh mục [GIẢ ĐỊNH: giá danh mục = giá vốn]",
            expected="USD", observed=f"{c0.cost0:,.2f} USD; mã giá vốn 0/NULL={int(c0.n_nocost)}", delta="—", evidence=ctx.save(c0.to_frame().T, "E286_begin_cost.csv"))
    c1 = q("""SELECT sum(q1*wavg_cost) cost1_wavg, sum(q1) FILTER (WHERE wavg_cost IS NOT NULL) q_cov, sum(q1) q_all,
                     sum(q1*cat_cost) FILTER (WHERE wavg_cost IS NOT NULL) cost1_cat_same, sum(q1*cat_cost) cost1_cat FROM snap JOIN px USING(Brand) WHERE q1 IS NOT NULL""", "E287").iloc[0]
    ctx.add("E287", "DONE", input="snap + purchases", method="giá vốn tồn cuối ≈ onHand × giá mua gia quyền kỳ (Brand có mua)", expected="USD + độ phủ",
            observed=f"{c1.cost1_wavg:,.2f} USD; phủ {c1.q_cov/c1.q_all*100:.2f}% lượng tồn cuối ({fmt(int(c1.q_cov))}/{fmt(int(c1.q_all))})", delta="—",
            evidence=ctx.save(c1.to_frame().T, "E287_E288_end_cost.csv"))
    ctx.add("E288", "DONE", input="E287", method="cùng tập mã có giá gia quyền: giá danh mục vs gia quyền", expected="chênh",
            observed=f"danh mục {c1.cost1_cat_same:,.2f} vs gia quyền {c1.cost1_wavg:,.2f} USD (khớp nhóm 08: giá mua bất biến theo Brand)",
            delta=f"{c1.cost1_cat_same - c1.cost1_wavg:+,.2f}", evidence="evidence/15/E287_E288_end_cost.csv")
    d289 = q("""SELECT Store, sum(q1) q_end, coalesce(sum(q1) FILTER (WHERE wavg_cost IS NULL),0) q_no_wavg,
                       coalesce(sum(q1) FILTER (WHERE cat_cost IS NULL OR cat_cost=0),0) q_no_cat
                FROM snap JOIN px USING(Brand) WHERE q1 IS NOT NULL GROUP BY Store ORDER BY Store""", "E289")
    d289["share_no_wavg"] = d289.q_no_wavg / d289.q_end
    ctx.add("E289", "DONE", input="E287", method="tỷ trọng lượng tồn cuối không định giá được (thiếu giá gia quyền / giá danh mục 0) theo Store", expected="bảng",
            observed=f"thiếu gia quyền: p50={d289.share_no_wavg.median()*100:.2f}%, max={d289.share_no_wavg.max()*100:.2f}% (Store {int(d289.loc[d289.share_no_wavg.idxmax(),'Store'])}); giá danh mục 0: {int(d289.q_no_cat.sum())} chai",
            delta="—", evidence=ctx.save(d289, "E289_unpriced_share_store.csv"))
    # ---------- E290 / E291 ----------
    pur = float(one("SELECT sum(Dollars) FROM purchases"))
    cogs = c0.cost0 + pur - c1.cost1_cat
    alt = float(one("SELECT sum(s.SalesQuantity * px.cat_cost) FROM sales s JOIN px USING(Brand)", "E291"))
    d290 = pd.DataFrame([{"begin_cost_cat": c0.cost0, "purchases_usd": pur, "end_cost_cat": c1.cost1_cat, "cogs_est": cogs, "qty_x_unitcost": alt, "diff": cogs - alt}])
    ev290 = ctx.save(d290, "E290_E291_cogs.csv")
    ctx.add("E290", "DONE", input="E286, purchases, E287", method="GVHB ước tính = tồn đầu(giá vốn) + tiền mua − tồn cuối(giá vốn), cùng cơ sở danh mục", expected="USD",
            observed=f"{c0.cost0:,.0f} + {pur:,.0f} − {c1.cost1_cat:,.0f} = {cogs:,.2f} USD [ƯỚC TÍNH]", delta="—", evidence=ev290)
    ctx.add("E291", "DONE", input="sales + purchase_prices", method="Σ lượng bán × PurchasePrice cố định (giá mua bất biến theo Brand)", expected="≈ E290",
            observed=f"{alt:,.2f} USD", delta=f"{cogs-alt:+,.2f} USD", evidence=ev290)
    # ---------- E292 cước vốn hóa ----------
    fr = q(f"""WITH f AS (SELECT Brand, sum(freight_alloc_cents)/100.0 fr, sum(Quantity) q FROM read_parquet('{ALLOC}') GROUP BY 1)
               SELECT sum(f.fr) fr_total, sum(s.q1 * f.fr / NULLIF(f.q,0)) fr_cap_end FROM f LEFT JOIN (SELECT Brand, sum(q1) q1 FROM snap GROUP BY 1) s USING(Brand)""", "E292").iloc[0]
    ctx.add("E292", "DONE", input="alloc_dollars (E190) + ảnh cuối", method="cước/chai theo Brand × lượng tồn cuối = phần vốn hóa; còn lại ghi chi phí kỳ", expected="hai phương án",
            observed=f"ghi hết kỳ: {fr.fr_total:,.2f}; vốn hóa vào tồn cuối: {fr.fr_cap_end:,.2f} ({fr.fr_cap_end/fr.fr_total*100:.2f}%) ⇒ chi phí kỳ {fr.fr_total-fr.fr_cap_end:,.2f} USD [giả định: tồn cuối mang cước bình quân kỳ]",
            delta="—", evidence=ctx.save(fr.to_frame().T, "E292_freight_capitalized.csv"))
    # ---------- E293 / E294 / E295 ----------
    A = f"read_parquet('{AVG}')"
    con.execute(f"""CREATE OR REPLACE TEMP TABLE sku AS
        WITH a AS (SELECT Brand, sum(avg_daily) avg_q, sum(avg_two_snap) avg2_q FROM {A} GROUP BY 1),
             s AS (SELECT Brand, sum(SalesQuantity) sold,
                          sum(SalesQuantity) FILTER (WHERE SalesDate > DATE '2024-12-31' - 28) s28,
                          sum(SalesQuantity) FILTER (WHERE SalesDate > DATE '2024-12-31' - 56) s56,
                          max(SalesDate) last_sale FROM sales GROUP BY 1),
             e AS (SELECT Brand, sum(q1) q_end FROM snap GROUP BY 1)
        SELECT a.Brand, px.Classification, px.cat_cost, a.avg_q, a.avg2_q, coalesce(s.sold,0) sold, coalesce(s.s28,0) s28, coalesce(s.s56,0) s56, s.last_sale,
               coalesce(e.q_end,0) q_end FROM a JOIN px USING(Brand) LEFT JOIN s USING(Brand) LEFT JOIN e USING(Brand)""")
    t = q("SELECT sum(avg_q*cat_cost) avg_cost, sum(avg2_q*cat_cost) avg2_cost FROM sku", "E293").iloc[0]
    d293 = pd.DataFrame([{"cogs_est": cogs, "avg_inv_cost_daily": t.avg_cost, "avg_inv_cost_2snap": t.avg2_cost,
                          "turn_daily": cogs / t.avg_cost, "turn_2snap": cogs / t.avg2_cost}])
    ctx.add("E293", "DONE", input="E290 + E273", method="vòng quay giá trị = GVHB ước tính / tồn bình quân (cùng giá danh mục)", expected="lần/năm",
            observed=f"{d293.turn_daily[0]:.3f} lần (bình quân ngày) vs {d293.turn_2snap[0]:.3f} (trung bình hai ảnh)", delta=f"{d293.turn_2snap[0]-d293.turn_daily[0]:+.3f}",
            evidence=ctx.save(d293, "E293_value_turnover.csv"))
    d294 = q("SELECT Brand, Classification, sold, avg_q, sold/NULLIF(avg_q,0) turn_qty FROM sku ORDER BY turn_qty DESC NULLS LAST", "E294")
    qs = d294.turn_qty.quantile([.1, .5, .9])
    ctx.add("E294", "DONE", input="E273 + sales", method="vòng quay lượng/SKU = lượng bán năm / tồn bình quân ngày; mẫu 0 ⇒ trống", expected="phân bố",
            observed=f"{d294.turn_qty.notna().sum()} SKU; p10={qs[.1]:.2f}, p50={qs[.5]:.2f}, p90={qs[.9]:.2f}; mẫu số 0: {d294.turn_qty.isna().sum()}", delta="—",
            evidence=ctx.save(d294, "E294_qty_turnover_sku.csv"))
    d295 = q(f"""WITH s AS (SELECT InventoryId id, sum(SalesQuantity) q, max(SalesDate) last_sale, min(SalesDate) first_sale FROM sales GROUP BY 1)
                 SELECT a.id, a.Brand, s.q sold, s.first_sale, s.last_sale, b.b_on
                 FROM {A} a JOIN s USING(id) JOIN read_parquet('{BAL}') b ON b.InventoryId = a.id WHERE a.avg_daily = 0 AND s.q > 0""", "E295")
    d295["case"] = d295.apply(lambda x: "ban_het_ton_dau_ngay_0101" if str(x.last_sale)[:10] == "2024-01-01" and x.b_on == x.sold else "khac", axis=1)
    k295 = d295["case"].value_counts()
    sku0 = int(one("SELECT count(*) FROM sku WHERE avg_q=0 AND sold>0"))
    ctx.add("E295", "DONE", input="E273", method="tồn bình quân (theo số dư CUỐI ngày) = 0 nhưng có bán; phân loại nguyên nhân", expected="đếm + giải thích",
            observed=f"mã: {len(d295)} (bán hết tồn đầu ngay 01/01: {int(k295.get('ban_het_ton_dau_ngay_0101',0))}, khác: {int(k295.get('khac',0))}); SKU: {sku0}. "
                     "Không có trường hợp bán trong ngày nhận (E264: 0 ngày vừa nhận vừa bán); đây là giới hạn của số dư cuối ngày ⇒ vòng quay các mã này để trống",
            delta=str(int(k295.get('khac', 0))), evidence=ctx.save(d295, "E295_zero_avg_with_sales.csv"))
    # ---------- E296 / E297 ----------
    valid28 = int(one("SELECT count(DISTINCT SalesDate) FROM sales WHERE SalesDate > DATE '2024-12-31' - 28"))
    valid56 = int(one("SELECT count(DISTINCT SalesDate) FROM sales WHERE SalesDate > DATE '2024-12-31' - 56"))
    sk = q("SELECT * FROM sku")
    sk["cover28"] = sk.q_end / (sk.s28 / valid28).where(sk.s28 > 0)
    sk["cover56"] = sk.q_end / (sk.s56 / valid56).where(sk.s56 > 0)
    pos = sk[sk.q_end > 0]
    ctx.add("E296", "DONE", input="ảnh cuối + sales 28 ngày cuối", method=f"ngày đủ bán = tồn cuối / (lượng bán 28 ngày / {valid28} ngày có dữ liệu)", expected="phân bố",
            observed=f"SKU tồn>0: {len(pos)}; p50={pos.cover28.median():.1f} ngày, p90={pos.cover28.quantile(.9):.1f}; không bán trong cửa sổ (vô hạn ⇒ trống)={int(pos.cover28.isna().sum())}",
            delta="—", evidence=ctx.save(sk[["Brand", "Classification", "q_end", "s28", "s56", "cover28", "cover56"]], "E296_E297_days_of_cover.csv"))
    both = pos.dropna(subset=["cover28", "cover56"])
    ctx.add("E297", "DONE", input="E296", method=f"cửa sổ 56 ngày ({valid56}/56 ngày có dữ liệu bán — 24/11 thiếu)", expected="so với 28",
            observed=f"p50 56n={pos.cover56.median():.1f} vs 28n={pos.cover28.median():.1f} ngày; Spearman={both.cover28.corr(both.cover56, method='spearman'):.3f} trên {len(both)} SKU; trống 56n={int(pos.cover56.isna().sum())}",
            delta=f"{pos.cover56.median()-pos.cover28.median():+.1f} ngày", evidence="evidence/15/E296_E297_days_of_cover.csv")
    # ---------- E298 / E299 ----------
    r298 = q("""WITH ls AS (SELECT InventoryId id, max(SalesDate) last_sale FROM sales GROUP BY 1)
                SELECT count(*) n_ids, sum(snap.q1) qty, sum(snap.q1*px.cat_cost) cost,
                       (SELECT sum(q1*cat_cost) FROM snap JOIN px USING(Brand) WHERE q1>0) cost_all_end
                FROM snap JOIN px USING(Brand) LEFT JOIN ls USING(id)
                WHERE snap.q1 > 0 AND (ls.last_sale IS NULL OR ls.last_sale <= DATE '2024-12-31' - 90)""", "E298").iloc[0]
    ctx.add("E298", "DONE", input="ảnh cuối + sales", method="mã (Store×Brand) tồn cuối > 0 và không bán trong 90 ngày cuối (03/10–31/12)", expected="vốn liên quan",
            observed=f"{fmt(int(r298.n_ids))} mã, {fmt(int(r298.qty))} chai, vốn ≈ {r298.cost:,.0f} USD = {r298.cost/r298.cost_all_end*100:.2f}% vốn tồn cuối [giá danh mục]",
            delta="—", evidence=ctx.save(r298.to_frame().T, "E298_no_sale_90d.csv"))
    rows = []
    for pct in (0.1, 0.2, 0.3):
        x = q(f"""WITH s AS (SELECT InventoryId id, sum(SalesQuantity) q FROM sales GROUP BY 1),
                       a AS (SELECT a.id, a.Brand, a.avg_daily, coalesce(s.q,0)/a.avg_daily turn FROM {A} a LEFT JOIN s USING(id) WHERE a.avg_daily > 0),
                       j AS (SELECT a.*, px.Classification cls, px.cat_cost, snap.q1 FROM a JOIN px USING(Brand) JOIN snap USING(id) WHERE snap.q1 > 0),
                       th AS (SELECT cls, quantile_cont(turn, {pct}) thr FROM j GROUP BY cls)
                  SELECT j.cls, sum(q1*cat_cost) FILTER (WHERE turn <= thr) slow_cost, sum(q1*cat_cost) all_cost, any_value(thr) thr
                  FROM j JOIN th USING(cls) GROUP BY j.cls ORDER BY 1""")
        x["pct"] = pct
        rows.append(x)
    d299 = pd.concat(rows)
    d299["share"] = d299.slow_cost / d299.all_cost
    ctx.add("E299", "DONE", input="E273 + ảnh cuối", method="nhóm bán chậm = vòng quay lượng ≤ phân vị p của từng Classification (p=10/20/30%); tỷ trọng vốn tồn cuối", expected="bảng",
            observed="; ".join(f"p{int(r.pct*100)} lớp {r.cls}: {r.share*100:.1f}%" for r in d299.itertuples()), delta="—",
            evidence=ctx.save(d299, "E299_slow_capital_share.csv"))
    # ---------- E300 ----------
    sk["cost_end"] = sk.q_end * sk.cat_cost
    sk["turn"] = sk.sold / sk.avg_q.where(sk.avg_q > 0)
    thr = sk[sk.q_end > 0].groupby("Classification").turn.quantile(0.2)
    sk["f_cover28"] = (sk.q_end > 0) & (sk.cover28.isna() | (sk.cover28 > 180))
    sk["f_cover56"] = (sk.q_end > 0) & (sk.cover56.isna() | (sk.cover56 > 180))
    sk["f_nosale90"] = (sk.q_end > 0) & (sk.last_sale.isna() | (pd.to_datetime(sk.last_sale) <= pd.Timestamp("2024-10-02")))
    sk["f_slow_p20"] = (sk.q_end > 0) & (sk.turn <= sk.Classification.map(thr))
    flags = ["f_cover28", "f_cover56", "f_nosale90", "f_slow_p20"]
    sk["n_flags"] = sk[flags].sum(axis=1)
    rank = sk[sk.n_flags > 0].sort_values(["n_flags", "cost_end"], ascending=[False, False]).reset_index(drop=True)
    rank["rank"] = rank.index + 1
    out = rank[["rank", "Brand", "Classification", "q_end", "cost_end", "sold", "turn", "cover28", "cover56", "last_sale", *flags, "n_flags"]]
    ctx.add("E300", "DONE", input="E294–E299", method="cờ qua 4 kịch bản (phủ>180 ngày 28n/56n, không bán 90n, vòng quay ≤p20 lớp); xếp theo số cờ rồi vốn tồn cuối", expected="danh sách rà soát",
            observed=f"{len(out)} SKU có ≥1 cờ; ổn định 4/4: {int((out.n_flags==4).sum())} SKU, vốn {out[out.n_flags==4].cost_end.sum():,.0f} USD; top1={int(out.Brand.iloc[0])}",
            delta="—", evidence=ctx.save(out, "E300_review_rank.csv"))
    sk.to_parquet(SKU)
