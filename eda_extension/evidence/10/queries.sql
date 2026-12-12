-- Nhóm 10, run R20261213-031324. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E181]
SELECT count(*) FILTER (WHERE Freight<0) neg, count(*) FILTER (WHERE Freight=0) zero, count(*) FILTER (WHERE Freight IS NULL) nul,
                       min(Freight) mn, max(Freight) mx FROM vendor_invoice;

-- [E182]
SELECT row_no, VendorNumber, PONumber, Dollars, Freight, Quantity, InvoiceDate, PayDate, Approval,
                      Freight/NULLIF(Dollars,0) fr_ratio FROM vendor_invoice;

-- [E186]

    WITH m AS (SELECT po, freight_cents FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/invoice_map.parquet') WHERE status='chắc chắn'),
    l AS (SELECT p.row_no, p.PONumber, p.Store, p.Brand, p.VendorNumber, p.Quantity, round(p.Dollars*100)::BIGINT cents,
                 (cents)::HUGEINT w FROM purchases p),
    t AS (SELECT PONumber, sum(w) wsum FROM l GROUP BY 1),
    b AS (SELECT l.*, m.freight_cents, t.wsum,
                 CASE WHEN t.wsum>0 THEN (m.freight_cents*l.w) // t.wsum END base,
                 CASE WHEN t.wsum>0 THEN (m.freight_cents*l.w) % t.wsum END rem
          FROM l JOIN m ON m.po=l.PONumber JOIN t USING(PONumber)),
    r AS (SELECT *, freight_cents - sum(base) OVER (PARTITION BY PONumber) left_over,
                 row_number() OVER (PARTITION BY PONumber ORDER BY rem DESC, row_no) rk FROM b)
    SELECT row_no, PONumber, Store, Brand, VendorNumber, Quantity, cents, wsum,
           (base + CASE WHEN rk <= left_over THEN 1 ELSE 0 END)::BIGINT freight_alloc_cents FROM r;

-- [E190]
WITH a AS (SELECT PONumber, sum(freight_alloc_cents) s FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/alloc_dollars.parquet') GROUP BY 1), b AS (SELECT PONumber, sum(freight_alloc_cents) s FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/alloc_qty.parquet') GROUP BY 1),
                   mm AS (SELECT po, freight_cents FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/invoice_map.parquet') WHERE status='chắc chắn')
                SELECT count(*) n_po, count(*) FILTER (WHERE a.s<>mm.freight_cents) diff_dollars, count(*) FILTER (WHERE b.s<>mm.freight_cents) diff_qty
                FROM mm JOIN a ON a.PONumber=mm.po JOIN b ON b.PONumber=mm.po;

-- [E191]
SELECT (SELECT sum(s) FROM (SELECT Store, sum(freight_alloc_cents) s FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/alloc_dollars.parquet') GROUP BY 1)) by_store,
                        (SELECT sum(s) FROM (SELECT Brand, sum(freight_alloc_cents) s FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/alloc_dollars.parquet') GROUP BY 1)) by_brand,
                        (SELECT sum(freight_alloc_cents) FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/alloc_dollars.parquet')) total;

-- [E192]
WITH a AS (SELECT Brand, sum(freight_alloc_cents) fa, sum(cents) c, sum(Quantity) qn FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/alloc_dollars.parquet') GROUP BY 1),
                    b AS (SELECT Brand, sum(freight_alloc_cents) fb FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/alloc_qty.parquet') GROUP BY 1)
               SELECT Brand, c/100.0 usd, qn, fa/100.0 freight_dollars_w, fb/100.0 freight_qty_w,
                      (c+fa)/100.0/qn landed_unit_dw, (c+fb)/100.0/qn landed_unit_qw FROM a JOIN b USING(Brand);
