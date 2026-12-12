"""Nhóm 04 · Khóa và quan hệ (E061–E080)."""
from __future__ import annotations

import linecache

import pandas as pd

from lib.common import RAW, fmt


def run(ctx):
    q, one = ctx.q, ctx.one
    # ---------- E061 / E062 ----------
    d61 = q("""SELECT 'begin' snap, count(*) n, count(InventoryId) non_null, count(DISTINCT InventoryId) dist,
                      count(DISTINCT (Store, Brand)) dist_store_brand FROM begin_inventory
               UNION ALL SELECT 'end', count(*), count(InventoryId), count(DISTINCT InventoryId), count(DISTINCT (Store, Brand)) FROM end_inventory""", "E061")
    ok61 = bool((d61.n == d61.non_null).all() and (d61.n == d61.dist).all())
    ctx.add("E061", "DONE", input="begin/end_inventory", method="count vs count(non-null) vs count(DISTINCT InventoryId)",
            expected="duy nhất, không null", observed="; ".join(f"{r.snap}: n={fmt(r.n)}, khác null={fmt(r.non_null)}, phân biệt={fmt(r.dist)}" for r in d61.itertuples()),
            delta="0" if ok61 else "trùng/null", evidence=ctx.save(d61, "E061_E062_snapshot_keys.csv"))
    ctx.add("E062", "DONE", input="begin/end_inventory", method="count(DISTINCT Store×Brand) so với số dòng và InventoryId",
            expected="= số dòng", observed="; ".join(f"{r.snap}: Store×Brand={fmt(r.dist_store_brand)} / {fmt(r.n)}" for r in d61.itertuples()),
            delta=str(int((d61.n - d61.dist_store_brand).sum())), evidence="evidence/04/E061_E062_snapshot_keys.csv")
    # ---------- E063 / E064 ----------
    b = q("SELECT count(*) n, count(DISTINCT Brand) d FROM purchase_prices", "E063").iloc[0]
    ctx.add("E063", "DONE", input="purchase_prices", method="count vs count(DISTINCT Brand)", expected="12 261 = 12 261",
            observed=f"{fmt(b.n)} dòng, {fmt(b.d)} Brand", delta=str(int(b.n - b.d)), evidence=ctx.save(b.to_frame().T, "E063_brand_unique.csv"))
    v = q("SELECT count(*) n, count(DISTINCT PONumber) d FROM vendor_invoice", "E064").iloc[0]
    ctx.add("E064", "DONE", input="vendor_invoice", method="count vs count(DISTINCT PONumber)", expected="5 543 = 5 543",
            observed=f"{fmt(v.n)} hóa đơn, {fmt(v.d)} PONumber phân biệt (quan hệ với mua kiểm ở nhóm 09)", delta=str(int(v.n - v.d)),
            evidence=ctx.save(v.to_frame().T, "E064_po_unique.csv"))
    # ---------- E065 / E066 ----------
    d65 = q("""SELECT InventoryId, SalesDate, count(*) n_rows, count(DISTINCT VendorNo) n_vendor, list(row_no ORDER BY row_no) row_nos,
                      list(VendorNo ORDER BY row_no) vendors, sum(SalesQuantity) qty, sum(SalesDollars) usd
               FROM sales GROUP BY InventoryId, SalesDate HAVING count(*)>1 ORDER BY n_rows DESC, InventoryId""", "E065")
    ctx.add("E065", "DONE", input="sales", method="GROUP BY InventoryId×SalesDate HAVING count>1",
            expected="khóa duy nhất nếu grain = Store×Brand×ngày", observed=f"{fmt(len(d65))} nhóm trùng, {fmt(int(d65.n_rows.sum()) if len(d65) else 0)} dòng; số dòng tối đa/nhóm={int(d65.n_rows.max()) if len(d65) else 0}",
            delta=str(len(d65)), evidence=ctx.save(d65, "E065_sales_key_dups.csv"))
    d66 = q("""SELECT count(*) groups FROM (SELECT 1 FROM sales GROUP BY InventoryId, SalesDate, VendorNo HAVING count(*)>1)""", "E066")
    ctx.add("E066", "DONE", input="sales", method="thêm VendorNo vào khóa, đếm nhóm còn trùng",
            expected="0", observed=f"nhóm trùng còn lại={int(d66.groups[0])} (trước khi thêm: {len(d65)}; nhóm có >1 NCC: {int((d65.n_vendor>1).sum()) if len(d65) else 0})",
            delta=str(int(d66.groups[0])), evidence=ctx.save(d66, "E066_sales_key_with_vendor.csv"))
    # ---------- E067 / E068 ----------
    d67 = q("""WITH g AS (SELECT PONumber, Store, Brand, ReceivingDate, count(*) n,
                     count(DISTINCT (PurchasePrice, Quantity, Dollars, InventoryId, VendorNumber, PODate, InvoiceDate, PayDate, Description, Size, Classification)) n_distinct_attr,
                     list(row_no ORDER BY row_no) row_nos, list(Quantity ORDER BY row_no) qtys, list(PurchasePrice ORDER BY row_no) prices
               FROM purchases GROUP BY PONumber, Store, Brand, ReceivingDate HAVING count(*)>1)
               SELECT *, CASE WHEN n_distinct_attr=1 THEN 'giống toàn bộ thuộc tính' ELSE 'khác giá/lượng' END kind FROM g ORDER BY n DESC""", "E067")
    ctx.add("E067", "DONE", input="purchases", method="GROUP BY PONumber×Store×Brand×ReceivingDate HAVING count>1",
            expected="khóa duy nhất", observed=f"{fmt(len(d67))} nhóm va chạm, {fmt(int(d67.n.sum()) if len(d67) else 0)} dòng",
            delta=str(len(d67)), evidence=ctx.save(d67, "E067_E068_purchase_key_collisions.csv"))
    kinds = d67.kind.value_counts().to_dict() if len(d67) else {}
    ctx.add("E068", "DONE", input="E067", method="trong nhóm va chạm: đếm tổ hợp thuộc tính phân biệt (1 = trùng toàn bộ)",
            expected="tách hai loại", observed=f"{kinds or 'không có va chạm'}", delta="—", evidence="evidence/04/E067_E068_purchase_key_collisions.csv")
    # ---------- E069 ----------
    samp = q("SELECT row_no, PONumber, Store, Brand, Quantity, Dollars FROM purchases USING SAMPLE 25 ROWS (reservoir, 42) ORDER BY row_no", "E069")
    ok = 0
    recs = []
    path = str(RAW / "purchases.csv")
    for r in samp.itertuples():
        line = linecache.getline(path, int(r.row_no) + 1).rstrip("\n").split(",")
        hit = line[7] == str(r.PONumber) and line[1] == str(r.Store) and line[2] == str(r.Brand) and line[13] == str(r.Quantity)
        ok += hit
        recs.append({"row_no": r.row_no, "file_line": r.row_no + 1, "match": hit})
    uniq = one("SELECT count(*)=count(DISTINCT row_no) FROM purchases")
    ctx.add("E069", "DONE" if ok == len(samp) and uniq else "BLOCKED", input="purchases.csv",
            method="mã truy vết = 'P'+row_no (thứ tự bản ghi trong tệp, không có xuống dòng nhúng — E029); kiểm 25 dòng ngẫu nhiên đọc thẳng từ tệp",
            expected="25/25 khớp, row_no duy nhất", observed=f"{ok}/{len(samp)} khớp dòng tệp; row_no duy nhất={uniq}",
            delta=str(len(samp) - ok), evidence=ctx.save(pd.DataFrame(recs), "E069_trace_id_check.csv"))
    # ---------- E070 / E071 ----------
    d70 = q("SELECT count(*) n, count(DISTINCT (VendorNumber, Brand)) d, count(DISTINCT Brand) brands FROM vendor_sales_summary", "E070").iloc[0]
    ctx.add("E070", "DONE", input="vendor_sales_summary", method="count vs count(DISTINCT VendorNumber×Brand)", expected="10 692",
            observed=f"{fmt(d70.n)} dòng, {fmt(d70.d)} cặp, {fmt(d70.brands)} Brand", delta=str(int(d70.n - d70.d)), evidence=ctx.save(d70.to_frame().T, "E070_vss_key.csv"))
    d71 = q("""SELECT n_vendor, n_podate, count(*) n_po FROM (SELECT PONumber, count(DISTINCT VendorNumber) n_vendor, count(DISTINCT PODate) n_podate
               FROM purchases GROUP BY PONumber) GROUP BY ALL ORDER BY ALL""", "E071")
    ctx.add("E071", "DONE", input="purchases", method="mỗi PONumber: số VendorNumber và PODate phân biệt",
            expected="1 và 1", observed="; ".join(f"NCC={r.n_vendor}, PODate={r.n_podate}: {fmt(r.n_po)} PO" for r in d71.itertuples()),
            delta=str(int(d71[(d71.n_vendor > 1) | (d71.n_podate > 1)].n_po.sum())), evidence=ctx.save(d71, "E071_po_vendor_date.csv"))
    # ---------- E072 ----------
    parts = []
    for t in ("begin_inventory", "end_inventory", "purchases", "sales"):
        parts.append(q(f"""SELECT '{t}' t, count(*) n,
            count(*) FILTER (WHERE NOT regexp_full_match(InventoryId, '[0-9]+_.+_[0-9]+')) bad_pattern,
            count(*) FILTER (WHERE try_cast(regexp_extract(InventoryId, '^([0-9]+)_', 1) AS BIGINT) <> Store) store_mismatch,
            count(*) FILTER (WHERE try_cast(regexp_extract(InventoryId, '_([0-9]+)$', 1) AS BIGINT) <> Brand) brand_mismatch
            FROM {t}""", "E072"))
    d72 = pd.concat(parts)
    ctx.add("E072", "DONE", input="4 bảng có InventoryId", method="regex ^Store_City_Brand$; so phần đầu với Store, phần cuối với Brand",
            expected="0 lệch", observed="; ".join(f"{r.t}: mẫu sai={r.bad_pattern}, Store lệch={r.store_mismatch}, Brand lệch={r.brand_mismatch}" for r in d72.itertuples()),
            delta=str(int(d72[["bad_pattern", "store_mismatch", "brand_mismatch"]].sum().sum())), evidence=ctx.save(d72, "E072_inventoryid_parts.csv"))
    # ---------- E073 ----------
    d73 = q("""WITH u AS (SELECT DISTINCT InventoryId, Store, Brand FROM (
                  SELECT InventoryId, Store, Brand FROM begin_inventory UNION ALL SELECT InventoryId, Store, Brand FROM end_inventory
                  UNION ALL SELECT DISTINCT InventoryId, Store, Brand FROM purchases UNION ALL SELECT DISTINCT InventoryId, Store, Brand FROM sales))
               SELECT Store, Brand, count(*) n_ids, list(InventoryId) ids FROM u GROUP BY ALL HAVING count(*)>1 ORDER BY n_ids DESC""", "E073")
    ctx.add("E073", "DONE", input="4 bảng", method="hợp (InventoryId, Store, Brand) xuyên nguồn; Store×Brand có >1 InventoryId",
            expected="0", observed=f"{fmt(len(d73))} cặp Store×Brand có nhiều InventoryId" + (f"; ví dụ {d73.ids.iloc[0]}" if len(d73) else ""),
            delta=str(len(d73)), evidence=ctx.save(d73, "E073_multi_inventoryid.csv"))
    # ---------- E074 / E075 ----------
    d74 = q("""SELECT 'purchases' src, count(DISTINCT p.Brand) brands, count(*) rows, sum(Dollars) usd FROM purchases p ANTI JOIN purchase_prices USING(Brand)
        UNION ALL SELECT 'sales', count(DISTINCT s.Brand), count(*), sum(SalesDollars) FROM sales s ANTI JOIN purchase_prices USING(Brand)
        UNION ALL SELECT 'begin_inventory', count(DISTINCT b.Brand), count(*), sum(onHand*Price) FROM begin_inventory b ANTI JOIN purchase_prices USING(Brand)
        UNION ALL SELECT 'end_inventory', count(DISTINCT e.Brand), count(*), sum(onHand*Price) FROM end_inventory e ANTI JOIN purchase_prices USING(Brand)
        UNION ALL SELECT 'vendor_sales_summary', count(DISTINCT v.Brand), count(*), sum(TotalSalesDollars) FROM vendor_sales_summary v ANTI JOIN purchase_prices USING(Brand)""", "E074")
    ctx.add("E074", "DONE", input="5 nguồn vs purchase_prices", method="ANTI JOIN theo Brand, cộng tiền bị ảnh hưởng",
            expected="0 Brand mồ côi (§4)", observed="; ".join(f"{r.src}: {r.brands} Brand, {fmt(r.rows)} dòng" for r in d74.itertuples()),
            delta=str(int(d74.brands.sum())), evidence=ctx.save(d74, "E074_orphan_brands.csv"))
    d75 = q("""SELECT pp.Brand, pp.Description, pp.VendorNumber, pp.Price FROM purchase_prices pp
               WHERE Brand NOT IN (SELECT Brand FROM purchases) AND Brand NOT IN (SELECT Brand FROM sales)
                 AND Brand NOT IN (SELECT Brand FROM begin_inventory) AND Brand NOT IN (SELECT Brand FROM end_inventory) ORDER BY Brand""", "E075")
    ctx.add("E075", "DONE", input="purchase_prices", method="Brand danh mục không xuất hiện ở mua, bán, hai ảnh tồn",
            expected="liệt kê", observed=f"{fmt(len(d75))} / 12 261 Brand danh mục không hoạt động ({len(d75)/12261:.1%})",
            delta="—", evidence=ctx.save(d75, "E075_catalog_unused.csv"))
    # ---------- E076 ----------
    vi = set(q("SELECT DISTINCT VendorNumber FROM vendor_invoice", "E076").VendorNumber)
    vp = set(q("SELECT DISTINCT VendorNumber FROM purchases").VendorNumber)
    ctx.add("E076", "DONE", input="vendor_invoice, purchases", method="hiệu tập VendorNumber hai chiều",
            expected="∅", observed=f"|hóa đơn|={len(vi)}, |mua|={len(vp)}, chỉ hóa đơn={sorted(vi-vp)}, chỉ mua={sorted(vp-vi)}",
            delta=str(len(vi ^ vp)), evidence=ctx.save(pd.DataFrame({"only_invoice": [sorted(vi - vp)], "only_purchases": [sorted(vp - vi)]}), "E076_vendor_set_diff.csv"))
    # ---------- E077 / E078 ----------
    d77 = q("""WITH s AS (SELECT VendorNo VendorNumber, Brand, sum(SalesDollars) usd FROM sales GROUP BY ALL),
                    p AS (SELECT VendorNumber, Brand, sum(Dollars) usd FROM purchases GROUP BY ALL)
               SELECT s.*, s.usd / (SELECT sum(usd) FROM s) share FROM s ANTI JOIN p USING(VendorNumber, Brand) ORDER BY usd DESC""", "E077")
    ctx.add("E077", "DONE", input="sales, purchases", method="cặp VendorNo×Brand ở bán, không ở mua; tỷ trọng doanh thu",
            expected="đo", observed=f"{fmt(len(d77))} cặp, doanh thu {d77.usd.sum():,.2f} USD = {d77.share.sum():.4%} tổng",
            delta="—", evidence=ctx.save(d77, "E077_pairs_sales_only.csv"))
    d78 = q("""WITH s AS (SELECT VendorNo VendorNumber, Brand FROM sales GROUP BY ALL),
                    p AS (SELECT VendorNumber, Brand, sum(Dollars) usd FROM purchases GROUP BY ALL)
               SELECT p.*, p.usd / (SELECT sum(usd) FROM p) share FROM p ANTI JOIN s USING(VendorNumber, Brand) ORDER BY usd DESC""", "E078")
    ctx.add("E078", "DONE", input="sales, purchases", method="cặp ở mua, không ở bán; tỷ trọng chi phí",
            expected="đo", observed=f"{fmt(len(d78))} cặp, tiền mua {d78.usd.sum():,.2f} USD = {d78.share.sum():.4%} tổng",
            delta="—", evidence=ctx.save(d78, "E078_pairs_purchase_only.csv"))
    # ---------- E079 ----------
    d79 = q("""WITH p AS (SELECT InventoryId, count(*) np FROM purchases GROUP BY 1), s AS (SELECT InventoryId, count(*) ns FROM sales GROUP BY 1)
               SELECT sum(np*ns) join_rows, (SELECT count(*) FROM purchases) p_rows, (SELECT count(*) FROM sales) s_rows,
                      max(np) max_np, max(ns) max_ns FROM p JOIN s USING(InventoryId)""", "E079").iloc[0]
    ctx.add("E079", "DONE", input="purchases, sales", method="Σ theo InventoryId (số dòng mua × số dòng bán)",
            expected="≫ số dòng nguồn → cấm nối dòng-dòng", observed=f"nối trực tiếp sinh {fmt(int(d79.join_rows))} dòng = {d79.join_rows/d79.s_rows:.1f}× sales, {d79.join_rows/d79.p_rows:.1f}× purchases",
            delta="—", evidence=ctx.save(d79.to_frame().T, "E079_join_explosion.csv"))
    # ---------- E080 ----------
    contracts = pd.DataFrame([
        ("purchases → purchase_prices", "Brand", "N:1", fmt(2372474), "ΣDollars purchases giữ nguyên; 0 dòng mất (E074)"),
        ("sales → purchase_prices", "Brand", "N:1", fmt(12825363), "ΣSalesDollars giữ nguyên"),
        ("begin/end_inventory → purchase_prices", "Brand", "N:1", "206 529 / 224 489", "ΣonHand giữ nguyên"),
        ("purchases ↔ vendor_invoice", "KHÔNG dùng PONumber; ghép theo (VendorNumber, ΣQuantity, Σcent) + PODate gần nhất (nhóm 09)", "PO 1:1 hóa đơn sau phân giải", "5 543 PO", "ΣDollars hóa đơn = ΣDollars PO ghép được; ΣFreight = ghép + treo (E179)"),
        ("purchases ↔ sales", "InventoryId (chỉ sau khi gộp mỗi phía)", "1:1 sau gộp", f"nối dòng sinh {fmt(int(d79.join_rows))} dòng → CẤM", "Σ mỗi phía bảo toàn sau FULL JOIN (E246, E342)"),
        ("inventory begin ↔ end", "InventoryId", "1:1 (FULL)", "hợp 276 389 (E241)", "ΣonHand mỗi ảnh giữ nguyên"),
        ("sales → vendor", "VendorNo = VendorNumber", "N:1", fmt(12825363), "ΣSalesDollars giữ nguyên"),
        ("vendor_sales_summary", "VendorNumber×Brand", "1 dòng/cặp", "10 692", "so lại nhóm 16"),
    ], columns=["quan_he", "khoa", "boi_so", "so_dong", "tong_bao_toan"])
    ctx.add("E080", "DONE", input="E061–E079", method="hợp đồng ghép: khóa, bội số, số dòng, tổng phải bảo toàn",
            expected="mỗi quan hệ 1 hợp đồng", observed=f"{len(contracts)} hợp đồng", delta="0", evidence=ctx.save(contracts, "E080_join_contracts.csv"))
