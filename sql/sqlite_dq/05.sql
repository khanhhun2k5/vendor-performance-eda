BEGIN;
DROP TABLE IF EXISTS ten_ncc;
DROP TABLE IF EXISTS ncc;
CREATE TABLE ten_ncc AS
 SELECT VendorNumber ma,trim(VendorName) ten FROM purchase_prices
 UNION SELECT VendorNumber,trim(VendorName) FROM vendor_invoice
 UNION SELECT VendorNumber,trim(VendorName) FROM purchases
 UNION SELECT VendorNo,trim(VendorName) FROM sales;
CREATE TABLE ncc AS SELECT ma,count(*) so_ten,
 CASE WHEN count(*)=1 THEN min(ten) ELSE 'NCC '||ma END hien_thi FROM ten_ncc GROUP BY ma;
CREATE UNIQUE INDEX ncc_id ON ncc(ma);
COMMIT;
SELECT count(*) so_ncc FROM ncc;
SELECT * FROM ncc WHERE so_ten>1 OR ma='201359';
