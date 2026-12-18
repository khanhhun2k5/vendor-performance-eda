BEGIN;
CREATE UNIQUE INDEX IF NOT EXISTS brand_id ON purchase_prices(Brand);
DROP VIEW IF EXISTS ban_sach;
DROP VIEW IF EXISTS nhap_sach;
CREATE VIEW ban_sach AS SELECT s.rowid row_no,s.*,s.VendorNo VendorNumber,
 p.VendorNumber ncc_danh_muc,s.VendorNo<>p.VendorNumber lech_ncc,
 cast(s.SalesQuantity AS INTEGER)>0 AND cast(s.SalesDollars AS NUMERIC)=0 AND trim(s.SalesDollars)<>'' ban_0,
 instr(s.InventoryId,'__')>0 loi_ma
FROM sales s LEFT JOIN purchase_prices p USING(Brand);
CREATE VIEW nhap_sach AS SELECT s.rowid row_no,s.*,p.VendorNumber ncc_danh_muc,
 s.VendorNumber<>p.VendorNumber lech_ncc,instr(s.InventoryId,'__')>0 loi_ma
FROM purchases s LEFT JOIN purchase_prices p USING(Brand);
DROP TABLE IF EXISTS kq04;
CREATE TABLE kq04 AS SELECT 'ban' nguon,count(*) dong,sum(lech_ncc) lech,sum(loi_ma) ma_loi,sum(ncc_danh_muc IS NULL) thieu FROM ban_sach
UNION ALL SELECT 'nhap',count(*),sum(lech_ncc),sum(loi_ma),sum(ncc_danh_muc IS NULL) FROM nhap_sach;
COMMIT;
SELECT * FROM kq04;
