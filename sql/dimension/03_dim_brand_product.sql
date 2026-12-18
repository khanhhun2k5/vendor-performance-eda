CREATE TABLE dim_brand_product (
 product_key INTEGER PRIMARY KEY, Brand INTEGER NOT NULL UNIQUE,
 ten TEXT, quy_cach TEXT, dung_tich TEXT, Classification INTEGER,
 gia_ban NUMERIC, gia_mua NUMERIC, ncc_danh_muc INTEGER NOT NULL,
 can_xac_minh INTEGER NOT NULL CHECK(can_xac_minh IN (0,1))
);
INSERT INTO dim_brand_product
SELECT row_number() OVER (ORDER BY s.Brand), s.Brand,s.ten,s.quy_cach,
 s.dung_tich,p.Classification,s.gia_ban,s.gia_mua,s.VendorNumber,s.can_xac_minh
FROM stg.san_pham s JOIN stg.purchase_prices p USING(Brand);
