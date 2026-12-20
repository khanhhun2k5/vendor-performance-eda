-- Lớp chỉ số: một nơi định nghĩa công thức cho SQL, notebook và Power BI. Chạy sau marts.sql.
-- Giá vốn là PurchasePrice danh mục nên mọi chỉ số theo giá vốn là ước tính (giá thiếu hoặc bằng 0 thì bỏ khỏi phép tính).
-- Tỷ lệ luôn tính lại từ tử số và mẫu số cộng được, không lấy trung bình tỷ lệ.

-- Một dòng mỗi tháng x cửa hàng: mọi cột đều cộng được qua cửa hàng. Tháng nằm ngoài hai mốc tồn có cột tồn NULL.
CREATE TABLE agg_store_month (year_month TEXT NOT NULL,
  store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  sales_qty INTEGER NOT NULL, sales_cents INTEGER NOT NULL,
  costed_sales_cents INTEGER NOT NULL,    -- doanh thu của SKU có giá vốn
  cost_cents INTEGER NOT NULL,            -- giá vốn ước tính của lượng bán
  end_qty INTEGER, end_cost_cents INTEGER,
  PRIMARY KEY (year_month, store_key)) WITHOUT ROWID;
INSERT INTO agg_store_month
SELECT year_month, store_key, SUM(sales_qty), SUM(sales_cents), SUM(costed_sales_cents), SUM(cost_cents),
       SUM(end_qty), SUM(end_cost_cents)
FROM (
  SELECT a.year_month, a.store_key, a.quantity AS sales_qty, a.sales_cents,
         CASE WHEN d.purchase_price_cents > 0 THEN a.sales_cents ELSE 0 END AS costed_sales_cents,
         a.quantity * COALESCE(d.purchase_price_cents, 0) AS cost_cents, NULL AS end_qty, NULL AS end_cost_cents
    FROM agg_sales_store_month a JOIN dim_product d USING (product_key)
  UNION ALL
  SELECT m.year_month, m.store_key, 0, 0, 0, 0, m.end_qty, m.end_qty * COALESCE(d.purchase_price_cents, 0)
    FROM agg_stock_month m JOIN dim_product d USING (product_key)
) GROUP BY year_month, store_key;

-- Thành phần cộng được theo phạm vi: scope = 'store' (một cửa hàng) hoặc 'chain' (toàn chuỗi, store_key NULL).
CREATE VIEW kpi_component AS
WITH m AS (
  SELECT store_key, SUM(sales_qty) AS sales_qty, SUM(sales_cents) AS sales_cents,
         SUM(costed_sales_cents) AS costed_sales_cents, SUM(cost_cents) AS cost_cents,
         SUM(end_cost_cents) AS month_end_cost_cents
  FROM agg_store_month GROUP BY store_key),
b AS (
  SELECT b.store_key, SUM(b.begin_qty) AS begin_qty, SUM(b.received_qty) AS received_qty, SUM(b.sold_qty) AS sold_qty,
         SUM(b.begin_qty * COALESCE(d.purchase_price_cents, 0)) AS begin_cost_cents,
         SUM(b.end_qty * COALESCE(d.purchase_price_cents, 0)) AS end_cost_cents,
         SUM(b.in_end) AS end_pairs, SUM(b.in_end = 1 AND b.end_qty = 0) AS empty_pairs
  FROM agg_stock_balance b JOIN dim_product d USING (product_key) GROUP BY b.store_key),
s AS (SELECT b.*, COALESCE(m.sales_qty, 0) AS sales_qty, COALESCE(m.sales_cents, 0) AS sales_cents,
             COALESCE(m.costed_sales_cents, 0) AS costed_sales_cents, COALESCE(m.cost_cents, 0) AS cost_cents,
             COALESCE(m.month_end_cost_cents, 0) AS month_end_cost_cents
      FROM b LEFT JOIN m USING (store_key))
SELECT 'store' AS scope, store_key, sales_qty, sales_cents, costed_sales_cents, cost_cents, begin_qty, received_qty,
       sold_qty, begin_cost_cents, end_cost_cents, month_end_cost_cents, end_pairs, empty_pairs FROM s
