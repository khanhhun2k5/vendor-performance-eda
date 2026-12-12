"""Nhóm 17 · Đánh giá nhà cung cấp (E321–E340)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lib.common import WORK, fmt
from lib.figstyle import PALETTE, create_subplots

POP = (WORK / "po_profile.parquet").as_posix()
INV = (WORK / "invoice_map.parquet").as_posix()
SPEND = (WORK / "vendor_spend.parquet").as_posix()
LEAD_THRESHOLD = 14   # ngưỡng thử nghiệm (ngày từ PODate tới lần nhận cuối)


def hhi(s):
    sh = s / s.sum()
    return float((sh ** 2).sum())


def run(ctx):
    q, one, con = ctx.q, ctx.one, ctx.con
    # ---------- E321 / E322 ----------
    sp = q("""SELECT VendorNumber, any_value(VendorName) VendorName, sum(round(Dollars*100))::BIGINT cents, sum(Quantity) qty,
                     count(DISTINCT PONumber) n_po FROM purchases GROUP BY 1""", "E321")
    sp = sp.sort_values(["cents", "VendorNumber"], ascending=[False, True]).reset_index(drop=True)
    sp["rank"] = sp.index + 1
    sp["share"] = sp.cents / sp.cents.sum()
    sp["cum_share"] = sp.share.cumsum()
    sp.to_parquet(SPEND)
    ctx.add("E321", "DONE", input="purchases", method="Σ Dollars (cent) theo NCC, giảm dần; hòa hạng xếp theo VendorNumber tăng", expected="bảng",
            observed=f"{len(sp)} NCC; top1 {int(sp.VendorNumber[0])} ({sp.share[0]*100:.2f}%); top10 {sp.cum_share[9]*100:.2f}%", delta="—",
            evidence=ctx.save(sp, "E321_vendor_spend_pareto.csv"))
    n80 = int((sp.cum_share < 0.8).sum() + 1)
    ties = int(sp.cents.duplicated(keep=False).sum())
    ctx.add("E322", "DONE", input="E321", method="số NCC nhỏ nhất có tỷ trọng lũy kế ≥ 80%", expected="số NCC",
            observed=f"{n80} NCC ({n80/len(sp)*100:.1f}% số NCC) đạt {sp.cum_share[n80-1]*100:.2f}%; giá trị hòa (cùng cent): {ties} NCC — không ảnh hưởng ranh giới" if ties == 0 or not sp.cents.iloc[n80-1] in set(sp.cents[sp.cents.duplicated(keep=False)]) else f"{n80} NCC; ranh giới có hòa — xem tệp",
            delta="—", evidence="evidence/17/E321_vendor_spend_pareto.csv")
    # ---------- E323 / E324 ----------
    H = hhi(sp.cents)
    ctx.add("E323", "DONE", input="E321", method="HHI = Σ thị phần² (0–1)", expected="0–1",
            observed=f"HHI={H:.4f} (tương đương {1/H:.1f} NCC đều nhau)", delta="—",
            evidence=ctx.save(pd.DataFrame([{"hhi": H, "equiv_n": 1 / H, "n_vendor": len(sp)}]), "E323_hhi.csv"))
    seg = q("""SELECT Classification cls, quarter(ReceivingDate) qtr, VendorNumber, sum(Dollars) usd FROM purchases GROUP BY ALL""", "E324")
    rows = [{"dim": "Classification", "key": k, "hhi": hhi(g.usd), "n_vendor": len(g)} for k, g in seg.groupby("cls")]
    rows += [{"dim": "quý nhận", "key": k, "hhi": hhi(g.groupby("VendorNumber").usd.sum()), "n_vendor": g.VendorNumber.nunique()} for k, g in seg.groupby("qtr")]
    d324 = pd.DataFrame(rows)
    ctx.add("E324", "DONE", input="purchases", method="HHI theo Classification và theo quý nhận", expected="bảng",
            observed="; ".join(f"{r.dim} {r.key}: {r.hhi:.4f} ({r.n_vendor} NCC)" for r in d324.itertuples()), delta="—", evidence=ctx.save(d324, "E324_hhi_segments.csv"))
    # ---------- E325 ----------
    d325 = q("""WITH b AS (SELECT Brand, count(DISTINCT VendorNumber) nv, any_value(VendorNumber) v FROM purchases GROUP BY 1),
                     s AS (SELECT Brand, sum(SalesDollars) rev FROM sales GROUP BY 1)
                SELECT b.nv = 1 single_vendor, count(*) n_brand, sum(coalesce(s.rev,0)) rev FROM b LEFT JOIN s USING(Brand) GROUP BY 1""", "E325")
    tot_rev = d325.rev.sum()
    one_v = d325[d325.single_vendor].iloc[0]
    ctx.add("E325", "DONE", input="purchases, sales", method="Brand có đúng 1 NCC mua quan sát được; doanh thu liên quan", expected="đếm",
            observed=f"{int(one_v.n_brand):,} Brand một NCC, doanh thu {one_v.rev:,.0f} USD = {one_v.rev/tot_rev*100:.2f}% doanh thu các Brand có mua", delta="—",
            evidence=ctx.save(d325, "E325_single_vendor_brands.csv"))
    # ---------- E326 / E327 / E328 ----------
    d326 = q("""WITH x AS (SELECT Store, VendorNumber, sum(Dollars) usd FROM purchases GROUP BY 1,2)
                SELECT Store, max(usd)/sum(usd) top_share, arg_max(VendorNumber, usd) top_vendor, count(*) n_vendor FROM x GROUP BY 1 ORDER BY 1""", "E326")
    ctx.add("E326", "DONE", input="purchases", method="tỷ trọng tiền mua từ NCC lớn nhất của từng Store", expected="bảng",
            observed=f"{len(d326)} Store; p50={d326.top_share.median()*100:.1f}%, max={d326.top_share.max()*100:.1f}%; NCC đứng đầu: {d326.top_vendor.value_counts().head(3).to_dict()}",
            delta="—", evidence=ctx.save(d326, "E326_store_top_vendor_share.csv"))
    cov = q("""WITH r AS (SELECT VendorNumber, count(DISTINCT Store) st_recv FROM purchases GROUP BY 1),
                    s AS (SELECT VendorNo VendorNumber, count(DISTINCT Store) st_sale FROM sales GROUP BY 1)
               SELECT coalesce(r.VendorNumber, s.VendorNumber) VendorNumber, r.st_recv, s.st_sale,
                      r.st_recv / (SELECT count(DISTINCT Store) FROM purchases) cov_recv,
                      s.st_sale / (SELECT count(DISTINCT Store) FROM sales) cov_sale FROM r FULL JOIN s USING(VendorNumber)""", "E327")
    ctx.add("E327", "DONE", input="purchases", method="độ phủ = số Store nhận / số Store có nhận (80)", expected="0–1",
            observed=f"{int(cov.st_recv.notna().sum())} NCC; p50={cov.cov_recv.median()*100:.1f}%; phủ 100%: {int((cov.cov_recv==1).sum())} NCC", delta="—",
            evidence=ctx.save(cov, "E327_E328_store_coverage.csv"))
    both = cov.dropna(subset=["st_recv", "st_sale"])
    ctx.add("E328", "DONE", input="E327 + sales", method="độ phủ Store bán vs Store nhận cùng NCC", expected="so",
            observed=f"{len(both)} NCC có cả hai; bán>nhận: {int((both.st_sale>both.st_recv).sum())}, bằng: {int((both.st_sale==both.st_recv).sum())}, nhỏ hơn: {int((both.st_sale<both.st_recv).sum())}; chỉ bán: {int(cov.st_recv.isna().sum())}, chỉ nhận: {int(cov.st_sale.isna().sum())}",
            delta="—", evidence="evidence/17/E327_E328_store_coverage.csv")
    d329 = q("""WITH x AS (SELECT VendorNo VendorNumber, Brand, sum(SalesDollars) rev FROM sales GROUP BY 1,2)
                SELECT VendorNumber, max(rev)/NULLIF(sum(rev),0) top_brand_share, arg_max(Brand, rev) top_brand, count(*) n_brand, sum(rev) rev FROM x GROUP BY 1""", "E329")
    ctx.add("E329", "DONE", input="sales", method="tỷ trọng doanh thu của Brand lớn nhất trong NCC", expected="bảng",
            observed=f"{len(d329)} NCC; p50={d329.top_brand_share.median()*100:.1f}%; NCC 1 Brand ≥90%: {int((d329.top_brand_share>=0.9).sum())}", delta="—",
            evidence=ctx.save(d329, "E329_top_brand_share.csv"))
    # ---------- E330–E333 ----------
    po = pd.read_parquet(POP)
    g = po.groupby("VendorNumber")
    lead = pd.DataFrame({"n_po": g.size(), "lead_p50": g.lead_last.median(), "lead_p90": g.lead_last.quantile(0.9),
                         "lead_q1": g.lead_last.quantile(0.25), "lead_q3": g.lead_last.quantile(0.75),
                         "multi_batch_share": g.n_recv_days.apply(lambda s: (s > 1).mean()),
                         "over_thr_share": g.lead_last.apply(lambda s: (s > LEAD_THRESHOLD).mean()), "usd": g.usd.sum()}).reset_index()
    lead["lead_iqr"] = lead.lead_q3 - lead.lead_q1
    lead["size_grp"] = pd.qcut(lead.usd.rank(method="first"), 4, labels=["S1 nhỏ", "S2", "S3", "S4 lớn"])
    ev_lead = ctx.save(lead, "E330_E333_vendor_lead.csv")
    ctx.add("E330", "DONE", input="po_profile (E141–E160)", method="p50, p90 ngày PODate → lần nhận cuối theo NCC; kèm số PO", expected="bảng",
            observed=f"{len(lead)} NCC; p50 các NCC: trung vị {lead.lead_p50.median():.1f}, max {lead.lead_p50.max():.1f}; NCC <5 PO: {int((lead.n_po<5).sum())}", delta="—", evidence=ev_lead)
    ctx.add("E331", "DONE", input="E330", method="IQR = q3 − q1 của lead_last", expected="bảng",
            observed=f"IQR trung vị {lead.lead_iqr.median():.1f} ngày; max {lead.lead_iqr.max():.1f} (NCC {int(lead.loc[lead.lead_iqr.idxmax(),'VendorNumber'])}, {int(lead.loc[lead.lead_iqr.idxmax(),'n_po'])} PO)", delta="—", evidence=ev_lead)
    mb = lead.groupby("size_grp", observed=True).multi_batch_share.agg(["median", "min", "max", "count"])
    ctx.add("E332", "DONE", input="po_profile", method="tỷ lệ PO >1 ngày nhận theo NCC, so trong nhóm quy mô (tứ phân vị tiền mua)", expected="bảng",
            observed="; ".join(f"{k}: p50={r['median']*100:.0f}% [{r['min']*100:.0f}–{r['max']*100:.0f}] n={int(r['count'])}" for k, r in mb.iterrows()), delta="—", evidence=ev_lead)
    ctx.add("E333", "DONE", input="po_profile", method=f"tỷ trọng PO có lead_last > {LEAD_THRESHOLD} ngày (ngưỡng THỬ NGHIỆM, không phải SLA)", expected="bảng",
            observed=f"toàn chuỗi {(po.lead_last>LEAD_THRESHOLD).mean()*100:.2f}% PO; NCC có >0: {int((lead.over_thr_share>0).sum())}; max {lead.over_thr_share.max()*100:.1f}%", delta="—", evidence=ev_lead)
    # ---------- E334 / E335 ----------
    inv = pd.read_parquet(INV)
    fr = inv.groupby("inv_vendor").agg(freight=("Freight", "sum"), usd=("inv_cents", lambda s: s.sum() / 100), n_inv=("inv_id", "size")).reset_index().rename(columns={"inv_vendor": "VendorNumber"})
    fr["fr_per_100"] = fr.freight / fr.usd * 100
    fr = fr.merge(lead[["VendorNumber", "size_grp"]], on="VendorNumber", how="left")
    fr["rank_in_grp"] = fr.groupby("size_grp", observed=True).fr_per_100.rank(method="min")
    d334 = fr.groupby("size_grp", observed=True).fr_per_100.describe()[["count", "50%", "min", "max"]]
    ctx.add("E334", "DONE", input="vendor_invoice", method="cước / 100 USD hóa đơn theo NCC, so trong nhóm quy mô", expected="bảng",
            observed="; ".join(f"{k}: p50={r['50%']:.3f} [{r['min']:.3f}–{r['max']:.3f}] USD" for k, r in d334.iterrows()), delta="—", evidence=ctx.save(fr, "E334_freight_per_100.csv"))
    uni = inv[inv.n_candidates == 1].groupby("inv_vendor").agg(freight=("Freight", "sum"), usd=("inv_cents", lambda s: s.sum() / 100)).reset_index()
    uni["fr_u"] = uni.freight / uni.usd * 100
    cmp_ = fr.merge(uni[["inv_vendor", "fr_u"]].rename(columns={"inv_vendor": "VendorNumber"}), on="VendorNumber", how="left")
    cmp_["rank_all"] = cmp_.fr_per_100.rank(method="min")
    cmp_["rank_uni"] = cmp_.fr_u.rank(method="min")
    rho = cmp_.rank_all.corr(cmp_.rank_uni, method="spearman")
    ctx.add("E335", "DONE", input="invoice_map (E161–E180)", method="hóa đơn chưa phân giải = 0 (E178); độ nhạy: xếp hạng chỉ dùng hóa đơn có 1 ứng viên PO vs mọi hóa đơn", expected="đo phụ thuộc",
            observed=f"chưa phân giải: {int((inv.status!='chắc chắn').sum())}; Spearman={rho:.4f}; dịch hạng max={int((cmp_.rank_all-cmp_.rank_uni).abs().max())}; NCC mất dữ liệu khi chỉ dùng 1 ứng viên: {int(cmp_.fr_u.isna().sum())}",
            delta="—", evidence=ctx.save(cmp_, "E335_freight_rank_sensitivity.csv"))
    # ---------- E336 / E337 ----------
    d336 = q("""WITH s AS (SELECT s.VendorNo VendorNumber, sum(s.SalesDollars) rev, sum(s.SalesQuantity * p.PurchasePrice) cogs
                          FROM sales s JOIN purchase_prices p USING(Brand) GROUP BY 1),
                     b AS (SELECT VendorNumber, sum(Dollars) purch FROM purchases GROUP BY 1)
                SELECT s.VendorNumber, s.rev, b.purch, s.rev - b.purch gap, s.rev - s.cogs gp_est FROM s JOIN b USING(VendorNumber)""", "E336")
    d336["rank_gap"] = d336.gap.rank(ascending=False, method="min")
    d336["rank_gp"] = d336.gp_est.rank(ascending=False, method="min")
    d336["shift"] = (d336.rank_gap - d336.rank_gp).abs()
    ctx.add("E336", "DONE", input="sales, purchases, purchase_prices", method="hạng theo chênh bán–mua vs hạng theo lãi gộp ước tính (doanh thu − lượng bán × giá mua danh mục)", expected="so hạng",
            observed=f"{len(d336)} NCC; Spearman={d336.rank_gap.corr(d336.rank_gp, method='spearman'):.4f}; dịch hạng max={int(d336['shift'].max())}, p90={d336['shift'].quantile(.9):.0f}",
            delta="—", evidence=ctx.save(d336.sort_values("shift", ascending=False), "E336_gap_vs_gp_rank.csv"))
    d337 = q("""WITH bv AS (SELECT Brand, count(DISTINCT VendorNumber) nv FROM purchases GROUP BY 1),
                     e AS (SELECT e.Brand, e.onHand, bv.nv, p.VendorNumber cat_v FROM end_inventory e LEFT JOIN bv USING(Brand) LEFT JOIN purchase_prices p USING(Brand))
                SELECT CASE WHEN nv = 1 THEN 'mot_NCC_mua' WHEN nv > 1 THEN 'nhieu_NCC_mua' WHEN cat_v IS NOT NULL THEN 'chi_NCC_danh_muc' ELSE 'khong_xac_dinh' END grp,
                       sum(onHand) qty, count(*) n FROM e GROUP BY 1""", "E337")
    d337["share"] = d337.qty / d337.qty.sum()
    ctx.add("E337", "DONE", input="end_inventory, purchases, purchase_prices", method="gán NCC cho tồn cuối: Brand một NCC mua (chắc), nhiều NCC (mơ hồ), chỉ danh mục (giả định)", expected="tỷ lệ bao phủ",
            observed="; ".join(f"{r.grp}: {r.share*100:.2f}%" for r in d337.itertuples()), delta="—", evidence=ctx.save(d337, "E337_inventory_vendor_coverage.csv"))
    # ---------- E338 ----------
    dep = d329[["VendorNumber", "top_brand_share"]].merge(d326.groupby("top_vendor").size().rename("n_store_top").reset_index().rename(columns={"top_vendor": "VendorNumber"}), how="left").fillna({"n_store_top": 0})
    card = lead.merge(dep, on="VendorNumber", how="left").merge(sp[["VendorNumber", "share"]], on="VendorNumber", how="left")
    long_ = card.lead_p50 >= card.lead_p50.quantile(0.75)
    high = (card.share >= card.share.quantile(0.75)) | (card.n_store_top > 0)
    review = card[long_ & high]
    ctx.add("E338", "DONE", input="E326, E329, E330", method="giao dài (p50 ≥ tứ phân vị 3 các NCC) VÀ phụ thuộc cao (tỷ trọng mua ≥ q3 hoặc đứng đầu ở ≥1 Store)", expected="danh sách",
            observed=f"{len(review)} NCC: {review.VendorNumber.astype(int).tolist()}", delta="—", evidence=ctx.save(review, "E338_review_long_dependent.csv"))
    # ---------- E339 ----------
    pol = q("SELECT PONumber, VendorNumber, sum(round(Dollars*100))::BIGINT cents FROM purchases GROUP BY 1,2", "E339")
    big = pol.sort_values(["VendorNumber", "cents", "PONumber"], ascending=[True, False, True]).groupby("VendorNumber").head(1)
    rows = []
    base_rank = sp.set_index("VendorNumber")["rank"]
    for _, b in big.iterrows():
        s2 = sp.set_index("VendorNumber").cents.copy()
        s2[b.VendorNumber] -= b.cents
        r2 = s2.reset_index().sort_values(["cents", "VendorNumber"], ascending=[False, True]).reset_index(drop=True)
        r2["rank"] = r2.index + 1
        rows.append({"VendorNumber": b.VendorNumber, "dropped_po": b.PONumber, "po_share_of_vendor": b.cents / sp.set_index("VendorNumber").cents[b.VendorNumber],
                     "rank_before": int(base_rank[b.VendorNumber]), "rank_after": int(r2.set_index("VendorNumber")["rank"][b.VendorNumber])})
    d339 = pd.DataFrame(rows)
    d339["shift"] = d339.rank_after - d339.rank_before
    ctx.add("E339", "DONE", input="E321", method="bỏ PO lớn nhất của từng NCC (mỗi lần một NCC), đo dịch hạng chi tiêu", expected="độ ổn định",
            observed=f"NCC đổi hạng: {int((d339['shift']!=0).sum())}/{len(d339)}; dịch max={int(d339['shift'].max())}; NCC phụ thuộc 1 PO (>50% tiền): {int((d339.po_share_of_vendor>0.5).sum())}",
            delta="—", evidence=ctx.save(d339.sort_values("shift", ascending=False), "E339_drop_largest_po.csv"))
    # ---------- E340 phiếu ----------
    issues = []
    # Hai nguồn cùng đếm PO theo NCC. Kiểm tra trước khi dùng số PO để xếp độ tin cậy.
    counts = sp[["VendorNumber", "n_po"]].merge(
        lead[["VendorNumber", "n_po"]], on="VendorNumber", how="outer", validate="one_to_one"
    )
    if not counts["n_po_x"].eq(counts["n_po_y"]).all():
        raise ValueError("E340: số PO theo nhà cung cấp không khớp giữa mua hàng và giao hàng")
    sc = sp[["VendorNumber", "VendorName", "rank", "share", "cents", "n_po"]].merge(lead.drop(columns=["usd", "n_po"]), on="VendorNumber", how="left") \
        .merge(cov[["VendorNumber", "cov_recv", "cov_sale"]], on="VendorNumber", how="left") \
        .merge(fr[["VendorNumber", "fr_per_100", "n_inv"]], on="VendorNumber", how="left") \
        .merge(d329[["VendorNumber", "top_brand_share", "n_brand"]], on="VendorNumber", how="left") \
        .merge(d339[["VendorNumber", "po_share_of_vendor", "shift"]].rename(columns={"shift": "rank_shift_drop_po"}), on="VendorNumber", how="left") \
        .merge(d336[["VendorNumber", "gap", "gp_est"]], on="VendorNumber", how="left")
    def flags(r):
        f = []
        if r.n_po < 5: f.append("ít PO (<5) — số đo thời gian giao kém tin cậy")
        if pd.notna(r.lead_p50) and r.lead_p50 >= lead.lead_p50.quantile(0.75): f.append("giao dài")
        if pd.notna(r.po_share_of_vendor) and r.po_share_of_vendor > 0.5: f.append("phụ thuộc 1 PO")
        if pd.notna(r.top_brand_share) and r.top_brand_share >= 0.9: f.append("tập trung 1 Brand")
        if pd.notna(r.cov_sale) and pd.notna(r.cov_recv) and r.cov_sale > r.cov_recv: f.append("Store bán > Store nhận")
        if pd.isna(r.fr_per_100): f.append("không có hóa đơn cước")
        if r.VendorNumber in set(review.VendorNumber): f.append("E338 rà soát")
        return "; ".join(f)
    sc["reliability"] = np.where(sc.n_po >= 20, "cao", np.where(sc.n_po >= 5, "vừa", "thấp"))
    sc["issues_to_verify"] = sc.apply(flags, axis=1)
    ev340 = ctx.save(sc, "E340_vendor_scorecard.csv")
    ctx.add("E340", "DONE", input="E321–E339", method="phiếu: quy mô, tốc độ giao, độ phủ, cước, độ tin cậy (số PO), vấn đề cần xác minh", expected=f"{len(sp)} NCC",
            observed=f"{len(sc)} phiếu; độ tin cậy: {sc.reliability.value_counts().to_dict()}; NCC có ≥1 vấn đề: {int((sc.issues_to_verify!='').sum())}", delta="—",
            evidence=ev340)
