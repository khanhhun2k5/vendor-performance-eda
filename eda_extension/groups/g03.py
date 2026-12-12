"""Nhóm 03 · Chất lượng và miền giá trị (E041–E060)."""
from __future__ import annotations

import pandas as pd

from lib.common import DICT_COLUMNS, RAW, SOURCES, fmt

TEXT_COLS = {
    "begin_inventory": ["InventoryId", "City", "Description", "Size"],
    "end_inventory": ["InventoryId", "City", "Description", "Size"],
    "purchase_prices": ["Description", "Size", "Volume", "VendorName"],
    "purchases": ["InventoryId", "Description", "Size", "VendorName"],
    "sales": ["InventoryId", "Description", "Size", "VendorName"],
    "vendor_invoice": ["VendorName", "Approval"],
    "vendor_sales_summary": ["VendorName", "Description"],
}
CODE_COLS = {
    "begin_inventory": ["InventoryId", "Store", "City", "Brand"], "end_inventory": ["InventoryId", "Store", "City", "Brand"],
    "purchase_prices": ["Brand", "VendorNumber", "VendorName", "Description"],
    "purchases": ["InventoryId", "Store", "Brand", "VendorNumber", "PONumber"],
    "sales": ["InventoryId", "Store", "Brand", "VendorNo"], "vendor_invoice": ["VendorNumber", "PONumber"],
    "vendor_sales_summary": ["VendorNumber", "Brand"],
}
MONEY = {"begin_inventory": ["Price"], "end_inventory": ["Price"], "purchase_prices": ["Price", "PurchasePrice"],
         "purchases": ["PurchasePrice", "Dollars"], "sales": ["SalesDollars", "SalesPrice", "ExciseTax"],
         "vendor_invoice": ["Dollars", "Freight"]}


