BEGIN;
DROP VIEW IF EXISTS cuoc_ncc;
CREATE VIEW cuoc_ncc AS SELECT VendorNumber,count(*) so_hd,sum(cuoc) cuoc_cent
FROM ap GROUP BY VendorNumber;
COMMIT;
WITH x AS (SELECT sum(cuoc_cent) goc FROM cuoc_ncc),
 y AS (SELECT sum(round(cast(FreightCost AS REAL)*100)) lap FROM vendor_sales_summary)
SELECT goc cuoc_dung_cent,lap cuoc_lap_cent,round(lap*1.0/goc,2) so_lan FROM x,y;
