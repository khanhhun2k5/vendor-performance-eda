-- Nạp dim và fact từ staging.db (bí danh stg, chỉ đọc). dim_date do Python nạp trước.
-- Thành viên 0 (khóa tự nhiên NULL, tên "Không xác định") hứng khóa thiếu; khóa thay thế là
-- ROW_NUMBER() theo khóa tự nhiên nên chạy lại cho cùng kết quả.

-- dim_store: hợp store của 4 nguồn; city lấy ở begin, không có thì ở end. Không dùng UPPER
-- của SQLite (chỉ xử lý ASCII, hỏng chữ có dấu).
INSERT INTO dim_store (store_key, store_number, city, city_source)
SELECT 0, NULL, 'Không xác định', NULL;
INSERT INTO dim_store (store_key, store_number, city, city_source)
SELECT ROW_NUMBER() OVER (ORDER BY n.store), n.store, COALESCE(b.city, e.city),
       CASE WHEN b.city IS NOT NULL THEN 'begin_inventory'
            WHEN e.city IS NOT NULL THEN 'end_inventory' END
FROM (SELECT store FROM stg.begin_inventory UNION SELECT store FROM stg.end_inventory
      UNION SELECT store FROM stg.purchases UNION SELECT store FROM stg.sales) n
LEFT JOIN (SELECT store, MIN(TRIM(city)) AS city FROM stg.begin_inventory
           WHERE city IS NOT NULL AND TRIM(city) <> '' GROUP BY store) b ON b.store = n.store
LEFT JOIN (SELECT store, MIN(TRIM(city)) AS city FROM stg.end_inventory
           WHERE city IS NOT NULL AND TRIM(city) <> '' GROUP BY store) e ON e.store = n.store;

-- dim_vendor: hợp NCC của 4 nguồn. Tên chọn: khác NULL, nhiều dòng nhất, hòa thì theo bảng chữ cái.
CREATE TEMP TABLE vname AS
SELECT vendor_number, vendor_name, SUM(n) AS n FROM (
  SELECT vendor_number, NULLIF(TRIM(vendor_name), '') AS vendor_name, COUNT(*) AS n
    FROM stg.purchase_prices GROUP BY 1, 2
  UNION ALL SELECT vendor_number, NULLIF(TRIM(vendor_name), ''), COUNT(*) FROM stg.purchases GROUP BY 1, 2
  UNION ALL SELECT vendor_number, NULLIF(TRIM(vendor_name), ''), COUNT(*) FROM stg.sales GROUP BY 1, 2
  UNION ALL SELECT vendor_number, NULLIF(TRIM(vendor_name), ''), COUNT(*) FROM stg.vendor_invoice GROUP BY 1, 2
) GROUP BY vendor_number, vendor_name;
INSERT INTO dim_vendor (vendor_key, vendor_number, vendor_name, name_count)
SELECT 0, NULL, 'Không xác định', 0;
INSERT INTO dim_vendor (vendor_key, vendor_number, vendor_name, name_count)
SELECT ROW_NUMBER() OVER (ORDER BY vendor_number), vendor_number, vendor_name, name_count FROM (
  SELECT vendor_number, vendor_name,
         ROW_NUMBER() OVER (PARTITION BY vendor_number
                            ORDER BY vendor_name IS NULL, n DESC, vendor_name) AS rk,
         COUNT(vendor_name) OVER (PARTITION BY vendor_number) AS name_count
  FROM vname)
WHERE rk = 1;
DROP TABLE temp.vname;

-- dim_product: lấy purchase_prices trước (in_price_list = 1). Brand chỉ có ở nguồn khác được thêm
-- với MIN description, size, classification khác NULL, giá NULL, in_price_list = 0.
-- Giá 0 trong danh mục giữ nguyên (Brand 2166 có giá mua 0; Brand 4202 chỉ có giá bán 0, giá mua 11,19);
-- kiểm tra L10 cảnh báo, mart_04 coi giá mua 0 là thiếu.
CREATE TEMP TABLE prod_src AS
SELECT brand, NULLIF(TRIM(description), '') AS description,
       NULLIF(NULLIF(TRIM(size), ''), 'Unknown') AS size, NULLIF(TRIM(volume), '') AS volume,
       NULLIF(TRIM(classification), '') AS classification,
       price_cents AS list_price_cents, purchase_price_cents, 1 AS in_price_list
FROM stg.purchase_prices
UNION ALL
SELECT brand, MIN(NULLIF(TRIM(description), '')), MIN(NULLIF(NULLIF(TRIM(size), ''), 'Unknown')),
       MIN(NULLIF(TRIM(volume), '')), MIN(NULLIF(TRIM(classification), '')), NULL, NULL, 0
