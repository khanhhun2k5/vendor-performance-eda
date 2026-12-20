-- Bảng gom agg_* (cent, tính một lần khi dựng) và view mart_*, v_* (số thập phân cho Power BI).
-- mart_* luôn là VIEW: refresh không quét lại hàng chục triệu dòng fact.

CREATE TABLE agg_po_receipt (po_key INTEGER PRIMARY KEY REFERENCES dim_po(po_key),
  receipt_lines INTEGER NOT NULL, store_count INTEGER NOT NULL, sku_count INTEGER NOT NULL,
  quantity INTEGER NOT NULL, amount_cents INTEGER NOT NULL);
INSERT INTO agg_po_receipt
SELECT po_key, COUNT(*), COUNT(DISTINCT store_key), COUNT(DISTINCT product_key),
       SUM(quantity), SUM(amount_cents)
FROM fact_purchase_receipt GROUP BY po_key;

CREATE TABLE agg_stock_balance (store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  begin_qty INTEGER NOT NULL, received_qty INTEGER NOT NULL, sold_qty INTEGER NOT NULL, end_qty INTEGER NOT NULL,
  in_begin INTEGER NOT NULL, in_receipt INTEGER NOT NULL, in_sales INTEGER NOT NULL, in_end INTEGER NOT NULL,
  PRIMARY KEY (store_key, product_key)) WITHOUT ROWID;
-- Bốn nhánh UNION ALL (nhận và bán gom trước theo cặp), rồi GROUP BY: SUM lượng, MAX cột in_*.
INSERT INTO agg_stock_balance
SELECT store_key, product_key, SUM(begin_qty), SUM(received_qty), SUM(sold_qty), SUM(end_qty),
       MAX(in_begin), MAX(in_receipt), MAX(in_sales), MAX(in_end)
FROM (
  SELECT store_key, product_key, on_hand AS begin_qty, 0 AS received_qty, 0 AS sold_qty, 0 AS end_qty,
         1 AS in_begin, 0 AS in_receipt, 0 AS in_sales, 0 AS in_end
    FROM fact_inventory_snapshot WHERE snapshot_type = 'BEGIN'
  UNION ALL
  SELECT store_key, product_key, 0, 0, 0, on_hand, 0, 0, 0, 1
    FROM fact_inventory_snapshot WHERE snapshot_type = 'END'
  UNION ALL
  SELECT store_key, product_key, 0, SUM(quantity), 0, 0, 0, 1, 0, 0
    FROM fact_purchase_receipt GROUP BY store_key, product_key
  UNION ALL
  SELECT store_key, product_key, 0, 0, SUM(quantity), 0, 0, 0, 1, 0
    FROM fact_sales_daily GROUP BY store_key, product_key
) GROUP BY store_key, product_key;

CREATE TABLE agg_sales_month (year_month TEXT NOT NULL,
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  quantity INTEGER NOT NULL, sales_cents INTEGER NOT NULL, excise_tax_cents INTEGER NOT NULL,
  selling_days INTEGER NOT NULL,          -- số ngày phân biệt có bán
  PRIMARY KEY (year_month, product_key)) WITHOUT ROWID;
INSERT INTO agg_sales_month
SELECT d.year_month, f.product_key, SUM(f.quantity), SUM(f.sales_cents), SUM(f.excise_tax_cents),
       COUNT(DISTINCT f.date_key)
FROM fact_sales_daily f JOIN dim_date d ON d.date_key = f.date_key
GROUP BY d.year_month, f.product_key;

-- Bán theo tháng x cửa hàng x SKU. selling_days đếm ngày phân biệt nên không cộng được qua cửa hàng hay SKU;
-- vì vậy mart 04 vẫn đọc agg_sales_month.
CREATE TABLE agg_sales_store_month (year_month TEXT NOT NULL,
  store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  quantity INTEGER NOT NULL, sales_cents INTEGER NOT NULL, selling_days INTEGER NOT NULL,
  PRIMARY KEY (year_month, store_key, product_key)) WITHOUT ROWID;
INSERT INTO agg_sales_store_month
SELECT d.year_month, f.store_key, f.product_key, SUM(f.quantity), SUM(f.sales_cents), COUNT(DISTINCT f.date_key)
FROM fact_sales_daily f JOIN dim_date d ON d.date_key = f.date_key
GROUP BY d.year_month, f.store_key, f.product_key;

