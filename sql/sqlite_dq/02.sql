BEGIN;
DROP VIEW IF EXISTS hoa_don;
DROP VIEW IF EXISTS san_pham;
CREATE VIEW san_pham AS
SELECT Brand,nullif(trim(Description),'') ten,nullif(trim(Size),'') quy_cach,
 CASE WHEN upper(trim(Volume))<>'UNKNOWN' THEN nullif(trim(Volume),'') END dung_tich,
 CASE WHEN cast(Price AS NUMERIC)>0 THEN Price END gia_ban,PurchasePrice gia_mua,
 VendorNumber, Brand='4202' can_xac_minh FROM purchase_prices;
-- Tiền nguồn có tối đa 2 số lẻ. Ghép phần nguyên và phần lẻ để tránh REAL.
CREATE VIEW hoa_don AS
SELECT PONumber,VendorNumber,PODate,InvoiceDate,PayDate,cast(Quantity AS INTEGER) sl,
 cast(Dollars AS INTEGER)*100+cast(substr(substr(Dollars,instr(Dollars||'.','.')+1)||'00',1,2) AS INTEGER) tien,
 cast(Freight AS INTEGER)*100+cast(substr(substr(Freight,instr(Freight||'.','.')+1)||'00',1,2) AS INTEGER) cuoc,
 trim(Approval)<>'' co_ten_duyet FROM vendor_invoice;
COMMIT;
SELECT co_ten_duyet,count(*) so_hd,sum(tien>25000000) tren_250k FROM hoa_don GROUP BY 1;
SELECT * FROM san_pham WHERE can_xac_minh;