UNION ALL
SELECT 'chain', NULL, SUM(sales_qty), SUM(sales_cents), SUM(costed_sales_cents), SUM(cost_cents), SUM(begin_qty),
       SUM(received_qty), SUM(sold_qty), SUM(begin_cost_cents), SUM(end_cost_cents), SUM(month_end_cost_cents),
       SUM(end_pairs), SUM(empty_pairs) FROM s;

-- Hai bảng chỉ số dưới đây là bảng chứ không phải view: chỉ vài chục dòng, có kiểu khai báo cho ODBC, và DuckDB 2.0.1
-- dịch sai SQL của view khi đọc SQLite qua ATTACH.

-- Chỉ số bán và tồn. Số chính dùng tồn bình quân của tồn đầu kỳ và mọi cuối tháng; hậu tố _2_points chỉ dùng hai mốc.
-- is_full_period = 0: cửa hàng không bán đủ mọi tháng của kỳ, không xếp hạng chung với cửa hàng đủ kỳ.
-- Giá vốn gồm cả lượng bán ngoài hai mốc tồn (nếu có), còn tồn bình quân thì không; kiểm tra L08 và W15 cảnh báo việc này.
CREATE TABLE kpi_sales_stock (scope TEXT NOT NULL, store_number INTEGER, city TEXT,
  selling_months INTEGER NOT NULL, is_full_period INTEGER NOT NULL,
  sales_qty INTEGER NOT NULL, sales_amount REAL NOT NULL, avg_price REAL, estimated_cost REAL NOT NULL,
  estimated_gross_margin REAL NOT NULL, estimated_margin_rate REAL, avg_stock_cost REAL, turnover REAL,
  days_of_stock REAL, gmroi REAL, avg_stock_cost_2_points REAL, turnover_2_points REAL, gmroi_2_points REAL,
  sell_through REAL, out_of_stock_rate REAL);
INSERT INTO kpi_sales_stock
WITH win AS (
  SELECT (SELECT COUNT(DISTINCT year_month) FROM agg_store_month WHERE end_qty IS NOT NULL) AS months,
         (SELECT julianday(MAX(full_date)) - julianday(MIN(full_date)) + 1
          FROM dim_date WHERE date_key IN (SELECT date_key FROM fact_inventory_snapshot)) AS days),
k AS (SELECT c.*, 1.0 * (c.begin_cost_cents + c.month_end_cost_cents) / (w.months + 1) AS avg_cost,
             (c.begin_cost_cents + c.end_cost_cents) / 2.0 AS avg_cost_2, w.days
      FROM kpi_component c CROSS JOIN win w),
sold AS (SELECT store_key, year_month FROM agg_store_month              -- chỉ tháng trong kỳ, bỏ tháng ngoài hai mốc tồn
         WHERE sales_qty > 0 AND year_month IN (SELECT year_month FROM agg_store_month WHERE end_qty IS NOT NULL)),
n AS (SELECT store_key, COUNT(DISTINCT year_month) AS months FROM sold GROUP BY store_key
      UNION ALL SELECT NULL, COUNT(DISTINCT year_month) FROM sold)
SELECT k.scope, s.store_number, s.city, COALESCE(n.months, 0), COALESCE(n.months, 0) = (SELECT months FROM win),
  k.sales_qty, k.sales_cents / 100.0 AS sales_amount,
  k.sales_cents / 100.0 / NULLIF(k.sales_qty, 0) AS avg_price,
  k.cost_cents / 100.0 AS estimated_cost,
  (k.costed_sales_cents - k.cost_cents) / 100.0 AS estimated_gross_margin,
  1.0 * (k.costed_sales_cents - k.cost_cents) / NULLIF(k.costed_sales_cents, 0) AS estimated_margin_rate,
  k.avg_cost / 100.0 AS avg_stock_cost, k.cost_cents / NULLIF(k.avg_cost, 0) AS turnover,
  k.days * k.avg_cost / NULLIF(k.cost_cents, 0) AS days_of_stock,
  (k.costed_sales_cents - k.cost_cents) / NULLIF(k.avg_cost, 0) AS gmroi,
  k.avg_cost_2 / 100.0 AS avg_stock_cost_2_points, k.cost_cents / NULLIF(k.avg_cost_2, 0) AS turnover_2_points,
  (k.costed_sales_cents - k.cost_cents) / NULLIF(k.avg_cost_2, 0) AS gmroi_2_points,
  1.0 * k.sold_qty / NULLIF(k.begin_qty + k.received_qty, 0) AS sell_through,
  1.0 * k.empty_pairs / NULLIF(k.end_pairs, 0) AS out_of_stock_rate
