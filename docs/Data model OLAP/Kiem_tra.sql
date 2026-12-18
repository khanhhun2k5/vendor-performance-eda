.bail on
.headers on
.mode column
-- Mỗi hàng tổng hợp chỉ quét view tương ứng một lần.
SELECT count(*) hoa_don,count(DISTINCT invoice_po) ma_goc,
       sum(po_key=-1) cho_xac_minh,sum(freight_cent) cuoc_cent,
       sum(CASE WHEN po_key=-1 THEN freight_cent ELSE 0 END) cho_cent,
       sum(po_key IS NULL OR vendor_key IS NULL OR order_date_key IS NULL
           OR invoice_date_key IS NULL OR pay_date_key IS NULL) loi_khoa
FROM fact_ap_invoice;
SELECT moc,count(*) dong,sum(on_hand) ton,
       sum(store_key IS NULL OR product_key IS NULL OR snapshot_date_key IS NULL
           OR catalog_vendor_key IS NULL) loi_khoa
FROM fact_inventory_snapshot GROUP BY moc;
SELECT count(*) dong,sum(units_received) nhap,sum(purchase_cent) mua_cent,
       sum(po_key IS NULL OR vendor_key IS NULL OR product_key IS NULL OR store_key IS NULL
           OR order_date_key IS NULL OR receipt_date_key IS NULL) loi_khoa
FROM fact_purchase_receipt;
SELECT count(*) dong,sum(units_sold) ban,sum(sales_cent) ban_cent,
       sum(vendor_key IS NULL OR product_key IS NULL OR store_key IS NULL
           OR sales_date_key IS NULL) loi_khoa
FROM fact_sales_daily;
