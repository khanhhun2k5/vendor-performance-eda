"""Nhóm 09 · Ghép hóa đơn với PO (E161–E180)."""
from __future__ import annotations

import pandas as pd

from lib.common import WORK, fmt
from lib.figstyle import PALETTE, create_subplots
from lib.matching import assign_clusters


def run(ctx):
    q, one = ctx.q, ctx.one
    po = pd.read_parquet(WORK / "po_profile.parquet")
    # ---------- E161 / E162 ----------
    inv = q("""SELECT 'I'||lpad(row_no::VARCHAR, 4, '0') inv_id, row_no, PONumber inv_po, VendorNumber inv_vendor, Quantity inv_qty,
                      round(Dollars*100)::BIGINT inv_cents, Dollars inv_usd, round(Freight*100)::BIGINT freight_cents, Freight, PODate inv_podate,
                      InvoiceDate inv_date, PayDate inv_pay, Approval FROM vendor_invoice ORDER BY row_no""", "E161")
    ctx.add("E161", "DONE", input="vendor_invoice", method="inv_id = 'I'+row_no; giữ nguyên PONumber hóa đơn (inv_po) và PONumber mua (po)",
            expected="5 543 mã duy nhất", observed=f"{inv.inv_id.nunique()} mã duy nhất / {len(inv)}", delta=str(len(inv) - inv.inv_id.nunique()),
            evidence=ctx.save(inv, "E161_invoice_source.csv"))
    rec = po[["PONumber", "VendorNumber", "qty", "cents", "PODate", "inv_date", "pay_date", "usd"]].copy()
    ctx.add("E162", "DONE", input="E141", method="1 dòng/PO mua: NCC, Σlượng, Σcent, PODate (+ InvoiceDate/PayDate dòng mua)",
            expected="5 543 dòng", observed=f"{len(rec)} dòng, PONumber duy nhất={rec.PONumber.is_unique}", delta=str(len(rec) - 5543),
            evidence=ctx.save(rec, "E162_po_reconcile_base.csv"))
    # ---------- E163–E166 chẩn đoán theo số PO ----------
    d = inv.merge(rec, left_on="inv_po", right_on="PONumber", how="left")
    d["bad_vendor"] = d.inv_vendor != d.VendorNumber
    d["bad_qty"] = d.inv_qty != d.qty
    d["bad_cents"] = d.inv_cents != d.cents
    d["bad_any"] = d.bad_vendor | d.bad_qty | d.bad_cents
    ctx.add("E163", "DONE", input="vendor_invoice ⋈ E162 theo PONumber (chỉ chẩn đoán)", method="đếm lệch NCC / lượng / cent riêng",
            expected="đo", observed=f"lệch NCC={int(d.bad_vendor.sum())}, lệch lượng={int(d.bad_qty.sum())}, lệch tiền={int(d.bad_cents.sum())}; không có PO mua={int(d.PONumber.isna().sum())}",
            delta="—", evidence=ctx.save(d[["inv_id", "inv_po", "bad_vendor", "bad_qty", "bad_cents", "bad_any"]], "E163_diag_by_po.csv"))
    nb = int(d.bad_any.sum())
    ctx.add("E164", "DONE", input="E163", method="hợp ba loại lệch", expected="1 336 / 5 543", observed=f"{nb} / {len(d)} ({nb/len(d):.2%})",
            delta=str(nb - 1336), evidence="evidence/09/E163_diag_by_po.csv")
    bad = d[d.bad_any]
    po_min = int(bad.inv_po.min())
    before = int(d[(d.inv_po < po_min)].bad_any.sum())
    after_ok = int((~d[d.inv_po >= po_min].bad_any).sum())
    podate_min = d[d.bad_any].PODate.min()
    by_date_before = int(d[(d.PODate < pd.Timestamp("2024-09-25")) & d.bad_any].shape[0])
    ctx.add("E165", "DONE", input="E163", method="kiểm độc lập: số PO nhỏ nhất bị lệch; PODate (phía mua) nhỏ nhất bị lệch; lệch trước mốc; khớp sau mốc",
            expected="12311 và 2024-09-25", observed=f"PO lệch nhỏ nhất={po_min}; PODate lệch nhỏ nhất={podate_min.date()}; lệch trước mốc số={before}; lệch trước 25/09={by_date_before}; PO ≥ mốc nhưng khớp={after_ok}",
            delta=f"PO {po_min-12311:+d}", evidence=ctx.save(pd.DataFrame([{"po_min_bad": po_min, "podate_min_bad": podate_min, "bad_before": before, "ok_after": after_ok}]), "E165_breakpoint.csv"))
    d["week"] = d.PODate.dt.to_period("W-SUN").astype(str)
    wk = d.groupby("week").agg(n=("inv_id", "count"), bad=("bad_any", "sum")).reset_index()
    wk["rate"] = wk.bad / wk.n
    ctx.add("E166", "DONE", input="E163", method="tuần (theo PODate mua) × tỷ lệ lệch", expected="0% trước, ~100% sau mốc",
            observed=f"tuần có tỷ lệ ở (0;1): {wk[(wk.rate>0)&(wk.rate<1)][['week','rate']].round(3).values.tolist()}; tuần 0%: {int((wk.rate==0).sum())}, 100%: {int((wk.rate==1).sum())}",
            delta="—", evidence=ctx.save(wk, "E166_week_mismatch.csv"))
    # ---------- E167–E172 ứng viên ----------
    cand = inv.merge(rec.rename(columns={"PONumber": "po"}), left_on=["inv_vendor", "inv_qty", "inv_cents"], right_on=["VendorNumber", "qty", "cents"], how="left")
    cand["signed_days"] = (cand.inv_podate - cand.PODate).dt.days
    cand["abs_days"] = cand.signed_days.abs()
    cand = cand.sort_values(["inv_id", "abs_days", "po"])
    cand["rank"] = cand.groupby("inv_id").abs_days.rank(method="min")
    ncand = cand.groupby("inv_id").po.count()
    ctx.add("E167", "DONE", input="vendor_invoice, E162", method="ứng viên = PO mua cùng VendorNumber, Σlượng, Σcent (không xét ngày)",
            expected="sinh ứng viên", observed=f"{int(cand.po.notna().sum())} cặp ứng viên cho {len(inv)} hóa đơn", delta="—",
            evidence=ctx.save(cand[["inv_id", "inv_po", "po", "signed_days", "abs_days", "rank"]], "E167_E169_candidates.csv"))
    dist = ncand.map(lambda x: "0" if x == 0 else ("1" if x == 1 else "≥2")).value_counts().to_dict()
    ctx.add("E168", "DONE", input="E167", method="số ứng viên mỗi hóa đơn trước khi xét ngày", expected="đếm", observed=str(dist), delta="—",
            evidence=ctx.save(ncand.value_counts().sort_index().reset_index(), "E168_candidate_counts.csv"))
    ctx.add("E169", "DONE", input="E167", method="xếp hạng theo |PODate hóa đơn − PODate mua|, giữ lệch có dấu", expected="rank + dấu",
            observed=f"ứng viên hạng 1: lệch có dấu min={cand[cand['rank']==1].signed_days.min()}, max={cand[cand['rank']==1].signed_days.max()}",
            delta="—", evidence="evidence/09/E167_E169_candidates.csv")
    best = cand[cand["rank"] == 1]
    within = best.groupby("inv_id").abs_days.min() <= 5
    ctx.add("E170", "DONE", input="E169", method="tỷ lệ hóa đơn có ứng viên tốt nhất trong ±5 ngày", expected="≈100% (§3.6)",
            observed=f"{within.mean():.4%} ({int(within.sum())}/{len(within)}); ngoài khoảng={int((~within).sum())}", delta=str(int((~within).sum())),
            evidence=ctx.save(best[best.abs_days > 5][["inv_id", "po", "signed_days"]], "E170_outside_5d.csv"))
    ties = best.groupby("inv_id").po.count()
    tied = ties[ties > 1].index
    ctx.add("E171", "DONE", input="E169", method="hóa đơn có ≥2 ứng viên đồng hạng gần nhất", expected="tách rà soát",
            observed=f"{len(tied)} hóa đơn đồng hạng", delta="—", evidence=ctx.save(best[best.inv_id.isin(tied)], "E171_ties.csv"))
    b1 = best.drop_duplicates("inv_id")
    multi = b1.groupby("po").inv_id.count()
    ctx.add("E172", "DONE", input="E169", method="PO được ≥2 hóa đơn chọn làm tốt nhất (lấy 1 ứng viên/hóa đơn)", expected="đếm xung đột",
            observed=f"{int((multi>1).sum())} PO bị nhiều hóa đơn chọn", delta="—", evidence=ctx.save(multi[multi > 1].reset_index(name="n_invoices"), "E172_po_conflicts.csv"))
    # ---------- E173–E177 ghép một-một ----------
    edges = {(r.inv_id, int(r.po)): float(r.signed_days) for r in cand.dropna(subset=["po"]).itertuples()}
    chosen, clusters = assign_clusters(edges)
    ch = pd.DataFrame(chosen)
    cl = pd.DataFrame(clusters)
    ctx.add("E173", "DONE", input="E167", method="cụm = thành phần liên thông đồ thị ứng viên; ghép một-một: tối đa số cặp, rồi tối thiểu Σ|lệch ngày| (linear_sum_assignment)",
            expected="ghép tối đa", observed=f"{len(cl)} cụm ({int((cl.n_inv>1).sum())} cụm >1 hóa đơn); {len(ch)} cặp", delta="—",
            evidence=ctx.save(cl, "E173_clusters.csv"))
    und = cl[~cl.unique_optimum]
    ctx.add("E174", "DONE", input="E173", method="cấm từng cạnh đã chọn, giải lại; cùng giá trị tối ưu ⇒ cụm chưa xác định",
            expected="đánh dấu", observed=f"{len(und)} cụm có nhiều nghiệm tối ưu, {int(und.n_inv.sum())} hóa đơn", delta="—",
            evidence=ctx.save(und, "E174_ambiguous_clusters.csv"))
    m = inv[["inv_id", "inv_po", "inv_vendor", "inv_qty", "inv_cents", "freight_cents", "Freight", "inv_podate", "inv_date", "inv_pay"]].merge(
        ch, on="inv_id", how="left").merge(ncand.rename("n_candidates").reset_index(), on="inv_id", how="left")
    m = m.merge(cand[["inv_id", "po", "rank"]].dropna(), on=["inv_id", "po"], how="left")
    m["status"] = "treo"
    m.loc[m.po.notna() & m.cluster_unique.fillna(False).astype(bool), "status"] = "chắc chắn"
    m.loc[m.po.notna() & ~m.cluster_unique.fillna(True).astype(bool), "status"] = "chưa xác định"
    m["reason"] = m.apply(lambda r: "khớp NCC+lượng+cent, ứng viên duy nhất" if r.n_candidates == 1 and r.status == "chắc chắn"
                          else ("khớp NCC+lượng+cent, chọn PODate gần nhất trong cụm (nghiệm duy nhất)" if r.status == "chắc chắn"
                                else ("nhiều nghiệm tối ưu" if r.status == "chưa xác định" else "không có ứng viên")), axis=1)
    m["po_same_as_invoice"] = m.po == m.inv_po
    m.to_parquet(WORK / "invoice_map.parquet", index=False)
    ctx.add("E175", "DONE", input="E173–E174", method="lưu lý do, số ứng viên, hạng, lệch ngày có dấu, trạng thái cho từng hóa đơn",
            expected="5 543 dòng", observed=f"{len(m)} dòng; trạng thái: {m.status.value_counts().to_dict()}", delta=str(len(m) - 5543),
            evidence=ctx.save(m, "E175_invoice_map.csv"))
    cert = (m.status == "chắc chắn").mean()
    ctx.add("E176", "DONE", input="E175", method="độ phủ ghép chắc chắn so với tuyên bố 100%", expected="100% (§3.6)",
            observed=f"chắc chắn={cert:.4%}, chưa xác định={(m.status=='chưa xác định').mean():.4%}, treo={(m.status=='treo').mean():.4%}; PO giữ nguyên số={int(m.po_same_as_invoice.sum())}",
            delta=f"{(cert-1)*100:+.4f} điểm %", evidence="evidence/09/E175_invoice_map.csv")
    acc = m[m.status == "chắc chắn"]
    ok177 = acc.inv_id.is_unique and acc.po.is_unique
    ctx.add("E177", "DONE" if ok177 else "BLOCKED", input="E175", method="mỗi inv_id và mỗi PO xuất hiện ≤1 lần trong tập chấp nhận",
            expected="duy nhất hai phía", observed=f"inv_id duy nhất={acc.inv_id.is_unique}, PO duy nhất={acc.po.is_unique} trên {len(acc)} cặp",
            delta="0" if ok177 else "trùng", evidence="evidence/09/E175_invoice_map.csv")
    # ---------- E178 ----------
    mm = m.merge(rec[["PONumber", "inv_date", "pay_date"]].rename(columns={"PONumber": "po", "inv_date": "line_inv_date", "pay_date": "line_pay_date"}), on="po", how="left")
    mm["inv_date_diff"] = (mm.inv_date - mm.line_inv_date).dt.days
    mm["pay_date_diff"] = (mm.inv_pay - mm.line_pay_date).dt.days
    sub = mm[mm.po.notna()]
    ctx.add("E178", "DONE", input="E175", method="so InvoiceDate/PayDate hóa đơn với dòng mua sau ghép; giữ cả hai phiên bản",
            expected="đo", observed=f"InvoiceDate khác={int((sub.inv_date_diff!=0).sum())} ({sub.inv_date_diff.min()}..{sub.inv_date_diff.max()} ngày); PayDate khác={int((sub.pay_date_diff!=0).sum())} ({sub.pay_date_diff.min()}..{sub.pay_date_diff.max()})",
            delta="—", evidence=ctx.save(mm[["inv_id", "po", "inv_date", "line_inv_date", "inv_date_diff", "inv_pay", "line_pay_date", "pay_date_diff"]], "E178_dates_two_versions.csv"))
    # ---------- E179 ----------
    tot = {"inv_cents": int(inv.inv_cents.sum()), "freight_cents": int(inv.freight_cents.sum())}
    part = m.groupby(m.status.isin(["chắc chắn"]).map({True: "ghép", False: "treo/chưa xác định"}))[["inv_cents", "freight_cents"]].sum()
    po_cents_matched = int(rec[rec.PONumber.isin(acc.po)].cents.sum())
    d179 = part.reset_index().rename(columns={"status": "nhom"})
    ok179 = int(part.inv_cents.sum()) == tot["inv_cents"] and int(part.freight_cents.sum()) == tot["freight_cents"]
    ctx.add("E179", "DONE" if ok179 else "BLOCKED", input="E175", method="Σcent hàng + Σcent cước nguồn = phần ghép + phần treo; phần ghép = Σcent PO mua tương ứng",
            expected="cân tuyệt đối", observed=f"hàng: nguồn {fmt(tot['inv_cents'])} = {' + '.join(fmt(int(x)) for x in part.inv_cents)}; cước: {fmt(tot['freight_cents'])} = {' + '.join(fmt(int(x)) for x in part.freight_cents)}; PO mua ghép={fmt(po_cents_matched)} vs hóa đơn ghép={fmt(int(acc.inv_cents.sum()))}",
            delta=str(po_cents_matched - int(acc.inv_cents.sum())), evidence=ctx.save(d179, "E179_balance.csv"))
    # ---------- E180 ----------
    vss = q("SELECT VendorNumber, max(FreightCost) vss_freight, count(DISTINCT FreightCost) n_val FROM vendor_sales_summary GROUP BY 1", "E180")
    f_orig = inv.groupby("inv_vendor").Freight.sum().rename("freight_invoice_vendor")
    f_po_naive = inv.merge(rec[["PONumber", "VendorNumber"]], left_on="inv_po", right_on="PONumber", how="left").groupby("VendorNumber").Freight.sum().rename("freight_by_po_number")
    f_match = m[m.po.notna()].merge(rec[["PONumber", "VendorNumber"]], left_on="po", right_on="PONumber").groupby("VendorNumber").Freight.sum().rename("freight_after_match")
    fr = vss.set_index("VendorNumber").join([f_orig, f_po_naive, f_match], how="outer")
    for c in ("freight_invoice_vendor", "freight_by_po_number", "freight_after_match"):
        fr[f"match_{c}"] = (fr[c].round(2) - fr.vss_freight.round(2)).abs() < 0.011
    k = {c: int(fr[f"match_{c}"].sum()) for c in ("freight_invoice_vendor", "freight_by_po_number", "freight_after_match")}
    ctx.add("E180", "DONE", input="vendor_invoice, E175, vendor_sales_summary", method="cước/NCC theo 3 cách so với vss.FreightCost (±0,01 USD)",
            expected="nối theo số PO: 9; sau ghép: 126", observed=f"NCC gốc hóa đơn: {k['freight_invoice_vendor']}; quy theo số PO: {k['freight_by_po_number']}; sau ghép: {k['freight_after_match']} / {len(vss)} NCC",
            delta=f"{k['freight_by_po_number']-9:+d} / {k['freight_after_match']-126:+d}", evidence=ctx.save(fr.reset_index(), "E180_freight_vendor_compare.csv"))
    fig, axs = create_subplots(1, 1, figsize=(12, 4.5))
    ax = axs[0]
    x = pd.to_datetime(wk.week.str.split("/").str[0])
    ax.bar(x, wk.rate * 100, width=5, color=[PALETTE["red_strong"] if r > 0 else PALETTE["neutral"] for r in wk.rate], edgecolor="black", lw=0.4)
    ax.axvline(pd.Timestamp("2024-09-25"), color=PALETTE["blue_main"], ls="--", lw=1.6, label="25/09/2024")
    ax.set_ylabel("% hóa đơn lệch khi nối theo số PO")
    ax.legend()
    ctx.fig(fig, "E166_week_mismatch.png", unit="% hóa đơn", scope="5 543 hóa đơn, tuần theo PODate dòng mua", source="vendor_invoice.csv, purchases.csv")
