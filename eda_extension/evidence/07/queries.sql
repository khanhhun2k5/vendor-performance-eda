-- Nhóm 07, run R20261213-030913. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E121]
SELECT count(DISTINCT VendorNo) before_map, count(DISTINCT VendorNo) FILTER (WHERE VendorNo IN (SELECT VendorNumber FROM purchase_prices)) in_catalog,
                       (SELECT count(DISTINCT VendorNumber) FROM (SELECT VendorNo AS VendorNumber FROM sales)) after_map FROM sales;

-- [E122]
SELECT 'purchase_prices' t, count(*) n, count(*) FILTER (WHERE VendorName<>trim(VendorName)) changed_rows,
                         count(DISTINCT VendorName) names_raw, count(DISTINCT trim(VendorName)) names_trim,
                         count(DISTINCT upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g'))) names_norm FROM purchase_prices;

-- [E122]
SELECT 'purchases' t, count(*) n, count(*) FILTER (WHERE VendorName<>trim(VendorName)) changed_rows,
                         count(DISTINCT VendorName) names_raw, count(DISTINCT trim(VendorName)) names_trim,
                         count(DISTINCT upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g'))) names_norm FROM purchases;

-- [E122]
SELECT 'sales' t, count(*) n, count(*) FILTER (WHERE VendorName<>trim(VendorName)) changed_rows,
                         count(DISTINCT VendorName) names_raw, count(DISTINCT trim(VendorName)) names_trim,
                         count(DISTINCT upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g'))) names_norm FROM sales;

-- [E122]
SELECT 'vendor_invoice' t, count(*) n, count(*) FILTER (WHERE VendorName<>trim(VendorName)) changed_rows,
                         count(DISTINCT VendorName) names_raw, count(DISTINCT trim(VendorName)) names_trim,
                         count(DISTINCT upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g'))) names_norm FROM vendor_invoice;

-- [E122]
SELECT 'vendor_sales_summary' t, count(*) n, count(*) FILTER (WHERE VendorName<>trim(VendorName)) changed_rows,
                         count(DISTINCT VendorName) names_raw, count(DISTINCT trim(VendorName)) names_trim,
                         count(DISTINCT upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g'))) names_norm FROM vendor_sales_summary;

-- [E123]
SELECT count(DISTINCT VendorNumber) codes, count(DISTINCT VendorName) names_raw, count(DISTINCT trim(VendorName)) names_trim,
                        count(DISTINCT upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g'))) names_norm, count(DISTINCT (VendorNumber, upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g')))) code_name_pairs
                 FROM purchase_prices;

-- [E124]
WITH u AS (
                   SELECT 'purchases' src, VendorNumber, upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g')) nm, sum(Dollars) usd FROM purchases GROUP BY ALL
                   UNION ALL SELECT 'sales', VendorNo, upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g')), sum(SalesDollars) FROM sales GROUP BY ALL
                   UNION ALL SELECT 'vendor_invoice', VendorNumber, upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g')), sum(Dollars) FROM vendor_invoice GROUP BY ALL
                   UNION ALL SELECT 'catalog', VendorNumber, upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g')), 0 FROM purchase_prices GROUP BY ALL)
                SELECT * FROM u;

-- [E127]
SELECT DISTINCT VendorNumber FROM purchases;

-- [E128]
SELECT Brand, count(DISTINCT VendorNumber) n_vendor, list(DISTINCT VendorNumber) vendors, sum(Dollars) usd FROM purchases
                GROUP BY 1 HAVING count(DISTINCT VendorNumber)>1 ORDER BY usd DESC;

-- [E129]
SELECT s.Brand, s.VendorNo sales_vendor, pp.VendorNumber catalog_vendor, sum(s.SalesDollars) usd FROM sales s JOIN purchase_prices pp USING(Brand)
                WHERE s.VendorNo <> pp.VendorNumber GROUP BY ALL ORDER BY usd DESC;

-- [E130]
WITH mb AS (SELECT Brand FROM purchases GROUP BY 1 HAVING count(DISTINCT VendorNumber)>1)
                SELECT 'purchases' src, Brand, VendorNumber, min(ReceivingDate) first_d, max(ReceivingDate) last_d, sum(Quantity) qty FROM purchases WHERE Brand IN (SELECT Brand FROM mb) GROUP BY ALL
                UNION ALL SELECT 'sales', Brand, VendorNo, min(SalesDate), max(SalesDate), sum(SalesQuantity) FROM sales WHERE Brand IN (SELECT Brand FROM mb) GROUP BY ALL
                ORDER BY Brand, src, first_d;

-- [E131]
SELECT VendorNumber, upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g')) nm, min(ReceivingDate) d0, max(ReceivingDate) d1, sum(Dollars) usd, count(*) n
                 FROM purchases WHERE VendorNumber IN (SELECT VendorNumber FROM purchases GROUP BY 1 HAVING count(DISTINCT upper(regexp_replace(trim(VendorName), '\s+', ' ', 'g')))>1)
                 GROUP BY ALL ORDER BY 1, d0;

-- [E133]
SELECT DISTINCT Store FROM begin_inventory;

-- [E134]
SELECT Store, min(d) first_activity, max(d) last_activity, list(DISTINCT src) srcs FROM (
                   SELECT Store, ReceivingDate d, 'purchases' src FROM purchases UNION ALL SELECT Store, SalesDate, 'sales' FROM sales)
                 WHERE Store NOT IN (SELECT DISTINCT Store FROM begin_inventory) GROUP BY 1;

-- [E135]
WITH u AS (SELECT Store, City FROM begin_inventory UNION ALL SELECT Store, City FROM end_inventory
                           UNION ALL SELECT DISTINCT Store, regexp_extract(InventoryId, '^[0-9]+_(.*)_[0-9]+$', 1) FROM purchases
                           UNION ALL SELECT DISTINCT Store, regexp_extract(InventoryId, '^[0-9]+_(.*)_[0-9]+$', 1) FROM sales)
                SELECT Store, count(DISTINCT City) FILTER (WHERE City IS NOT NULL AND City<>'') n_city, list(DISTINCT City) cities FROM u GROUP BY 1 ORDER BY n_city DESC, Store;

-- [E136]
SELECT Store, count(*) n FROM end_inventory WHERE City IS NULL GROUP BY 1;

-- [E137]
SELECT 'end_inventory' src, count(*) FILTER (WHERE City IS NULL) city_null, count(*) FILTER (WHERE regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)='') id_city_empty,
                       count(*) FILTER (WHERE City IS NOT NULL AND regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)<>City) id_vs_col_diff FROM end_inventory WHERE Store=46
                UNION ALL SELECT 'begin_inventory', count(*) FILTER (WHERE City IS NULL), count(*) FILTER (WHERE regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)=''),
                       count(*) FILTER (WHERE City IS NOT NULL AND regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)<>City) FROM begin_inventory WHERE Store=46
                UNION ALL SELECT 'purchases', NULL, count(*) FILTER (WHERE regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)=''), NULL FROM purchases WHERE Store=46
                UNION ALL SELECT 'sales', NULL, count(*) FILTER (WHERE regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)=''), NULL FROM sales WHERE Store=46;

-- [E139]
WITH sc AS (SELECT DISTINCT Store, City FROM begin_inventory UNION SELECT DISTINCT Store, City FROM end_inventory WHERE City IS NOT NULL)
                SELECT City, count(DISTINCT Store) n_store, list(DISTINCT Store) stores FROM sc GROUP BY 1 HAVING count(DISTINCT Store)>1 ORDER BY 2 DESC;

-- [E140]
SELECT Store, min(d) first_obs, max(d) last_obs, count(DISTINCT d) active_days FROM (
                   SELECT Store, SalesDate d FROM sales UNION ALL SELECT Store, ReceivingDate FROM purchases) GROUP BY 1 ORDER BY first_obs DESC, Store;

-- [E140]
SELECT Store, regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)='' id_city_empty, 'sales' src, min(SalesDate) d0, max(SalesDate) d1, count(*) n
                 FROM sales WHERE Store IN (46,81) GROUP BY ALL
                 UNION ALL SELECT Store, regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)='', 'purchases', min(ReceivingDate), max(ReceivingDate), count(*)
                 FROM purchases WHERE Store IN (46,81) GROUP BY ALL ORDER BY 1,3,2;