-- Tồn cuối tháng tính từ tồn đầu + nhận - bán, không phải kết quả kiểm đếm. Đủ mọi tháng giữa hai mốc tồn cho mỗi
-- cặp có tồn đầu hoặc có phát sinh. Phát sinh ngoài hai mốc không tính (kiểm tra L08 cảnh báo riêng).
CREATE TABLE agg_stock_month (year_month TEXT NOT NULL,
  store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  end_qty INTEGER NOT NULL,
  PRIMARY KEY (year_month, store_key, product_key)) WITHOUT ROWID;
CREATE TEMP TABLE stock_window AS
SELECT (SELECT MIN(date_key) FROM fact_inventory_snapshot WHERE snapshot_type = 'BEGIN') AS lo,
       (SELECT MAX(date_key) FROM fact_inventory_snapshot WHERE snapshot_type = 'END') AS hi;
CREATE TEMP TABLE stock_move (store_key INTEGER, product_key INTEGER, year_month TEXT, qty INTEGER,
  PRIMARY KEY (store_key, product_key, year_month)) WITHOUT ROWID;
INSERT INTO stock_move
SELECT m.store_key, m.product_key, d.year_month, SUM(m.qty) FROM (
  SELECT store_key, product_key, receipt_date_key AS date_key, quantity AS qty FROM fact_purchase_receipt
  UNION ALL
  SELECT store_key, product_key, date_key, -quantity FROM fact_sales_daily
) m CROSS JOIN stock_window w JOIN dim_date d ON d.date_key = m.date_key
WHERE m.date_key BETWEEN w.lo AND w.hi GROUP BY 1, 2, 3;
INSERT INTO agg_stock_month
SELECT m.year_month, b.store_key, b.product_key,
       b.begin_qty + SUM(COALESCE(v.qty, 0)) OVER (PARTITION BY b.store_key, b.product_key ORDER BY m.year_month)
FROM agg_stock_balance b
CROSS JOIN (SELECT DISTINCT d.year_month FROM dim_date d, stock_window w WHERE d.date_key BETWEEN w.lo AND w.hi) m
LEFT JOIN stock_move v ON v.store_key = b.store_key AND v.product_key = b.product_key AND v.year_month = m.year_month
WHERE b.in_begin = 1 OR b.in_receipt = 1 OR b.in_sales = 1;
DROP TABLE temp.stock_move;
DROP TABLE temp.stock_window;

-- Mart 01: một dòng mỗi PO. order_date là ngày đặt hiệu lực; po_status cho biết ngày còn tranh chấp hay không.
-- Nguồn không có lượng đặt riêng, nên "đủ hàng" là lần nhận cuối quan sát được.
CREATE VIEW mart_01_procurement AS
SELECT p.po_number, v.vendor_number, v.vendor_name, p.eff_order_date AS order_date, p.first_receipt_date, p.last_receipt_date,
  CAST(julianday(p.last_receipt_date) - julianday(p.eff_order_date) AS INTEGER) AS days_to_full_receipt,
  r.receipt_lines, r.store_count, r.sku_count, r.quantity, r.amount_cents / 100.0 AS po_amount,
  i.has_approval,                         -- NULL nếu PO chưa ghép hóa đơn
  i.match_method, i.match_needs_review, p.po_status, p.chosen_side
FROM agg_po_receipt r JOIN dim_po p ON p.po_key = r.po_key
JOIN dim_vendor v ON v.vendor_number = p.vendor_number
LEFT JOIN fact_ap_invoice i ON i.po_key = r.po_key AND i.po_key <> 0;

-- Mart 02: một dòng mỗi hóa đơn, kể cả chưa ghép. Cước không phân bổ xuống dòng nhận hay SKU.
-- PO và hóa đơn ghép 1-1 nên mỗi PO có một dòng cước. invoice_date và pay_date là ngày hiệu lực; hóa đơn chưa ghép
-- dùng ngày ghi trên hóa đơn. Ngày gốc trên hóa đơn vẫn ở fact_ap_invoice.
CREATE VIEW mart_02_freight_ap AS
SELECT i.source_row_no AS invoice_id, p.po_number, i.invoice_po_number, v.vendor_number, v.vendor_name,
  COALESCE(p.eff_invoice_date, di.full_date) AS invoice_date, COALESCE(p.eff_pay_date, dp.full_date) AS pay_date,
  i.quantity, i.amount_cents / 100.0 AS invoice_amount, i.freight_cents / 100.0 AS freight_amount,
  1.0 * i.freight_cents / NULLIF(i.amount_cents, 0) AS freight_rate,
  CAST(julianday(COALESCE(p.eff_pay_date, dp.full_date))
       - julianday(COALESCE(p.eff_invoice_date, di.full_date)) AS INTEGER) AS days_to_pay,
  i.match_method, i.match_needs_review, p.po_status, p.chosen_side