FROM (SELECT brand, description, size, NULL AS volume, NULL AS classification FROM stg.begin_inventory
      UNION ALL SELECT brand, description, size, NULL, NULL FROM stg.end_inventory
      UNION ALL SELECT brand, description, size, NULL, classification FROM stg.purchases
      UNION ALL SELECT brand, description, size, volume, classification FROM stg.sales)
WHERE brand NOT IN (SELECT brand FROM stg.purchase_prices)
GROUP BY brand;
INSERT INTO dim_product (product_key, brand, description, size, volume_ml, classification_code,
                         classification_name, list_price_cents, purchase_price_cents, in_price_list)
SELECT 0, NULL, 'Không xác định', NULL, NULL, NULL, 'Không xác định', NULL, NULL, 0;
-- Nhãn ngành chưa được xác nhận nên chỉ hiển thị "Nhóm <mã>", không đặt nhãn rượu mạnh hay vang.
INSERT INTO dim_product (product_key, brand, description, size, volume_ml, classification_code,
                         classification_name, list_price_cents, purchase_price_cents, in_price_list)
SELECT ROW_NUMBER() OVER (ORDER BY brand), brand, description, size,
       CASE WHEN volume GLOB '[0-9]*' AND volume NOT GLOB '*[^0-9.]*' THEN CAST(volume AS REAL) END,
       classification, COALESCE('Nhóm ' || classification, 'Không xác định'),
       list_price_cents, purchase_price_cents, in_price_list
FROM prod_src;
DROP TABLE temp.prod_src;

-- dim_po: gom purchases theo po_number.
-- Ngày của phía hóa đơn lấy qua audit_po_match; trạng thái và phía được chọn lấy từ po_resolution.
INSERT INTO dim_po (po_key, po_status) SELECT 0, 'chua_ghep';
INSERT INTO dim_po (po_key, po_number, vendor_number, order_date, first_receipt_date, last_receipt_date,
                    pur_invoice_date, pur_pay_date, inv_po_number, inv_order_date, inv_invoice_date, inv_pay_date,
                    po_status, chosen_side)
SELECT ROW_NUMBER() OVER (ORDER BY p.po_number), p.po_number, p.vendor_number, p.order_date, p.first_receipt,
       p.last_receipt, p.invoice_date, p.pay_date, a.invoice_po_number, a.invoice_order_date, a.invoice_date,
       a.invoice_pay_date,
       CASE WHEN a.invoice_row_no IS NULL THEN 'chua_ghep' WHEN a.has_diff = 0 THEN 'da_khop'
            ELSE COALESCE(r.status, 'tranh_chap') END,
       CASE WHEN a.has_diff = 1 THEN r.chosen_side END
FROM (SELECT po_number, MIN(vendor_number) AS vendor_number, MIN(po_date) AS order_date,
             MIN(receiving_date) AS first_receipt, MAX(receiving_date) AS last_receipt,
             MIN(invoice_date) AS invoice_date, MIN(pay_date) AS pay_date
      FROM stg.purchases GROUP BY po_number) p
LEFT JOIN audit_po_match a ON a.po_number = p.po_number
LEFT JOIN po_resolution r ON r.receipt_po_number = a.po_number AND r.invoice_po_number = a.invoice_po_number;
UPDATE dim_po SET
  eff_order_date = CASE chosen_side WHEN 'hoa_don' THEN inv_order_date ELSE order_date END,
  eff_invoice_date = CASE chosen_side WHEN 'nhan_hang' THEN pur_invoice_date
                     ELSE COALESCE(inv_invoice_date, pur_invoice_date) END,
  eff_pay_date = CASE chosen_side WHEN 'nhan_hang' THEN pur_pay_date ELSE COALESCE(inv_pay_date, pur_pay_date) END;

-- Fact: LEFT JOIN theo khóa tự nhiên, COALESCE về khóa 0, giữ thứ tự source_row_no.
INSERT INTO fact_sales_daily (source_row_no, date_key, store_key, product_key, vendor_key,
                              quantity, unit_price_cents, sales_cents, excise_tax_cents)
SELECT s.row_no, CAST(REPLACE(s.sales_date, '-', '') AS INTEGER), COALESCE(st.store_key, 0),
       COALESCE(p.product_key, 0), COALESCE(v.vendor_key, 0),
       s.sales_quantity, s.sales_price_cents, s.sales_dollars_cents, s.excise_tax_cents
