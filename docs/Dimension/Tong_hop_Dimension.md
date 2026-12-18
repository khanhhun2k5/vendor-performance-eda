# Tổng kết bước Dimension và bàn giao cho OLAP

**Dự án quản trị tồn kho chuỗi bán lẻ đồ uống · Dữ liệu năm 2024**

Bước Dimension đã tạo **5 bảng chiều dùng chung**. Để xây dựng mô hình OLAP từ kết quả này, cần lấy cả [dimension.db](../../vendor-performance-eda/outputs/dimension/dimension.db) để tra khóa và [staging.db](../../vendor-performance-eda/outputs/sqlite_dq/staging.db) để lấy số liệu nghiệp vụ. Bước tiếp theo là tạo 4 bảng Fact, nối với các chiều và kiểm tra tổng trước khi đưa lên Power BI.

## 1. Bước Dimension có công dụng gì?

Fact lưu **đo được bao nhiêu**. Dimension cho biết **khi nào, ở đâu, sản phẩm nào, nhà cung cấp nào và thuộc đơn mua nào**. Nhờ dùng chung chiều, nhóm có thể lọc cùng một cửa hàng và sản phẩm để so sánh lượng nhập, lượng bán và số dư tồn kho.

### Ví dụ từ một dòng bán hàng thực tế

Dòng đầu của `ban_sach` ghi nhận ngày 01/01/2024, cửa hàng 1, mã hàng 1004, nhà cung cấp 12546, bán 1 chai với doanh thu 16,49 USD. Khi tạo Fact bán hàng, ETL tra bốn khóa sau.

| Giá trị nguồn | Khóa lưu trong Fact | Thông tin dùng khi phân tích |
|---|---|---|
| SalesDate = 2024-01-01 | date_key = 20240101 | Tháng 1, quý I, năm 2024 |
| Store = 1 | store_key = 1 | Thành phố HARDERSFIELD |
| Brand = 1004 | product_key = 544 | Jim Beam w/2 Rocks Glasses |
| VendorNumber = 12546 | vendor_key = 101 | JIM BEAM BRANDS COMPANY |

Số lượng 1 và doanh thu 16,49 USD nằm ở Fact. Khi người dùng lọc quý I và thành phố HARDERSFIELD, các chiều giúp chọn đúng dòng để cộng. Ví dụ cũng cho thấy vì sao phải tra khóa. Mã sản phẩm 1004 ở nguồn tương ứng với khóa 544 trong kho.

## 2. Đã đạt được gì?

| Bảng trong dimension.db | Số dòng | Khóa tra cứu → khóa kho | Công dụng |
|---|---:|---|---|
| `dim_date` | 456 | full_date → date_key | Phân tích năm → quý → tháng → ngày. Lịch từ 01/12/2023 đến 28/02/2025 bao phủ chứng từ vắt năm. |
| `dim_store` | 80 | Store → store_key | Lọc theo thành phố và cửa hàng. Dùng `so_sanh_nam = 1` khi chỉ so sánh 78 cửa hàng đủ kỳ. |
| `dim_brand_product` | 12.261 | Brand → product_key | Phân tích nhóm hàng, SKU, quy cách và dung tích. Brand là mã SKU trong bộ này. |
| `dim_vendor` | 132 | ma → vendor_key | Gom giao dịch theo mã nhà cung cấp (NCC), kể cả khi một mã có nhiều cách viết tên. |
| `dim_po_header` | 5.544 | po → po_key | Theo dõi 5.543 đơn mua (PO) và một dòng kỹ thuật có khóa −1 dành cho hóa đơn chưa ghép. |

[Báo cáo kiểm tra](../../vendor-performance-eda/outputs/dimension/validation_report.csv) ghi nhận **30/30 phép kiểm đạt**. Khi tra khóa, toàn bộ dòng bán, nhập, tồn và hóa đơn được giữ lại. Tổng cước sau đối chiếu vẫn là **1.640.474,69 USD**.

**Giới hạn cần nhớ** là 1.139 hóa đơn còn chờ xác minh, chiếm 390.104,90 USD tiền cước. Trong 5.543 hóa đơn, 4.207 đã ghép trực tiếp và 197 đã ghép bổ sung. Các phép kiểm xác nhận hệ thống giữ đúng cả ba nhóm. Việc xác minh từng hóa đơn còn lại vẫn chưa hoàn tất.

## 3. Cần dữ liệu nào cho OLAP?

| Đầu vào | Cách sử dụng |
|---|---|
| [dimension.db](../../vendor-performance-eda/outputs/dimension/dimension.db) | Lấy năm bảng chiều và khóa kho. Có thể dùng [năm CSV cùng tên](../../vendor-performance-eda/outputs/dimension/) nếu công cụ nhập CSV thuận tiện hơn. Chỉ chọn một bản của mỗi chiều. |
| [staging.db](../../vendor-performance-eda/outputs/sqlite_dq/staging.db) | Đọc bốn view bên dưới để tạo Fact. Năm CSV chiều riêng lẻ chưa cung cấp doanh thu, lượng nhập, tồn thực đo hay cước. |
| [validation_report.csv](../../vendor-performance-eda/outputs/dimension/validation_report.csv) | Dùng làm mốc đối chiếu sau khi nạp. Giữ tệp này ngoài mô hình phân tích. |

