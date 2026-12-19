# Nội dung thay thế cho sơ đồ Data Warehouse và Data Pipeline

Áp dụng cho bộ dữ liệu năm 2024. Giữ bố cục, màu sắc và số cột của hai hình gốc. Trong các bảng dưới đây, cột bên phải là nội dung có thể chép vào hình. Mỗi dòng trong ô tương ứng với một dòng hoặc một ý trên hình.

**Quy ước chung** — Dùng nét liền cho phần đã chạy đến kiểm tra OLAP. Dùng nét đứt và nhãn **Dự kiến** cho các chủ đề Data Mart và báo cáo Power BI. Xuất 9 CSV là bước tùy chọn đã có hướng dẫn. Năm CSV chiều đã được tạo khi dựng Dimension.

## 1. [Data Warehouse](Data_Warehouse/Img/data-warehouse.pdf) · 5 tầng

### Cột 1 · DATA SOURCES

Giữ nguyên 7 tên tệp và hai chú thích. `sales.csv` nằm trong `data/raw` của dự án. `vendor_sales_summary` chỉ dùng đối chiếu cước, loại khỏi phép tính KPI.

### Cột 2 · STAGING AREA

| Vị trí trên hình gốc | Nội dung thay thế |
|---|---|
| A. Trích xuất | **A. Nạp nguồn**<br>Đọc 7 CSV từ data/raw.<br>Dùng SQLite CLI nhập 7 bảng vào raw.db tạm. |
| B. Nạp vào SQLite | **B. Kiểm tra sau nạp**<br>Kiểm tra lỗi nhập và số dòng từng bảng.<br>Đạt yêu cầu mới đổi tên raw.db thành staging.db. |
| C. Hợp nhất toàn lô | **C. Làm sạch trong staging.db**<br>Chuẩn hóa dữ liệu tồn, sản phẩm và nhà cung cấp.<br>Đối sánh hóa đơn với đơn mua (PO).<br>Kiểm tra chất lượng dữ liệu. |
| Biểu tượng cuối cột | Bash · SQLite CLI |

### Cột 3 · DATA WAREHOUSE

| Vị trí trên hình gốc | Nội dung thay thế |
|---|---|
| Mô hình sao | **Mô hình OLAP**<br>Python và SQLite tạo dimension.db từ staging.db.<br>Mo_hinh.sql đọc cả hai cơ sở dữ liệu để tra khóa chiều. |
| 5 chiều | **5 chiều dùng chung**<br>Sản phẩm<br>Cửa hàng<br>Nhà cung cấp<br>Ngày<br>Đầu đơn mua (PO) |
| 4 bảng fact | **4 Fact dạng view tạm**<br>Dòng bán POS theo ngày<br>Dòng nhận hàng theo PO<br>Tồn đầu kỳ và cuối kỳ<br>Hóa đơn phải trả (AP) |
| Biểu tượng cuối cột | SQLite · Python |

### Cột 4 · DATA MARTS

Đổi tiêu đề thành **DATA MARTS · DỰ KIẾN**. Bỏ biểu tượng DuckDB. Bốn ô mô tả nhu cầu phân tích trên cùng mô hình OLAP.

| Vị trí | Nội dung thay thế |
|---|---|
| 01 | **Thu mua và nhà cung cấp**<br>D1 · Giá trị đơn mua, trạng thái phê duyệt và thời gian nhận hàng. |
| 02 | **Cước và công nợ**<br>D2 · Cước theo hóa đơn và thời gian thanh toán. |
| 03 | **Quản trị tồn kho**<br>D3 · Đối soát tồn, nhập và bán toàn chuỗi. Tính vòng quay cho 78 cửa hàng đủ năm. |
| 04 | **Sức bán và biên lợi nhuận**<br>D4 · Lãi trước cước theo SKU, lãi sau cước cho toàn chuỗi. |
| Cuối cột | 4 chủ đề phân tích |

