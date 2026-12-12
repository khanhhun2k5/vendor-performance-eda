-- Nhóm 05, run R20261213-030439. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E081]
regexp_full_match(col,'[0-9]{4}-[0-9]{2}-[0-9]{2}') AND try_strptime(col,'%Y-%m-%d') trên CSV all_varchar;

-- [E084]
SELECT d::DATE AS date FROM range(DATE '2023-12-20', DATE '2025-02-19' + INTERVAL 1 DAY, INTERVAL 1 DAY) t(d);

-- [E088]
WITH po AS (SELECT PONumber, min(PODate) po_d, min(ReceivingDate) recv_first, max(ReceivingDate) recv_last,
                                  min(InvoiceDate) inv_d, min(PayDate) pay_d FROM purchases GROUP BY 1)
               SELECT 'PODate' role, count(*) FILTER (WHERE po_d BETWEEN '2024-12-01' AND '2024-12-31') n_po_dec FROM po
               UNION ALL SELECT 'ReceivingDate(cuối)', count(*) FILTER (WHERE recv_last BETWEEN '2024-12-01' AND '2024-12-31') FROM po
               UNION ALL SELECT 'InvoiceDate', count(*) FILTER (WHERE inv_d BETWEEN '2024-12-01' AND '2024-12-31') FROM po
               UNION ALL SELECT 'PayDate', count(*) FILTER (WHERE pay_d BETWEEN '2024-12-01' AND '2024-12-31') FROM po;

-- [E089]
SELECT DISTINCT SalesDate FROM sales;

-- [E091]
SELECT DISTINCT ReceivingDate FROM purchases;

-- [E093]
WITH s AS (SELECT SalesDate d, count(DISTINCT Store) stores_sales, sum(SalesDollars) usd FROM sales GROUP BY 1),
                    r AS (SELECT ReceivingDate d, count(DISTINCT Store) stores_recv, sum(Quantity) qty_recv FROM purchases GROUP BY 1)
               SELECT * FROM s FULL JOIN r USING(d) ORDER BY d;

-- [E098]
SELECT count(DISTINCT PONumber) n_po, count(*) n_lines, sum(Dollars) usd FROM purchases
               WHERE PODate < '2024-01-01' AND ReceivingDate >= '2024-01-01';

-- [E099]
SELECT 'purchases dòng' lvl, count(*) FILTER (WHERE InvoiceDate>'2024-12-31') inv_2025, count(*) FILTER (WHERE PayDate>'2024-12-31') pay_2025,
                      sum(Dollars) FILTER (WHERE InvoiceDate>'2024-12-31') usd_inv_2025, sum(Dollars) FILTER (WHERE PayDate>'2024-12-31') usd_pay_2025 FROM purchases
               UNION ALL SELECT 'vendor_invoice', count(*) FILTER (WHERE InvoiceDate>'2024-12-31'), count(*) FILTER (WHERE PayDate>'2024-12-31'),
                      sum(Dollars) FILTER (WHERE InvoiceDate>'2024-12-31'), sum(Dollars) FILTER (WHERE PayDate>'2024-12-31') FROM vendor_invoice;

-- [E100]
SELECT strftime(PODate,'%Y-%m') po_month, strftime(ReceivingDate,'%Y-%m') recv_month, strftime(PayDate,'%Y-%m') pay_month,
                       count(*) n_lines, sum(Dollars) usd FROM purchases GROUP BY ALL ORDER BY ALL;