FROM k LEFT JOIN dim_store s ON s.store_key = k.store_key LEFT JOIN n ON n.store_key IS k.store_key;

-- Chỉ số mua hàng và thanh toán: một dòng mỗi tháng của ngày hóa đơn hiệu lực, và một dòng toàn chuỗi.
-- disputed_invoices phải hiện cạnh mọi chỉ số theo ngày.
CREATE TABLE kpi_purchasing (scope TEXT NOT NULL, year_month TEXT, invoices INTEGER NOT NULL,
  disputed_invoices INTEGER NOT NULL, invoice_amount REAL NOT NULL, freight_amount REAL NOT NULL, freight_rate REAL,
  approval_rate REAL, days_to_full_receipt REAL, days_to_pay REAL);
INSERT INTO kpi_purchasing
WITH i AS (
  SELECT substr(f.invoice_date, 1, 7) AS year_month, f.invoice_amount, f.freight_amount, f.days_to_pay, f.po_status,
         a.has_approval, p.days_to_full_receipt
  FROM mart_02_freight_ap f JOIN fact_ap_invoice a ON a.source_row_no = f.invoice_id
  LEFT JOIN mart_01_procurement p ON p.po_number = f.po_number)
SELECT 'month' AS scope, year_month, COUNT(*) AS invoices, SUM(po_status = 'tranh_chap') AS disputed_invoices,
  ROUND(SUM(invoice_amount), 2) AS invoice_amount, ROUND(SUM(freight_amount), 2) AS freight_amount,
  SUM(freight_amount) / NULLIF(SUM(invoice_amount), 0) AS freight_rate, AVG(has_approval) AS approval_rate,
  AVG(days_to_full_receipt) AS days_to_full_receipt, AVG(days_to_pay) AS days_to_pay
FROM i GROUP BY year_month
UNION ALL
SELECT 'chain', NULL, COUNT(*), SUM(po_status = 'tranh_chap'), ROUND(SUM(invoice_amount), 2),
  ROUND(SUM(freight_amount), 2), SUM(freight_amount) / NULLIF(SUM(invoice_amount), 0), AVG(has_approval),
  AVG(days_to_full_receipt), AVG(days_to_pay) FROM i;

-- Từ điển chỉ số. can_publish = 0: mục A04 của tài liệu nghiệp vụ chưa cho công bố, chỉ dùng nội bộ.
CREATE TABLE kpi_definition (source_table TEXT NOT NULL, column_name TEXT NOT NULL, name TEXT NOT NULL,
  formula TEXT NOT NULL, unit TEXT NOT NULL, is_estimate INTEGER NOT NULL, can_publish INTEGER NOT NULL,
  PRIMARY KEY (source_table, column_name)) WITHOUT ROWID;