### Cột 5 · BUSINESS INTELLIGENCE

Đổi tiêu đề thành **POWER BI · DỰ KIẾN**. Giữ biểu tượng Power BI và bốn thẻ D1–D4. Thay phần mô tả phía trên các thẻ bằng hai dòng sau.

> Tùy chọn nhập 9 CSV gồm 5 chiều và 4 Fact.  
> Power Query nhập dữ liệu, DAX tính KPI.

## 2. [Data Pipeline](Data_Warehouse/Img/data-pipeline.pdf) · 6 bước

### Cột 1 · DATA SOURCES

Giữ danh sách nguồn và số liệu trên hình. Tổng cộng **15.657.351 dòng**, gồm 15.646.659 dòng nghiệp vụ và 10.692 dòng đối chiếu.

### Cột 2 · Đổi EXTRACT & VALIDATION thành IMPORT CSV

| Vị trí trên hình gốc | Nội dung thay thế |
|---|---|
| A. Chốt lô dữ liệu | **A. Kiểm tra đích nạp**<br>nap.sh dừng nếu staging.db đã tồn tại để tránh ghi đè. |
| B. Kiểm tra cấu trúc | **B. Nạp vào raw.db**<br>00.sql dùng lệnh .import của SQLite CLI để nạp 7 CSV vào cơ sở dữ liệu tạm. |
| C. Đọc theo khối | **C. Kiểm tra lỗi nhập**<br>Dừng nếu lệnh nạp thất bại hoặc import.log có nội dung. |
| Biểu tượng | Bash · SQLite CLI |

### Cột 3 · STAGING

| Vị trí trên hình gốc | Nội dung thay thế |
|---|---|
| A. Nạp vào staging.db | **A. Kiểm đếm**<br>check.sql so số dòng từng bảng với mốc dữ liệu 2024. |
| B. Kiểm đếm sau nạp | **B. Lưu staging.db**<br>Dừng khi số dòng lệch. Nếu cả 7 bảng đạt, đổi tên raw.db thành staging.db. |
| C. Tách dữ liệu | **C. Phân loại nguồn**<br>6 bảng nghiệp vụ dùng để dựng kho. Bảng tổng hợp chỉ dùng đối chiếu cước. |
| D. Bàn giao toàn lô | **D. Chạy ETL**<br>chay.sh chạy lần lượt 01.sql đến 08.sql, sau đó chạy test.sql trên staging.db. |
| Biểu tượng | Bash · SQLite |

### Cột 4 · TRANSFORM & MATCH

Chia ô B dài của hình gốc thành hai phần B và C để tách kết quả ghép PO khỏi kiểm định.

| Vị trí | Nội dung thay thế |
|---|---|
| A | **A. Chuẩn hóa**<br>Bổ sung thành phố cho cửa hàng 46. Thống nhất mã nhà cung cấp (NCC). Gắn cờ 55 dòng bán có lượng dương và doanh thu 0 USD. |
| B | **B. Đối sánh PO**<br>So NCC, lượng, tiền và ngày đặt. Ưu tiên trùng mã PO. Chỉ ghép bổ sung khi duy nhất ở cả hai phía.<br>4.207 ghép trực tiếp<br>197 ghép bổ sung<br>1.139 chờ xác minh |
| C | **C. Kiểm định**<br>Giữ đủ 5.543 hóa đơn AP. Cộng cước một lần mỗi hóa đơn.<br>test.sql kiểm tra 18 điều kiện. |
| Biểu tượng | SQLite |

### Cột 5 · DATA WAREHOUSE

| Vị trí trên hình gốc | Nội dung thay thế |
|---|---|
| 5 bảng chiều | **5 bảng chiều trong dimension.db**<br>dim_brand_product<br>dim_store<br>dim_vendor<br>dim_date<br>dim_po_header |
| 4 bảng sự kiện | **4 Fact dạng view tạm**<br>fact_sales_daily<br>fact_purchase_receipt<br>fact_inventory_snapshot<br>fact_ap_invoice |
| Dựng kho theo lô | **Dựng mô hình OLAP**<br>build.py tạo 5 chiều từ staging.db.<br>Mo_hinh.sql đọc staging.db và dimension.db để tạo 4 view trong phiên SQLite. |
| Biểu tượng | SQLite · Python |