### Bốn bảng Fact cần xây dựng ở mức chi tiết của kho

| View nguồn → Fact đích | Một dòng biểu diễn | Trường tra chiều và truy vết | Số đo nguồn |
|---|---|---|---|
| `ban_sach` → `fact_sales_daily` | Ngày bán × cửa hàng × SKU | SalesDate, Store, Brand, VendorNumber | SalesQuantity, SalesDollars, ExciseTax |
| `nhap_sach` → `fact_purchase_receipt` | PO × cửa hàng × SKU × ngày nhận | PONumber, PODate, ReceivingDate, Store, Brand, VendorNumber | Quantity, Dollars, PurchasePrice |
| `ton_sach` → `fact_inventory_snapshot` | Ngày chốt × cửa hàng × SKU | ngay, moc, Store, Brand | so_du |
| `ap` → `fact_ap_invoice` | Một hóa đơn nguồn | PONumber gốc, po_nhap, trang_thai, VendorNumber, PODate, InvoiceDate, PayDate | sl, tien, cuoc |

### Quy tắc nối và tính số liệu

- **Ngày** dùng một bảng lịch với từng khóa riêng cho ngày bán, đặt, nhận, lập hóa đơn, thanh toán và chốt tồn. Lọc lượng nhận theo ngày nhận, lọc chi tiền theo ngày thanh toán.
- **NCC** lấy từ VendorNumber của giao dịch và tra `dim_vendor.ma`. Với tồn kho, nếu cần phân tích theo NCC, dùng `dim_brand_product.ncc_danh_muc` và ghi rõ đây là NCC theo danh mục. Khi cân đối tồn, đối chiếu theo cửa hàng và SKU.
- **PO** dùng `nhap_sach.PONumber` và `ap.po_nhap` để tra `dim_po_header.po`. Giữ `ap.PONumber` gốc trên Fact hóa đơn. Khi `po_nhap` trống, gán khóa −1 cho hóa đơn. Các PO nhập có mã thật vẫn giữ khóa riêng.
- **Tiền** trong `ap.tien` và `ap.cuoc` tính bằng cent. Chia cho 100,0 khi hiển thị USD. SalesDollars và Dollars đã là USD. Chỉ cộng cước từ Fact hóa đơn, tránh nối xuống từng dòng nhận. Loại `vendor_sales_summary` khỏi nguồn tính KPI vì cước bị lặp 400,40 lần.
- **Tồn kho** chỉ cộng giữa các cửa hàng hoặc SKU tại cùng ngày chốt. Giữ riêng hai mốc 01/01 và 31/12. Dòng có số dư 0 và trường hợp thiếu bản ghi mang ý nghĩa khác nhau. Muốn tính giá trị tồn cần chốt thêm quy tắc định giá.

## 4. Làm gì tiếp theo và kiểm tra thế nào?

1. Tạo bốn Fact theo bảng trên. Tra khóa từ đúng bản `dimension.db` đã bàn giao. Giữ mã gốc để truy vết và kiểm tra mỗi dòng chỉ khớp một thành viên của từng chiều áp dụng.
2. Tạo quan hệ một–nhiều từ khóa chính của chiều tới khóa ngoại Fact. Khi so sánh nhập, bán và tồn, tổng hợp từng Fact về cùng cửa hàng, SKU và kỳ trước khi ghép kết quả.
3. Đối chiếu các mốc sau **trước khi gộp tháng**.

| Phạm vi | Số dòng cần giữ | Tổng đối chiếu toàn chuỗi |
|---|---:|---:|
| Bán hàng | 12.825.363 | 32.917.876 chai bán |
| Nhận hàng | 2.372.474 | 33.584.377 chai nhận |
| Tồn kho | 431.018 | Đầu kỳ 4.219.275 chai, cuối kỳ 4.885.776 chai |
| Hóa đơn | 5.543 | 164.047.469 cent tiền cước |

**Kiểm tra cân đối** cho cả 80 cửa hàng trong năm 2024 phải cho kết quả 4.219.275 + 33.584.377 − 32.917.876 = **4.885.776 chai**.

4. Chuẩn bị lớp báo cáo. [Slide OLAP hiện có](../Data%20model%20OLAP/Noi_dung_slide.md) gộp bán và nhận theo tháng, tách chiều Ảnh tồn và theo dõi vòng đời PO. Để tái tạo lớp này, tổng hợp từ Fact chi tiết, tách hai giá trị `moc` và tính ngày nhận đầu, nhận cuối theo PO. Chỉ bổ sung ngày hóa đơn và thanh toán khi đã ghép đúng PO. Số dòng sau gộp tháng sẽ giảm, tổng lượng và tiền cùng kỳ phải giữ nguyên.

Xem [hướng dẫn Dimension](README.md) để dựng lại dữ liệu và tra cứu chi tiết quy tắc xử lý ngoại lệ.
