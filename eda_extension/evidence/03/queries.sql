-- Nhóm 03, run R20261213-030033. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E041]
read_csv(..., all_varchar=true, allow_quoted_nulls=false): ô trống không ngoặc = NULL, "" = chuỗi rỗng;

-- [E043]
SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("Price")) nonfinite, min("Price") mn,
                     quantile_cont("Price",0.5) p50, quantile_cont("Price",0.95) p95, quantile_cont("Price",0.99) p99, max("Price") mx
                     FROM begin_inventory WHERE isfinite("Price");

-- [E043]
SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("Price")) nonfinite, min("Price") mn,
                     quantile_cont("Price",0.5) p50, quantile_cont("Price",0.95) p95, quantile_cont("Price",0.99) p99, max("Price") mx
                     FROM end_inventory WHERE isfinite("Price");

-- [E043]
SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("Price")) nonfinite, min("Price") mn,
                     quantile_cont("Price",0.5) p50, quantile_cont("Price",0.95) p95, quantile_cont("Price",0.99) p99, max("Price") mx
                     FROM purchase_prices WHERE isfinite("Price");

-- [E043]
SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("PurchasePrice")) nonfinite, min("PurchasePrice") mn,
                     quantile_cont("PurchasePrice",0.5) p50, quantile_cont("PurchasePrice",0.95) p95, quantile_cont("PurchasePrice",0.99) p99, max("PurchasePrice") mx
                     FROM purchase_prices WHERE isfinite("PurchasePrice");

-- [E043]
SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("PurchasePrice")) nonfinite, min("PurchasePrice") mn,
                     quantile_cont("PurchasePrice",0.5) p50, quantile_cont("PurchasePrice",0.95) p95, quantile_cont("PurchasePrice",0.99) p99, max("PurchasePrice") mx
                     FROM purchases WHERE isfinite("PurchasePrice");

-- [E043]
SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("Dollars")) nonfinite, min("Dollars") mn,
                     quantile_cont("Dollars",0.5) p50, quantile_cont("Dollars",0.95) p95, quantile_cont("Dollars",0.99) p99, max("Dollars") mx
                     FROM purchases WHERE isfinite("Dollars");

-- [E043]
SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("SalesDollars")) nonfinite, min("SalesDollars") mn,
                     quantile_cont("SalesDollars",0.5) p50, quantile_cont("SalesDollars",0.95) p95, quantile_cont("SalesDollars",0.99) p99, max("SalesDollars") mx
                     FROM sales WHERE isfinite("SalesDollars");

-- [E043]
SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("SalesPrice")) nonfinite, min("SalesPrice") mn,
                     quantile_cont("SalesPrice",0.5) p50, quantile_cont("SalesPrice",0.95) p95, quantile_cont("SalesPrice",0.99) p99, max("SalesPrice") mx
                     FROM sales WHERE isfinite("SalesPrice");

-- [E043]
SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("ExciseTax")) nonfinite, min("ExciseTax") mn,
                     quantile_cont("ExciseTax",0.5) p50, quantile_cont("ExciseTax",0.95) p95, quantile_cont("ExciseTax",0.99) p99, max("ExciseTax") mx
                     FROM sales WHERE isfinite("ExciseTax");

-- [E043]
SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("Dollars")) nonfinite, min("Dollars") mn,
                     quantile_cont("Dollars",0.5) p50, quantile_cont("Dollars",0.95) p95, quantile_cont("Dollars",0.99) p99, max("Dollars") mx
                     FROM vendor_invoice WHERE isfinite("Dollars");

-- [E043]
SELECT count(*) n, count(*) FILTER (WHERE NOT isfinite("Freight")) nonfinite, min("Freight") mn,
                     quantile_cont("Freight",0.5) p50, quantile_cont("Freight",0.95) p95, quantile_cont("Freight",0.99) p99, max("Freight") mx
                     FROM vendor_invoice WHERE isfinite("Freight");

