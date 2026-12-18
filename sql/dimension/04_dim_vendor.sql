CREATE TABLE dim_vendor (
 vendor_key INTEGER PRIMARY KEY, ma INTEGER NOT NULL UNIQUE,
 hien_thi TEXT NOT NULL, so_ten INTEGER NOT NULL CHECK(so_ten>0)
);
INSERT INTO dim_vendor
SELECT row_number() OVER (ORDER BY ma),ma,hien_thi,so_ten FROM stg.ncc;
