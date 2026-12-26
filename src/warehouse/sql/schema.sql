CREATE TABLE etl_run (run_id TEXT PRIMARY KEY, staging_run_id TEXT NOT NULL, built_at TEXT NOT NULL);

CREATE TABLE audit_po_match (
  match_id INTEGER PRIMARY KEY,
  method TEXT NOT NULL CHECK (method IN
    ('exact','unique_group','date_order','unmatched_invoice','unmatched_po')),
  confidence TEXT NOT NULL CHECK (confidence IN ('high','medium','low','none')),
  needs_review INTEGER NOT NULL CHECK (needs_review IN (0,1)),
  vendor_number INTEGER NOT NULL,
  po_number INTEGER UNIQUE,
  invoice_row_no INTEGER UNIQUE,
  invoice_po_number INTEGER,
  quantity INTEGER NOT NULL, amount_cents INTEGER NOT NULL,
  po_order_date DATE, invoice_order_date DATE,
  order_gap_days INTEGER,
  po_invoice_date DATE, invoice_date DATE,
  invoice_gap_days INTEGER,
  po_pay_date DATE, invoice_pay_date DATE,
  diff_po_number INTEGER, diff_order_date INTEGER, diff_invoice_date INTEGER, diff_pay_date INTEGER,
  has_diff INTEGER,
  CHECK (po_number IS NOT NULL OR invoice_row_no IS NOT NULL)
);
CREATE TABLE po_resolution (
  receipt_po_number INTEGER NOT NULL, invoice_po_number INTEGER NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('da_xac_minh','suy_ra_tu_mau')),
  chosen_side TEXT NOT NULL CHECK (chosen_side IN ('nhan_hang','hoa_don')),
  evidence_ref TEXT NOT NULL,
  approver_role TEXT NOT NULL, decided_on DATE NOT NULL,
  PRIMARY KEY (receipt_po_number, invoice_po_number)
);
CREATE TABLE dq_result (
  check_code TEXT NOT NULL, stage TEXT NOT NULL, level TEXT NOT NULL,
  passed INTEGER NOT NULL, violations INTEGER,
  expected INTEGER, actual INTEGER,
  description TEXT NOT NULL,
  PRIMARY KEY (stage, check_code)
);

CREATE TABLE dim_product (
  product_key INTEGER PRIMARY KEY,
  brand INTEGER UNIQUE,
  description TEXT, size TEXT, volume_ml REAL,
  classification_code TEXT, classification_name TEXT NOT NULL,
  list_price_cents INTEGER, purchase_price_cents INTEGER,
  in_price_list INTEGER NOT NULL CHECK (in_price_list IN (0,1))
);
CREATE TABLE dim_store (
  store_key INTEGER PRIMARY KEY, store_number INTEGER UNIQUE,
  city TEXT, city_source TEXT
);
CREATE TABLE dim_vendor (
  vendor_key INTEGER PRIMARY KEY, vendor_number INTEGER UNIQUE,
  vendor_name TEXT, name_count INTEGER NOT NULL
);
CREATE TABLE dim_date (
  date_key INTEGER PRIMARY KEY,
  full_date DATE NOT NULL UNIQUE, year INTEGER NOT NULL, quarter INTEGER NOT NULL,
  month INTEGER NOT NULL, month_name TEXT NOT NULL, year_month TEXT NOT NULL,
  day INTEGER NOT NULL, weekday INTEGER NOT NULL, weekday_name TEXT NOT NULL,
  is_weekend INTEGER NOT NULL
);
CREATE TABLE dim_po (
  po_key INTEGER PRIMARY KEY, po_number INTEGER UNIQUE,
  vendor_number INTEGER, order_date DATE, first_receipt_date DATE, last_receipt_date DATE,
  pur_invoice_date DATE, pur_pay_date DATE,
  inv_po_number INTEGER, inv_order_date DATE, inv_invoice_date DATE, inv_pay_date DATE,
  po_status TEXT NOT NULL CHECK (po_status IN
    ('da_khop','tranh_chap','da_xac_minh','suy_ra_tu_mau','chua_ghep')),
  chosen_side TEXT CHECK (chosen_side IN ('nhan_hang','hoa_don')),
  eff_order_date DATE, eff_invoice_date DATE, eff_pay_date DATE
);

CREATE TABLE fact_sales_daily (
  source_row_no INTEGER PRIMARY KEY,
  date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  vendor_key INTEGER NOT NULL REFERENCES dim_vendor(vendor_key),
  quantity INTEGER NOT NULL, unit_price_cents INTEGER NOT NULL,
  sales_cents INTEGER NOT NULL, excise_tax_cents INTEGER NOT NULL
);
CREATE TABLE fact_purchase_receipt (
  source_row_no INTEGER PRIMARY KEY,
  receipt_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  order_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  vendor_key INTEGER NOT NULL REFERENCES dim_vendor(vendor_key),
  po_key INTEGER NOT NULL REFERENCES dim_po(po_key),
  quantity INTEGER NOT NULL, unit_cost_cents INTEGER NOT NULL, amount_cents INTEGER NOT NULL
);
CREATE TABLE fact_inventory_snapshot (
  snapshot_key INTEGER PRIMARY KEY,
  snapshot_type TEXT NOT NULL CHECK (snapshot_type IN ('BEGIN','END')),
  source_row_no INTEGER NOT NULL, inventory_id TEXT NOT NULL,
  date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  on_hand INTEGER NOT NULL, unit_price_cents INTEGER NOT NULL
);
CREATE TABLE fact_ap_invoice (
  source_row_no INTEGER PRIMARY KEY,
  vendor_key INTEGER NOT NULL REFERENCES dim_vendor(vendor_key),
  po_key INTEGER NOT NULL REFERENCES dim_po(po_key),
  invoice_po_number INTEGER NOT NULL,
  order_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  invoice_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  pay_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  quantity INTEGER NOT NULL, amount_cents INTEGER NOT NULL, freight_cents INTEGER NOT NULL,
  has_approval INTEGER NOT NULL CHECK (has_approval IN (0,1)),
  match_method TEXT NOT NULL, match_needs_review INTEGER NOT NULL
);
