"""Nhóm 10 · Cước và thanh toán (E181–E200)."""
from __future__ import annotations

import pandas as pd
from scipy.stats import spearmanr

from lib.common import WORK, fmt
from lib.figstyle import PALETTE, create_subplots


def alloc_sql(weight: str) -> str:
    """Phân bổ cent cước hóa đơn đã ghép xuống dòng mua theo trọng số; phần dư lớn nhất, hòa → row_no nhỏ trước."""
    return f"""
    WITH m AS (SELECT po, freight_cents FROM read_parquet('{(WORK / 'invoice_map.parquet').as_posix()}') WHERE status='chắc chắn'),
    l AS (SELECT p.row_no, p.PONumber, p.Store, p.Brand, p.VendorNumber, p.Quantity, round(p.Dollars*100)::BIGINT cents,
                 ({weight})::HUGEINT w FROM purchases p),
    t AS (SELECT PONumber, sum(w) wsum FROM l GROUP BY 1),
    b AS (SELECT l.*, m.freight_cents, t.wsum,
                 CASE WHEN t.wsum>0 THEN (m.freight_cents*l.w) // t.wsum END base,
                 CASE WHEN t.wsum>0 THEN (m.freight_cents*l.w) % t.wsum END rem
          FROM l JOIN m ON m.po=l.PONumber JOIN t USING(PONumber)),
    r AS (SELECT *, freight_cents - sum(base) OVER (PARTITION BY PONumber) left_over,
                 row_number() OVER (PARTITION BY PONumber ORDER BY rem DESC, row_no) rk FROM b)
    SELECT row_no, PONumber, Store, Brand, VendorNumber, Quantity, cents, wsum,
           (base + CASE WHEN rk <= left_over THEN 1 ELSE 0 END)::BIGINT freight_alloc_cents FROM r"""


