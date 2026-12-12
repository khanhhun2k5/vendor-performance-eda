-- Nhóm 04, run R20261213-030201. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E061]
SELECT 'begin' snap, count(*) n, count(InventoryId) non_null, count(DISTINCT InventoryId) dist,
                      count(DISTINCT (Store, Brand)) dist_store_brand FROM begin_inventory
               UNION ALL SELECT 'end', count(*), count(InventoryId), count(DISTINCT InventoryId), count(DISTINCT (Store, Brand)) FROM end_inventory;

-- [E063]
SELECT count(*) n, count(DISTINCT Brand) d FROM purchase_prices;

-- [E064]
SELECT count(*) n, count(DISTINCT PONumber) d FROM vendor_invoice;

-- [E065]
SELECT InventoryId, SalesDate, count(*) n_rows, count(DISTINCT VendorNo) n_vendor, list(row_no ORDER BY row_no) row_nos,
                      list(VendorNo ORDER BY row_no) vendors, sum(SalesQuantity) qty, sum(SalesDollars) usd
               FROM sales GROUP BY InventoryId, SalesDate HAVING count(*)>1 ORDER BY n_rows DESC, InventoryId;

-- [E066]
SELECT count(*) groups FROM (SELECT 1 FROM sales GROUP BY InventoryId, SalesDate, VendorNo HAVING count(*)>1);

-- [E067]
WITH g AS (SELECT PONumber, Store, Brand, ReceivingDate, count(*) n,
                     count(DISTINCT (PurchasePrice, Quantity, Dollars, InventoryId, VendorNumber, PODate, InvoiceDate, PayDate, Description, Size, Classification)) n_distinct_attr,
                     list(row_no ORDER BY row_no) row_nos, list(Quantity ORDER BY row_no) qtys, list(PurchasePrice ORDER BY row_no) prices
               FROM purchases GROUP BY PONumber, Store, Brand, ReceivingDate HAVING count(*)>1)
               SELECT *, CASE WHEN n_distinct_attr=1 THEN 'giống toàn bộ thuộc tính' ELSE 'khác giá/lượng' END kind FROM g ORDER BY n DESC;

-- [E069]
SELECT row_no, PONumber, Store, Brand, Quantity, Dollars FROM purchases USING SAMPLE 25 ROWS (reservoir, 42) ORDER BY row_no;

-- [E070]
SELECT count(*) n, count(DISTINCT (VendorNumber, Brand)) d, count(DISTINCT Brand) brands FROM vendor_sales_summary;

-- [E071]
SELECT n_vendor, n_podate, count(*) n_po FROM (SELECT PONumber, count(DISTINCT VendorNumber) n_vendor, count(DISTINCT PODate) n_podate
               FROM purchases GROUP BY PONumber) GROUP BY ALL ORDER BY ALL;

-- [E072]
SELECT 'begin_inventory' t, count(*) n,
            count(*) FILTER (WHERE NOT regexp_full_match(InventoryId, '[0-9]+_.+_[0-9]+')) bad_pattern,
            count(*) FILTER (WHERE try_cast(regexp_extract(InventoryId, '^([0-9]+)_', 1) AS BIGINT) <> Store) store_mismatch,
            count(*) FILTER (WHERE try_cast(regexp_extract(InventoryId, '_([0-9]+)$', 1) AS BIGINT) <> Brand) brand_mismatch
            FROM begin_inventory;

-- [E072]
SELECT 'end_inventory' t, count(*) n,
            count(*) FILTER (WHERE NOT regexp_full_match(InventoryId, '[0-9]+_.+_[0-9]+')) bad_pattern,
            count(*) FILTER (WHERE try_cast(regexp_extract(InventoryId, '^([0-9]+)_', 1) AS BIGINT) <> Store) store_mismatch,
            count(*) FILTER (WHERE try_cast(regexp_extract(InventoryId, '_([0-9]+)$', 1) AS BIGINT) <> Brand) brand_mismatch
            FROM end_inventory;

-- [E072]
SELECT 'purchases' t, count(*) n,
            count(*) FILTER (WHERE NOT regexp_full_match(InventoryId, '[0-9]+_.+_[0-9]+')) bad_pattern,
            count(*) FILTER (WHERE try_cast(regexp_extract(InventoryId, '^([0-9]+)_', 1) AS BIGINT) <> Store) store_mismatch,
            count(*) FILTER (WHERE try_cast(regexp_extract(InventoryId, '_([0-9]+)$', 1) AS BIGINT) <> Brand) brand_mismatch
            FROM purchases;

