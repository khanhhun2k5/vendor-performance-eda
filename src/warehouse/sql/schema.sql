-- DDL warehouse.db. Không dùng STRICT vì STRICT không cho kiểu khai báo DATE mà ODBC cần để nhận ra ngày.
-- Tiền lưu INTEGER cent; số thập phân chỉ xuất hiện ở view v_* và mart_*.
CREATE TABLE etl_run (run_id TEXT PRIMARY KEY, staging_run_id TEXT NOT NULL, built_at TEXT NOT NULL);

-- audit_po_match và dq_result: DDL giống hệt staging, nội dung được chép từ staging.db.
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
  CHECK (po_number IS NOT NULL OR invoice_row_no IS NOT NULL)
);
CREATE TABLE dq_result (
  check_code TEXT NOT NULL, stage TEXT NOT NULL, level TEXT NOT NULL,
  passed INTEGER NOT NULL, violations INTEGER,
  expected INTEGER, actual INTEGER,
  description TEXT NOT NULL,
  PRIMARY KEY (stage, check_code)
);

CREATE TABLE dim_product (               -- grain: một Brand (SKU)
  product_key INTEGER PRIMARY KEY,
  brand INTEGER UNIQUE,                  -- NULL chỉ ở thành viên 0
  description TEXT, size TEXT, volume_ml REAL,
  classification_code TEXT, classification_name TEXT NOT NULL,
  list_price_cents INTEGER, purchase_price_cents INTEGER,
  in_price_list INTEGER NOT NULL CHECK (in_price_list IN (0,1))
);
CREATE TABLE dim_store (
  store_key INTEGER PRIMARY KEY, store_number INTEGER UNIQUE,
  city TEXT, city_source TEXT            -- begin_inventory | end_inventory | NULL
);
CREATE TABLE dim_vendor (
  vendor_key INTEGER PRIMARY KEY, vendor_number INTEGER UNIQUE,
  vendor_name TEXT, name_count INTEGER NOT NULL   -- > 1: có nhiều tên ở nguồn
);
CREATE TABLE dim_date (
  date_key INTEGER PRIMARY KEY,          -- YYYYMMDD
  full_date DATE NOT NULL UNIQUE, year INTEGER NOT NULL, quarter INTEGER NOT NULL,
  month INTEGER NOT NULL, month_name TEXT NOT NULL, year_month TEXT NOT NULL, -- 'Tháng 1', '2024-01'
  day INTEGER NOT NULL, weekday INTEGER NOT NULL, weekday_name TEXT NOT NULL, -- ISO: 1 = Thứ Hai
  is_weekend INTEGER NOT NULL
);
CREATE TABLE dim_po (                    -- grain: một PO theo purchases
  po_key INTEGER PRIMARY KEY, po_number INTEGER UNIQUE,
  vendor_number INTEGER, order_date DATE, first_receipt_date DATE, last_receipt_date DATE
);

CREATE TABLE fact_sales_daily (          -- grain: cửa hàng x SKU x ngày bán
  source_row_no INTEGER PRIMARY KEY,
  date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  vendor_key INTEGER NOT NULL REFERENCES dim_vendor(vendor_key),
  quantity INTEGER NOT NULL, unit_price_cents INTEGER NOT NULL,
  sales_cents INTEGER NOT NULL, excise_tax_cents INTEGER NOT NULL
);
CREATE TABLE fact_purchase_receipt (     -- grain: PO x cửa hàng x SKU x ngày nhận
  source_row_no INTEGER PRIMARY KEY,
  receipt_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  order_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  vendor_key INTEGER NOT NULL REFERENCES dim_vendor(vendor_key),
  po_key INTEGER NOT NULL REFERENCES dim_po(po_key),
  quantity INTEGER NOT NULL, unit_cost_cents INTEGER NOT NULL, amount_cents INTEGER NOT NULL
);
CREATE TABLE fact_inventory_snapshot (   -- grain: mốc x cửa hàng x SKU; tồn không cộng qua hai mốc
  snapshot_key INTEGER PRIMARY KEY,
  snapshot_type TEXT NOT NULL CHECK (snapshot_type IN ('BEGIN','END')),
  source_row_no INTEGER NOT NULL, inventory_id TEXT NOT NULL,   -- mã gốc
  date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  store_key INTEGER NOT NULL REFERENCES dim_store(store_key),
  product_key INTEGER NOT NULL REFERENCES dim_product(product_key),
  on_hand INTEGER NOT NULL, unit_price_cents INTEGER NOT NULL
);
CREATE TABLE fact_ap_invoice (           -- grain: một hóa đơn
  source_row_no INTEGER PRIMARY KEY,
  vendor_key INTEGER NOT NULL REFERENCES dim_vendor(vendor_key),
  po_key INTEGER NOT NULL REFERENCES dim_po(po_key),      -- qua audit_po_match; 0 nếu chưa ghép
  invoice_po_number INTEGER NOT NULL,                     -- số gốc trên hóa đơn
  order_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),   -- PODate ghi trên hóa đơn
  invoice_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  pay_date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
  quantity INTEGER NOT NULL, amount_cents INTEGER NOT NULL, freight_cents INTEGER NOT NULL,
  has_approval INTEGER NOT NULL CHECK (has_approval IN (0,1)),
  match_method TEXT NOT NULL, match_needs_review INTEGER NOT NULL
);
