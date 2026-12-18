CREATE TABLE dim_po_header (
 po_key INTEGER PRIMARY KEY, po INTEGER UNIQUE, ncc INTEGER, ngay TEXT,
 po_ap INTEGER UNIQUE, trang_thai TEXT NOT NULL, co_ten_duyet INTEGER,
 CHECK ((po_key=-1 AND po IS NULL AND ncc IS NULL AND ngay IS NULL)
     OR (po_key>0 AND po IS NOT NULL AND ncc IS NOT NULL AND ngay IS NOT NULL)),
 CHECK ((trang_thai='CHO_XAC_MINH' AND po_ap IS NULL AND co_ten_duyet IS NULL)
     OR (trang_thai IN ('TRUC_TIEP','BO_SUNG') AND po_ap IS NOT NULL
         AND co_ten_duyet IS NOT NULL AND co_ten_duyet IN (0,1)))
);
-- Dòng kỹ thuật chỉ dành cho hóa đơn chưa xác định được PO nhập.
INSERT INTO dim_po_header VALUES (-1,NULL,NULL,NULL,NULL,'CHO_XAC_MINH',NULL);
INSERT INTO dim_po_header
SELECT row_number() OVER (ORDER BY d.po),d.po,d.ncc,d.ngay,a.PONumber,
 coalesce(a.trang_thai,'CHO_XAC_MINH'),a.co_ten_duyet
FROM stg.don d LEFT JOIN stg.ap a ON a.po_nhap=d.po;