FROM stg.sales s
LEFT JOIN dim_store st ON st.store_number = s.store
LEFT JOIN dim_product p ON p.brand = s.brand
LEFT JOIN dim_vendor v ON v.vendor_number = s.vendor_number
ORDER BY s.row_no;

INSERT INTO fact_purchase_receipt (source_row_no, receipt_date_key, order_date_key, store_key, product_key,
                                   vendor_key, po_key, quantity, unit_cost_cents, amount_cents)
SELECT s.row_no, CAST(REPLACE(s.receiving_date, '-', '') AS INTEGER), CAST(REPLACE(s.po_date, '-', '') AS INTEGER),
       COALESCE(st.store_key, 0), COALESCE(p.product_key, 0), COALESCE(v.vendor_key, 0),
       COALESCE(po.po_key, 0), s.quantity, s.purchase_price_cents, s.dollars_cents
FROM stg.purchases s
LEFT JOIN dim_store st ON st.store_number = s.store
LEFT JOIN dim_product p ON p.brand = s.brand
LEFT JOIN dim_vendor v ON v.vendor_number = s.vendor_number
LEFT JOIN dim_po po ON po.po_number = s.po_number
ORDER BY s.row_no;

-- Snapshot: nạp begin rồi end. Mã InventoryId gốc giữ ở inventory_id; cặp cửa hàng x SKU
-- mới là khóa nghiệp vụ (cùng cặp có thể khác InventoryId giữa hai mốc).
INSERT INTO fact_inventory_snapshot (snapshot_type, source_row_no, inventory_id, date_key, store_key,
                                     product_key, on_hand, unit_price_cents)
SELECT 'BEGIN', s.row_no, s.inventory_id, CAST(REPLACE(s.snapshot_date, '-', '') AS INTEGER),
       COALESCE(st.store_key, 0), COALESCE(p.product_key, 0), s.on_hand, s.price_cents
FROM stg.begin_inventory s
LEFT JOIN dim_store st ON st.store_number = s.store
LEFT JOIN dim_product p ON p.brand = s.brand
ORDER BY s.row_no;
INSERT INTO fact_inventory_snapshot (snapshot_type, source_row_no, inventory_id, date_key, store_key,
                                     product_key, on_hand, unit_price_cents)
SELECT 'END', s.row_no, s.inventory_id, CAST(REPLACE(s.snapshot_date, '-', '') AS INTEGER),
       COALESCE(st.store_key, 0), COALESCE(p.product_key, 0), s.on_hand, s.price_cents
FROM stg.end_inventory s
LEFT JOIN dim_store st ON st.store_number = s.store
LEFT JOIN dim_product p ON p.brand = s.brand
ORDER BY s.row_no;

-- AP: po_key đi qua audit_po_match, TUYỆT ĐỐI không nối bằng số PO ghi trên hóa đơn.
-- has_approval chỉ là có hoặc không có tên ở cột Approval; tên người duyệt ở lại staging.
INSERT INTO fact_ap_invoice (source_row_no, vendor_key, po_key, invoice_po_number, order_date_key,
                             invoice_date_key, pay_date_key, quantity, amount_cents, freight_cents,
                             has_approval, match_method, match_needs_review)
SELECT i.row_no, COALESCE(v.vendor_key, 0), COALESCE(p.po_key, 0), i.po_number,
       CAST(REPLACE(i.po_date, '-', '') AS INTEGER), CAST(REPLACE(i.invoice_date, '-', '') AS INTEGER),
       CAST(REPLACE(i.pay_date, '-', '') AS INTEGER), i.quantity, i.dollars_cents, i.freight_cents,
       (i.approval IS NOT NULL), a.method, a.needs_review
FROM stg.vendor_invoice i
LEFT JOIN stg.audit_po_match a ON a.invoice_row_no = i.row_no
LEFT JOIN dim_po p ON p.po_number = a.po_number
LEFT JOIN dim_vendor v ON v.vendor_number = i.vendor_number
ORDER BY i.row_no;

-- Chỉ mục sau nạp, là lớp chặn trùng thứ hai. Không thêm chỉ mục khác: Import đọc trọn bảng.
CREATE UNIQUE INDEX ux_sales ON fact_sales_daily(date_key, store_key, product_key);
CREATE UNIQUE INDEX ux_receipt ON fact_purchase_receipt(po_key, store_key, product_key, receipt_date_key);
CREATE UNIQUE INDEX ux_snapshot ON fact_inventory_snapshot(snapshot_type, store_key, product_key);
