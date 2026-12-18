# Tổng kết bước xây dựng mô hình OLAP năm 2024

**Đã dựng và kiểm tra 4 Fact dưới dạng view tạm trong SQLite, sử dụng 5 Dimension dùng chung.** Cả 4 Fact giữ đủ số dòng nguồn và không có khóa chiều nào bị NULL sau tra cứu. Tồn kho toàn chuỗi cân đối đến từng chai. Phần Power BI đã có thiết kế và công thức mẫu, chưa triển khai thành báo cáo mới.

## 1. Bước này dùng để làm gì?

Bước Dimension cho biết từng mã đại diện cho ngày, cửa hàng, sản phẩm, nhà cung cấp (NCC) hoặc đơn mua (PO) nào. Bước OLAP gắn các mã đó với số liệu bán, nhập, tồn và hóa đơn để có thể phân tích cùng một chỉ tiêu theo nhiều chiều.

Ví dụ, khi tìm nguyên nhân tồn kho tăng, có thể chọn cùng cửa hàng và SKU, rồi đối chiếu lượng nhập với lượng bán giữa hai kỳ chốt. Riêng cước vận chuyển chỉ có ở cấp hóa đơn nên chưa thể báo cáo cước thực tế cho từng cửa hàng hoặc SKU.

## 2. Đầu vào (Input)

| Nguồn | Dữ liệu sử dụng | Vai trò |
|---|---|---|
| [staging.db](../../vendor-performance-eda/outputs/sqlite_dq/staging.db) | Bốn view ban_sach, nhap_sach, ton_sach và ap | Cung cấp giao dịch, số dư, mã nghiệp vụ và trạng thái đối soát sau xử lý chất lượng dữ liệu |
| [dimension.db](../../vendor-performance-eda/outputs/dimension/dimension.db) | dim_date, dim_store, dim_brand_product, dim_vendor và dim_po_header | Tra khóa ngày, cửa hàng, SKU, NCC và PO cho từng dòng Fact |
| [validation_report.csv](../../vendor-performance-eda/outputs/dimension/validation_report.csv) | 30 kết quả kiểm tra của bước Dimension | Làm mốc đối chiếu số dòng, khóa và cước trước khi dựng Fact |

Hai cơ sở dữ liệu được mở ở chế độ chỉ đọc. Bảng tổng hợp cũ `vendor_sales_summary` được loại khỏi nguồn tính KPI vì cộng lặp cước.

## 3. Công việc đã thực hiện

1. Xác định một dòng của mỗi Fact đại diện cho nghiệp vụ nào và lập ma trận liên kết Fact với Dimension.
2. Dùng phép nối trái để giữ các dòng nguồn khi tra khóa. Với bán và nhập, dùng NCC trên giao dịch. Với tồn, chỉ có thể suy NCC từ danh mục.
3. Chuẩn hóa tiền về cent, giữ riêng từng vai trò ngày và hai mốc tồn. Tính cước một lần trên mỗi hóa đơn.
4. Chạy truy vấn kiểm tra trên toàn bộ dữ liệu. Thử xuất 9 CSV trong thư mục tạm với 5 chiều và 3 dòng mẫu mỗi Fact để kiểm tra tên cột dùng trong DAX.

## 4. Kết quả đã kiểm chứng bằng SQLite

| Nguồn → Fact | Một dòng biểu diễn | Số dòng | Dòng thiếu khóa chiều |
|---|---|---:|---:|
| ban_sach → fact_sales_daily | Ngày bán × cửa hàng × SKU | 12.825.363 | 0 |
| nhap_sach → fact_purchase_receipt | PO × ngày nhận × cửa hàng × SKU | 2.372.474 | 0 |
| ton_sach → fact_inventory_snapshot | Ngày chốt × cửa hàng × SKU | 431.018 | 0 |
| ap → fact_ap_invoice | Một hóa đơn nguồn | 5.543 | 0 |

### Cân đối hàng hóa trên 80 cửa hàng

| Chỉ tiêu | Giá trị |
|---|---:|
| Tồn đầu ngày 01/01/2024 | 4.219.275 chai |
| Nhập trong năm | 33.584.377 chai |
| Bán trong năm | 32.917.876 chai |
| Tồn cuối ngày 31/12/2024 | 4.885.776 chai |

**Tồn tăng 666.501 chai**, đúng bằng lượng nhập trừ lượng bán. Chênh lệch giữa tồn cuối tính toán và số dư ghi nhận là **0 chai**. Đây là kiểm tra toàn chuỗi. Muốn xác nhận từng cửa hàng và SKU cần đối chiếu riêng từng cặp. Hai ảnh tồn chỉ cho biết số dư tại hai ngày chốt.

### Tiền và hóa đơn

| Chỉ tiêu | Giá trị |
|---|---:|
| Doanh thu bán hàng | 452.062.952,02 USD |
| Trị giá hàng nhận | 321.900.765,53 USD |
| Tổng cước của 5.543 hóa đơn | 1.640.474,69 USD |
| Trong đó, cước của 1.139 hóa đơn chờ xác minh | 390.104,90 USD |

**Vì sao vẫn còn 1.139 hóa đơn chờ dù số dòng thiếu khóa bằng 0?** Các hóa đơn này dùng khóa kỹ thuật `po_key = -1` và giữ mã gốc `invoice_po`. Nhờ đó tổng cước vẫn đầy đủ trong khi liên kết tới từng PO nhập còn chờ xác minh. Không tính −1 là một đơn mua thực.

## 5. Đầu ra (Output) và trạng thái bàn giao

| Tệp đã lưu | Nội dung |
|---|---|
| [README.md](README.md) | Quy trình thực hành, ma trận quan hệ, lệnh xuất CSV, công thức DAX và tiêu chí nghiệm thu |
| [Mo_hinh.sql](Mo_hinh.sql) | Định nghĩa 4 view Fact tạm. Chạy lại trong phiên SQLite mới khi cần xem dữ liệu |
| [Kiem_tra.sql](Kiem_tra.sql) | Truy vấn kiểm tra số dòng, khóa, số lượng và tiền |
| [Ket_qua_kiem_tra.txt](Ket_qua_kiem_tra.txt) | Kết quả chạy thực tế của các truy vấn, tiền tính bằng cent |

**Phần còn lại để sử dụng trên Power BI** nằm ở bước 4–7 của README. Cần xuất đầy đủ 4 CSV Fact cùng 5 CSV Dimension, nhập vào Power BI, thiết lập 16 quan hệ hoạt động và 3 quan hệ ngày dự phòng, sau đó kiểm tra các chỉ số DAX với số liệu ở mục 4. Chưa có bộ 9 CSV đầy đủ, bảng Fact lưu cố định hoặc tệp Power BI mới từ lần thực hành này.

Khi đối chiếu [slide OLAP hiện có](Noi_dung_slide.md), lưu ý slide gộp bán và nhận theo tháng, dùng chiều Ảnh tồn và theo dõi vòng đời PO. Mô hình thực hành giữ dữ liệu theo ngày, dùng chiều đầu đơn và giữ riêng từng hóa đơn. Khi so sánh hai mô hình, hãy so tổng lượng và tiền trên cùng kỳ, cùng phạm vi lọc.
