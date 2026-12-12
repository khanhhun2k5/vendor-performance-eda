# Kho dữ liệu: Vendor Performance Analysis (EDA)

Phân tích khám phá bộ dữ liệu bán lẻ rượu năm 2024 (Kaggle *Vendor Performance Analysis*). Mô tả từng cột xem tại [data/data_dictionary.md](data/data_dictionary.md). Tóm tắt kết quả xem tại [reports/eda_findings.md](reports/eda_findings.md).

## Cấu trúc

| Thư mục | Nội dung |
| --- | --- |
| `docs/` | [Kiến trúc kho dữ liệu](docs/KIEN_TRUC_KHO.md) và [checklist 400 phép kiểm EDA](docs/CHECKLIST_EDA_400.md) |
| `docs/references/` | Sách tham khảo PDF lưu cục bộ |
| `eda_extension/` | Chạy các nhóm kiểm tra qua phần 05 của notebook, ghi [tiến độ](eda_extension/progress.csv) và lưu bằng chứng trong `evidence/` |
| `data/raw/` | **6 CSV nguồn** + `vendor_sales_summary.csv` (chỉ để kiểm chứng). `inventory.db` **không được dùng** |
| `data/interim/staging.db` | CSV nạp nguyên trạng vào SQLite (`sql/staging`) |
| `data/processed/analytics.db` | Bảng tổng hợp do `sql/build` sinh ra (~89 MB) |
| `sql/` | `staging/` nạp CSV, `build/` dựng mart và kiểm chứng, `queries/` chứa truy vấn cho notebook, `templates/` chứa mẫu profiling. Xem [sql/README.md](sql/README.md) |
| `src/` | `config` (đường dẫn), `data_loader` (build + chạy SQL), `preprocessing` (thống kê, Pareto, định dạng), `visualization` (biểu đồ xuất bản, bảng màu đậm) |
| [notebooks/EDA.ipynb](notebooks/EDA.ipynb) | Phần 01–04 phân tích dữ liệu, 05 chạy và đọc EDA mở rộng, 06 kiểm tra hình |
| [Kiểm tra 40 hình](reports/kiem_tra_hinh.md) | Phép tính đối chiếu, sai lệch ở bản gốc và cách đọc hình sau khi sửa |
| `reports/figure/` | Biểu đồ PNG 300 dpi + PDF |
| `reports/table/` | Bảng CSV xuất từ notebook |
| `reports/eda_findings.md` | Báo cáo tổng hợp phát hiện EDA và chất lượng dữ liệu |
| `tests/` | 22 test pytest: hàm thống kê và test tích hợp toàn bộ pipeline SQL trên CSV tổng hợp |

## Dữ liệu

Repo **không chứa dữ liệu** (khoảng 1,9 GB CSV). Tải bộ [Vendor Performance Analysis](https://www.kaggle.com/datasets/harshmadhavan/vendor-performance-analysis) trên Kaggle, rồi đặt 7 file CSV vào `data/raw/`:

```text
data/raw/begin_inventory.csv   end_inventory.csv   purchase_prices.csv
         purchases.csv         sales.csv           vendor_invoice.csv
         vendor_sales_summary.csv      # chỉ dùng để kiểm chứng
```

`staging.db` và `analytics.db` được sinh tự động từ các CSV này.

## Chạy

```bash
pip install -r requirements.txt
# Lần đầu: nạp CSV → staging.db rồi dựng analytics.db (~10 phút). Phần 01 cũng tự gọi bước này.
python -c "from src.data_loader import build_marts; build_marts()"
python -m pytest tests -q          # kiểm tra src/ + pipeline SQL (~3 s)
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1200 notebooks/EDA.ipynb
```

Chạy các ô từ trên xuống. Phần 05 mặc định đọc kết quả đã lưu. Đặt `RUN_EXTENSION = True` để tính lại các nhóm đã có mã, cập nhật bằng chứng và checklist. Phần 06 ghi nhận xét theo từng hình của bộ dữ liệu 2024.