-- [E044]
SELECT 'purchases.Quantity' col, count(*) FILTER (WHERE Quantity<=0) non_positive, min(Quantity) mn, max(Quantity) mx FROM purchases
        UNION ALL SELECT 'vendor_invoice.Quantity', count(*) FILTER (WHERE Quantity<=0), min(Quantity), max(Quantity) FROM vendor_invoice
        UNION ALL SELECT 'sales.SalesQuantity', count(*) FILTER (WHERE SalesQuantity<=0), min(SalesQuantity), max(SalesQuantity) FROM sales;

-- [E045]
SELECT 'begin' snap, count(*) FILTER (WHERE onHand<0) neg, count(*) FILTER (WHERE onHand=0) zero, count(*) FILTER (WHERE onHand>0) pos FROM begin_inventory
        UNION ALL SELECT 'end', count(*) FILTER (WHERE onHand<0), count(*) FILTER (WHERE onHand=0), count(*) FILTER (WHERE onHand>0) FROM end_inventory;

-- [E046]
SELECT count(*) FROM begin_inventory WHERE "Price"<0;

-- [E046]
SELECT count(*) FROM end_inventory WHERE "Price"<0;

-- [E046]
SELECT count(*) FROM purchase_prices WHERE "Price"<0;

-- [E046]
SELECT count(*) FROM purchase_prices WHERE "PurchasePrice"<0;

-- [E046]
SELECT count(*) FROM purchases WHERE "PurchasePrice"<0;

-- [E046]
SELECT count(*) FROM purchases WHERE "Dollars"<0;

-- [E046]
SELECT count(*) FROM sales WHERE "SalesDollars"<0;

-- [E046]
SELECT count(*) FROM sales WHERE "SalesPrice"<0;

-- [E046]
SELECT count(*) FROM sales WHERE "ExciseTax"<0;

-- [E046]
SELECT count(*) FROM vendor_invoice WHERE "Dollars"<0;

-- [E046]
SELECT count(*) FROM vendor_invoice WHERE "Freight"<0;

-- [E047]
SELECT row_no, PONumber, Store, Brand, VendorNumber, Quantity, Dollars, ReceivingDate FROM purchases WHERE PurchasePrice=0 ORDER BY row_no;

-- [E048]
SELECT row_no, InventoryId, SalesDate, Brand, SalesQuantity, SalesDollars, ExciseTax FROM sales WHERE SalesPrice=0 ORDER BY row_no;

-- [E049]
SELECT pp.Brand, pp.Description, count(*) sales_rows, sum(s.SalesQuantity) qty, sum(s.SalesDollars) usd
               FROM purchase_prices pp JOIN sales s USING(Brand) WHERE pp.Price=0 AND s.SalesDollars>0 GROUP BY ALL ORDER BY usd DESC;

-- [E050]
SELECT Store, count(*) rows, count(*) FILTER (WHERE Price=0) rows_price0, sum(onHand) onhand,
                      sum(onHand) FILTER (WHERE Price=0) onhand_price0 FROM begin_inventory GROUP BY Store ORDER BY rows_price0 DESC;

-- [E051]
SELECT 'purchase_prices' t, Classification, count(*) n FROM purchase_prices GROUP BY ALL
        UNION ALL SELECT 'purchases', Classification, count(*) FROM purchases GROUP BY ALL
        UNION ALL SELECT 'sales', Classification, count(*) FROM sales GROUP BY ALL ORDER BY 1,2;

-- [E052]
SELECT count(*) FILTER (WHERE Description IS NULL) desc_null,
                      count(*) FILTER (WHERE Size IS NULL) size_null, count(*) FILTER (WHERE Size='Unknown') size_unknown,
                      count(*) FILTER (WHERE Volume IS NULL) vol_null, count(*) FILTER (WHERE Volume='Unknown') vol_unknown,
                      count(*) FILTER (WHERE Volume IS NOT NULL AND try_cast(Volume AS DOUBLE) IS NULL) vol_non_numeric
               FROM purchase_prices;

-- [E052]
SELECT * EXCLUDE(row_no) FROM purchase_prices WHERE Description IS NULL OR Size IS NULL OR Size='Unknown'
                  OR Volume IS NULL OR try_cast(Volume AS DOUBLE) IS NULL;

