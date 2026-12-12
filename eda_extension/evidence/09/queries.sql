-- Nhóm 09, run R20261213-031154. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E161]
SELECT 'I'||lpad(row_no::VARCHAR, 4, '0') inv_id, row_no, PONumber inv_po, VendorNumber inv_vendor, Quantity inv_qty,
                      round(Dollars*100)::BIGINT inv_cents, Dollars inv_usd, round(Freight*100)::BIGINT freight_cents, Freight, PODate inv_podate,
                      InvoiceDate inv_date, PayDate inv_pay, Approval FROM vendor_invoice ORDER BY row_no;

-- [E180]
SELECT VendorNumber, max(FreightCost) vss_freight, count(DISTINCT FreightCost) n_val FROM vendor_sales_summary GROUP BY 1;
