-- Nhóm 01, run R20261213-033939. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E001]
WITH po AS (SELECT PONumber, VendorNumber, min(PODate) d0, max(ReceivingDate) d1, sum(Dollars) usd
                    FROM purchases GROUP BY 1,2)
        SELECT p.VendorNumber, sum(p.Dollars) spend_usd,
               (SELECT median(date_diff('day', d0, d1)) FROM po WHERE po.VendorNumber=p.VendorNumber) p50_lead_last_days,
               count(DISTINCT p.Brand) n_brand, count(DISTINCT p.Store) n_store
        FROM purchases p GROUP BY 1 ORDER BY spend_usd DESC;

-- [E003]
SELECT sum(s.SalesDollars)/sum(s.SalesQuantity) realized_unit_usd,
                        sum(s.SalesQuantity*pp.Price)/sum(s.SalesQuantity) catalog_unit_usd,
                        count(*) n_rows
                 FROM sales s JOIN purchase_prices pp USING(Brand);

-- [E004]
SELECT count(*) n_inv, sum(Freight) freight, count(DISTINCT VendorNumber) n_vendor FROM vendor_invoice;

-- [E006]
SELECT count(*) n,
        sum((ReceivingDate < PODate)::INT) recv_before_po,
        sum((InvoiceDate < ReceivingDate)::INT) inv_before_recv,
        sum((PayDate < InvoiceDate)::INT) pay_before_inv FROM purchases;

-- [E006]
SELECT count(*) n, sum((InvoiceDate<PODate)::INT) inv_before_po, sum((PayDate<InvoiceDate)::INT) pay_before_inv FROM vendor_invoice;

-- [E014]
SELECT 'sales' src, count(*) n, sum((year(SalesDate)=2024)::INT) n_2024 FROM sales
                  UNION ALL SELECT 'purchases', count(*), sum((year(ReceivingDate)=2024)::INT) FROM purchases;

-- [E015]
SELECT 'purchases.PODate<2024' c, count(*) n, sum(Dollars) usd FROM purchases WHERE PODate<'2024-01-01'
        UNION ALL SELECT 'purchases.InvoiceDate>2024', count(*), sum(Dollars) FROM purchases WHERE InvoiceDate>'2024-12-31'
        UNION ALL SELECT 'purchases.PayDate>2024', count(*), sum(Dollars) FROM purchases WHERE PayDate>'2024-12-31'
        UNION ALL SELECT 'vendor_invoice.PODate<2024', count(*), sum(Dollars) FROM vendor_invoice WHERE PODate<'2024-01-01'
        UNION ALL SELECT 'vendor_invoice.InvoiceDate>2024', count(*), sum(Dollars) FROM vendor_invoice WHERE InvoiceDate>'2024-12-31'
        UNION ALL SELECT 'vendor_invoice.PayDate>2024', count(*), sum(Dollars) FROM vendor_invoice WHERE PayDate>'2024-12-31';

-- [E018]
SELECT 'purchases PurchasePrice=0' c, count(*) n FROM purchases WHERE PurchasePrice=0
                 UNION ALL SELECT 'sales SalesPrice=0', count(*) FROM sales WHERE SalesPrice=0
                 UNION ALL SELECT 'purchase_prices Price=0', count(*) FROM purchase_prices WHERE Price=0;
