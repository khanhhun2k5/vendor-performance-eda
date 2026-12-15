# Nội dung điền sơ đồ Vendor Performance 2024

[Bản xem trước hai sơ đồ](So_do_2024.html) · [Mẫu kho dữ liệu](Data_WareHouse.png) · [Mẫu pipeline](PipeLine.png)

Các khối dưới đây theo thứ tự từ trái sang phải, từ trên xuống dưới. Dòng cuối mỗi cột là nhãn công nghệ hoặc phạm vi. NCC là nhà cung cấp, PO là đơn mua.

## 1. Kiến trúc kho dữ liệu

### 1. DATA SOURCES

**7 tệp CSV**

- begin_inventory
- end_inventory
- purchase_prices
- purchases
- sales
- vendor_invoice
- vendor_sales_summary \*

*** Tệp đối chiếu**

- Chỉ dùng để kiểm tra KPI theo nhà cung cấp và sản phẩm.

*CSV · 2024*

### 2. STAGING & SQL

**A. Đọc và kiểm tra**

- Đọc CSV theo lô.
- Kiểm tra số cột.
- Đổi ô rỗng thành NULL.

**B. Nạp staging.db**

- Giữ từng dòng nguồn trong 7 bảng SQLite.

**C. Dựng analytics.db**

- Chuẩn hóa tên NCC.
- Ghép hóa đơn với PO.
- Tổng hợp mua, bán, tồn.

*Python · SQLite*

### 3. DATA WAREHOUSE

**Mô hình sao**

- DuckDB đọc CSV và analytics.db để tạo các bảng Parquet.

**5 chiều**

- Sản phẩm
- Cửa hàng
- Nhà cung cấp
- Lịch
- Ảnh tồn (đầu / cuối kỳ)

**4 bảng fact**

- Bán hàng
- Nhận hàng
- Tồn kho
- Đơn mua

*DuckDB · Parquet*

### 4. DATA MARTS

**01   Bán hàng**

- Doanh thu, số lượng bán và thuế tiêu thụ đặc biệt.

**02   Mua hàng**

- Tiền mua, cước và thời gian nhận hàng.

**03   Tồn kho**

- Tồn đầu kỳ, cuối kỳ và chênh lệch nhập – bán.

**04   Nhà cung cấp**

- Tỷ trọng doanh thu và chi phí theo NCC.

*4 chủ đề phân tích*

### 5. BUSINESS INTELLIGENCE

**D1   Tổng quan**

- KPI toàn chuỗi

**D2   Khám phá OLAP**

- Xoay bảng, xem chi tiết

**D3   Đơn mua & giao nhận**

- Tiến độ theo PO

**D4   Tồn kho**

- Cân đối nhập – bán – tồn

**D5   Ma trận bus & chất lượng dữ liệu**

- Đối chiếu fact và chiều

*Power BI · DAX*

## 2. Pipeline xử lý dữ liệu

### 1. DATA SOURCES

**6 nguồn + 1 đối chiếu**

- begin_inventory
- end_inventory
- purchase_prices
- purchases
- sales
- vendor_invoice
- vendor_sales_summary \*

**Số dòng năm 2024**

- Nghiệp vụ   15.646.659
- Đối chiếu   10.692
- Tổng   15.657.351

*** Tệp đối chiếu**

- Dùng để đối chiếu KPI đã tính lại.

*CSV*

### 2. EXTRACT & VALIDATE

**A. Đọc tệp**

- Đọc UTF-8 từ data/raw/.
- Mỗi lô tối đa 200.000 dòng.

**B. Kiểm tra cấu trúc**

- So số cột tiêu đề với lược đồ SQLite.
- Dừng nếu số cột lệch.

**C. Xử lý giá trị**

- Ô rỗng → NULL.
- Giữ khoảng trắng gốc ở bước nạp.

*Python · csv*

### 3. LOAD TO STAGING

**A. Tạo bảng**

- Dùng 00_schema.sql để tạo 7 bảng trong staging.db.

**B. Nạp theo lô**

- 6 bảng cùng tên với tệp nghiệp vụ.
- 1 bảng đối chiếu
- ref_vendor_sales_summary

**C. Kiểm tra sau nạp**

- Đếm dòng và ô NULL.
- Kiểm tra ngày bán.
- Thiếu 27/03 và 24/11.