### Cột 6 · Đổi DATA MARTS & BI OUTPUT thành OLAP CHECKS & BI

Đặt ô kiểm định lên đầu và giữ nét liền cho ô này. Dùng nét đứt cho các ô phía dưới.

| Thứ tự mới | Nội dung thay thế |
|---|---|
| 1 | **Kiểm định OLAP**<br>Đối chiếu số dòng, khóa chiều, tổng tiền và lượng tồn.<br>Tồn cuối kỳ 4.885.776 chai. |
| 2 | **Xuất 9 CSV · Tùy chọn**<br>Lấy 5 CSV chiều và xuất 4 Fact trong phiên SQLite đang mở. |
| 3 | **Power BI · Dự kiến**<br>Power Query nhập 9 CSV cùng lần dựng. Tạo quan hệ theo khóa chiều và tính KPI bằng DAX. |
| 4 | **4 dashboard dự kiến**<br>D1 · Thu mua và NCC<br>D2 · Cước nhập hàng và công nợ AP<br>D3 · Quản trị tồn kho<br>D4 · Sức bán và biên lợi nhuận |
| Biểu tượng | Power BI · DAX (dự kiến) |

**Dải mũi tên cuối hình** — Thay cả sáu nhãn theo thứ tự sau.

> Sources → Import CSV → Validate Staging → Transform & Match → Build OLAP → Check & Export

## 3. Ghi chú đối chiếu dành cho người chỉnh hình

- **Phạm vi công nghệ.** Bỏ các nhãn quản lý mã lô, SHA-256 tự động, đọc khối 200.000 dòng, ghi sang `analytics.db`, DuckDB, Parquet và phát hành tự động khỏi luồng đã chạy. Các bước nạp thực tế nằm trong [nap.sh](../sql/sqlite_dq/nap.sh), [00.sql](../sql/sqlite_dq/00.sql) và [check.sql](../sql/sqlite_dq/check.sql).
- **Phạm vi đối sánh.** Toàn kỳ có 4.404 hóa đơn đã ghép và 1.139 chờ xác minh. Riêng 1.351 PO từ 25/09/2024 gồm 15 ghép trực tiếp, 197 ghép bổ sung và 1.139 chờ xác minh. [03.sql](../sql/sqlite_dq/03.sql) giữ mã gốc. [Mo_hinh.sql](Data%20model%20OLAP/Mo_hinh.sql) gán `po_key = -1` cho hóa đơn chưa ghép. Tổng cước của cả 5.543 hóa đơn là **1.640.474,69 USD**.
- **Mức chi tiết.** Fact bán và nhận giữ từng dòng nguồn. Hai mốc tồn cùng nằm trong một Fact. Khi tính vòng quay đủ năm, loại cửa hàng 46 và 81 theo [06.sql](../sql/sqlite_dq/06.sql). Khi đối soát toàn chuỗi, giữ cả hai cửa hàng.
- **Cân đối tồn kho.** 4.219.275 tồn đầu + 33.584.377 nhập − 32.917.876 bán = **4.885.776 chai tồn cuối**. Xem [18 kiểm tra ETL](../sql/sqlite_dq/test.sql) và [kết quả OLAP](Data%20model%20OLAP/Ket_qua_kiem_tra.txt).
- **Bàn giao.** [build.py](../sql/dimension/build.py) tạo năm bảng chiều và năm CSV chiều. [Hướng dẫn chạy lại, mục 5](Chay_lai_tu_Raw.md) mô tả cách xuất thêm bốn Fact trước khi đóng phiên SQLite.
