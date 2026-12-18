-- SQLite CLI, chạy từ BTL trong phiên :memory: mới.
.bail on
ATTACH 'file:vendor-performance-eda/outputs/sqlite_dq/staging.db?mode=ro' AS stg;
ATTACH 'file:vendor-performance-eda/outputs/dimension/dimension.db?mode=ro' AS dim;

-- Giữ từng dòng nguồn. Tiền lưu bằng cent để cộng bằng số nguyên.
CREATE TEMP VIEW fact_sales_daily AS
SELECT s.row_no, d.date_key AS sales_date_key, c.store_key, p.product_key, v.vendor_key,
       s.SalesQuantity AS units_sold, CAST(round(s.SalesDollars*100) AS INTEGER) AS sales_cent,
       CAST(round(s.ExciseTax*100) AS INTEGER) AS tax_cent, s.ban_0, s.lech_ncc
FROM stg.ban_sach s
LEFT JOIN dim.dim_date d ON d.full_date=CAST(s.SalesDate AS TEXT)
LEFT JOIN dim.dim_store c ON c.Store=s.Store
LEFT JOIN dim.dim_brand_product p ON p.Brand=s.Brand
LEFT JOIN dim.dim_vendor v ON v.ma=s.VendorNumber;

CREATE TEMP VIEW fact_purchase_receipt AS
SELECT s.row_no, h.po_key, o.date_key AS order_date_key, r.date_key AS receipt_date_key,
       c.store_key, p.product_key, v.vendor_key, s.Quantity AS units_received,
       CAST(round(s.Dollars*100) AS INTEGER) AS purchase_cent,
       CAST(round(s.PurchasePrice*100) AS INTEGER) AS unit_price_cent, s.lech_ncc
FROM stg.nhap_sach s
LEFT JOIN dim.dim_po_header h ON h.po=s.PONumber
LEFT JOIN dim.dim_date o ON o.full_date=CAST(s.PODate AS TEXT)
LEFT JOIN dim.dim_date r ON r.full_date=CAST(s.ReceivingDate AS TEXT)
LEFT JOIN dim.dim_store c ON c.Store=s.Store
LEFT JOIN dim.dim_brand_product p ON p.Brand=s.Brand
LEFT JOIN dim.dim_vendor v ON v.ma=s.VendorNumber;

CREATE TEMP VIEW fact_inventory_snapshot AS
SELECT t.moc,t.row_no,d.date_key AS snapshot_date_key,c.store_key,p.product_key,
       v.vendor_key AS catalog_vendor_key,t.so_du AS on_hand
FROM stg.ton_sach t
LEFT JOIN dim.dim_date d ON d.full_date=CAST(t.ngay AS TEXT)
LEFT JOIN dim.dim_store c ON c.Store=t.Store
LEFT JOIN dim.dim_brand_product p ON p.Brand=t.Brand
LEFT JOIN dim.dim_vendor v ON v.ma=p.ncc_danh_muc;

-- Chỉ dùng -1 khi staging chưa ghép. PO có mã nhưng tra sai phải hiện NULL.
CREATE TEMP VIEW fact_ap_invoice AS
SELECT a.PONumber AS invoice_po, a.trang_thai,
       CASE WHEN a.po_nhap IS NULL THEN -1 ELSE h.po_key END AS po_key,
       v.vendor_key,o.date_key AS order_date_key,i.date_key AS invoice_date_key,
       t.date_key AS pay_date_key,a.sl AS units_invoiced,a.tien AS invoice_cent,
       a.cuoc AS freight_cent,a.co_ten_duyet
FROM stg.ap a
LEFT JOIN dim.dim_po_header h ON h.po=a.po_nhap
LEFT JOIN dim.dim_vendor v ON v.ma=a.VendorNumber
LEFT JOIN dim.dim_date o ON o.full_date=CAST(a.PODate AS TEXT)
LEFT JOIN dim.dim_date i ON i.full_date=CAST(a.InvoiceDate AS TEXT)
LEFT JOIN dim.dim_date t ON t.full_date=CAST(a.PayDate AS TEXT);
