# Kho dữ liệu — Vendor Performance Analysis

Dự án phân tích khám phá dữ liệu (EDA) bán lẻ rượu năm 2024, từ kiểm tra chất lượng dữ liệu đến đánh giá nhà cung cấp, sản phẩm và tồn kho. Điểm vào là [notebooks/EDA.ipynb](notebooks/EDA.ipynb). Có thể xem ngay [kết quả phân tích](reports/eda_findings.md) và [bộ biểu đồ](reports/figure/) trên repo.

**Dashboard tự động** — [Mở bản công khai](https://vendor-performance-2024.pages.dev/) hoặc mở shortcut **Vendor Performance 2024** trên Desktop. Xem [kiến trúc, DAX và cách vận hành](docs/DASHBOARD_AUTO.md).

## 1. Đường dẫn dự án

Trên máy hiện tại, thư mục gốc là `D:\2026.1\Kho dữ liệu`. Nếu lưu dự án ở nơi khác, mở PowerShell tại thư mục chứa `README.md`. Các đường dẫn bên dưới đều tính từ thư mục đó.

| Đường dẫn | Nội dung |
| --- | --- |
| `data/raw/` | Nơi đặt 7 tệp CSV tải từ Kaggle. Tạo thư mục này khi thiết lập lần đầu. |
| `data/interim/staging.db` | SQLite chứa các bảng nạp từ CSV, giữ dữ liệu ở cấp dòng. Tự sinh khi dựng dữ liệu. |
| `data/processed/analytics.db` | SQLite chứa bảng chiều, bảng tổng hợp và kết quả kiểm tra. Tự sinh khi dựng dữ liệu. |
| [`data/data_dictionary.md`](data/data_dictionary.md) | Từ điển dữ liệu, mô tả cột và các vấn đề chất lượng đã ghi nhận. |
| [`sql/`](sql/) và [`src/`](src/) | Mã nạp, biến đổi, truy vấn và trực quan hóa dữ liệu. |
| [`notebooks/EDA.ipynb`](notebooks/EDA.ipynb) | Notebook phân tích chính gồm 6 phần, chạy từ trên xuống. |
| [`eda_extension/`](eda_extension/) | Mã, tiến độ và bằng chứng của EDA mở rộng. |
| [`reports/figure/`](reports/figure/) và [`reports/table/`](reports/table/) | Biểu đồ PNG/PDF và bảng CSV do notebook xuất. |
| [`reports/eda_findings.md`](reports/eda_findings.md) | Báo cáo tổng hợp phát hiện về kinh doanh và chất lượng dữ liệu. |
| [`reports/kiem_tra_hinh.md`](reports/kiem_tra_hinh.md) | Phép tính đối chiếu và cách đọc 40 hình trong notebook. |
| [`docs/KIEN_TRUC_KHO.md`](docs/KIEN_TRUC_KHO.md) | Thiết kế kho dữ liệu, mô hình bảng và định hướng báo cáo trên web. |
| [`docs/CHECKLIST_EDA_400.md`](docs/CHECKLIST_EDA_400.md) | Danh sách 400 phép kiểm EDA mở rộng, kèm trạng thái và bằng chứng. |
| `docs/references/` | Sách PDF tham khảo lưu cục bộ. |
| [`tests/`](tests/) | Kiểm thử Python và quy trình xử lý SQL trên dữ liệu mẫu. |
| [`graphify-out/`](graphify-out/) | Đồ thị tri thức để tra cứu quan hệ giữa các thành phần dự án. |

## 2. Từng tệp làm gì

### Luồng phân tích chính

```mermaid
flowchart LR
    raw["data/raw/*.csv"] --> stage["data_loader.py + 00_schema.sql"]
    stage --> staging["staging.db"]
    staging --> build["sql/build/ + sql/templates/"]
    build --> analytics["analytics.db"]
    analytics --> query["data_loader.py chạy sql/queries/"]
    query --> notebook["EDA.ipynb · Phần 01–04"]
    helpers["preprocessing.py + visualization.py"] --> notebook
    notebook --> reports["reports/figure/ + reports/table/"]
```

| Tệp | Chức năng |
| --- | --- |
| [`requirements.txt`](requirements.txt) | Danh sách thư viện Python cho notebook, kiểm thử và EDA mở rộng. |
| [`.gitignore`](.gitignore) | Loại dữ liệu tải về, cơ sở dữ liệu sinh lại được và môi trường Python khỏi Git. |
| [`src/__init__.py`](src/__init__.py) | Khai báo các mô-đun của gói `src`. |
| [`src/config.py`](src/config.py) | Tính đường dẫn từ thư mục gốc và khai báo tên các CSV nguồn. |
| [`src/data_loader.py`](src/data_loader.py) | `build_staging()` nạp CSV. `build_marts()` dựng bảng phân tích. `query()` chạy truy vấn theo tên tệp SQL. |
| [`src/preprocessing.py`](src/preprocessing.py) | Tính thống kê mô tả, phát hiện ngoại lai, tính Pareto và định dạng số liệu. |
| [`src/visualization.py`](src/visualization.py) | Định dạng, vẽ và lưu biểu đồ phân tích. |
| [`sql/staging/00_schema.sql`](sql/staging/00_schema.sql) | Khai báo cấu trúc bảng trước khi nạp CSV vào `staging.db`. |
| [`sql/build/01_dimensions.sql`](sql/build/01_dimensions.sql) | Dựng bảng chiều nhà cung cấp, sản phẩm và cửa hàng. |
| [`sql/build/02_sales_marts.sql`](sql/build/02_sales_marts.sql) | Tổng hợp bán hàng theo ngày, sản phẩm, cửa hàng và nhà cung cấp. Tạo mẫu giao dịch bán. |
| [`sql/build/03_purchase_marts.sql`](sql/build/03_purchase_marts.sql) | Tổng hợp giao dịch mua, ghép hóa đơn với đơn mua (PO) và tính thời gian giao hàng, thanh toán. |
| [`sql/build/04_inventory_marts.sql`](sql/build/04_inventory_marts.sql) | Ghép tồn đầu kỳ với tồn cuối kỳ và tổng hợp tồn theo cửa hàng. |
| [`sql/build/05_vendor_marts.sql`](sql/build/05_vendor_marts.sql) | Tính chỉ số theo nhà cung cấp và sản phẩm, gồm phân bổ cước và tỷ trọng tích lũy Pareto. |
| [`sql/build/06_quality_checks.sql`](sql/build/06_quality_checks.sql) | Ghi các vấn đề chất lượng và đếm số dòng bị ảnh hưởng. |
| [`sql/build/07_validation.sql`](sql/build/07_validation.sql) | So sánh chỉ số tự tính với tệp tham chiếu `vendor_sales_summary.csv`. |
| [`sql/build/08_consistency_checks.sql`](sql/build/08_consistency_checks.sql) | Kiểm tra ngày tháng, cân đối nhập–xuất–tồn và tính nhất quán giữa các nguồn. |
| [`sql/templates/profile_table.sql`](sql/templates/profile_table.sql) | Mẫu truy vấn lập hồ sơ dữ liệu cho một bảng trong một lần quét. |
| [`sql/templates/profile_column.sql`](sql/templates/profile_column.sql) | Mẫu biểu thức tính số ô trống, giá trị phân biệt, giá trị 0 và các thống kê cho từng cột. |
| [`sql/queries/`](sql/queries/) | Mỗi tệp là một truy vấn cho notebook. Ví dụ, `top_vendors.sql` trả nhà cung cấp dẫn đầu và `sales_monthly.sql` trả doanh số theo tháng. Danh mục theo từng phần có trong [hướng dẫn SQL](sql/README.md#queries-truy-vấn-cho-notebook). |
| [`notebooks/EDA.ipynb`](notebooks/EDA.ipynb) | Phần 01 lập hồ sơ, 02 xem phân phối, 03 phân tích quan hệ, 04 tổng hợp chỉ số, 05 xem EDA mở rộng, 06 đối chiếu các hình. |

### EDA mở rộng

```mermaid
flowchart LR
    raw["data/raw/*.csv"] --> load["lib/load.py"]
    load --> db["work/vpa.duckdb"]
    db --> groups["run_all.py gọi groups/gNN.py"]
    staging["data/interim/staging.db"] -->|Đối soát tại nhóm 02| groups
    groups --> evidence["evidence/NN/ + progress.csv"]
    groups --> log["run_manifest.json + checklist"]
    evidence --> notebook["EDA.ipynb · Phần 05"]
```

| Tệp | Chức năng |
| --- | --- |
| [`eda_extension/run_all.py`](eda_extension/run_all.py) | Chạy các nhóm được chọn, cập nhật tiến độ, checklist và lịch sử chạy. |
| [`eda_extension/lib/load.py`](eda_extension/lib/load.py) | Nạp CSV với kiểu cột khai báo trước vào `eda_extension/work/vpa.duckdb`. |
| [`eda_extension/lib/common.py`](eda_extension/lib/common.py) | Dùng chung cấu hình, kết nối DuckDB, cách ghi kết quả và bằng chứng. |
| [`eda_extension/lib/figstyle.py`](eda_extension/lib/figstyle.py) | Định dạng và xuất biểu đồ của các nhóm mở rộng. |
| [`eda_extension/lib/matching.py`](eda_extension/lib/matching.py) | Ghép một–một hóa đơn với đơn mua trong các cụm có xung đột. |
| [`eda_extension/lib/size.py`](eda_extension/lib/size.py) | Chuẩn hóa quy cách sang mL mỗi chai và số chai mỗi đơn vị bán. |
| [`eda_extension/groups/`](eda_extension/groups/) | Mỗi `gNN.py` chạy 20 phép kiểm theo nhóm tương ứng trong checklist. |
| [`eda_extension/progress.csv`](eda_extension/progress.csv) | Trạng thái, kết quả quan sát và đường dẫn bằng chứng theo mã E001–E400. |
| [`eda_extension/run_manifest.json`](eda_extension/run_manifest.json) | Lịch sử lượt chạy, nhóm đã chạy và số lượng kết quả theo trạng thái. |
| [`eda_extension/evidence/`](eda_extension/evidence/) | Bảng, hình, truy vấn và ghi chú để kiểm tra lại từng kết quả theo thư mục nhóm. |

| Nhóm tệp trong `eda_extension/groups/` | Nội dung theo thứ tự |
| --- | --- |
| `g01.py`–`g05.py` | Phạm vi phân tích → kiểm kê nguồn → chất lượng → khóa và quan hệ → lịch. |
| `g06.py`–`g10.py` | Quy cách sản phẩm → nhà cung cấp và cửa hàng → đợt nhận → ghép hóa đơn → cước và thanh toán. |
| `g11.py`–`g15.py` | Nhịp bán → giá và thuế → cân đối hai ảnh tồn → tồn theo ngày → giá trị tồn và hiệu quả sử dụng vốn. |
| `g16.py`–`g17.py` | Tái lập bảng KPI tham chiếu → đánh giá nhà cung cấp. |

### Kiểm thử

| Tệp | Chức năng |
| --- | --- |
| [`tests/conftest.py`](tests/conftest.py) | Thiết lập đường dẫn import `src` cho pytest. |
| [`tests/test_pipeline.py`](tests/test_pipeline.py) | Kiểm tra toàn bộ luồng CSV → staging → bảng phân tích với dữ liệu tổng hợp nhỏ. |
| [`tests/test_preprocessing.py`](tests/test_preprocessing.py) | Kiểm tra các hàm thống kê và xử lý số liệu. |
| [`tests/test_visualization.py`](tests/test_visualization.py) | Kiểm tra tần số của histogram trên trục log, gồm cả hai giá trị biên. |

## 3. Hướng dẫn chạy

### Bước 1 — Chuẩn bị môi trường

Dùng Python 3.13 và SQLite 3.39 trở lên. Python đã tích hợp `sqlite3`. Chạy các lệnh sau trong PowerShell từ thư mục gốc.

```powershell
Set-Location -LiteralPath 'D:\2026.1\Kho dữ liệu'
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import sqlite3; print(sqlite3.sqlite_version)"
```

### Bước 2 — Đặt các tệp dữ liệu

Tải [Vendor Performance Analysis trên Kaggle](https://www.kaggle.com/datasets/harshmadhavan/vendor-performance-analysis), giải nén và đặt các tệp vào `data/raw/` theo đúng tên dưới đây. Dữ liệu CSV chiếm khoảng 2 GB. Chừa thêm dung lượng cho các cơ sở dữ liệu và tệp trung gian.

```powershell
New-Item -ItemType Directory -Force -Path 'data/raw' | Out-Null
```

| Tệp trong `data/raw/` | Nội dung |
| --- | --- |
| `begin_inventory.csv` | Ảnh chụp tồn đầu kỳ theo cửa hàng và mặt hàng. |
| `end_inventory.csv` | Ảnh chụp tồn cuối kỳ theo cửa hàng và mặt hàng. |
| `purchase_prices.csv` | Danh mục sản phẩm, quy cách và giá mua. |
| `purchases.csv` | Dòng mua hàng và ngày nhận hàng. |
| `sales.csv` | Dòng bán hàng, số lượng, doanh thu và thuế. |
| `vendor_invoice.csv` | Hóa đơn nhà cung cấp, cước và ngày thanh toán. |
| `vendor_sales_summary.csv` | Bảng tham chiếu dùng để đối chiếu kết quả tự tính. |

### Bước 3 — Dựng dữ liệu và chạy notebook

```powershell
.\.venv\Scripts\python.exe -c "from src.data_loader import build_marts; build_marts()"
.\.venv\Scripts\python.exe -m nbconvert --to notebook --execute --output EDA.executed --ExecutePreprocessor.timeout=1200 notebooks/EDA.ipynb
```

Lần đầu, lệnh dựng dữ liệu tạo `staging.db` và `analytics.db`. Các lần sau dùng lại cơ sở dữ liệu đã có. Notebook cũng tự gọi bước dựng ở đầu phần 01. Sau khi chạy, mở `notebooks/EDA.executed.ipynb` để xem kết quả từng ô. Biểu đồ và bảng được ghi vào `reports/figure/` và `reports/table/`.

Nếu muốn chạy tương tác, cài và mở JupyterLab bằng hai lệnh dưới đây. Mở `notebooks/EDA.ipynb`, chọn kernel Python của môi trường vừa cài và chạy các ô từ trên xuống.

```powershell
.\.venv\Scripts\python.exe -m pip install jupyterlab
.\.venv\Scripts\python.exe -m jupyterlab
```

Khi sửa SQL trong `sql/build/` hoặc `sql/templates/`, dựng lại bảng phân tích bằng `build_marts(force=True)`. Khi thay CSV nguồn, gọi `build_staging(force=True)` trước rồi `build_marts(force=True)`.

### Chạy lại EDA mở rộng khi cần

Phần 05 mặc định hiển thị bằng chứng đã lưu. Để tính lại, hoàn thành bước 3, cài `pyarrow` để pandas đọc Parquet và chọn một trong hai cách sau.

```powershell
.\.venv\Scripts\python.exe -m pip install pyarrow
$edaGroups = 1..17
.\.venv\Scripts\python.exe -X utf8 eda_extension/run_all.py $edaGroups
```

- Từ notebook, đặt `RUN_EXTENSION = True` trong phần 05 rồi chạy ô đó để tự dò các nhóm có mã. Nếu vừa thay CSV, đặt thêm `RELOAD_RAW = True`. Với dòng lệnh, thêm cờ `--reload` sau danh sách nhóm.
- Khi chạy từ dòng lệnh, truyền danh sách nhóm như ví dụ. Các nhóm sau có thể dùng tệp Parquet do nhóm trước tạo, vì vậy hãy giữ thứ tự tăng dần khi chạy trên dữ liệu mới.

### Chạy kiểm thử

Chạy bộ kiểm thử ngay sau bước 1. Pytest tự tạo dữ liệu nhỏ để kiểm tra luồng SQL.

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```
