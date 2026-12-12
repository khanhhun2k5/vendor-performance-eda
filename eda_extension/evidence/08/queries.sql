-- Nhóm 08, run R20261213-031024. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E141]
WITH f AS (SELECT PONumber, min(ReceivingDate) d0 FROM purchases GROUP BY 1)
              SELECT p.PONumber, any_value(VendorNumber) VendorNumber, min(PODate) PODate, count(*) n_lines,
                     count(DISTINCT Store) n_store, count(DISTINCT Brand) n_brand, count(DISTINCT ReceivingDate) n_recv_days,
                     min(ReceivingDate) recv_first, max(ReceivingDate) recv_last, sum(Quantity) qty, sum(round(Dollars*100)::BIGINT) cents,
                     sum(Dollars) usd, count(DISTINCT InvoiceDate) n_invdate, count(DISTINCT PayDate) n_paydate,
                     min(InvoiceDate) inv_date, min(PayDate) pay_date, sum(Quantity) FILTER (WHERE ReceivingDate=f.d0) qty_first_day
              FROM purchases p JOIN f USING(PONumber) GROUP BY p.PONumber;

-- [E144]
SELECT PONumber, ReceivingDate, count(*) n_lines, count(DISTINCT Store) n_store, sum(Quantity) qty, sum(Dollars) usd
               FROM purchases GROUP BY ALL ORDER BY PONumber, ReceivingDate;

-- [E146]
WITH s AS (SELECT PONumber, Store, count(DISTINCT ReceivingDate) nd FROM purchases GROUP BY ALL)
              SELECT PONumber, max(nd) max_days_per_store, count(*) n_store FROM s GROUP BY 1;

-- [E150]
SELECT count(*) n, count(*) FILTER (WHERE date_diff('day', PODate, ReceivingDate) < 0) neg, min(date_diff('day', PODate, ReceivingDate)) mn,
                       avg(date_diff('day', PODate, ReceivingDate)) mean_line, sum(date_diff('day', PODate, ReceivingDate)*Quantity)/sum(Quantity) mean_qty_w,
                       quantile_cont(date_diff('day', PODate, ReceivingDate), 0.5) p50 FROM purchases;

-- [E155]
SELECT (p.PurchasePrice=0) zero_row, count(*) n, count(*) FILTER (WHERE round(p.PurchasePrice*100) <> round(pp.PurchasePrice*100)) n_diff,
                       count(DISTINCT p.Brand) FILTER (WHERE round(p.PurchasePrice*100) <> round(pp.PurchasePrice*100)) brands_diff
                FROM purchases p JOIN purchase_prices pp USING(Brand) GROUP BY 1;

-- [E156]
SELECT VendorNumber, Brand, sum(Dollars)/sum(Quantity) wavg_price, sum(Quantity) qty, sum(Dollars) usd,
                       min(PurchasePrice) FILTER (WHERE PurchasePrice>0) pmin, max(PurchasePrice) pmax FROM purchases GROUP BY ALL;

-- [E157]
SELECT n_levels, count(*) n_groups FROM (SELECT VendorNumber, Brand, date_trunc('month', ReceivingDate) m, count(DISTINCT PurchasePrice) n_levels
                FROM purchases GROUP BY ALL) GROUP BY 1 ORDER BY 1;

-- [E158]
WITH po AS (SELECT PONumber, sum(Dollars) po_usd FROM purchases GROUP BY 1),
                     b AS (SELECT p.*, ntile(4) OVER (ORDER BY po.po_usd) size_q FROM purchases p JOIN po USING(PONumber) WHERE p.PurchasePrice>0),
                     bb AS (SELECT Brand, size_q, sum(Dollars)/sum(Quantity) price, count(*) n FROM b GROUP BY ALL),
                     ref AS (SELECT Brand, sum(Dollars)/sum(Quantity) ref_price FROM b GROUP BY 1)
                SELECT size_q, count(*) n_brand_cells, sum(n) n_lines, median(price/ref_price - 1) median_rel_diff,
                       avg(abs(price/ref_price - 1)) mean_abs_rel_diff FROM bb JOIN ref USING(Brand) GROUP BY 1 ORDER BY 1;

-- [E159]
SELECT Store, strftime(ReceivingDate,'%Y-%m') m, sum(round(Dollars*100)::BIGINT) cents FROM purchases GROUP BY ALL ORDER BY ALL;
