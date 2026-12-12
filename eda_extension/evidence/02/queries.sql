-- Nhóm 02, run R20261213-025638. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E028]
SELECT 'purchase_prices' t, count(*) FILTER (WHERE regexp_matches(Description, '[^\x00-\x7F]')) non_ascii,
               count(*) FILTER (WHERE regexp_matches(Description, '[&''/#,"]')) special
        FROM purchase_prices
        UNION ALL SELECT 'sales', count(*) FILTER (WHERE regexp_matches(Description, '[^\x00-\x7F]')),
               count(*) FILTER (WHERE regexp_matches(Description, '[&''/#,"]')) FROM (SELECT DISTINCT Description FROM sales)
        UNION ALL SELECT 'purchases', count(*) FILTER (WHERE regexp_matches(Description, '[^\x00-\x7F]')),
               count(*) FILTER (WHERE regexp_matches(Description, '[&''/#,"]')) FROM (SELECT DISTINCT Description FROM purchases);

-- [E028]
SELECT DISTINCT Description FROM purchase_prices
                    WHERE regexp_matches(Description, '[^\x00-\x7F&''"]') LIMIT 20;

-- [E029]
SELECT 'purchase_prices' t, count(*) FILTER (WHERE Description LIKE '%,%') comma, count(*) FILTER (WHERE Description LIKE '%"%') dquote FROM purchase_prices
                   UNION ALL SELECT 'purchases', count(*) FILTER (WHERE Description LIKE '%,%'), count(*) FILTER (WHERE Description LIKE '%"%') FROM purchases
                   UNION ALL SELECT 'sales', count(*) FILTER (WHERE Description LIKE '%,%'), count(*) FILTER (WHERE Description LIKE '%"%') FROM sales
                   UNION ALL SELECT 'begin_inventory', count(*) FILTER (WHERE Description LIKE '%,%'), count(*) FILTER (WHERE Description LIKE '%"%') FROM begin_inventory
                   UNION ALL SELECT 'end_inventory', count(*) FILTER (WHERE Description LIKE '%,%'), count(*) FILTER (WHERE Description LIKE '%"%') FROM end_inventory;

-- [E031]
SELECT sum(round(SalesDollars*100)::BIGINT) FROM sales;

-- [E032]
SELECT strftime(ReceivingDate,'%Y-%m') m, sum(Quantity) q_csv FROM purchases GROUP BY 1;

-- [E033]
SELECT PONumber FROM vendor_invoice;

-- [E034]
SELECT InventoryId, onHand onHand_csv FROM begin_inventory;

-- [E034]
SELECT InventoryId, onHand onHand_csv FROM end_inventory;

-- [E035]
SELECT 'purchase_prices' t, count(*) FILTER (WHERE VendorName<>rtrim(VendorName)) trailing_ws_loaded FROM purchase_prices
                  UNION ALL SELECT 'purchases', count(*) FILTER (WHERE VendorName<>rtrim(VendorName)) FROM purchases;

-- [E038]
SELECT count(*) rows, sum(round(SalesDollars*100)::BIGINT) cents, count(DISTINCT InventoryId) ids, count(DISTINCT Brand) brands FROM sales;
