"""Nhóm 16 · Tái lập bảng KPI nguồn vendor_sales_summary (E301–E320)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lib.common import fmt

MONEY_TOL = 0.005      # USD — tiền nguồn so theo cent
RATIO_TOL = 1e-6       # sai số tương đối cho tỷ lệ dẫn xuất


def run(ctx):
    q, one, con = ctx.q, ctx.one, ctx.con
    rebuild_sql = """
    CREATE OR REPLACE TEMP TABLE rb AS
    WITH p AS (SELECT p.VendorNumber, p.Brand, sum(p.Quantity) tpq, sum(round(p.Dollars*100))::BIGINT tpd_c,
                      list(DISTINCT p.PurchasePrice) prices, list(DISTINCT p.VendorName) vnames, list(DISTINCT p.Description) descs
               FROM purchases p WHERE p.PurchasePrice > 0 GROUP BY 1, 2),
         s AS (SELECT VendorNo VendorNumber, Brand, sum(SalesQuantity) tsq, sum(round(SalesDollars*100))::BIGINT tsd_c,
                      sum(SalesPrice) tsp, sum(ExciseTax) tax, count(*) n_sales_rows FROM sales GROUP BY 1, 2),
         f AS (SELECT VendorNumber, sum(Freight) freight FROM vendor_invoice GROUP BY 1)
    SELECT p.*, pp.Price cat_price, pp.Volume cat_volume, pp.PurchasePrice cat_cost, pp.Description cat_desc,
           coalesce(s.tsq,0) tsq, coalesce(s.tsd_c,0) tsd_c, coalesce(s.tsp,0) tsp, coalesce(s.tax,0) tax, s.n_sales_rows, f.freight
    FROM p LEFT JOIN purchase_prices pp ON pp.Brand = p.Brand LEFT JOIN s ON s.VendorNumber = p.VendorNumber AND s.Brand = p.Brand LEFT JOIN f ON f.VendorNumber = p.VendorNumber"""
    con.execute(rebuild_sql)
    ctx.queries.append(("rb (tái lập độc lập)", rebuild_sql))
    v = q("SELECT * FROM vendor_sales_summary")
    rb = q("SELECT * FROM rb")
    m = v.merge(rb, on=["VendorNumber", "Brand"], how="outer", indicator=True)
    both = m[m._merge == "both"].copy()
    # ---------- E301 ----------
    k = m._merge.value_counts()
    ctx.add("E301", "DONE", input="purchases (PurchasePrice>0)", method="tập VendorNumber×Brand có mua giá dương vs khóa vss", expected="10 692",
            observed=f"tái lập {len(rb):,} cặp; vss {len(v):,}; khớp {int(k.get('both',0)):,}, chỉ vss {int(k.get('left_only',0))}, chỉ tái lập {int(k.get('right_only',0))}",
            delta=str(len(rb) - 10692), evidence=ctx.save(m[m._merge != "both"][["VendorNumber", "Brand", "_merge"]], "E301_pair_set_diff.csv"))
    # ---------- E302 ----------
    pb = q("""SELECT count(DISTINCT Brand) all_b, count(DISTINCT Brand) FILTER (WHERE PurchasePrice>0) pos_b FROM purchases""").iloc[0]
    miss = q("""SELECT Brand, any_value(Description) descr, sum(Quantity) qty, sum(Dollars) usd, list(DISTINCT PurchasePrice) prices, list(DISTINCT VendorNumber) vendors
                FROM purchases WHERE Brand NOT IN (SELECT Brand FROM vendor_sales_summary) GROUP BY 1""", "E302")
    ctx.add("E302", "DONE", input="purchases, vss", method="Brand mua (mọi giá / giá dương) vs Brand vss", expected="10 664 vs 10 663",
            observed=f"Brand mua={int(pb.all_b):,}, giá dương={int(pb.pos_b):,}, vss={v.Brand.nunique():,}; Brand vắng trong vss: {miss.Brand.tolist()} (giá {[list(map(float, x)) for x in miss.prices]})",
            delta=str(int(pb.all_b) - v.Brand.nunique()), evidence=ctx.save(miss, "E302_missing_brand.csv"))
    # ---------- E303 ----------
    mix = q("""SELECT VendorNumber, Brand, count(*) FILTER (WHERE PurchasePrice=0) n0, count(*) FILTER (WHERE PurchasePrice>0) npos
               FROM purchases GROUP BY 1,2 HAVING n0>0""", "E303")
    both_mix = mix[mix.npos > 0]
    ctx.add("E303", "DONE", input="purchases", method="cặp có cả dòng giá 0 và giá dương ⇒ phân biệt lọc trước/sau gộp", expected="xác định thời điểm lọc",
            observed=f"cặp có dòng giá 0: {len(mix)}; trong đó có cả giá dương: {len(both_mix)} ⇒ "
                     + ("lọc trước hay sau gộp cho cùng kết quả; thời điểm lọc không phân biệt được bằng dữ liệu" if len(both_mix) == 0 else "xem tệp"),
            delta="—", evidence=ctx.save(mix, "E303_zero_price_pairs.csv"))
    # ---------- E304 ----------
    def norm(s):
        return s.astype(str).str.upper().str.strip().str.replace(r"\s+", " ", regex=True)
    both["vn_ok"] = [norm(pd.Series([a]))[0] in set(norm(pd.Series(list(b)))) for a, b in zip(both.VendorName, both.vnames)]
    both["desc_ok_purch"] = [norm(pd.Series([a]))[0] in set(norm(pd.Series(list(b)))) for a, b in zip(both.Description, both.descs)]
    both["desc_ok_cat"] = norm(both.Description) == norm(both.cat_desc)
    ctx.add("E304", "DONE", input="E301", method="VendorName vss ∈ tên NCC trong purchases của cặp; Description vss vs purchases / danh mục (UPPER, trim, gộp khoảng trắng)", expected="khớp",
            observed=f"VendorName khớp {int(both.vn_ok.sum()):,}/{len(both):,}; Description khớp purchases {int(both.desc_ok_purch.sum()):,}, khớp danh mục {int(both.desc_ok_cat.sum()):,}",
            delta=str(int((~both.vn_ok).sum())), evidence=ctx.save(both[~both.vn_ok | ~both.desc_ok_purch][["VendorNumber", "Brand", "VendorName", "vnames", "Description", "descs", "cat_desc"]], "E304_name_desc_diff.csv"))
    # ---------- E305 / E306 ----------
    both["n_price_cand"] = both.prices.apply(len)
    both["pp_in_cand"] = [round(a, 2) in {round(x, 2) for x in b} for a, b in zip(both.PurchasePrice, both.prices)]
    ctx.add("E305", "DONE", input="E301", method="vss.PurchasePrice ∈ tập giá mua của cặp; đếm cặp nhiều giá ứng viên", expected="duy nhất",
            observed=f"thuộc tập ứng viên {int(both.pp_in_cand.sum()):,}/{len(both):,}; cặp >1 giá ứng viên: {int((both.n_price_cand>1).sum())}",
            delta=str(int((~both.pp_in_cand).sum())), evidence=ctx.save(both[(both.n_price_cand > 1) | ~both.pp_in_cand][["VendorNumber", "Brand", "PurchasePrice", "prices"]], "E305_price_candidates.csv"))
    both["vol_num"] = pd.to_numeric(both.cat_volume, errors="coerce")
    ap_ok = (both.ActualPrice - both.cat_price).abs() < MONEY_TOL
    vol_ok = (both.Volume - both.vol_num).abs() < 1e-9
    ctx.add("E306", "DONE", input="E301", method="ActualPrice = Price danh mục; Volume vss (DOUBLE) = Volume danh mục (VARCHAR→số)", expected="khớp",
            observed=f"ActualPrice khớp {int(ap_ok.sum()):,}/{len(both):,}; Volume khớp {int(vol_ok.sum()):,}; Volume danh mục không đổi được sang số: {int(both.vol_num.isna().sum())}",
            delta=str(int((~ap_ok).sum() + (~vol_ok).sum())), evidence=ctx.save(both[~ap_ok | ~vol_ok][["VendorNumber", "Brand", "ActualPrice", "cat_price", "Volume", "cat_volume"]], "E306_price_volume_diff.csv"))
    # ---------- trường số ----------
    both["r_tpd"] = both.tpd_c / 100
    both["r_tsd"] = both.tsd_c / 100
    both["r_gp"] = both.r_tsd - both.r_tpd
    both["r_pm"] = np.where(both.r_tsd > 0, both.r_gp / both.r_tsd.where(both.r_tsd > 0) * 100, np.nan)
    both["r_st"] = both.tsq / both.tpq.where(both.tpq > 0)
    both["r_spr"] = both.r_tsd / both.r_tpd.where(both.r_tpd > 0)
    both["fc_vendor"] = both.freight
    fields = [  # (trường vss, cột tái lập, loại)
        ("TotalPurchaseQuantity", "tpq", "int"), ("TotalPurchaseDollars", "r_tpd", "money"),
        ("TotalSalesQuantity", "tsq", "int"), ("TotalSalesDollars", "r_tsd", "money"),
        ("TotalSalesPrice", "tsp", "money"), ("TotalExciseTax", "tax", "money"),
        ("FreightCost", "fc_vendor", "money"), ("GrossProfit", "r_gp", "money"),
        ("ProfitMargin", "r_pm", "ratio"), ("StockTurnover", "r_st", "ratio"), ("SalestoPurchaseRatio", "r_spr", "ratio")]
    rows = []
    for f, c, kind in fields:
        a, b = both[f].astype(float), both[c].astype(float)
        fin = np.isfinite(a) & np.isfinite(b)
        if kind == "ratio":
            err = ((a - b).abs() / b.abs().clip(lower=1e-12)).where(fin)
            tol = RATIO_TOL
        else:
            err = (a - b).abs().where(fin)
            tol = MONEY_TOL if kind == "money" else 0
        bad = (err > tol) | (fin == False) & ~(a.isin([-np.inf]) & b.isna())  # noqa: E712
        nonfin_ok = int((a.isin([-np.inf, np.inf]) & b.isna()).sum())
        ex = both.loc[bad, ["VendorNumber", "Brand"]].head(1)
        rows.append({"field": f, "kind": kind, "tol": tol, "n": len(both), "n_match": int(len(both) - bad.sum()), "n_diff": int(bad.sum()),
                     "max_err": float(err.max()) if err.notna().any() else np.nan, "nonfinite_vss_vs_null_rebuild": nonfin_ok,
                     "example_key": f"{int(ex.VendorNumber.iloc[0])}×{int(ex.Brand.iloc[0])}" if len(ex) else ""})
    fd = pd.DataFrame(rows).set_index("field")
    ev320 = ctx.save(fd.reset_index(), "E320_kpi_field_diff.csv")

    def obs(f):
        r = fd.loc[f]
        return f"khớp {r.n_match:,}/{r.n:,}; lệch {r.n_diff}; sai số max {r.max_err:.6g}" + (f"; ví dụ {r.example_key}" if r.example_key else "")
    ctx.add("E307", "DONE", input="E301", method="ΣQuantity, ΣDollars (cent) theo cặp, giá dương", expected="khớp",
            observed="Qty: " + obs("TotalPurchaseQuantity") + " | USD: " + obs("TotalPurchaseDollars"), delta=str(int(fd.loc[["TotalPurchaseQuantity", "TotalPurchaseDollars"]].n_diff.sum())), evidence=ev320)
    ctx.add("E308", "DONE", input="sales theo VendorNo×Brand", method="ΣSalesQuantity, ΣSalesDollars (cent) độc lập", expected="khớp",
            observed="Qty: " + obs("TotalSalesQuantity") + " | USD: " + obs("TotalSalesDollars"), delta=str(int(fd.loc[["TotalSalesQuantity", "TotalSalesDollars"]].n_diff.sum())), evidence=ev320)
    nosale = both[both.n_sales_rows.isna()]
    zero_rev = both[both.n_sales_rows.notna() & (both.r_tsd == 0)]
    ctx.add("E309", "DONE", input="E308", method="cặp vắng bán (không dòng sales) được vss gán 0 vs cặp có dòng bán doanh thu 0", expected="tách",
            observed=f"vắng bán: {len(nosale)} cặp (vss TotalSalesQuantity=0: {int((nosale.TotalSalesQuantity==0).sum())}); có dòng bán nhưng doanh thu 0: {len(zero_rev)}",
            delta="—", evidence=ctx.save(pd.concat([nosale.assign(kind="vang_ban"), zero_rev.assign(kind="doanh_thu_0")])[["VendorNumber", "Brand", "kind", "TotalSalesQuantity", "TotalSalesDollars", "n_sales_rows"]], "E309_nosale_vs_zero.csv"))
    ctx.add("E310", "DONE", input="sales", method="ΣExciseTax cùng khóa VendorNo×Brand", expected="khớp", observed=obs("TotalExciseTax"),
            delta=str(int(fd.loc["TotalExciseTax"].n_diff)), evidence=ev320)
    ctx.add("E311", "DONE", input="sales", method="TotalSalesPrice = Σ SalesPrice (tổng đơn giá) — CẤM dùng làm doanh thu", expected="khớp",
            observed=obs("TotalSalesPrice") + f"; Σ trên vss={both.TotalSalesPrice.sum():,.0f} vs doanh thu={both.TotalSalesDollars.sum():,.0f} USD", delta=str(int(fd.loc["TotalSalesPrice"].n_diff)), evidence=ev320)
    fv = q("SELECT VendorNumber, count(DISTINCT FreightCost) n_val, count(*) n_rows, any_value(FreightCost) fc FROM vendor_sales_summary GROUP BY 1", "E312")
    ctx.add("E312", "DONE", input="vss", method="số giá trị FreightCost khác nhau trong mỗi NCC; so với Σ Freight hóa đơn theo NCC", expected="1/NCC",
            observed=f"NCC bất biến {int((fv.n_val==1).sum())}/{len(fv)}; " + obs("FreightCost"), delta=str(int((fv.n_val > 1).sum())), evidence=ctx.save(fv, "E312_freight_per_vendor.csv"))
    over = float((fv.fc * fv.n_rows).sum() - fv.fc.sum())
    tot_fr = float(one("SELECT sum(Freight) FROM vendor_invoice"))
    ctx.add("E313", "DONE", input="E312", method="Σ FreightCost qua mọi dòng Brand − Σ một lần/NCC", expected="đo cộng thừa",
            observed=f"cộng qua Brand={(fv.fc*fv.n_rows).sum():,.2f}; đúng (1 lần/NCC)={fv.fc.sum():,.2f} (Σ hóa đơn {tot_fr:,.2f}); thừa {over:,.2f} USD (×{(fv.fc*fv.n_rows).sum()/fv.fc.sum():.1f})",
            delta=f"{over:,.2f}", evidence=ctx.save(pd.DataFrame([{"sum_over_rows": (fv.fc * fv.n_rows).sum(), "sum_once": fv.fc.sum(), "invoice_total": tot_fr, "overcount": over}]), "E313_freight_overcount.csv"))
    ctx.add("E314", "DONE", input="E307–E308", method="GrossProfit = doanh thu − tiền mua (chênh bán–mua, không phải lãi gộp kế toán)", expected="2 127 âm",
            observed=obs("GrossProfit") + f"; âm: vss {int((both.GrossProfit<0).sum())}, tái lập {int((both.r_gp<0).sum())}", delta=str(int((both.r_gp < 0).sum()) - 2127), evidence=ev320)
    ctx.add("E315", "DONE", input="E314", method="ProfitMargin = GP / doanh thu × 100 trên dòng doanh thu > 0", expected="khớp",
            observed=obs("ProfitMargin"), delta=str(int(fd.loc["ProfitMargin"].n_diff)), evidence=ev320)
    ninf = both[np.isinf(both.ProfitMargin)]
    reason = pd.DataFrame({"VendorNumber": ninf.VendorNumber, "Brand": ninf.Brand, "ProfitMargin_vss": ninf.ProfitMargin,
                           "ProfitMargin_analysis": np.nan, "reason": np.where(ninf.n_sales_rows.isna(), "khong_co_dong_ban", "doanh_thu_0")})
    ctx.add("E316", "DONE", input="vss", method="−inf ⇒ NULL kèm lý do ở lớp phân tích (không sửa nguồn)", expected="178",
            observed=f"{len(ninf)} dòng −inf; lý do: {reason.reason.value_counts().to_dict()}; tái lập trả NULL ở {int(fd.loc['ProfitMargin'].nonfinite_vss_vs_null_rebuild)} dòng",
            delta=str(len(ninf) - 178), evidence=ctx.save(reason, "E316_neg_inf_reason.csv"))
    ctx.add("E317", "DONE", input="E307–E308", method="StockTurnover = lượng bán / lượng mua ⇒ đặt tên 'tỷ lệ bán/mua theo lượng' (không phải vòng quay tồn)", expected="khớp",
            observed=obs("StockTurnover") + f"; >1 ở {int((both.r_st>1).sum())} cặp", delta=str(int(fd.loc["StockTurnover"].n_diff)), evidence=ev320)
    ctx.add("E318", "DONE", input="E307–E308", method="SalestoPurchaseRatio = doanh thu / tiền mua", expected="khớp",
            observed=obs("SalestoPurchaseRatio"), delta=str(int(fd.loc["SalestoPurchaseRatio"].n_diff)), evidence=ev320)
    # ---------- E319 ----------
    tot = int(one("SELECT sum(round(SalesDollars*100))::BIGINT FROM sales"))
    in_vss = q("""SELECT
        sum(round(s.SalesDollars*100)) FILTER (WHERE v.Brand IS NOT NULL)::BIGINT in_vss,
        sum(round(s.SalesDollars*100)) FILTER (WHERE v.Brand IS NULL AND pb.Brand IS NULL)::BIGINT pair_never_purchased,
        sum(round(s.SalesDollars*100)) FILTER (WHERE v.Brand IS NULL AND pb.Brand IS NOT NULL)::BIGINT pair_purchased_price0
        FROM sales s
        LEFT JOIN (SELECT DISTINCT VendorNumber, Brand FROM vendor_sales_summary) v ON v.VendorNumber = s.VendorNo AND v.Brand = s.Brand
        LEFT JOIN (SELECT DISTINCT VendorNumber, Brand FROM purchases) pb ON pb.VendorNumber = s.VendorNo AND pb.Brand = s.Brand""", "E319").iloc[0]
    d319 = pd.DataFrame([{"component": "tổng sales nguồn", "usd": tot / 100},
                         {"component": "trong vss (cặp có mua giá dương)", "usd": in_vss.in_vss / 100},
                         {"component": "cặp VendorNo×Brand chưa từng mua", "usd": (in_vss.pair_never_purchased or 0) / 100},
                         {"component": "cặp chỉ mua giá 0", "usd": (in_vss.pair_purchased_price0 or 0) / 100}])
    resid = tot - int(in_vss.in_vss) - int(in_vss.pair_never_purchased or 0) - int(in_vss.pair_purchased_price0 or 0)
    ctx.add("E319", "DONE", input="sales, vss", method="cầu nối doanh thu: toàn nguồn = trong vss + cặp chưa từng mua + cặp chỉ mua giá 0 (cent)", expected="phần dư 0",
            observed="; ".join(f"{r.component}: {r.usd:,.2f}" for r in d319.itertuples()), delta=str(resid), evidence=ctx.save(d319, "E319_revenue_bridge.csv"))
    ctx.add("E320", "DONE", input="E307–E318", method="mỗi trường: số cặp khớp, lệch, sai số max, khóa ví dụ (tiền ±0,005 USD, tỷ lệ 1e-6 tương đối)", expected="bảng",
            observed="; ".join(f"{i}: {int(r.n_diff)} lệch" for i, r in fd.iterrows()), delta=str(int(fd.n_diff.sum())), evidence=ev320)
