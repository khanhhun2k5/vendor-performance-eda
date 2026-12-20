-- Bảng hỗ trợ của staging.db (7 bảng nguồn được sinh từ config.SOURCES).
CREATE TABLE etl_run (
  run_id TEXT PRIMARY KEY,               -- datetime UTC ISO, có micro giây
  built_at TEXT NOT NULL
);
CREATE TABLE load_audit (
  source TEXT PRIMARY KEY, file_name TEXT NOT NULL, file_bytes INTEGER NOT NULL,
  sha256 TEXT NOT NULL,
  rows_read INTEGER NOT NULL, rows_loaded INTEGER NOT NULL, rows_rejected INTEGER NOT NULL,
  is_reference_only INTEGER NOT NULL
);
CREATE TABLE rejected_row (               -- mỗi dòng lỗi đúng 1 bản ghi, gom mọi lý do
  source TEXT NOT NULL, row_no INTEGER NOT NULL,
  reasons TEXT NOT NULL,                  -- JSON: {"SalesDate": "ngày không hợp lệ"}
  raw_row TEXT NOT NULL,                  -- JSON mảng chuỗi gốc, ensure_ascii=False
  PRIMARY KEY (source, row_no)
);
CREATE TABLE audit_po_match (
  match_id INTEGER PRIMARY KEY,
  method TEXT NOT NULL CHECK (method IN
    ('exact','unique_group','date_order','unmatched_invoice','unmatched_po')),
  confidence TEXT NOT NULL CHECK (confidence IN ('high','medium','low','none')),
  needs_review INTEGER NOT NULL CHECK (needs_review IN (0,1)),
  vendor_number INTEGER NOT NULL,
  po_number INTEGER UNIQUE,               -- số PO theo purchases
  invoice_row_no INTEGER UNIQUE,          -- vendor_invoice.row_no
  invoice_po_number INTEGER,              -- số PO gốc ghi trên hóa đơn, không sửa
  quantity INTEGER NOT NULL, amount_cents INTEGER NOT NULL,
  po_order_date DATE, invoice_order_date DATE,
  order_gap_days INTEGER,                 -- hóa đơn trừ PO
  po_invoice_date DATE, invoice_date DATE, -- InvoiceDate theo purchases và theo hóa đơn
  invoice_gap_days INTEGER,               -- chỉ làm bằng chứng kiểm tra, không dùng để ghép
  po_pay_date DATE, invoice_pay_date DATE, -- PayDate theo purchases và theo hóa đơn
  -- Đánh dấu chỗ lệch giữa hai phía của cặp đã ghép (1 = khác nhau); NULL khi chưa ghép.
  diff_po_number INTEGER, diff_order_date INTEGER, diff_invoice_date INTEGER, diff_pay_date INTEGER,
  has_diff INTEGER,                        -- 1 nếu có ít nhất một chỗ lệch
  CHECK (po_number IS NOT NULL OR invoice_row_no IS NOT NULL)
);
CREATE TABLE dq_result (
  check_code TEXT NOT NULL, stage TEXT NOT NULL, level TEXT NOT NULL,
  passed INTEGER NOT NULL, violations INTEGER,
  expected INTEGER, actual INTEGER,       -- chỉ dùng cho kiểm tra tham chiếu
  description TEXT NOT NULL,
  PRIMARY KEY (stage, check_code)
);