-- [E072]
SELECT 'sales' t, count(*) n,
            count(*) FILTER (WHERE NOT regexp_full_match(InventoryId, '[0-9]+_.+_[0-9]+')) bad_pattern,
            count(*) FILTER (WHERE try_cast(regexp_extract(InventoryId, '^([0-9]+)_', 1) AS BIGINT) <> Store) store_mismatch,
            count(*) FILTER (WHERE try_cast(regexp_extract(InventoryId, '_([0-9]+)$', 1) AS BIGINT) <> Brand) brand_mismatch
            FROM sales;

-- [E073]
WITH u AS (SELECT DISTINCT InventoryId, Store, Brand FROM (
                  SELECT InventoryId, Store, Brand FROM begin_inventory UNION ALL SELECT InventoryId, Store, Brand FROM end_inventory
                  UNION ALL SELECT DISTINCT InventoryId, Store, Brand FROM purchases UNION ALL SELECT DISTINCT InventoryId, Store, Brand FROM sales))
               SELECT Store, Brand, count(*) n_ids, list(InventoryId) ids FROM u GROUP BY ALL HAVING count(*)>1 ORDER BY n_ids DESC;

-- [E074]
SELECT 'purchases' src, count(DISTINCT p.Brand) brands, count(*) rows, sum(Dollars) usd FROM purchases p ANTI JOIN purchase_prices USING(Brand)
        UNION ALL SELECT 'sales', count(DISTINCT s.Brand), count(*), sum(SalesDollars) FROM sales s ANTI JOIN purchase_prices USING(Brand)
        UNION ALL SELECT 'begin_inventory', count(DISTINCT b.Brand), count(*), sum(onHand*Price) FROM begin_inventory b ANTI JOIN purchase_prices USING(Brand)
        UNION ALL SELECT 'end_inventory', count(DISTINCT e.Brand), count(*), sum(onHand*Price) FROM end_inventory e ANTI JOIN purchase_prices USING(Brand)
        UNION ALL SELECT 'vendor_sales_summary', count(DISTINCT v.Brand), count(*), sum(TotalSalesDollars) FROM vendor_sales_summary v ANTI JOIN purchase_prices USING(Brand);

-- [E075]
SELECT pp.Brand, pp.Description, pp.VendorNumber, pp.Price FROM purchase_prices pp
               WHERE Brand NOT IN (SELECT Brand FROM purchases) AND Brand NOT IN (SELECT Brand FROM sales)
                 AND Brand NOT IN (SELECT Brand FROM begin_inventory) AND Brand NOT IN (SELECT Brand FROM end_inventory) ORDER BY Brand;

-- [E076]
SELECT DISTINCT VendorNumber FROM vendor_invoice;

-- [E077]
WITH s AS (SELECT VendorNo VendorNumber, Brand, sum(SalesDollars) usd FROM sales GROUP BY ALL),
                    p AS (SELECT VendorNumber, Brand, sum(Dollars) usd FROM purchases GROUP BY ALL)
               SELECT s.*, s.usd / (SELECT sum(usd) FROM s) share FROM s ANTI JOIN p USING(VendorNumber, Brand) ORDER BY usd DESC;

-- [E078]
WITH s AS (SELECT VendorNo VendorNumber, Brand FROM sales GROUP BY ALL),
                    p AS (SELECT VendorNumber, Brand, sum(Dollars) usd FROM purchases GROUP BY ALL)
               SELECT p.*, p.usd / (SELECT sum(usd) FROM p) share FROM p ANTI JOIN s USING(VendorNumber, Brand) ORDER BY usd DESC;

-- [E079]
WITH p AS (SELECT InventoryId, count(*) np FROM purchases GROUP BY 1), s AS (SELECT InventoryId, count(*) ns FROM sales GROUP BY 1)
               SELECT sum(np*ns) join_rows, (SELECT count(*) FROM purchases) p_rows, (SELECT count(*) FROM sales) s_rows,
                      max(np) max_np, max(ns) max_ns FROM p JOIN s USING(InventoryId);
