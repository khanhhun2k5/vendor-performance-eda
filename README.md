# Kho dữ liệu quản trị tồn kho chuỗi bán lẻ đồ uống

Dự án tích hợp dữ liệu bán lẻ năm 2024 để phân tích thu mua, công nợ phải trả, tồn kho và sức bán. Quy trình đi từ CSV nguồn đến kho SQLite và báo cáo Power BI, kèm kiểm tra chất lượng và đối soát hóa đơn.

[Mở báo cáo Power BI](dashboard/KhoDuLieu.pbix) · [Xem sơ đồ kho dữ liệu](docs/data-warehouse.html) · [Tra từ điển dữ liệu](data/data_dictionary.md)

Trang chủ Power BI tổng hợp các chỉ số vận hành năm 2024. Từ biểu đồ trên Trang chủ, dùng drill-through (mở trang với bộ lọc từ mục đã chọn) để xem thu mua, cước và công nợ, tồn kho hoặc sức bán. Xem [hướng dẫn Power BI](dashboard/README.md) để tra các đường drill-through và phím tắt.

```mermaid
flowchart LR
    CSV["7 CSV nguồn"] --> STG["SQLite staging"]
    STG --> DWH["Kho dữ liệu SQLite"]
    DWH --> PQ["Parquet cho báo cáo"]
    PQ --> BI["Power BI"]
```

## Bắt đầu

| Mục đích | Tài liệu hoặc tệp cần mở |
|---|---|
| Xem kết quả | Mở `dashboard/KhoDuLieu.pbix` bằng Power BI Desktop trên Windows. Bản PBIX có dữ liệu đã nhập. |
| Dựng kho từ nguồn | Chuẩn bị bảy CSV theo [hướng dẫn dữ liệu](data/readme.md), rồi chạy lệnh bên dưới. |
| Cập nhật báo cáo | Xuất Parquet từ kho và làm mới PBIX theo [hướng dẫn Power BI](dashboard/README.md). |
| Đọc thiết kế và hồ sơ kiểm tra | Bắt đầu ở [mục lục tài liệu](docs/README.md). |

## Dựng và kiểm tra kho dữ liệu

Cần Python 3.12 trở lên, khoảng 6 GB dung lượng trống và bảy CSV trong `data/raw/`. Các lệnh chạy từ thư mục gốc trong PowerShell. Gói dựng kho dùng thư viện chuẩn Python.

```powershell
$env:PYTHONPATH = "src"
python -m warehouse
```

Lệnh tạo `data/interim/staging.db` và `data/processed/warehouse.db`. Kho gồm 5 bảng chiều, 4 bảng sự kiện, các bảng tổng hợp theo tháng, 4 data mart (tập dữ liệu theo chủ đề) và lớp chỉ số `kpi_*`. Nếu một kiểm tra mức `BLOCK` thất bại, bước tương ứng giữ lại tệp đầu ra trước đó.

- Chạy riêng từng bước bằng `python -m warehouse --steps staging` hoặc `python -m warehouse --steps warehouse`. Bước dựng kho cần staging đã nạp.
- Với dữ liệu thử nghiệm cùng cấu trúc CSV, thêm `--no-reference` để bỏ đối chiếu với các mốc năm 2024. Các kiểm tra chất lượng của pipeline vẫn chạy.
- Với bộ 2024, 1.409 cặp đơn mua (PO) và hóa đơn có mã hoặc ngày khác nhau giữa hai nguồn. Báo cáo coi dữ liệu hiện tại là chuẩn và tính mọi PO như nhau. Kho vẫn giữ giá trị ở cả hai nguồn để truy vết. Khi có chứng từ, cập nhật [po_resolution.csv](data/reference/po_resolution.csv) theo [quy trình xác minh PO](docs/Tái%20cấu%20trúc%20hệ%20thống/README.md) rồi chạy lại bước dựng kho.

```powershell
python -m pip install "pytest>=8"
python -m pytest test/warehouse
python -m pytest test/warehouse -m real_data
```

Lệnh cuối chạy riêng bài kiểm thử trên bộ CSV năm 2024 và dựng kho trong thư mục tạm.

## Khám phá dữ liệu

Sau khi có hai tệp SQLite, cài các gói Python và mở JupyterLab từ thư mục gốc.

```powershell
python -m pip install -r requirements.txt jupyterlab
python -m jupyterlab
```

Mở [EDA.ipynb](notebooks/EDA.ipynb) trong JupyterLab và chạy các ô theo thứ tự. Phần dựng hình bằng R cần R 4.x, `ggplot2`, `gridExtra`, `showtext`, `psych` và font Latin Modern Sans. Phần dùng Analysis ToolPak cần Excel trên Windows. Bảng xuất ở `report/table/`, hình PNG ở `report/figure/` và hình PDF ở `report/pdf/`.

## Cấu trúc repository

| Thư mục | Nội dung |
|---|---|
| [data/](data/readme.md) | Nguồn, từ điển, quyết định đối soát và đầu ra dữ liệu |
| [src/warehouse/](src/warehouse/) | Pipeline dựng kho, quy tắc ghép PO và các phép kiểm chất lượng |
| [dashboard/](dashboard/README.md) | Báo cáo PBIX bàn giao, bản dựng PBIP ban đầu, mã xuất Parquet và tiện ích phím số |
| [notebooks/](notebooks/) và [src/eda/](src/eda/) | Notebook và mã phân tích khám phá dữ liệu (EDA) |
| [test/warehouse/](test/warehouse/) | Kiểm thử pipeline dựng kho |
| [docs/](docs/README.md) | Hồ sơ nghiệp vụ, thiết kế, nghiệm thu và vận hành |
| [outputs/etl_stg/](outputs/etl_stg/README.md) | Công cụ tạo SQLite độc lập theo từng CSV để xem và truy vết nguồn |

## Đồ thị tri thức

Đọc [báo cáo Graphify](graphify-out/GRAPH_REPORT.md) để tra nhóm thành phần và các mối liên hệ. Mở [graph.html](graphify-out/graph.html) trong trình duyệt để khám phá đồ thị tương tác. Khi đã cài Graphify, chạy từ thư mục gốc.

```powershell
graphify query "Power BI lấy dữ liệu từ đâu?"
graphify update .
```
