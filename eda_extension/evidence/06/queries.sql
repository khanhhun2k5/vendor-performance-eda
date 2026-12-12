-- Nhóm 06, run R20261213-030721. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E101]
SELECT 'catalog' src, Brand, Size, 1 n_rows, 0 qty FROM purchase_prices
UNION ALL SELECT 'begin', Brand, Size, count(*), sum(onHand) FROM begin_inventory GROUP BY ALL
UNION ALL SELECT 'end', Brand, Size, count(*), sum(onHand) FROM end_inventory GROUP BY ALL
UNION ALL SELECT 'purchases', Brand, Size, count(*), sum(Quantity) FROM purchases GROUP BY ALL
UNION ALL SELECT 'sales', Brand, Size, count(*), sum(SalesQuantity) FROM sales GROUP BY ALL;

-- [E104]
SELECT 'catalog' src, Volume::VARCHAR vol, count(*) n FROM purchase_prices WHERE Size='Liter' GROUP BY ALL
                UNION ALL SELECT 'sales', Volume::VARCHAR, count(*) FROM sales WHERE Size='Liter' GROUP BY ALL ORDER BY 1,3 DESC;

-- [E105]
SELECT s.Brand, any_value(s.Description) descr, any_value(s.Volume) sales_volume, any_value(pp.Volume) cat_volume, any_value(pp.Price) cat_price,
                       sum(s.SalesDollars)/sum(s.SalesQuantity) realized_unit_price, sum(s.SalesQuantity) qty
                FROM sales s JOIN purchase_prices pp USING(Brand) WHERE s.Size='187mL 4 Pk' GROUP BY s.Brand ORDER BY qty DESC;

-- [E107]
SELECT Brand, Volume raw, try_cast(Volume AS DOUBLE) vol_num,
                       CASE WHEN Volume IS NULL THEN 'NULL ở nguồn' WHEN try_cast(Volume AS DOUBLE) IS NULL THEN 'chuỗi '||Volume END reason, Size, Description
                FROM purchase_prices WHERE try_cast(Volume AS DOUBLE) IS NULL;

-- [E108]
SELECT Brand, Size, Volume, Description FROM purchase_prices
                WHERE try_cast(Volume AS DOUBLE) IS NOT NULL AND (try_cast(Volume AS DOUBLE)<20 OR try_cast(Volume AS DOUBLE)>20000);

-- [E109]
SELECT s.Brand, s.Volume sales_vol, try_cast(pp.Volume AS DOUBLE) cat_vol, sum(s.SalesQuantity) qty, count(*) n_rows
                FROM sales s JOIN purchase_prices pp USING(Brand) GROUP BY ALL
                HAVING cat_vol IS NULL OR sales_vol <> cat_vol ORDER BY qty DESC;

-- [E114]
SELECT b.row_no, b.Brand, b.Description begin_desc, pp.Description catalog_desc FROM begin_inventory b JOIN purchase_prices pp USING(Brand)
                WHERE b.Description IS DISTINCT FROM pp.Description;

-- [E115]
SELECT Description, count(*) n_brand, count(DISTINCT Volume) n_vol, list(Brand ORDER BY Brand) brands, list(Volume ORDER BY Brand) vols
                FROM purchase_prices WHERE Description IS NOT NULL GROUP BY 1 HAVING count(*)>1 ORDER BY n_brand DESC;

-- [E116]
SELECT Classification, count(*) n_brand, median(Price) p50_price, median(try_cast(Volume AS DOUBLE)) p50_vol,
                       count(*) FILTER (WHERE Size='750mL')::DOUBLE/count(*) share_750, count(*) FILTER (WHERE Size IN ('50mL','1.75L','375mL'))::DOUBLE/count(*) share_spirit_sizes,
                       count(*) FILTER (WHERE Size IN ('1.5L','3L','5L'))::DOUBLE/count(*) share_wine_sizes FROM purchase_prices GROUP BY 1 ORDER BY 1;

-- [E117]
WITH u AS (SELECT 'catalog' src, Brand, Classification FROM purchase_prices
                           UNION ALL SELECT DISTINCT 'purchases', Brand, Classification FROM purchases
                           UNION ALL SELECT DISTINCT 'sales', Brand, Classification FROM sales)
                SELECT Brand, count(DISTINCT Classification) n_class, list(src||':'||Classification) detail FROM u GROUP BY 1 HAVING count(DISTINCT Classification)>1;

-- [E118]
SELECT Classification, sum(ExciseTax)/sum(SalesQuantity*Volume/1000) tax_per_liter, sum(SalesDollars)/sum(SalesQuantity*Volume/1000) usd_per_liter
                FROM sales GROUP BY 1 ORDER BY 1;

-- [E119]
WITH u AS (SELECT 'catalog' src, Brand, Description FROM purchase_prices UNION ALL SELECT DISTINCT 'begin', Brand, Description FROM begin_inventory
                           UNION ALL SELECT DISTINCT 'end', Brand, Description FROM end_inventory UNION ALL SELECT DISTINCT 'purchases', Brand, Description FROM purchases
                           UNION ALL SELECT DISTINCT 'sales', Brand, Description FROM sales)
                SELECT Brand, count(DISTINCT Description) n_desc, list(DISTINCT Description) descs FROM u GROUP BY 1 HAVING count(DISTINCT Description)>1 ORDER BY n_desc DESC;