FROM fact_ap_invoice i JOIN dim_po p ON p.po_key = i.po_key JOIN dim_vendor v ON v.vendor_key = i.vendor_key
JOIN dim_date di ON di.date_key = i.invoice_date_key JOIN dim_date dp ON dp.date_key = i.pay_date_key;

-- Mart 03: một dòng mỗi cặp cửa hàng x SKU. Nguồn vắng được tính là 0; cột in_* cho biết
-- 0 là quan sát được hay là giả định.
CREATE VIEW mart_03_inventory_balance AS
SELECT s.store_number, s.city, d.brand, d.description, b.begin_qty, b.received_qty, b.sold_qty, b.end_qty,
  b.begin_qty + b.received_qty - b.sold_qty AS expected_end_qty,
  b.end_qty - (b.begin_qty + b.received_qty - b.sold_qty) AS difference_qty,
  (b.end_qty = b.begin_qty + b.received_qty - b.sold_qty) AS is_balanced,
  b.in_begin, b.in_receipt, b.in_sales, b.in_end
FROM agg_stock_balance b JOIN dim_store s USING (store_key) JOIN dim_product d USING (product_key);

-- Mart 04: một dòng mỗi tháng x SKU. Giá vốn là PurchasePrice danh mục, không phải FIFO hay bình quân;
-- chưa trừ cước và thuế. Giá mua thiếu hoặc bằng 0 được coi là chưa có giá vốn (một SKU có giá mua 0 trong
-- danh mục), nên chi phí và biên là NULL; dim_product vẫn giữ giá 0 gốc. Tỷ lệ theo ngành phải là
-- SUM(margin) / SUM(sales) trên các dòng có giá vốn, không lấy trung bình estimated_margin_rate.
-- Cần lọc theo cửa hàng thì dùng fact.
CREATE VIEW mart_04_sales_margin AS
SELECT a.year_month, d.brand, d.description, d.classification_code, d.classification_name,
  a.quantity, a.selling_days, a.sales_cents / 100.0 AS sales_amount, a.excise_tax_cents / 100.0 AS excise_tax,
  a.quantity * NULLIF(d.purchase_price_cents, 0) / 100.0 AS estimated_cost,
  (a.sales_cents - a.quantity * NULLIF(d.purchase_price_cents, 0)) / 100.0 AS estimated_gross_margin,
  1.0 * (a.sales_cents - a.quantity * NULLIF(d.purchase_price_cents, 0)) / NULLIF(a.sales_cents, 0)
    AS estimated_margin_rate
FROM agg_sales_month a JOIN dim_product d USING (product_key);

-- View thập phân cho Power BI: đủ cột của fact, cột *_cents đổi thành /100.0 và bỏ hậu tố.
CREATE VIEW v_fact_sales_daily AS
SELECT source_row_no, date_key, store_key, product_key, vendor_key, quantity,
       unit_price_cents / 100.0 AS unit_price, sales_cents / 100.0 AS sales_amount,
       excise_tax_cents / 100.0 AS excise_tax
FROM fact_sales_daily;
CREATE VIEW v_fact_purchase_receipt AS
SELECT source_row_no, receipt_date_key, order_date_key, store_key, product_key, vendor_key, po_key, quantity,
       unit_cost_cents / 100.0 AS unit_cost, amount_cents / 100.0 AS amount
FROM fact_purchase_receipt;
CREATE VIEW v_fact_inventory_snapshot AS
SELECT snapshot_key, snapshot_type, source_row_no, inventory_id, date_key, store_key, product_key, on_hand,
       unit_price_cents / 100.0 AS unit_price
FROM fact_inventory_snapshot;
CREATE VIEW v_fact_ap_invoice AS
SELECT source_row_no, vendor_key, po_key, invoice_po_number, order_date_key, invoice_date_key, pay_date_key,
       quantity, amount_cents / 100.0 AS amount, freight_cents / 100.0 AS freight_amount,
       has_approval, match_method, match_needs_review
FROM fact_ap_invoice;
CREATE VIEW v_dim_product AS
SELECT product_key, brand, description, size, volume_ml, classification_code, classification_name,
       list_price_cents / 100.0 AS list_price, purchase_price_cents / 100.0 AS purchase_price, in_price_list
FROM dim_product;
