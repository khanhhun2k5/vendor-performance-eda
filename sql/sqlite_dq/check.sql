CREATE TEMP TABLE checks (name TEXT, actual INTEGER, expected INTEGER, CHECK(actual=expected));
INSERT INTO checks VALUES
('sales',(SELECT count(*) FROM sales),12825363),
('purchases',(SELECT count(*) FROM purchases),2372474),
('purchase_prices',(SELECT count(*) FROM purchase_prices),12261),
('vendor_invoice',(SELECT count(*) FROM vendor_invoice),5543),
('begin_inventory',(SELECT count(*) FROM begin_inventory),206529),
('end_inventory',(SELECT count(*) FROM end_inventory),224489),
('vendor_sales_summary',(SELECT count(*) FROM vendor_sales_summary),10692);
SELECT * FROM checks;