-- [E053]
SELECT p.row_no, p.PONumber, p.Brand, p.Store, p.Description, p.Quantity, p.Dollars, pp.Size catalog_size, pp.Volume catalog_volume
               FROM purchases p LEFT JOIN purchase_prices pp USING(Brand) WHERE p.Size IS NULL;

-- [E054]
SELECT count(*) FROM begin_inventory WHERE abs("Price"*100 - round("Price"*100)) > 1e-6;

-- [E054]
SELECT count(*) FROM end_inventory WHERE abs("Price"*100 - round("Price"*100)) > 1e-6;

-- [E054]
SELECT count(*) FROM purchase_prices WHERE abs("Price"*100 - round("Price"*100)) > 1e-6;

-- [E054]
SELECT count(*) FROM purchase_prices WHERE abs("PurchasePrice"*100 - round("PurchasePrice"*100)) > 1e-6;

-- [E054]
SELECT count(*) FROM purchases WHERE abs("PurchasePrice"*100 - round("PurchasePrice"*100)) > 1e-6;

-- [E054]
SELECT count(*) FROM purchases WHERE abs("Dollars"*100 - round("Dollars"*100)) > 1e-6;

-- [E054]
SELECT count(*) FROM sales WHERE abs("SalesDollars"*100 - round("SalesDollars"*100)) > 1e-6;

-- [E054]
SELECT count(*) FROM sales WHERE abs("SalesPrice"*100 - round("SalesPrice"*100)) > 1e-6;

-- [E054]
SELECT count(*) FROM sales WHERE abs("ExciseTax"*100 - round("ExciseTax"*100)) > 1e-6;

-- [E054]
SELECT count(*) FROM vendor_invoice WHERE abs("Dollars"*100 - round("Dollars"*100)) > 1e-6;

-- [E054]
SELECT count(*) FROM vendor_invoice WHERE abs("Freight"*100 - round("Freight"*100)) > 1e-6;

-- [E055]
SELECT count(*) n, count(*) FILTER (WHERE round(Dollars*100)::BIGINT <> round(PurchasePrice*Quantity*100)::BIGINT) n_diff,
                      sum(abs(round(Dollars*100)::BIGINT - round(PurchasePrice*Quantity*100)::BIGINT)) abs_cents
               FROM purchases;

-- [E056]
WITH x AS (SELECT round(SalesDollars*100)::BIGINT - round(SalesPrice*SalesQuantity*100)::BIGINT d FROM sales)
               SELECT d diff_cents, count(*) n FROM x WHERE d<>0 GROUP BY d ORDER BY n DESC;

-- [E056]
SELECT row_no, InventoryId, SalesDate, SalesQuantity, SalesPrice, SalesDollars,
                round(SalesDollars*100)::BIGINT - round(SalesPrice*SalesQuantity*100)::BIGINT diff_cents FROM sales
                WHERE round(SalesDollars*100)::BIGINT <> round(SalesPrice*SalesQuantity*100)::BIGINT ORDER BY abs(diff_cents) DESC, row_no;

-- [E057]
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
        UNION ALL SELECT 'vss.ProfitMargin', count(*) FILTER (WHERE isnan(ProfitMargin)), count(*) FILTER (WHERE isinf(ProfitMargin)) FROM vendor_sales_summary;

-- [E058]
WITH f AS (
          SELECT 'purchases' src, (p.PurchasePrice=0) price_err, (p.Size IS NULL OR p.Size='Unknown') size_err,
                 (pp.Brand IS NULL) key_err FROM purchases p LEFT JOIN purchase_prices pp USING(Brand)
          UNION ALL
          SELECT 'sales', (s.SalesPrice=0), (s.Size IS NULL OR s.Size='Unknown'), (pp.Brand IS NULL)
          FROM sales s LEFT JOIN purchase_prices pp USING(Brand))
        SELECT src, price_err, size_err, key_err, count(*) n FROM f WHERE price_err OR size_err OR key_err GROUP BY ALL ORDER BY ALL;
