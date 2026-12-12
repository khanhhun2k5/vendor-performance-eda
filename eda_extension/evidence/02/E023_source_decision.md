# E023 Nguồn chính và nguồn đối soát
- **Nguồn tính chính**: 7 CSV `data/raw/*.csv` → `eda_extension/work/vpa.duckdb` (lib/load.py, kiểu khai báo chặt, thêm `row_no`).
- **Nguồn đối soát**: `data/interim/staging.db` (SQLite, nạp từ cùng CSV bởi `src/data_loader.py`). Chỉ dùng ở E022, E027, E030–E034.
- **Không dùng**: `data/raw/inventory.db` (vắng trên máy; README dự án cũng loại bỏ).
- Tránh nạp hai lần: không có bảng nào hợp nhất hai nguồn; số liệu công bố chỉ đến từ DuckDB.
