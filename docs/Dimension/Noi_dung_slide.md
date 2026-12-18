# 08 · Dimension

## Slide 16 · Năm chiều cung cấp ngữ cảnh cho bốn loại số liệu

| Chiều | Khóa phía một | Số dòng | Thuộc tính để lọc hoặc phân cấp |
|---|---|---:|---|
| Lịch | Ngày | 456 | Năm → quý → tháng → ngày |
| Cửa hàng | Mã cửa hàng | 80 | Thành phố → cửa hàng |
| Sản phẩm | Mã SP (`Brand`) | 12.261 | Nhóm hàng → sản phẩm, phân khúc giá |
| Nhà cung cấp | Mã NCC | 133 | Nhóm ABC → tên NCC, hạng doanh thu |
| Ảnh tồn | Mã ảnh | 2 | 0 = 01/01 và 1 = 31/12/2024 |

**Lời dẫn** · “Chiều lịch trải từ 01/12/2023 đến 28/02/2025 để chứa chứng từ vắt năm. Dữ liệu bán và nhận chỉ chi tiết đến tháng trên Power BI. Hai ảnh tồn dùng chiều riêng, nên không thể kéo lịch xuống từng ngày để xem tồn thực đo.”

## Slide 17 · Vì sao có bốn con số về nhà cung cấp?

| Phạm vi | Số lượng | Giải thích |
|---|---:|---|
| `dim_vendor` | 132 | Hợp mã từ danh mục giá và hóa đơn |
| `dim_ncc` | 133 | Thêm mã −1 cho NCC chưa xác định |
| `mart_vendor` | 129 | Có hoạt động mua hoặc bán |
| NCC có doanh thu | 127 | Doanh thu lớn hơn 0 |

**Ví dụ xử lý**

- Mã 1587 có hai cách ghi tên. Gom theo mã, chuẩn hóa khoảng trắng và lưu số biến thể ở SQLite.
- Có 91 sản phẩm có NCC giao dịch khác danh mục. Fact bán và nhận lấy NCC giao dịch, fact tồn suy NCC từ danh mục. Phân tích cân đối ưu tiên cửa hàng × sản phẩm.
- Nhóm ABC theo doanh thu lũy kế dùng mốc 80% và 95%. Hạng và nhóm được tính lúc xuất, giữ nguyên khi lọc tháng.

**Lời dẫn** · “Một bảng chiều phải chứa cả đối tượng chưa có doanh thu. Khi hỏi có bao nhiêu NCC đang bán được hàng, nhóm lọc doanh thu dương thay vì đếm số dòng chiều.”

**Giới hạn lịch sử** · Mô hình giữ một dòng hiện tại cho từng mã, tương tự SCD loại 1 khi dựng lại. Muốn truy tên cũ theo thời điểm cần thêm khóa thay thế và khoảng hiệu lực theo SCD loại 2.

**Nguồn** · [Tạo chiều SQLite](../../vendor-performance-eda/sql/build/01_dimensions.sql) · [Xây chiều Power BI](../../vendor-performance-eda/outputs/dashboard/powerbi/build_powerbi.py) · [Các ngoại lệ](../../vendor-performance-eda/reports/table/01_consistency_checks.csv)
