"""Kho dữ liệu bán lẻ rượu: CSV gốc -> staging.db -> warehouse.db.

Kiến trúc theo docs/data-warehouse.html. Hai bước phát hành độc lập:

1. :func:`warehouse.staging.build_staging` nạp 7 CSV (data/raw, chỉ đọc) vào staging.db,
   ghép PO với hóa đơn (audit_po_match) và chạy kiểm tra stage load, match.
2. :func:`warehouse.build.build_warehouse` dựng 5 dim, 4 fact, các bảng agg, 4 view mart
   và lớp chỉ số kpi_* vào warehouse.db từ staging.db và po_resolution.csv, chạy kiểm tra stage warehouse.

Chỉ dùng thư viện chuẩn (csv, sqlite3, decimal, tomllib). Chạy: ``python -m warehouse``.
"""

__version__ = "0.1.0"
