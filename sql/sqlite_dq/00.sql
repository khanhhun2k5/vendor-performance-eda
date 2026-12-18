.bail on
PRAGMA cache_size=-100000;
.mode csv
.import data/raw/purchase_prices.csv purchase_prices
.import data/raw/vendor_invoice.csv vendor_invoice
.import data/raw/begin_inventory.csv begin_inventory
.import data/raw/end_inventory.csv end_inventory
.import data/raw/vendor_sales_summary.csv vendor_sales_summary
.import data/raw/purchases.csv purchases
.import data/raw/sales.csv sales
