-- Chạy bằng SQLite CLI ở chế độ -readonly. Không tạo bảng trong staging.
.bail on
.headers on
.mode column
.print '1. Bien ngay thuc te theo vai tro'
SELECT 'Dat (nhap)' vai_tro,min(ngay) tu,max(ngay) den FROM don
UNION ALL SELECT 'Nhan',min(ReceivingDate),max(ReceivingDate) FROM purchases
UNION ALL SELECT 'Dat (AP)',min(PODate),max(PODate) FROM ap
UNION ALL SELECT 'Lap HD',min(InvoiceDate),max(InvoiceDate) FROM ap
UNION ALL SELECT 'Tra',min(PayDate),max(PayDate) FROM ap
UNION ALL SELECT 'Ban',min(ban_dau),max(ban_cuoi) FROM cua_hang
UNION ALL SELECT 'Chot',min(ngay),max(ngay) FROM ton_sach;

.print '2. Thu sinh lich va kiem tra khoa ung vien'
WITH RECURSIVE lich(d) AS (
 VALUES('2023-12-01') UNION ALL SELECT date(d,'+1 day') FROM lich WHERE d<'2025-02-28'
), k(chieu,ma) AS (
 SELECT 'Ngay',d FROM lich UNION ALL SELECT 'CH',Store FROM cua_hang
 UNION ALL SELECT 'SKU',Brand FROM san_pham UNION ALL SELECT 'NCC',ma FROM ncc
 UNION ALL SELECT 'PO',po FROM don
)
SELECT chieu,count(*) dong,count(DISTINCT ma) ma_phan_biet,
 sum(nullif(trim(ma),'') IS NULL) thieu FROM k GROUP BY chieu;

.print '3. Ngoai le can giai thich'
SELECT c.Store, l.city, c.ban_dau,c.ban_cuoi FROM cua_hang c
LEFT JOIN city_lookup l USING(Store) WHERE NOT so_sanh_nam OR l.city IS NULL;
SELECT * FROM san_pham WHERE can_xac_minh;
SELECT * FROM ncc WHERE so_ten>1;
SELECT * FROM kq04;

.print '4. Thu ghep PO tu hai phia'
SELECT trang_thai,count(*) hoa_don,count(DISTINCT po_nhap) po_khop,
 sum(cuoc) cuoc_cent FROM ap GROUP BY trang_thai;
SELECT count(*) po_sau_noi,count(a.po_nhap) da_ghep,
 count(*)-count(a.po_nhap) chua_ghep FROM don d LEFT JOIN ap a ON a.po_nhap=d.po;
SELECT PONumber,po_nhap,trang_thai FROM ap WHERE PONumber=12342;
SELECT count(*) so_hd,sum(cuoc) cuoc_cent FROM ap;

.print '5. Kiem tra do phu khoa. Ba cot cuoi dem so dong khong tra duoc.'
SELECT 'Ban' nguon,count(*) dong,sum(c.Store IS NULL) mat_ch,
 sum(p.Brand IS NULL) mat_sku,sum(n.ma IS NULL) mat_ncc
FROM sales s LEFT JOIN cua_hang c USING(Store) LEFT JOIN purchase_prices p USING(Brand)
LEFT JOIN ncc n ON n.ma=s.VendorNo
UNION ALL
SELECT 'Nhap',count(*),sum(c.Store IS NULL),sum(p.Brand IS NULL),sum(n.ma IS NULL)
FROM purchases s LEFT JOIN cua_hang c USING(Store) LEFT JOIN purchase_prices p USING(Brand)
LEFT JOIN ncc n ON n.ma=s.VendorNumber
UNION ALL
SELECT 'Ton',count(*),sum(c.Store IS NULL),sum(p.Brand IS NULL),sum(n.ma IS NULL)
FROM ton_sach t LEFT JOIN cua_hang c USING(Store) LEFT JOIN purchase_prices p USING(Brand)
LEFT JOIN ncc n ON n.ma=p.VendorNumber;
SELECT count(*) ap_thieu_ncc FROM ap a LEFT JOIN ncc n ON n.ma=a.VendorNumber WHERE n.ma IS NULL;
