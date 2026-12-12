-- Nhóm 16, run R20261213-033003. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [rb (tái lập độc lập)]

    CREATE OR REPLACE TEMP TABLE rb AS
    WITH p AS (SELECT p.VendorNumber, p.Brand, sum(p.Quantity) tpq, sum(round(p.Dollars*100))::BIGINT tpd_c,
                      list(DISTINCT p.PurchasePrice) prices, list(DISTINCT p.VendorName) vnames, list(DISTINCT p.Description) descs
               FROM purchases p WHERE p.PurchasePrice > 0 GROUP BY 1, 2),
         s AS (SELECT VendorNo VendorNumber, Brand, sum(SalesQuantity) tsq, sum(round(SalesDollars*100))::BIGINT tsd_c,
                      sum(SalesPrice) tsp, sum(ExciseTax) tax, count(*) n_sales_rows FROM sales GROUP BY 1, 2),
         f AS (SELECT VendorNumber, sum(Freight) freight FROM vendor_invoice GROUP BY 1)
    SELECT p.*, pp.Price cat_price, pp.Volume cat_volume, pp.PurchasePrice cat_cost, pp.Description cat_desc,
           coalesce(s.tsq,0) tsq, coalesce(s.tsd_c,0) tsd_c, coalesce(s.tsp,0) tsp, coalesce(s.tax,0) tax, s.n_sales_rows, f.freight
    FROM p LEFT JOIN purchase_prices pp ON pp.Brand = p.Brand LEFT JOIN s ON s.VendorNumber = p.VendorNumber AND s.Brand = p.Brand LEFT JOIN f ON f.VendorNumber = p.VendorNumber;

-- [E302]
SELECT Brand, any_value(Description) descr, sum(Quantity) qty, sum(Dollars) usd, list(DISTINCT PurchasePrice) prices, list(DISTINCT VendorNumber) vendors
                FROM purchases WHERE Brand NOT IN (SELECT Brand FROM vendor_sales_summary) GROUP BY 1;

-- [E303]
SELECT VendorNumber, Brand, count(*) FILTER (WHERE PurchasePrice=0) n0, count(*) FILTER (WHERE PurchasePrice>0) npos
               FROM purchases GROUP BY 1,2 HAVING n0>0;

-- [E312]
SELECT VendorNumber, count(DISTINCT FreightCost) n_val, count(*) n_rows, any_value(FreightCost) fc FROM vendor_sales_summary GROUP BY 1;

-- [E319]
SELECT
        sum(round(s.SalesDollars*100)) FILTER (WHERE v.Brand IS NOT NULL)::BIGINT in_vss,
        sum(round(s.SalesDollars*100)) FILTER (WHERE v.Brand IS NULL AND pb.Brand IS NULL)::BIGINT pair_never_purchased,
        sum(round(s.SalesDollars*100)) FILTER (WHERE v.Brand IS NULL AND pb.Brand IS NOT NULL)::BIGINT pair_purchased_price0
        FROM sales s
        LEFT JOIN (SELECT DISTINCT VendorNumber, Brand FROM vendor_sales_summary) v ON v.VendorNumber = s.VendorNo AND v.Brand = s.Brand
        LEFT JOIN (SELECT DISTINCT VendorNumber, Brand FROM purchases) pb ON pb.VendorNumber = s.VendorNo AND pb.Brand = s.Brand;