*Python · SQLite*

### 4. TRANSFORM

**Chuẩn hóa**

- Bỏ khoảng trắng thừa ở tên nhà cung cấp.

**Ghép hóa đơn**

- Ghép lại 1.336 hóa đơn theo NCC, số lượng và số tiền.

**Cân đối tồn**

- Ghép tồn đầu và cuối kỳ theo InventoryId.
- Đối chiếu nhập và bán.

**Tổng hợp**

- Ghi bảng chiều, bảng tổng hợp và kết quả kiểm tra vào analytics.db.

*SQL · SQLite*

### 5. DATA WAREHOUSE

**Đầu vào mô hình**

- CSV gốc + analytics.db

**5 chiều**

- Sản phẩm
- Cửa hàng
- Nhà cung cấp
- Lịch
- Ảnh tồn (đầu / cuối kỳ)

**4 bảng fact**

- Bán hàng
- Nhận hàng
- Tồn kho
- Đơn mua

**Mức chi tiết**

- Bán, nhận theo tháng.
- Tồn theo 2 thời điểm.
- Đơn mua theo từng PO.

*DuckDB · Parquet*

### 6. DATA MARTS & BI OUTPUT

**4 chủ đề phân tích**

- 01   Bán hàng
- 02   Mua hàng
- 03   Tồn kho
- 04   Nhà cung cấp

**Kiểm định**

- Đối chiếu KPI với tệp tham chiếu và kiểm tra khóa cửa hàng.

**Power Query**

- Nhập các bảng Parquet từ thư mục DataFolder.

**1 báo cáo · 5 trang**

- D1   Tổng quan
- D2   Khám phá OLAP
- D3   Đơn mua & giao nhận
- D4   Tồn kho
- D5   Ma trận bus & chất lượng dữ liệu

*Power BI · DAX*

## Lưu ý khi cập nhật Figma

- **Data_WareHouse.png** — Đổi ô 01 bị lặp “Tồn kho” thành “Bán hàng”. Thêm D5 hoặc thu gọn chiều cao 5 ô báo cáo. Bốn chủ đề là cách nhóm chỉ số để trình bày. Mô hình Power BI dùng chung các bảng fact và chiều.
- **PipeLine.png** — Đổi vị trí cột 3 và 4. Thanh dưới ghi “Đọc CSV → Kiểm tra cấu trúc → Nạp SQLite → Biến đổi SQL → Dựng mô hình sao → Trực quan hóa”. Từ CSV có thêm đường tới DuckDB ở cột 5 vì mã dựng Power BI đọc cả CSV và analytics.db.
- **Cả hai hình** — Bốn chiều dùng chung là Lịch, Cửa hàng, Nhà cung cấp và Sản phẩm. Chiều Ảnh tồn chỉ áp dụng cho Tồn kho. Hóa đơn được ghép vào đơn mua. Bảng tổng hợp có sẵn chỉ phục vụ kiểm chứng. Nếu thiếu chỗ, rút D5 thành “Ma trận bus & chất lượng”.
- **Phạm vi** — Hai hình mô tả bản [Power BI dùng mô hình sao](../../outputs/dashboard/powerbi/VPA_Dashboard.pbip). Nhánh [OLAP trên trình duyệt](../../outputs/dashboard/olap/build_cube.py) đọc CSV bằng DuckDB và xuất data.js riêng.

### Căn cứ đối chiếu

- [Thống kê sáu bảng](../../reports/table/01_table_overview.csv) và [từ điển dữ liệu](../../data/data_dictionary.md) cho số dòng. Tổng 15.657.351 là tổng số dòng của 7 tệp ở nhiều mức chi tiết.
- [Mã nạp](../../src/data_loader.py), [lược đồ staging](../../sql/staging/00_schema.sql), [ghép hóa đơn](../../sql/build/03_purchase_marts.sql) và [báo cáo EDA](../../reports/eda_findings.md) mô tả quy trình và kết quả kiểm tra.
- [Mã dựng mô hình](../../outputs/dashboard/powerbi/build_powerbi.py) và [thứ tự trang](../../outputs/dashboard/powerbi/VPA_Dashboard.Report/definition/pages/pages.json) xác định bảng, công nghệ và đầu ra BI.