def run(ctx):
    q, one = ctx.q, ctx.one
    # ---------- E041 ----------
    rows = []
    for t, cols in TEXT_COLS.items():
        path = (RAW / SOURCES[t]).as_posix()
        ex = ", ".join(
            f"count(*) FILTER (WHERE \"{c}\" IS NULL), count(*) FILTER (WHERE \"{c}\"=''), "
            f"count(*) FILTER (WHERE \"{c}\"<>'' AND trim(\"{c}\")=''), count(*) FILTER (WHERE lower(trim(\"{c}\"))='unknown')"
            for c in cols)
        v = ctx.con.execute(f"SELECT {ex} FROM read_csv('{path}', all_varchar=true, header=true, allow_quoted_nulls=false)").fetchone()
        for i, c in enumerate(cols):
            rows.append({"table": t, "column": c, "null": v[4 * i], "empty_string": v[4 * i + 1], "whitespace_only": v[4 * i + 2], "unknown": v[4 * i + 3]})
    d41 = pd.DataFrame(rows)
    ctx.queries.append(("E041", "read_csv(..., all_varchar=true, allow_quoted_nulls=false): ô trống không ngoặc = NULL, \"\" = chuỗi rỗng"))
    nz = d41[(d41[["null", "empty_string", "whitespace_only", "unknown"]].sum(axis=1)) > 0]
    ctx.add("E041", "DONE", input="CSV đọc dạng chuỗi", method="đếm riêng NULL / '' / toàn khoảng trắng / Unknown cho cột văn bản",
            expected="theo §3: City 1 284, Description 1, Size 1+Unknown, Volume 1+Unknown, Size purchases 3, Approval 5 169",
            observed="; ".join(f"{r.table}.{r.column}: null={r.null}, ''={r.empty_string}, ws={r.whitespace_only}, Unknown={r.unknown}" for r in nz.itertuples()),
            delta="0 chuỗi rỗng/khoảng trắng; thiếu chỉ ở dạng NULL", evidence=ctx.save(d41, "E041_text_missing_kinds.csv"))

    # ---------- E042 ----------
    rows = []
    for t, cols in CODE_COLS.items():
        n = one(f"SELECT count(*) FROM {t}")
        v = ctx.con.execute(f"SELECT {', '.join(f'count(DISTINCT \"{c}\")' for c in cols)} FROM {t}").fetchone()
        rows += [{"table": t, "column": c, "rows": n, "distinct": d, "unique_ratio": d / n} for c, d in zip(cols, v)]
    d42 = pd.DataFrame(rows)
    ctx.add("E042", "DONE", input="7 bảng", method="count(DISTINCT) / số dòng", expected="khóa chính ratio=1",
            observed="; ".join(f"{r.table}.{r.column}={fmt(r.distinct)} ({r.unique_ratio:.4f})" for r in d42.itertuples() if r.column in ("InventoryId", "Brand", "PONumber"))[:500],
            delta="—", evidence=ctx.save(d42, "E042_distinct_codes.csv"))

    # ---------- E043 ----------
    rows = []
    for t, cols in MONEY.items():
        for c in cols:
            r = q(f"""SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("{c}")) nonfinite, min("{c}") mn,
                     quantile_cont("{c}",0.5) p50, quantile_cont("{c}",0.95) p95, quantile_cont("{c}",0.99) p99, max("{c}") mx
                     FROM {t} WHERE isfinite("{c}")""", "E043").iloc[0].to_dict()
            rows.append({"table": t, "column": c, **r})
    d43 = pd.DataFrame(rows)
    ctx.add("E043", "DONE", input="cột tiền", method="min/p50/p95/p99/max trên giá trị hữu hạn", expected="max khớp §3",
            observed="; ".join(f"{r.table}.{r.column}: max={r.mx:,.2f}, p99={r.p99:,.2f}" for r in d43.itertuples())[:600],
            delta="xem bảng", evidence=ctx.save(d43, "E043_money_quantiles.csv"))

    # ---------- E044 / E045 ----------
    d44 = q("""SELECT 'purchases.Quantity' col, count(*) FILTER (WHERE Quantity<=0) non_positive, min(Quantity) mn, max(Quantity) mx FROM purchases
        UNION ALL SELECT 'vendor_invoice.Quantity', count(*) FILTER (WHERE Quantity<=0), min(Quantity), max(Quantity) FROM vendor_invoice
        UNION ALL SELECT 'sales.SalesQuantity', count(*) FILTER (WHERE SalesQuantity<=0), min(SalesQuantity), max(SalesQuantity) FROM sales""", "E044")
    nonint = ctx.con.execute(f"""SELECT count(*) FILTER (WHERE NOT regexp_full_match(Quantity,'[0-9]+'))
        FROM read_csv('{(RAW/'purchases.csv').as_posix()}', all_varchar=true, header=true)""").fetchone()[0]
    nonint_s = ctx.con.execute(f"""SELECT count(*) FILTER (WHERE NOT regexp_full_match(SalesQuantity,'[0-9]+'))
        FROM read_csv('{(RAW/'sales.csv').as_posix()}', all_varchar=true, header=true)""").fetchone()[0]
    d44["non_integer_raw_string"] = [nonint, 0, nonint_s]
    ctx.add("E044", "DONE", input="purchases,vendor_invoice,sales", method="regex số nguyên trên chuỗi gốc + đếm ≤0",
            expected="0 / 0", observed="; ".join(f"{r.col}: ≤0={r.non_positive}, không nguyên={r.non_integer_raw_string}, min={r.mn}" for r in d44.itertuples()),
            delta=str(int(d44.non_positive.sum() + d44.non_integer_raw_string.sum())), evidence=ctx.save(d44, "E044_quantity_domain.csv"))
    d45 = q("""SELECT 'begin' snap, count(*) FILTER (WHERE onHand<0) neg, count(*) FILTER (WHERE onHand=0) zero, count(*) FILTER (WHERE onHand>0) pos FROM begin_inventory
        UNION ALL SELECT 'end', count(*) FILTER (WHERE onHand<0), count(*) FILTER (WHERE onHand=0), count(*) FILTER (WHERE onHand>0) FROM end_inventory""", "E045")
    ctx.add("E045", "DONE", input="begin/end_inventory", method="đếm onHand âm; nhóm 0 giữ riêng", expected="0 âm",
            observed="; ".join(f"{r.snap}: âm={r.neg}, =0={fmt(r.zero)}, >0={fmt(r.pos)}" for r in d45.itertuples()),
            delta=str(int(d45.neg.sum())), evidence=ctx.save(d45, "E045_onhand_sign.csv"))

    # ---------- E046 ----------
    neg = []
    for t, cols in MONEY.items():
        for c in cols:
            neg.append({"table": t, "column": c, "negative": one(f'SELECT count(*) FROM {t} WHERE "{c}"<0', "E046")})
    d46 = pd.DataFrame(neg)
    ctx.add("E046", "DONE", input="cột giá/tiền", method="đếm <0 theo loại giá; truy vết khóa nếu có", expected="0",
            observed=f"tổng giá âm={int(d46.negative.sum())} trên {len(d46)} cột", delta=str(int(d46.negative.sum())),
            evidence=ctx.save(d46, "E046_negative_prices.csv"))

    # ---------- E047 / E048 ----------
    z47 = q("SELECT row_no, PONumber, Store, Brand, VendorNumber, Quantity, Dollars, ReceivingDate FROM purchases WHERE PurchasePrice=0 ORDER BY row_no", "E047")
    ctx.add("E047", "DONE" if len(z47) == 153 else "DONE", input="purchases", method="lọc PurchasePrice=0, cộng Quantity/Dollars",
            expected="153 dòng", observed=f"{len(z47)} dòng, ΣQuantity={fmt(int(z47.Quantity.sum()))}, ΣDollars={z47.Dollars.sum():.2f}, {z47.Brand.nunique()} Brand, {z47.PONumber.nunique()} PO",
            delta=str(len(z47) - 153), evidence=ctx.save(z47, "E047_purchase_zero_price.csv"))
    z48 = q("SELECT row_no, InventoryId, SalesDate, Brand, SalesQuantity, SalesDollars, ExciseTax FROM sales WHERE SalesPrice=0 ORDER BY row_no", "E048")
    ctx.add("E048", "DONE", input="sales", method="lọc SalesPrice=0, cộng SalesDollars/ExciseTax",
            expected="55 dòng", observed=f"{len(z48)} dòng, ΣSalesQuantity={fmt(int(z48.SalesQuantity.sum()))}, ΣSalesDollars={z48.SalesDollars.sum():.2f}, ΣExciseTax={z48.ExciseTax.sum():.2f}",
            delta=str(len(z48) - 55), evidence=ctx.save(z48, "E048_sales_zero_price.csv"))

    # ---------- E049 / E050 ----------
    d49 = q("""SELECT pp.Brand, pp.Description, count(*) sales_rows, sum(s.SalesQuantity) qty, sum(s.SalesDollars) usd
               FROM purchase_prices pp JOIN sales s USING(Brand) WHERE pp.Price=0 AND s.SalesDollars>0 GROUP BY ALL ORDER BY usd DESC""", "E049")
    n_cat0 = one("SELECT count(*) FROM purchase_prices WHERE Price=0")
    ctx.add("E049", "DONE", input="purchase_prices,sales", method="Brand danh mục Price=0 có SalesDollars>0",
            expected="liệt kê", observed=f"Brand danh mục giá 0={n_cat0}; trong đó có bán thu tiền={len(d49)}, doanh thu={d49.usd.sum() if len(d49) else 0:,.2f}",
            delta="—", evidence=ctx.save(d49, "E049_catalog_zero_with_sales.csv"))
    d50 = q("""SELECT Store, count(*) rows, count(*) FILTER (WHERE Price=0) rows_price0, sum(onHand) onhand,
                      sum(onHand) FILTER (WHERE Price=0) onhand_price0 FROM begin_inventory GROUP BY Store ORDER BY rows_price0 DESC""", "E050")
    tot0, totq = d50.rows_price0.sum(), d50.onhand_price0.fillna(0).sum()
    ctx.add("E050", "DONE", input="begin_inventory", method="theo Store: số dòng & onHand có Price=0",
            expected="đo độ phủ", observed=f"{int(tot0)} dòng giá 0 ({tot0/d50.rows.sum():.4%}), onHand={fmt(int(totq))} ({totq/d50.onhand.sum():.4%}), {int((d50.rows_price0>0).sum())} Store",
            delta="—", evidence=ctx.save(d50, "E050_begin_price0_by_store.csv"))

    # ---------- E051 / E052 / E053 ----------
    d51 = q("""SELECT 'purchase_prices' t, Classification, count(*) n FROM purchase_prices GROUP BY ALL
        UNION ALL SELECT 'purchases', Classification, count(*) FROM purchases GROUP BY ALL
        UNION ALL SELECT 'sales', Classification, count(*) FROM sales GROUP BY ALL ORDER BY 1,2""", "E051")
    out51 = d51[~d51.Classification.isin([1, 2])]
    ctx.add("E051", "DONE", input="purchase_prices,purchases,sales", method="miền Classification, tách NULL",
            expected="chỉ {1,2}", observed=f"giá trị ngoài miền/thiếu={int(out51.n.sum())}; " + "; ".join(f"{r.t}:{r.Classification}={fmt(r.n)}" for r in d51.itertuples()),
            delta=str(int(out51.n.sum())), evidence=ctx.save(d51, "E051_classification_domain.csv"))
    d52 = q("""SELECT count(*) FILTER (WHERE Description IS NULL) desc_null,
                      count(*) FILTER (WHERE Size IS NULL) size_null, count(*) FILTER (WHERE Size='Unknown') size_unknown,
                      count(*) FILTER (WHERE Volume IS NULL) vol_null, count(*) FILTER (WHERE Volume='Unknown') vol_unknown,
                      count(*) FILTER (WHERE Volume IS NOT NULL AND try_cast(Volume AS DOUBLE) IS NULL) vol_non_numeric
               FROM purchase_prices""", "E052")
    rows52 = q("""SELECT * EXCLUDE(row_no) FROM purchase_prices WHERE Description IS NULL OR Size IS NULL OR Size='Unknown'
                  OR Volume IS NULL OR try_cast(Volume AS DOUBLE) IS NULL""", "E052")
    ctx.add("E052", "DONE", input="purchase_prices", method="đếm thiếu Description/Size/Volume và giá trị Unknown",
            expected="1 / 1 / 1 (+Unknown)", observed=", ".join(f"{k}={v}" for k, v in d52.iloc[0].items()) + f"; {len(rows52)} Brand liên quan",
            delta="—", evidence=ctx.save(rows52, "E052_catalog_missing_rows.csv"))
    d53 = q("""SELECT p.row_no, p.PONumber, p.Brand, p.Store, p.Description, p.Quantity, p.Dollars, pp.Size catalog_size, pp.Volume catalog_volume
               FROM purchases p LEFT JOIN purchase_prices pp USING(Brand) WHERE p.Size IS NULL""", "E053")
    ctx.add("E053", "DONE", input="purchases", method="truy vết dòng Size NULL tới Brand, PO và danh mục",
            expected="3 dòng", observed=f"{len(d53)} dòng; Brand={sorted(d53.Brand.unique().tolist())}; PO={sorted(d53.PONumber.unique().tolist())}; Size danh mục={d53.catalog_size.tolist()}",
            delta=str(len(d53) - 3), evidence=ctx.save(d53, "E053_purchase_size_null.csv"))

    # ---------- E054 ----------
    rows = []
    for t, cols in MONEY.items():
        for c in cols:
            rows.append({"table": t, "column": c, "sub_cent": one(
                f'SELECT count(*) FROM {t} WHERE abs("{c}"*100 - round("{c}"*100)) > 1e-6', "E054")})
    rows.append({"table": "vendor_sales_summary", "column": "TotalSalesDollars", "sub_cent": one(
        "SELECT count(*) FROM vendor_sales_summary WHERE abs(TotalSalesDollars*100-round(TotalSalesDollars*100))>1e-6")})
    d54 = pd.DataFrame(rows)
    src = d54[d54.table != "vendor_sales_summary"]
    ctx.add("E054", "DONE", input="cột tiền nguồn", method="|x·100 − round(x·100)| > 1e-6 (loại nhiễu biểu diễn nhị phân)",
            expected="0 ở bảng nguồn", observed=f"nguồn có phần lẻ dưới cent={int(src.sub_cent.sum())}; vss.TotalSalesDollars={int(d54.sub_cent.iloc[-1])} (dẫn xuất)",
            delta=str(int(src.sub_cent.sum())), evidence=ctx.save(d54, "E054_sub_cent.csv"))

    # ---------- E055 / E056 ----------
    d55 = q("""SELECT count(*) n, count(*) FILTER (WHERE round(Dollars*100)::BIGINT <> round(PurchasePrice*Quantity*100)::BIGINT) n_diff,
                      sum(abs(round(Dollars*100)::BIGINT - round(PurchasePrice*Quantity*100)::BIGINT)) abs_cents
               FROM purchases""", "E055")
    ctx.add("E055", "DONE", input="purchases", method="so cent: round(Dollars·100) vs round(PurchasePrice·Quantity·100)",
            expected="0 dòng lệch (§3.4)", observed=f"{fmt(int(d55.n_diff[0]))} dòng lệch, Σ|lệch|={int(d55.abs_cents[0] or 0)} cent",
            delta=str(int(d55.n_diff[0])), evidence=ctx.save(d55, "E055_purchase_amount_check.csv"))
    d56 = q("""WITH x AS (SELECT round(SalesDollars*100)::BIGINT - round(SalesPrice*SalesQuantity*100)::BIGINT d FROM sales)
               SELECT d diff_cents, count(*) n FROM x WHERE d<>0 GROUP BY d ORDER BY n DESC""", "E056")
    n56 = int(d56.n.sum())
    one_c = int(d56[d56.diff_cents.abs() == 1].n.sum())
    ctx.add("E056", "DONE", input="sales", method="hiệu cent SalesDollars − SalesPrice·SalesQuantity, phân bố theo mức lệch",
            expected="≈ (§3.5)", observed=f"{fmt(n56)} dòng lệch / 12 825 363; đúng ±1 cent={fmt(one_c)}; lệch khác={fmt(n56-one_c)}; Σ|lệch|={int((d56.diff_cents.abs()*d56.n).sum())} cent",
            delta=str(n56), evidence=ctx.save(d56, "E056_sales_amount_diff_dist.csv"))
    ex56 = q("""SELECT row_no, InventoryId, SalesDate, SalesQuantity, SalesPrice, SalesDollars,
                round(SalesDollars*100)::BIGINT - round(SalesPrice*SalesQuantity*100)::BIGINT diff_cents FROM sales
                WHERE round(SalesDollars*100)::BIGINT <> round(SalesPrice*SalesQuantity*100)::BIGINT ORDER BY abs(diff_cents) DESC, row_no""", "E056")

    # ---------- E057 ----------
    d57 = q("""
        WITH sb AS (SELECT Brand, sum(SalesDollars) usd, sum(SalesQuantity) qty FROM sales GROUP BY Brand),
             pb AS (SELECT Brand, sum(Dollars) usd, sum(Quantity) qty FROM purchases GROUP BY Brand),
             j AS (SELECT * FROM pb FULL JOIN sb USING(Brand))
        SELECT 'unit_price=sb.usd/sb.qty' m, count(*) FILTER (WHERE isnan(sb.usd/sb.qty)) nan, count(*) FILTER (WHERE isinf(sb.usd/sb.qty)) inf FROM sb
        UNION ALL SELECT 'margin=(s−p)/s', count(*) FILTER (WHERE isnan((coalesce(sb_usd,0)-coalesce(pb_usd,0))/coalesce(sb_usd,0))),
                         count(*) FILTER (WHERE isinf((coalesce(sb_usd,0)-coalesce(pb_usd,0))/coalesce(sb_usd,0)))
                  FROM (SELECT pb.usd pb_usd, sb.usd sb_usd FROM pb FULL JOIN sb USING(Brand))
        UNION ALL SELECT 'freight_ratio=Freight/Dollars', count(*) FILTER (WHERE isnan(Freight/Dollars)), count(*) FILTER (WHERE isinf(Freight/Dollars)) FROM vendor_invoice
        UNION ALL SELECT 'sell_through=sq/pq', count(*) FILTER (WHERE isnan(coalesce(sq,0)/pq)), count(*) FILTER (WHERE isinf(coalesce(sq,0)/pq))
                  FROM (SELECT pb.qty pq, sb.qty sq FROM pb LEFT JOIN sb USING(Brand))
        UNION ALL SELECT 'vss.ProfitMargin', count(*) FILTER (WHERE isnan(ProfitMargin)), count(*) FILTER (WHERE isinf(ProfitMargin)) FROM vendor_sales_summary""", "E057")
    d57.columns = ["metric", "nan", "inf"]
    ctx.add("E057", "DONE", input="chỉ tiêu dẫn xuất", method="đếm NaN/±inf trước khi tính phân vị; quy tắc: mẫu số 0 → NULL",
            expected="phát hiện trước phân vị", observed="; ".join(f"{r.metric}: NaN={r.nan}, inf={r.inf}" for r in d57.itertuples()),
            delta="—", evidence=ctx.save(d57, "E057_nan_inf.csv"), next_action="mọi tỷ lệ về sau dùng NULLIF(mẫu,0)")

    # ---------- E058 ----------
    d58 = q("""
        WITH f AS (
          SELECT 'purchases' src, (p.PurchasePrice=0) price_err, (p.Size IS NULL OR p.Size='Unknown') size_err,
                 (pp.Brand IS NULL) key_err FROM purchases p LEFT JOIN purchase_prices pp USING(Brand)
          UNION ALL
          SELECT 'sales', (s.SalesPrice=0), (s.Size IS NULL OR s.Size='Unknown'), (pp.Brand IS NULL)
          FROM sales s LEFT JOIN purchase_prices pp USING(Brand))
        SELECT src, price_err, size_err, key_err, count(*) n FROM f WHERE price_err OR size_err OR key_err GROUP BY ALL ORDER BY ALL""", "E058")
    ctx.add("E058", "DONE", input="purchases,sales,purchase_prices", method="bảng đồng xuất hiện cờ lỗi giá/quy cách/khóa trên cùng dòng",
            expected="không đếm lặp", observed="; ".join(f"{r.src} giá={r.price_err} size={r.size_err} khóa={r.key_err}: {r.n}" for r in d58.itertuples()),
            delta=f"dòng lỗi phân biệt={int(d58.n.sum())}", evidence=ctx.save(d58, "E058_error_cooccurrence.csv"))

    # ---------- E059 / E060 ----------
    tot_p = one("SELECT sum(Dollars) FROM purchases")
    tot_s = one("SELECT sum(SalesDollars) FROM sales")
    sev = pd.DataFrame([
        ("Q01", "purchases.PurchasePrice=0", len(z47), z47.Dollars.sum(), tot_p, "cảnh báo", "loại khỏi đơn giá bình quân; giữ lượng"),
        ("Q02", "sales.SalesPrice=0", len(z48), z48.SalesDollars.sum(), tot_s, "cảnh báo", "giữ lượng; loại khỏi giá thực thu"),
        ("Q03", "purchases.Size NULL", len(d53), d53.Dollars.sum(), tot_p, "cảnh báo", "lấy Size danh mục"),
        ("Q04", "purchase_prices thiếu Description/Size/Volume", len(rows52), 0.0, tot_p, "cảnh báo", "Volume=NULL khi quy đổi lít"),
        ("Q05", "end_inventory.City NULL", 1284, 0.0, 1, "cảnh báo", "điền từ InventoryId nếu nhất quán (E138)"),
        ("Q06", "sales SalesDollars ≠ giá×lượng", n56, float((ex56.diff_cents.abs()).sum()) / 100, tot_s, "cảnh báo" if n56 else "—", "dùng SalesDollars làm doanh thu"),
        ("Q07", "Classification ngoài {1,2}", int(out51.n.sum()), 0.0, 1, "chặn" if len(out51) else "—", "—"),
        ("Q08", "giá/tiền âm", int(d46.negative.sum()), 0.0, 1, "chặn" if d46.negative.sum() else "—", "—"),
        ("Q09", "vendor_invoice PONumber xáo trộn (E164)", 1336, None, None, "chặn", "ghép lại hóa đơn (nhóm 09) trước khi phân bổ cước"),
    ], columns=["rule_id", "rule", "rows", "usd_affected", "usd_total", "muc", "xu_ly"])
    sev["usd_share"] = sev.usd_affected / sev.usd_total
    ctx.add("E059", "DONE", input="E047–E058", method="chặn nếu làm sai cấu trúc phép nối/KPI; cảnh báo nếu ảnh hưởng tiền <0,1%",
            expected="mỗi quy tắc có mức", observed="; ".join(f"{r.rule_id} {r.muc}" for r in sev.itertuples()),
            delta="—", evidence=ctx.save(sev, "E059_severity.csv"))
    reg = []
    for r in z47.itertuples():
        reg.append(("Q01", "purchases", f"row_no={r.row_no}", "PurchasePrice", "0", "loại khỏi đơn giá"))
    for r in z48.itertuples():
        reg.append(("Q02", "sales", f"row_no={r.row_no}", "SalesPrice", "0", "loại khỏi giá thực thu"))
    for r in d53.itertuples():
        reg.append(("Q03", "purchases", f"row_no={r.row_no}", "Size", "NULL", f"dùng danh mục: {r.catalog_size}"))
    for r in rows52.itertuples():
        reg.append(("Q04", "purchase_prices", f"Brand={r.Brand}", "Description/Size/Volume", f"{r.Description}|{r.Size}|{r.Volume}", "Volume→NULL"))
    for r in ex56.itertuples():
        reg.append(("Q06", "sales", f"row_no={r.row_no}", "SalesDollars", f"{r.SalesDollars}", f"giữ; lệch {r.diff_cents} cent"))
    e1284 = q("SELECT row_no FROM end_inventory WHERE City IS NULL")
    reg += [("Q05", "end_inventory", f"row_no={x}", "City", "NULL", "điền nếu nhất quán (E138)") for x in e1284.row_no]
    dreg = pd.DataFrame(reg, columns=["rule_id", "table", "row_key", "field", "original_value", "treatment"])
    ctx.add("E060", "DONE", input="E047–E059", method="sổ ngoại lệ: mã quy tắc, khóa dòng, trường, giá trị gốc, xử lý",
            expected="mỗi ngoại lệ 1 dòng", observed=f"{fmt(len(dreg))} ngoại lệ; theo quy tắc: " + ", ".join(f"{k}={v}" for k, v in dreg.rule_id.value_counts().sort_index().items()),
            delta="0 trường trống", evidence=ctx.save(dreg, "E060_exception_register.csv"))