def run(ctx):
    q, one = ctx.q, ctx.one
    m = pd.read_parquet(WORK / "invoice_map.parquet")
    # ---------- E181 / E182 / E183 ----------
    d181 = q("""SELECT count(*) FILTER (WHERE Freight<0) neg, count(*) FILTER (WHERE Freight=0) zero, count(*) FILTER (WHERE Freight IS NULL) nul,
                       min(Freight) mn, max(Freight) mx FROM vendor_invoice""", "E181").iloc[0]
    ctx.add("E181", "DONE", input="vendor_invoice", method="đếm Freight âm/0/NULL", expected="0/0/0 (min 0,02)",
            observed=f"âm={d181.neg}, =0={d181.zero}, NULL={d181.nul}, min={d181.mn}, max={d181.mx}", delta=str(int(d181.neg + d181.zero + d181.nul)),
            evidence=ctx.save(d181.to_frame().T, "E181_freight_domain.csv"))
    inv = q("""SELECT row_no, VendorNumber, PONumber, Dollars, Freight, Quantity, InvoiceDate, PayDate, Approval,
                      Freight/NULLIF(Dollars,0) fr_ratio FROM vendor_invoice""", "E182")
    ctx.add("E182", "DONE", input="vendor_invoice", method="Freight/NULLIF(Dollars,0)", expected="0 mẫu số không hợp lệ",
            observed=f"mẫu ≤0 hoặc NULL={int((inv.Dollars<=0).sum())}; tỷ lệ p50={inv.fr_ratio.median():.4%}, p99={inv.fr_ratio.quantile(.99):.4%}, max={inv.fr_ratio.max():.4%}",
            delta=str(int((inv.Dollars <= 0).sum())), evidence=ctx.save(inv[["row_no", "VendorNumber", "Dollars", "Freight", "fr_ratio"]], "E182_invoice_freight_ratio.csv"))
    v = inv.groupby("VendorNumber").agg(n=("row_no", "count"), freight=("Freight", "sum"), usd=("Dollars", "sum"), mean_ratio=("fr_ratio", "mean")).reset_index()
    v["ratio_of_totals"] = v.freight / v.usd
    v["diff_pp"] = (v.mean_ratio - v.ratio_of_totals) * 100
    ctx.add("E183", "DONE", input="E182", method="Σcước/Σtiền theo NCC vs TB các tỷ lệ hóa đơn", expected="khác nhau khi hóa đơn lệch quy mô",
            observed=f"toàn chuỗi: Σ/Σ={inv.Freight.sum()/inv.Dollars.sum():.4%} vs TB={inv.fr_ratio.mean():.4%}; NCC lệch >0,1 điểm %: {int((v.diff_pp.abs()>0.1).sum())}/{len(v)}",
            delta=f"max {v.diff_pp.abs().max():.3f} pp", evidence=ctx.save(v, "E183_vendor_freight_ratio.csv"))
    # ---------- E184 / E185 ----------
    inv["value_band"] = pd.qcut(inv.Dollars, 4, labels=["Q1 nhỏ", "Q2", "Q3", "Q4 lớn"])
    d184 = inv.groupby(["VendorNumber", "value_band"], observed=True).fr_ratio.median().unstack()
    summ = d184.median().to_dict()
    ctx.add("E184", "DONE", input="vendor_invoice", method="nhóm giá trị hóa đơn theo tứ phân vị toàn chuỗi; trung vị tỷ lệ cước trong từng NCC × nhóm",
            expected="so trong cùng NCC", observed="trung vị qua NCC: " + ", ".join(f"{k}={v_:.4%}" for k, v_ in summ.items()), delta="—",
            evidence=ctx.save(d184.reset_index(), "E184_ratio_by_value_band.csv"))
    out = []
    for vn, g in inv.groupby("VendorNumber"):
        if len(g) < 20:
            continue
        q1, q3 = g.fr_ratio.quantile([.25, .75])
        iqr = q3 - q1
        o = g[(g.fr_ratio < q1 - 1.5 * iqr) | (g.fr_ratio > q3 + 1.5 * iqr)]
        out.append(o.assign(q1=q1, q3=q3))
    d185 = pd.concat(out) if out else pd.DataFrame()
    ctx.add("E185", "DONE", input="E182", method="ngoại lệ IQR (1,5×) trong NCC có ≥20 hóa đơn", expected="danh sách",
            observed=f"{len(d185)} hóa đơn bất thường thuộc {d185.VendorNumber.nunique() if len(d185) else 0} NCC; NCC đủ mẫu={sum(1 for _, g in inv.groupby('VendorNumber') if len(g)>=20)}",
            delta="—", evidence=ctx.save(d185, "E185_freight_outliers.csv"))
    # ---------- E186–E191 phân bổ ----------
    ctx.queries.append(("E186", alloc_sql("cents")))
    ctx.con.execute(f"COPY ({alloc_sql('cents')}) TO '{(WORK / 'alloc_dollars.parquet').as_posix()}' (FORMAT parquet)")
    ctx.con.execute(f"COPY ({alloc_sql('Quantity')}) TO '{(WORK / 'alloc_qty.parquet').as_posix()}' (FORMAT parquet)")
    A = f"read_parquet('{(WORK / 'alloc_dollars.parquet').as_posix()}')"
    B = f"read_parquet('{(WORK / 'alloc_qty.parquet').as_posix()}')"
    s186 = q(f"SELECT count(*) n_lines, sum(freight_alloc_cents) alloc, count(*) FILTER (WHERE cents=0) zero_weight_lines FROM {A}").iloc[0]
    ctx.add("E186", "DONE", input="E175 + purchases", method="cent cước × cent dòng / Σcent PO (chia nguyên), dư phân theo E189",
            expected="Σ = cước đã ghép", observed=f"{fmt(s186.n_lines)} dòng, Σ={fmt(int(s186.alloc))} cent; dòng trọng số 0 (giá 0)={s186.zero_weight_lines}",
            delta=str(int(s186.alloc) - int(m[m.status == 'chắc chắn'].freight_cents.sum())), evidence=ctx.note("E186_alloc_method.md",
            "Phân bổ theo Dollars: xem queries.sql [E186]. Kết quả dòng ở work/alloc_dollars.parquet (sinh lại được)."))
    s187 = q(f"SELECT sum(freight_alloc_cents) alloc FROM {B}").iloc[0]
    packs = q("""SELECT count(*) FILTER (WHERE Size LIKE '%Pk%' OR Size LIKE '%/%') pack_lines, count(*) n FROM purchases""").iloc[0]
    ctx.add("E187", "DONE", input="purchases", method="trọng số Quantity; giới hạn: 1 lốc = 1 đơn vị nên lốc 4 chai nhận cước như 1 chai; chai 50 mL = chai 1,75 L",
            expected="Σ = cước đã ghép", observed=f"Σ={fmt(int(s187.alloc))} cent; dòng lốc chịu sai lệch quy cách={fmt(packs.pack_lines)} ({packs.pack_lines/packs.n:.3%})",
            delta=str(int(s187.alloc) - int(s186.alloc)), evidence="evidence/10/E186_alloc_method.md")
    z = q(f"""SELECT 'dollars' w, count(DISTINCT PONumber) FILTER (WHERE wsum=0) po_zero FROM {A}
              UNION ALL SELECT 'quantity', count(DISTINCT PONumber) FILTER (WHERE wsum=0) FROM {B}""")
    unalloc = m[m.status != "chắc chắn"].freight_cents.sum()
    ctx.add("E188", "DONE", input="E186–E187", method="PO tổng trọng số 0 + hóa đơn chưa ghép → sổ cước chưa phân bổ", expected="sổ riêng",
            observed=f"PO trọng số 0: {z.set_index('w').po_zero.to_dict()}; cent chưa phân bổ do hóa đơn treo={int(unalloc)}", delta="0",
            evidence=ctx.save(z.assign(unmatched_invoice_cents=int(unalloc)), "E188_unallocated_ledger.csv"))
    ctx.add("E189", "DONE", input="E186", method="phần dư lớn nhất: mỗi PO cộng 1 cent cho (cước − Σphần nguyên) dòng có phần dư lớn nhất; hòa → row_no nhỏ",
            expected="tất định", observed="quy tắc nằm trong SQL (row_number ORDER BY rem DESC, row_no)", delta="0", evidence="evidence/10/queries.sql")
    chk = q(f"""WITH a AS (SELECT PONumber, sum(freight_alloc_cents) s FROM {A} GROUP BY 1), b AS (SELECT PONumber, sum(freight_alloc_cents) s FROM {B} GROUP BY 1),
                   mm AS (SELECT po, freight_cents FROM read_parquet('{(WORK / 'invoice_map.parquet').as_posix()}') WHERE status='chắc chắn')
                SELECT count(*) n_po, count(*) FILTER (WHERE a.s<>mm.freight_cents) diff_dollars, count(*) FILTER (WHERE b.s<>mm.freight_cents) diff_qty
                FROM mm JOIN a ON a.PONumber=mm.po JOIN b ON b.PONumber=mm.po""", "E190").iloc[0]
    ctx.add("E190", "DONE", input="E186–E187", method="Σ cent dòng = cent cước hóa đơn, từng PO", expected="0 PO lệch",
            observed=f"{chk.n_po} PO; lệch (Dollars)={chk.diff_dollars}, lệch (Quantity)={chk.diff_qty}", delta=str(int(chk.diff_dollars + chk.diff_qty)),
            evidence=ctx.save(chk.to_frame().T, "E190_po_alloc_check.csv"))
    d191 = q(f"""SELECT (SELECT sum(s) FROM (SELECT Store, sum(freight_alloc_cents) s FROM {A} GROUP BY 1)) by_store,
                        (SELECT sum(s) FROM (SELECT Brand, sum(freight_alloc_cents) s FROM {A} GROUP BY 1)) by_brand,
                        (SELECT sum(freight_alloc_cents) FROM {A}) total""", "E191").iloc[0]
    ctx.add("E191", "DONE", input="E186", method="Σ theo Store và theo Brand so tổng phân bổ", expected="bằng",
            observed=f"Store={fmt(int(d191.by_store))}, Brand={fmt(int(d191.by_brand))}, tổng={fmt(int(d191.total))}", delta=str(int(d191.by_store - d191.total) + int(d191.by_brand - d191.total)),
            evidence=ctx.save(d191.to_frame().T, "E191_store_brand_totals.csv"))
    # ---------- E192 / E193 ----------
    rk = q(f"""WITH a AS (SELECT Brand, sum(freight_alloc_cents) fa, sum(cents) c, sum(Quantity) qn FROM {A} GROUP BY 1),
                    b AS (SELECT Brand, sum(freight_alloc_cents) fb FROM {B} GROUP BY 1)
               SELECT Brand, c/100.0 usd, qn, fa/100.0 freight_dollars_w, fb/100.0 freight_qty_w,
                      (c+fa)/100.0/qn landed_unit_dw, (c+fb)/100.0/qn landed_unit_qw FROM a JOIN b USING(Brand)""", "E192")
    rk["rank_dw"] = rk.landed_unit_dw.rank(ascending=False)
    rk["rank_qw"] = rk.landed_unit_qw.rank(ascending=False)
    rho = spearmanr(rk.landed_unit_dw, rk.landed_unit_qw).statistic
    t20 = set(rk.nsmallest(20, "rank_dw").Brand)
    t20b = set(rk.nsmallest(20, "rank_qw").Brand)
    rk["abs_rank_shift"] = (rk.rank_dw - rk.rank_qw).abs()
    ctx.add("E192", "DONE", input="E186–E187", method="xếp hạng chi phí nhập/đv theo Brand dưới 2 trọng số; Spearman, giao top-20, dịch hạng",
            expected="đo độ nhạy", observed=f"Spearman={rho:.4f}; top-20 trùng {len(t20 & t20b)}/20; dịch hạng p90={rk.abs_rank_shift.quantile(.9):.0f}, max={rk.abs_rank_shift.max():.0f}",
            delta="—", evidence=ctx.save(rk.sort_values("abs_rank_shift", ascending=False), "E192_brand_rank_sensitivity.csv"))
    ctx.add("E193", "DONE", input="E186", method="(ΣDollars + Σcước phân bổ theo Dollars)/ΣQuantity theo Brand", expected="1 dòng/SKU",
            observed=f"{len(rk)} Brand; cước làm tăng chi phí/đv trung vị {((rk.landed_unit_dw/(rk.usd/rk.qn))-1).median():.3%}",
            delta="—", evidence="evidence/10/E192_brand_rank_sensitivity.csv")
    pd.DataFrame(rk[["Brand", "usd", "qn", "freight_dollars_w", "landed_unit_dw"]]).to_parquet(WORK / "landed_cost_brand.parquet", index=False)
    # ---------- E194–E197 ----------
    po = pd.read_parquet(WORK / "po_profile.parquet")
    tm = m.merge(po[["PONumber", "PODate", "recv_first", "recv_last", "inv_date", "pay_date", "usd"]].rename(columns={"inv_date": "line_inv_date", "pay_date": "line_pay_date"}),
                 left_on="po", right_on="PONumber", how="left")
    tm["inv_minus_last_recv"] = (tm.inv_date - tm.recv_last).dt.days
    tm["line_inv_minus_last_recv"] = (tm.line_inv_date - tm.recv_last).dt.days
    ctx.add("E194", "DONE", input="E175 + E141", method="InvoiceDate (nguồn: vendor_invoice; đối chiếu: dòng mua) − ngày nhận cuối quan sát",
            expected="đo, ghi nguồn", observed=f"vendor_invoice: <0 ở {int((tm.inv_minus_last_recv<0).sum())} PO, p50={tm.inv_minus_last_recv.median():.0f}; dòng mua: <0 ở {int((tm.line_inv_minus_last_recv<0).sum())}, p50={tm.line_inv_minus_last_recv.median():.0f}",
            delta="—", evidence=ctx.save(tm[["inv_id", "po", "recv_last", "inv_date", "line_inv_date", "inv_minus_last_recv", "line_inv_minus_last_recv"]], "E194_invoice_vs_last_receipt.csv"))
    inv["pay_days"] = (inv.PayDate - inv.InvoiceDate).dt.days
    ctx.add("E195", "DONE", input="vendor_invoice", method="PayDate − InvoiceDate theo hóa đơn", expected="≈35,5",
            observed=f"TB={inv.pay_days.mean():.2f}, p50={inv.pay_days.median():.0f}, min={inv.pay_days.min()}, max={inv.pay_days.max()}",
            delta=f"{inv.pay_days.mean()-35.5:+.2f}", evidence=ctx.save(inv[["row_no", "VendorNumber", "Dollars", "pay_days"]], "E195_pay_days.csv"))
    w = (inv.pay_days * inv.Dollars).sum() / inv.Dollars.sum()
    ctx.add("E196", "DONE", input="E195", method="TB thường vs TB trọng số Dollars", expected="đo",
            observed=f"thường={inv.pay_days.mean():.2f}, trọng số tiền={w:.2f}", delta=f"{w-inv.pay_days.mean():+.2f}", evidence="evidence/10/E195_pay_days.csv")
    late = inv[inv.PayDate > pd.Timestamp("2024-12-31")]
    ctx.add("E197", "DONE", input="vendor_invoice", method="hóa đơn có PayDate > 31/12/2024", expected="tổng phải trả cuối kỳ",
            observed=f"{len(late)} hóa đơn, {late.Dollars.sum():,.2f} USD hàng + {late.Freight.sum():,.2f} USD cước; trong đó xuất HĐ năm 2024: {int((late.InvoiceDate<=pd.Timestamp('2024-12-31')).sum())} ({late[late.InvoiceDate<=pd.Timestamp('2024-12-31')].Dollars.sum():,.2f} USD)",
            delta="—", evidence=ctx.save(late, "E197_payable_2025.csv"))
    # ---------- E198 / E199 ----------
    raw = ctx.con.execute(f"""SELECT count(*) FILTER (WHERE Approval IS NULL), count(*) FILTER (WHERE Approval=''), count(*) FILTER (WHERE trim(Approval)='' AND Approval<>'')
                              FROM read_csv('{(ctx.dir.parent.parent.parent / 'data' / 'raw' / 'vendor_invoice.csv').as_posix()}', all_varchar=true, allow_quoted_nulls=false)""").fetchone()
    ctx.add("E198", "DONE", input="vendor_invoice.csv", method="đọc chuỗi gốc: NULL (ô trống không ngoặc) vs '' vs khoảng trắng", expected="5 169 thiếu",
            observed=f"NULL={raw[0]}, chuỗi rỗng={raw[1]}, khoảng trắng={raw[2]}", delta=str(raw[0] + raw[1] + raw[2] - 5169),
            evidence=ctx.save(pd.DataFrame([{"null": raw[0], "empty": raw[1], "whitespace": raw[2]}]), "E198_approval_missing.csv"))
    inv["has_approver"] = inv.Approval.notna()
    d199 = inv.groupby("has_approver").agg(n=("row_no", "count"), usd_p50=("Dollars", "median"), usd_sum=("Dollars", "sum"),
                                           freight_p50=("Freight", "median"), ratio_p50=("fr_ratio", "median")).reset_index()
    ctx.add("E199", "DONE", input="vendor_invoice", method="phân bố tiền/cước theo có ghi người duyệt (mô tả, không suy ra trạng thái duyệt)",
            expected="so sánh mô tả", observed="; ".join(f"có duyệt={r.has_approver}: n={r.n}, p50 tiền={r.usd_p50:,.0f}, p50 tỷ lệ cước={r.ratio_p50:.4%}" for r in d199.itertuples()),
            delta="—", evidence=ctx.save(d199, "E199_approval_profile.csv"))
    # ---------- E200 ----------
    tm["flag_inv_before_po"] = tm.inv_date < tm.PODate
    tm["flag_inv_before_last_recv"] = tm.inv_minus_last_recv < 0
    tm["flag_pay_before_inv"] = tm.inv_pay < tm.inv_date
    tm["flag_dates_differ_sources"] = (tm.inv_date != tm.line_inv_date) | (tm.inv_pay != tm.line_pay_date)
    tm["flag_unknown_po"] = tm.po.isna()
    tl = tm[["po", "inv_id", "PODate", "recv_first", "recv_last", "inv_date", "line_inv_date", "inv_pay", "line_pay_date",
             "flag_inv_before_po", "flag_inv_before_last_recv", "flag_pay_before_inv", "flag_dates_differ_sources", "flag_unknown_po"]]
    tl.to_parquet(WORK / "po_timeline.parquet", index=False)
    fl = {c: int(tl[c].sum()) for c in tl.columns if c.startswith("flag")}
    ctx.add("E200", "DONE", input="E141, E175", method="1 dòng/PO: đặt, nhận đầu, nhận cuối, hóa đơn (2 nguồn), trả (2 nguồn) + cờ mâu thuẫn/chưa biết",
            expected="5 543 dòng", observed=f"{len(tl)} dòng; PO duy nhất={tl.po.is_unique}; cờ: {fl}", delta=str(len(tl) - 5543),
            evidence=ctx.save(tl, "E200_po_timeline.csv"))
    fig, ax = create_subplots(1, 2, figsize=(13, 4.8))
    ax[0].hist(inv.fr_ratio * 100, bins=60, color=PALETTE["blue_main"], edgecolor="black", lw=0.3)
    ax[0].set_xlabel("cước / tiền hàng (%)")
    ax[0].set_ylabel("số hóa đơn")
    ax[1].hist(inv.pay_days, bins=range(int(inv.pay_days.min()), int(inv.pay_days.max()) + 2), color=PALETTE["teal"], edgecolor="black", lw=0.3)
    ax[1].axvline(inv.pay_days.mean(), color=PALETTE["red_strong"], ls="--", lw=1.6, label=f"TB {inv.pay_days.mean():.1f}")
    ax[1].set_xlabel("PayDate − InvoiceDate (ngày)")
    ax[1].legend()
    ctx.fig(fig, "E182_E195_freight_pay.png", unit="%; ngày", scope="5 543 hóa đơn", source="vendor_invoice.csv")