INSERT INTO kpi_definition VALUES
 ('kpi_sales_stock', 'selling_months', 'Số tháng có bán', 'Đếm tháng giữa hai mốc tồn có lượng bán lớn hơn 0', 'tháng', 0, 1),
 ('kpi_sales_stock', 'is_full_period', 'Đủ kỳ', '1 nếu bán ở mọi tháng giữa hai mốc tồn; chỉ xếp hạng cửa hàng đủ kỳ', '0 hoặc 1', 0, 1),
 ('kpi_sales_stock', 'sales_amount', 'Doanh thu', 'Tổng thành tiền bán', 'USD', 0, 1),
 ('kpi_sales_stock', 'sales_qty', 'Lượng bán', 'Tổng số lượng bán', 'đơn vị', 0, 1),
 ('kpi_sales_stock', 'avg_price', 'Giá bán bình quân', 'Doanh thu / lượng bán', 'USD', 0, 1),
 ('kpi_sales_stock', 'estimated_cost', 'Giá vốn ước tính', 'Tổng lượng bán x giá mua danh mục', 'USD', 1, 0),
 ('kpi_sales_stock', 'estimated_gross_margin', 'Lãi gộp ước tính', 'Doanh thu của SKU có giá vốn - giá vốn', 'USD', 1, 0),
 ('kpi_sales_stock', 'estimated_margin_rate', 'Biên gộp ước tính', 'Lãi gộp / doanh thu của SKU có giá vốn', 'tỷ lệ', 1, 0),
 ('kpi_sales_stock', 'avg_stock_cost', 'Tồn bình quân theo tháng', 'Trung bình của tồn đầu kỳ và mọi cuối tháng, theo giá mua danh mục', 'USD', 1, 0),
 ('kpi_sales_stock', 'turnover', 'Vòng quay tồn kho theo giá vốn', 'Giá vốn / tồn bình quân theo tháng. Khác K17, vốn tính theo lượng', 'lần mỗi kỳ', 1, 0),
 ('kpi_sales_stock', 'days_of_stock', 'Số ngày tồn kho', 'Số ngày của kỳ / vòng quay', 'ngày', 1, 0),
 ('kpi_sales_stock', 'gmroi', 'GMROI', 'Lãi gộp / tồn bình quân theo tháng', 'USD trên 1 USD tồn', 1, 0),
 ('kpi_sales_stock', 'avg_stock_cost_2_points', 'Tồn bình quân hai mốc', 'Trung bình của tồn đầu kỳ và cuối kỳ', 'USD', 1, 0),
 ('kpi_sales_stock', 'turnover_2_points', 'Vòng quay tồn kho, hai mốc', 'Giá vốn / tồn bình quân hai mốc, để đối chiếu', 'lần mỗi kỳ', 1, 0),
 ('kpi_sales_stock', 'gmroi_2_points', 'GMROI, hai mốc', 'Lãi gộp / tồn bình quân hai mốc, để đối chiếu', 'USD trên 1 USD tồn', 1, 0),
 ('kpi_sales_stock', 'sell_through', 'Tỷ lệ tiêu thụ', 'Lượng bán / (tồn đầu + lượng nhận)', 'tỷ lệ', 0, 0),
 ('kpi_sales_stock', 'out_of_stock_rate', 'Tỷ lệ cặp hết tồn cuối kỳ', 'Số cặp cửa hàng và SKU có tồn 0 / số cặp ở mốc cuối', 'tỷ lệ', 0, 1),
 ('kpi_purchasing', 'invoices', 'Số hóa đơn', 'Đếm hóa đơn theo tháng của ngày hóa đơn hiệu lực', 'hóa đơn', 0, 1),
 ('kpi_purchasing', 'disputed_invoices', 'Số hóa đơn tranh chấp', 'Đếm hóa đơn có trạng thái tranh_chap', 'hóa đơn', 0, 1),
 ('kpi_purchasing', 'invoice_amount', 'Tiền hàng trên hóa đơn', 'Tổng thành tiền hóa đơn', 'USD', 0, 1),
 ('kpi_purchasing', 'freight_amount', 'Cước nhập', 'Tổng cước, mỗi hóa đơn một lần', 'USD', 0, 1),
 ('kpi_purchasing', 'freight_rate', 'Tỷ lệ cước', 'Cước / tiền hàng', 'tỷ lệ', 0, 1),
 ('kpi_purchasing', 'approval_rate', 'Tỷ lệ hóa đơn có thông tin phê duyệt', 'Hóa đơn có thông tin / số hóa đơn', 'tỷ lệ', 0, 1),
 ('kpi_purchasing', 'days_to_full_receipt', 'Thời gian nhận đủ hàng', 'Ngày nhận cuối - ngày đặt hiệu lực, bình quân hóa đơn đã ghép. Luôn hiện cạnh disputed_invoices', 'ngày', 0, 1),
 ('kpi_purchasing', 'days_to_pay', 'Số ngày trả tiền', 'Ngày trả hiệu lực - ngày hóa đơn hiệu lực. Luôn hiện cạnh disputed_invoices', 'ngày', 0, 1);
