CREATE TEMP TABLE po_sum AS
SELECT po_number, MIN(vendor_number) AS vendor_number, MIN(po_date) AS po_date,
       MIN(invoice_date) AS invoice_date, MIN(pay_date) AS pay_date,
       SUM(quantity) AS quantity, SUM(dollars_cents) AS amount_cents
FROM purchases GROUP BY po_number;
CREATE UNIQUE INDEX temp.ux_po_sum ON po_sum(po_number);

INSERT INTO audit_po_match (method, confidence, needs_review, vendor_number, po_number,
  invoice_row_no, invoice_po_number, quantity, amount_cents, po_order_date, invoice_order_date,
  order_gap_days, po_invoice_date, invoice_date, invoice_gap_days)
SELECT 'exact','high',0, i.vendor_number, p.po_number, i.row_no, i.po_number,
       i.quantity, i.dollars_cents, p.po_date, i.po_date, 0,
       p.invoice_date, i.invoice_date,
       CAST(julianday(i.invoice_date) - julianday(p.invoice_date) AS INTEGER)
FROM vendor_invoice i
JOIN po_sum p ON p.po_number = i.po_number AND p.vendor_number = i.vendor_number
 AND p.po_date = i.po_date AND p.quantity = i.quantity AND p.amount_cents = i.dollars_cents
ORDER BY i.row_no;

CREATE TEMP TABLE inv_left AS
SELECT i.*, ROW_NUMBER() OVER (PARTITION BY vendor_number, quantity, dollars_cents
                               ORDER BY po_date, po_number) AS rn,
       COUNT(*) OVER (PARTITION BY vendor_number, quantity, dollars_cents) AS n
FROM vendor_invoice i
WHERE NOT EXISTS (SELECT 1 FROM audit_po_match a WHERE a.invoice_row_no = i.row_no);

CREATE TEMP TABLE po_left AS
SELECT p.*, ROW_NUMBER() OVER (PARTITION BY vendor_number, quantity, amount_cents
                               ORDER BY po_date, po_number) AS rn,
       COUNT(*) OVER (PARTITION BY vendor_number, quantity, amount_cents) AS n
FROM po_sum p
WHERE NOT EXISTS (SELECT 1 FROM audit_po_match a WHERE a.po_number = p.po_number);

INSERT INTO audit_po_match (method, confidence, needs_review, vendor_number, po_number,
  invoice_row_no, invoice_po_number, quantity, amount_cents, po_order_date, invoice_order_date,
  order_gap_days, po_invoice_date, invoice_date, invoice_gap_days)
SELECT CASE WHEN i.n = 1 AND p.n = 1 THEN 'unique_group' ELSE 'date_order' END,
       CASE WHEN i.n = 1 AND p.n = 1 THEN 'medium' ELSE 'low' END,
       CASE WHEN i.n = 1 AND p.n = 1 AND i.po_date = p.po_date THEN 0 ELSE 1 END,
       i.vendor_number, p.po_number, i.row_no, i.po_number, i.quantity, i.dollars_cents,
       p.po_date, i.po_date, CAST(julianday(i.po_date) - julianday(p.po_date) AS INTEGER),
       p.invoice_date, i.invoice_date,
       CAST(julianday(i.invoice_date) - julianday(p.invoice_date) AS INTEGER)
FROM inv_left i
JOIN po_left p ON p.vendor_number = i.vendor_number AND p.quantity = i.quantity
 AND p.amount_cents = i.dollars_cents AND p.rn = i.rn AND p.n = i.n
WHERE ABS(julianday(i.po_date) - julianday(p.po_date)) <= (SELECT max_day_gap FROM param)
  AND i.invoice_date >= p.po_date
ORDER BY i.row_no;

INSERT INTO audit_po_match (method, confidence, needs_review, vendor_number, po_number,
  invoice_row_no, invoice_po_number, quantity, amount_cents, po_order_date, invoice_order_date,
  order_gap_days, po_invoice_date, invoice_date, invoice_gap_days)
SELECT 'unmatched_invoice','none',1, i.vendor_number, NULL, i.row_no, i.po_number, i.quantity,
       i.dollars_cents, NULL, i.po_date, NULL, NULL, i.invoice_date, NULL
FROM vendor_invoice i
WHERE NOT EXISTS (SELECT 1 FROM audit_po_match a WHERE a.invoice_row_no = i.row_no)
ORDER BY i.row_no;

INSERT INTO audit_po_match (method, confidence, needs_review, vendor_number, po_number,
  invoice_row_no, invoice_po_number, quantity, amount_cents, po_order_date, invoice_order_date,
  order_gap_days, po_invoice_date, invoice_date, invoice_gap_days)
SELECT 'unmatched_po','none',1, p.vendor_number, p.po_number, NULL, NULL, p.quantity,
       p.amount_cents, p.po_date, NULL, NULL, p.invoice_date, NULL, NULL
FROM po_sum p
WHERE NOT EXISTS (SELECT 1 FROM audit_po_match a WHERE a.po_number = p.po_number)
ORDER BY p.po_number;

UPDATE audit_po_match SET
  po_pay_date = (SELECT p.pay_date FROM po_sum p WHERE p.po_number = audit_po_match.po_number),
  invoice_pay_date = (SELECT i.pay_date FROM vendor_invoice i WHERE i.row_no = audit_po_match.invoice_row_no);
UPDATE audit_po_match SET
  diff_po_number = po_number <> invoice_po_number, diff_order_date = po_order_date <> invoice_order_date,
  diff_invoice_date = po_invoice_date <> invoice_date, diff_pay_date = po_pay_date <> invoice_pay_date
WHERE po_number IS NOT NULL AND invoice_row_no IS NOT NULL;
UPDATE audit_po_match SET has_diff = MAX(diff_po_number, diff_order_date, diff_invoice_date, diff_pay_date);

DROP TABLE temp.inv_left;
DROP TABLE temp.po_left;
DROP TABLE temp.po_sum;
