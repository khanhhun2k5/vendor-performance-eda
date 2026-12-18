BEGIN;
DROP TABLE IF EXISTS dq07;
CREATE TABLE dq07 AS SELECT row_no,Store,Brand,SalesDate,SalesQuantity,SalesDollars
FROM ban_sach WHERE ban_0;
COMMIT;
SELECT count(*) so_dong,sum(SalesQuantity) luong FROM dq07;
SELECT * FROM dq07 ORDER BY row_no LIMIT 2;
