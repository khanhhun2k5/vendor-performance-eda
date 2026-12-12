"""Nhóm 08 · Giao dịch mua và đợt nhận (E141–E160)."""
from __future__ import annotations

import pandas as pd

from lib.common import WORK, fmt
from lib.figstyle import PALETTE, create_subplots

PO_SQL = """
SELECT PONumber, any_value(VendorNumber) VendorNumber, min(PODate) PODate, count(*) n_lines,
       count(DISTINCT Store) n_store, count(DISTINCT Brand) n_brand, count(DISTINCT ReceivingDate) n_recv_days,
       min(ReceivingDate) recv_first, max(ReceivingDate) recv_last, sum(Quantity) qty, sum(round(Dollars*100)::BIGINT) cents,
       sum(Dollars) usd, count(DISTINCT InvoiceDate) n_invdate, count(DISTINCT PayDate) n_paydate,
       min(InvoiceDate) inv_date, min(PayDate) pay_date,
       sum(Quantity) FILTER (WHERE ReceivingDate = (SELECT min(ReceivingDate) FROM purchases p2 WHERE p2.PONumber = purchases.PONumber)) qty_first_day
FROM purchases GROUP BY PONumber
"""


def run(ctx):
    q, one = ctx.q, ctx.one
    po = q("""WITH f AS (SELECT PONumber, min(ReceivingDate) d0 FROM purchases GROUP BY 1)
              SELECT p.PONumber, any_value(VendorNumber) VendorNumber, min(PODate) PODate, count(*) n_lines,
                     count(DISTINCT Store) n_store, count(DISTINCT Brand) n_brand, count(DISTINCT ReceivingDate) n_recv_days,
                     min(ReceivingDate) recv_first, max(ReceivingDate) recv_last, sum(Quantity) qty, sum(round(Dollars*100)::BIGINT) cents,
                     sum(Dollars) usd, count(DISTINCT InvoiceDate) n_invdate, count(DISTINCT PayDate) n_paydate,
                     min(InvoiceDate) inv_date, min(PayDate) pay_date, sum(Quantity) FILTER (WHERE ReceivingDate=f.d0) qty_first_day
              FROM purchases p JOIN f USING(PONumber) GROUP BY p.PONumber""", "E141")
    po["lead_first"] = (po.recv_first - po.PODate).dt.days
    po["lead_last"] = (po.recv_last - po.PODate).dt.days
    po["span_days"] = (po.recv_last - po.recv_first).dt.days
    po["first_day_share"] = po.qty_first_day / po.qty
    po.to_parquet(WORK / "po_profile.parquet", index=False)
    # ---------- E141 / E142 / E143 ----------
    ctx.add("E141", "DONE", input="purchases", method="GROUP BY PONumber", expected="5 543 PO",
            observed=f"{len(po)} PO; Σcent={fmt(int(po.cents.sum()))} = Σ dòng={fmt(int(one('SELECT sum(round(Dollars*100)::BIGINT) FROM purchases')))}",
            delta=str(len(po) - 5543), evidence=ctx.save(po, "E141_po_profile.csv"))
    d142 = po[["n_lines", "n_store", "n_brand"]].describe(percentiles=[.5, .9, .99]).T.reset_index()
    ctx.add("E142", "DONE", input="E141", method="phân bố số dòng, Store, Brand mỗi PO", expected="đo",
            observed="; ".join(f"{r['index']}: p50={r['50%']:.0f}, p90={r['90%']:.0f}, max={r['max']:.0f}" for _, r in d142.iterrows()),
            delta="—", evidence=ctx.save(d142, "E142_po_shape.csv"))
    ms = po[po.n_store > 1]
    ctx.add("E143", "DONE", input="E141", method="PO giao >1 Store; tỷ trọng tiền", expected="đo",
            observed=f"{len(ms)} PO ({len(ms)/len(po):.1%}) chiếm {ms.usd.sum()/po.usd.sum():.2%} tiền mua", delta="—",
            evidence=ctx.save(pd.DataFrame([{"po_multi_store": len(ms), "share_po": len(ms) / len(po), "share_usd": ms.usd.sum() / po.usd.sum()}]), "E143_multi_store_po.csv"))
    # ---------- E144 / E145 / E146 ----------
    bat = q("""SELECT PONumber, ReceivingDate, count(*) n_lines, count(DISTINCT Store) n_store, sum(Quantity) qty, sum(Dollars) usd
               FROM purchases GROUP BY ALL ORDER BY PONumber, ReceivingDate""", "E144")
    bat.to_parquet(WORK / "po_batches.parquet", index=False)
    ctx.add("E144", "DONE", input="purchases", method="đợt nhận := PONumber × ReceivingDate (không có mã chuyến/phiếu nhập; 2 xe cùng ngày gộp 1 đợt)",
            expected="định nghĩa + đếm", observed=f"{fmt(len(bat))} đợt trên {len(po)} PO; TB {len(bat)/len(po):.2f} đợt/PO", delta="—",
            evidence=ctx.save(bat.groupby("PONumber").size().describe().to_frame("batches_per_po").reset_index(), "E144_batches_summary.csv"))
    mday = int((po.n_recv_days > 1).sum())
    ctx.add("E145", "DONE", input="E144", method="PO có >1 ReceivingDate", expected="5 000", observed=f"{mday} PO", delta=str(mday - 5000),
            evidence=ctx.save(po.n_recv_days.value_counts().sort_index().reset_index(), "E145_recv_days_dist.csv"))
    sd = q("""WITH s AS (SELECT PONumber, Store, count(DISTINCT ReceivingDate) nd FROM purchases GROUP BY ALL)
              SELECT PONumber, max(nd) max_days_per_store, count(*) n_store FROM s GROUP BY 1""", "E146").merge(po[["PONumber", "n_recv_days", "usd"]], on="PONumber")
    sd["kind"] = "một ngày"
    sd.loc[(sd.n_recv_days > 1) & (sd.max_days_per_store == 1), "kind"] = "nhiều ngày, mỗi Store một ngày"
    sd.loc[sd.max_days_per_store > 1, "kind"] = "có Store nhận nhiều ngày"
    d146 = sd.groupby("kind").agg(n_po=("PONumber", "count"), usd=("usd", "sum")).reset_index()
    ctx.add("E146", "DONE", input="purchases", method="phân loại PO: cùng Store nhận nhiều ngày vs các Store nhận ở các ngày khác nhau", expected="tách",
            observed="; ".join(f"{r.kind}: {r.n_po} PO" for r in d146.itertuples()), delta="—", evidence=ctx.save(d146, "E146_multi_day_kind.csv"))
    # ---------- E147 / E148 / E149 ----------
    ctx.add("E147", "DONE", input="E141", method="Σlượng ngày nhận đầu / Σlượng PO", expected="phân bố",
            observed=f"p50={po.first_day_share.median():.3f}, p10={po.first_day_share.quantile(.1):.3f}, TB có trọng số lượng={po.qty_first_day.sum()/po.qty.sum():.3f}",
            delta="—", evidence=ctx.save(po.first_day_share.describe(percentiles=[.1, .5, .9]).reset_index(), "E147_first_day_share.csv"))
    ctx.add("E148", "DONE", input="E141", method="ngày từ đợt đầu tới đợt cuối", expected="p50, p90",
            observed=f"p50={po.span_days.quantile(.5):.0f}, p90={po.span_days.quantile(.9):.0f}, max={po.span_days.max()} ngày", delta="—",
            evidence=ctx.save(po.span_days.describe(percentiles=[.5, .9, .99]).reset_index(), "E148_span_days.csv"))
    top = po.sort_values(["span_days", "usd"], ascending=False).iloc[0]
    tl = bat[bat.PONumber == top.PONumber]
    ctx.add("E149", "DONE", input="E144", method="PO có span lớn nhất + diễn biến lượng nhận", expected="1 PO",
            observed=f"PO {top.PONumber}: span {top.span_days} ngày, {len(tl)} đợt, lượng theo đợt={tl.qty.tolist()}", delta="—",
            evidence=ctx.save(tl, "E149_longest_span_po.csv"))
    # ---------- E150–E153 ----------
    d150 = q("""SELECT count(*) n, count(*) FILTER (WHERE date_diff('day', PODate, ReceivingDate) < 0) neg, min(date_diff('day', PODate, ReceivingDate)) mn,
                       avg(date_diff('day', PODate, ReceivingDate)) mean_line, sum(date_diff('day', PODate, ReceivingDate)*Quantity)/sum(Quantity) mean_qty_w,
                       quantile_cont(date_diff('day', PODate, ReceivingDate), 0.5) p50 FROM purchases""", "E150").iloc[0]
    ctx.add("E150", "DONE", input="purchases", method="ReceivingDate − PODate mỗi dòng", expected="0 âm",
            observed=f"âm={d150.neg}, min={d150.mn}, p50={d150.p50:.0f}", delta=str(int(d150.neg)), evidence=ctx.save(d150.to_frame().T, "E150_E153_line_lead.csv"))
    ctx.add("E151", "DONE", input="E141", method="TB (ngày nhận đầu − PODate) theo PO", expected="≈6,0",
            observed=f"{po.lead_first.mean():.2f} ngày (p50={po.lead_first.median():.0f})", delta=f"{po.lead_first.mean()-6.0:+.2f}",
            evidence=ctx.save(po[["PONumber", "lead_first", "lead_last"]], "E151_E152_po_lead.csv"))
    ctx.add("E152", "DONE", input="E141", method="TB (ngày nhận cuối quan sát − PODate) theo PO", expected="≈9,9",
            observed=f"{po.lead_last.mean():.2f} ngày (p50={po.lead_last.median():.0f})", delta=f"{po.lead_last.mean()-9.9:+.2f}",
            evidence="evidence/08/E151_E152_po_lead.csv")
    ctx.add("E153", "DONE", input="purchases", method="TB theo dòng vs TB trọng số Quantity", expected="≈7,7 theo dòng",
            observed=f"theo dòng={d150.mean_line:.2f}, trọng số lượng={d150.mean_qty_w:.2f}", delta=f"{d150.mean_line-7.7:+.2f}",
            evidence="evidence/08/E150_E153_line_lead.csv")
    # ---------- E154 ----------
    d154 = pd.DataFrame([{"po": len(po), "multi_invoice_date": int((po.n_invdate > 1).sum()), "multi_pay_date": int((po.n_paydate > 1).sum())}])
    ctx.add("E154", "DONE", input="E141", method="PO có >1 InvoiceDate / PayDate trên dòng mua", expected="đo",
            observed=f"nhiều InvoiceDate={d154.multi_invoice_date[0]} PO ({d154.multi_invoice_date[0]/len(po):.2%}); nhiều PayDate={d154.multi_pay_date[0]}",
            delta="—", evidence=ctx.save(d154, "E154_po_multi_inv_pay.csv"))
    # ---------- E155–E158 ----------
    d155 = q("""SELECT (p.PurchasePrice=0) zero_row, count(*) n, count(*) FILTER (WHERE round(p.PurchasePrice*100) <> round(pp.PurchasePrice*100)) n_diff,
                       count(DISTINCT p.Brand) FILTER (WHERE round(p.PurchasePrice*100) <> round(pp.PurchasePrice*100)) brands_diff
                FROM purchases p JOIN purchase_prices pp USING(Brand) GROUP BY 1""", "E155")
    nz = d155[~d155.zero_row].iloc[0]
    ctx.add("E155", "DONE", input="purchases, purchase_prices", method="so PurchasePrice dòng với danh mục (cent), tách dòng giá 0",
            expected="khớp (§4.16)", observed="; ".join(f"giá 0={r.zero_row}: {fmt(r.n)} dòng, lệch {fmt(r.n_diff)} ({r.brands_diff} Brand)" for r in d155.itertuples()),
            delta=str(int(nz.n_diff)), evidence=ctx.save(d155, "E155_price_vs_catalog.csv"))
    d156 = q("""SELECT VendorNumber, Brand, sum(Dollars)/sum(Quantity) wavg_price, sum(Quantity) qty, sum(Dollars) usd,
                       min(PurchasePrice) FILTER (WHERE PurchasePrice>0) pmin, max(PurchasePrice) pmax FROM purchases GROUP BY ALL""", "E156")
    d156.to_parquet(WORK / "wavg_price_vendor_brand.parquet", index=False)
    ctx.add("E156", "DONE", input="purchases", method="giá bình quân gia quyền = ΣDollars/ΣQuantity theo NCC×Brand", expected="1 dòng/cặp",
            observed=f"{len(d156)} cặp; cặp có wavg khác giá dòng (pmin≠pmax)={int((d156.pmin != d156.pmax).sum())}", delta="—",
            evidence=ctx.save(d156, "E156_wavg_price.csv"))
    d157 = q("""SELECT n_levels, count(*) n_groups FROM (SELECT VendorNumber, Brand, date_trunc('month', ReceivingDate) m, count(DISTINCT PurchasePrice) n_levels
                FROM purchases GROUP BY ALL) GROUP BY 1 ORDER BY 1""", "E157")
    ctx.add("E157", "DONE", input="purchases", method="số mức PurchasePrice mỗi NCC×Brand×tháng", expected="phân bố",
            observed="; ".join(f"{r.n_levels} mức: {fmt(r.n_groups)}" for r in d157.itertuples()), delta="—", evidence=ctx.save(d157, "E157_price_levels.csv"))
    d158 = q("""WITH po AS (SELECT PONumber, sum(Dollars) po_usd FROM purchases GROUP BY 1),
                     b AS (SELECT p.*, ntile(4) OVER (ORDER BY po.po_usd) size_q FROM purchases p JOIN po USING(PONumber) WHERE p.PurchasePrice>0),
                     bb AS (SELECT Brand, size_q, sum(Dollars)/sum(Quantity) price, count(*) n FROM b GROUP BY ALL),
                     ref AS (SELECT Brand, sum(Dollars)/sum(Quantity) ref_price FROM b GROUP BY 1)
                SELECT size_q, count(*) n_brand_cells, sum(n) n_lines, median(price/ref_price - 1) median_rel_diff,
                       avg(abs(price/ref_price - 1)) mean_abs_rel_diff FROM bb JOIN ref USING(Brand) GROUP BY 1 ORDER BY 1""", "E158")
    ctx.add("E158", "DONE", input="purchases", method="nhóm quy mô PO theo tứ phân vị tiền; đơn giá Brand trong nhóm / đơn giá Brand toàn năm",
            expected="kiểm chiết khấu theo quy mô", observed="; ".join(f"Q{r.size_q}: {fmt(r.n_brand_cells)} ô, trung vị lệch {r.median_rel_diff:+.4%}" for r in d158.itertuples()),
            delta="—", evidence=ctx.save(d158, "E158_price_by_po_size.csv"))
    # ---------- E159 ----------
    d159 = q("SELECT Store, strftime(ReceivingDate,'%Y-%m') m, sum(round(Dollars*100)::BIGINT) cents FROM purchases GROUP BY ALL ORDER BY ALL", "E159")
    tot = int(one("SELECT sum(round(Dollars*100)::BIGINT) FROM purchases"))
    ctx.add("E159", "DONE", input="purchases", method="Σcent theo Store × tháng nhận; cộng lại so tổng năm", expected="bằng",
            observed=f"{len(d159)} ô, Σ={fmt(int(d159.cents.sum()))} cent vs tổng {fmt(tot)}", delta=str(int(d159.cents.sum()) - tot),
            evidence=ctx.save(d159, "E159_store_month_receipts.csv"))
    # ---------- E160 ----------
    p90 = po.lead_last.quantile(.9)
    po["edge_start"] = po.PODate < pd.Timestamp("2024-01-01")
    po["edge_end"] = po.PODate > pd.Timestamp("2024-12-31") - pd.Timedelta(days=int(p90))
    d160 = po[po.edge_start | po.edge_end][["PONumber", "VendorNumber", "PODate", "recv_first", "recv_last", "n_recv_days", "qty", "usd", "edge_start", "edge_end"]]
    ctx.add("E160", "DONE", input="E141", method=f"cờ biên: PODate<2024 (đợt nhận 2023 không quan sát) hoặc PODate > 31/12 − p90 lead ({p90:.0f} ngày)",
            expected="đánh dấu", observed=f"biên đầu={int(po.edge_start.sum())} PO, biên cuối={int(po.edge_end.sum())} PO ({d160.usd.sum():,.0f} USD); kiểm lượng thiếu so hóa đơn ở E179",
            delta="—", evidence=ctx.save(d160, "E160_boundary_pos.csv"))
    # hình: phân bố lead
    fig, ax = create_subplots(1, 2, figsize=(13, 4.8))
    ax[0].hist(po.lead_first, bins=range(0, int(po.lead_last.max()) + 2), color=PALETTE["blue_main"], alpha=0.85, label="nhận đầu")
    ax[0].hist(po.lead_last, bins=range(0, int(po.lead_last.max()) + 2), color=PALETTE["red_strong"], alpha=0.55, label="nhận cuối")
    ax[0].set_xlabel("ngày từ PODate")
    ax[0].set_ylabel("số PO")
    ax[0].legend()
    ax[1].hist(po.first_day_share, bins=20, color=PALETTE["teal"], edgecolor="black", lw=0.6)
    ax[1].set_xlabel("tỷ lệ lượng nhận ngày đầu")
    ax[1].set_ylabel("số PO")
    ctx.fig(fig, "E151_lead_distributions.png", unit="ngày; tỷ lệ", scope=f"{len(po)} PO", source="purchases.csv")
