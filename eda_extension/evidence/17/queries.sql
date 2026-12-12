-- Nhóm 17, run R20261213-034915. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E321]
SELECT VendorNumber, any_value(VendorName) VendorName, sum(round(Dollars*100))::BIGINT cents, sum(Quantity) qty,
                     count(DISTINCT PONumber) n_po FROM purchases GROUP BY 1;

-- [E324]
SELECT Classification cls, quarter(ReceivingDate) qtr, VendorNumber, sum(Dollars) usd FROM purchases GROUP BY ALL;

-- [E325]
WITH b AS (SELECT Brand, count(DISTINCT VendorNumber) nv, any_value(VendorNumber) v FROM purchases GROUP BY 1),
                     s AS (SELECT Brand, sum(SalesDollars) rev FROM sales GROUP BY 1)
                SELECT b.nv = 1 single_vendor, count(*) n_brand, sum(coalesce(s.rev,0)) rev FROM b LEFT JOIN s USING(Brand) GROUP BY 1;

-- [E326]
WITH x AS (SELECT Store, VendorNumber, sum(Dollars) usd FROM purchases GROUP BY 1,2)
                SELECT Store, max(usd)/sum(usd) top_share, arg_max(VendorNumber, usd) top_vendor, count(*) n_vendor FROM x GROUP BY 1 ORDER BY 1;

-- [E327]
WITH r AS (SELECT VendorNumber, count(DISTINCT Store) st_recv FROM purchases GROUP BY 1),
                    s AS (SELECT VendorNo VendorNumber, count(DISTINCT Store) st_sale FROM sales GROUP BY 1)
               SELECT coalesce(r.VendorNumber, s.VendorNumber) VendorNumber, r.st_recv, s.st_sale,
                      r.st_recv / (SELECT count(DISTINCT Store) FROM purchases) cov_recv,
                      s.st_sale / (SELECT count(DISTINCT Store) FROM sales) cov_sale FROM r FULL JOIN s USING(VendorNumber);

-- [E329]
WITH x AS (SELECT VendorNo VendorNumber, Brand, sum(SalesDollars) rev FROM sales GROUP BY 1,2)
                SELECT VendorNumber, max(rev)/NULLIF(sum(rev),0) top_brand_share, arg_max(Brand, rev) top_brand, count(*) n_brand, sum(rev) rev FROM x GROUP BY 1;

-- [E336]
WITH s AS (SELECT s.VendorNo VendorNumber, sum(s.SalesDollars) rev, sum(s.SalesQuantity * p.PurchasePrice) cogs
                          FROM sales s JOIN purchase_prices p USING(Brand) GROUP BY 1),
                     b AS (SELECT VendorNumber, sum(Dollars) purch FROM purchases GROUP BY 1)
                SELECT s.VendorNumber, s.rev, b.purch, s.rev - b.purch gap, s.rev - s.cogs gp_est FROM s JOIN b USING(VendorNumber);

-- [E337]
WITH bv AS (SELECT Brand, count(DISTINCT VendorNumber) nv FROM purchases GROUP BY 1),
                     e AS (SELECT e.Brand, e.onHand, bv.nv, p.VendorNumber cat_v FROM end_inventory e LEFT JOIN bv USING(Brand) LEFT JOIN purchase_prices p USING(Brand))
                SELECT CASE WHEN nv = 1 THEN 'mot_NCC_mua' WHEN nv > 1 THEN 'nhieu_NCC_mua' WHEN cat_v IS NOT NULL THEN 'chi_NCC_danh_muc' ELSE 'khong_xac_dinh' END grp,
                       sum(onHand) qty, count(*) n FROM e GROUP BY 1;

-- [E339]
SELECT PONumber, VendorNumber, sum(round(Dollars*100))::BIGINT cents FROM purchases GROUP BY 1,2;
