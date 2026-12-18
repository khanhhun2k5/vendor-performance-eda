-- DuckDB, chạy từ thư mục vendor-performance-eda trong kết nối mới.
-- Chỉ tạo bảng tạm. Tiền USD chuyển sang cent trước khi cộng.
CREATE TEMP TABLE nhap AS
SELECT PONumber po, VendorNumber ncc, min(PODate) ngay,
       count(distinct PODate) so_ngay, sum(Quantity) sl,
       sum(cast(Dollars AS DECIMAL(18,2))*100)::BIGINT tien
FROM read_csv('data/raw/purchases.csv', types={'Dollars':'DECIMAL(18,2)'})
GROUP BY PONumber, VendorNumber;

CREATE TEMP TABLE hd AS
SELECT PONumber ma_hd, VendorNumber ncc, PODate ngay, Quantity sl,
       (Dollars*100)::BIGINT tien, (Freight*100)::BIGINT cuoc
FROM read_csv('data/raw/vendor_invoice.csv', types={'Dollars':'DECIMAL(18,2)','Freight':'DECIMAL(18,2)'});

-- Điều kiện của bộ 2024 cho phép dùng riêng mã PO để loại các cặp đã khóa.
SELECT CASE WHEN count(*)=count(distinct po) AND max(so_ngay)=1 AND min(so_ngay)=1
 THEN count(*) ELSE error('Kiểm tra lại PO nhập') END AS so_po FROM nhap;
SELECT CASE WHEN count(*)=count(distinct ma_hd) THEN count(*) ELSE error('Trùng hóa đơn') END AS so_hd FROM hd;

CREATE TEMP TABLE ung_vien AS
SELECT po, ma_hd, n.ngay ngay_nhap_po, h.ngay ngay_hd_po, cuoc
FROM nhap n JOIN hd h USING(ncc,sl,tien);

CREATE TEMP TABLE truc_tiep AS
SELECT * FROM ung_vien WHERE po=ma_hd AND ngay_nhap_po=ngay_hd_po;

CREATE TEMP TABLE bo_sung AS
SELECT * FROM ung_vien
WHERE po NOT IN (SELECT po FROM truc_tiep)
  AND ma_hd NOT IN (SELECT ma_hd FROM truc_tiep)
  AND ngay_nhap_po=ngay_hd_po
QUALIFY count(*) OVER (PARTITION BY po)=1 AND count(*) OVER (PARTITION BY ma_hd)=1;

CREATE TEMP VIEW khop AS
SELECT *, 'truc_tiep' cach FROM truc_tiep UNION ALL
SELECT *, 'bo_sung' cach FROM bo_sung;

SELECT coalesce(cach,'chua_ghep') nhom, count(*) so_hd, sum(h.cuoc) cuoc_cent
FROM hd h LEFT JOIN khop USING(ma_hd) GROUP BY 1 ORDER BY 1;
SELECT count(*) FILTER (WHERE t.po IS NULL) chua_khop_truc_tiep,
       count(*) so_po_tu_25_09
FROM nhap n LEFT JOIN truc_tiep t USING(po) WHERE n.ngay>=DATE '2024-09-25';
SELECT count(*) po_nhieu_ung_vien_tu_12311 FROM
 (SELECT po FROM ung_vien WHERE po>=12311 AND ma_hd>=12311 GROUP BY po HAVING count(*)>1);
SELECT sum(sl) luong_nhap, sum(tien) tien_nhap_cent FROM nhap;
SELECT sum(SalesQuantity) luong_ban, sum(SalesDollars) doanh_thu,
       sum(SalesQuantity) FILTER (WHERE SalesQuantity>0 AND SalesDollars=0) luong_dq07
FROM read_csv('data/raw/sales.csv',types={'SalesDollars':'DECIMAL(18,2)'});

-- Phép thử số học riêng. Giữ NULL và cờ thiếu mốc cho đánh giá nghiệp vụ.
CREATE TEMP TABLE ton AS
WITH d AS (SELECT Store,Brand,onHand dau FROM 'data/raw/begin_inventory.csv'),
 c AS (SELECT Store,Brand,onHand cuoi FROM 'data/raw/end_inventory.csv'),
 n AS (SELECT Store,Brand,sum(Quantity) nhan FROM 'data/raw/purchases.csv' GROUP BY ALL),
 b AS (SELECT Store,Brand,sum(SalesQuantity) ban FROM 'data/raw/sales.csv' GROUP BY ALL)
SELECT *, coalesce(cuoi,0)-coalesce(dau,0)-coalesce(nhan,0)+coalesce(ban,0) lech
FROM d FULL JOIN c USING(Store,Brand) FULL JOIN n USING(Store,Brand)
FULL JOIN b USING(Store,Brand);
SELECT count(*) so_cap, count(*) FILTER (WHERE dau IS NULL OR cuoi IS NULL) thieu_moc,
       sum(dau) ton_dau, sum(cuoi) ton_cuoi, count(*) FILTER (WHERE lech<>0) so_cap_lech
FROM ton;
