# Minh chứng chất lượng dữ liệu trước ETL

Mở [trang minh chứng](Minh_chung.html) trong trình duyệt rồi chọn mã DQ cần đối chiếu. Mỗi khung cung cấp phần trích CSV để chụp vào báo cáo. Số dòng tính cả tiêu đề ở dòng 1 và ký hiệu ∅ biểu thị ô trống. Để tra lại bản ghi gốc, mở tệp theo [hướng dẫn dữ liệu](../../../data/readme.md) và tìm dòng trong bảng bên dưới.

Mã DQ01–DQ08 tương ứng tám vấn đề trong [hiện trạng trước ETL](../Hien_trang_truoc_ETL.md). Để xem kết quả sau xử lý, mở [minh chứng sau ETL](../After_Img/Minh_chung.html).

| Tên ảnh | Vấn đề | Tệp và dòng | Điểm cần thấy |
|---|---|---|---|
| DQ01.png | Khóa tồn kho phụ thuộc tên thành phố | begin_inventory.csv · 108345, 108346<br>end_inventory.csv · 113897, 113898 | Cùng Store 46 và Brand 58, 62. City cuối kỳ trống nên InventoryId thay đổi. |
| DQ02a.png | Giá trị trống có ý nghĩa khác nhau | vendor_invoice.csv · 2, 95 | Đối chiếu Approval trống ở PO 8124 với ô có tên người duyệt ở PO 8288. |
| DQ02b.png | Giá trị trống có ý nghĩa khác nhau | purchase_prices.csv · 7917 | Brand 4202 thiếu Description, Size và Volume. Price bằng 0, còn PurchasePrice bằng 11,19 USD. |
| DQ03.png | Mã đơn mua lệch giữa phiếu nhập và hóa đơn | purchases.csv · 1740403<br>vendor_invoice.csv · 4202, 4194 | PO nhập 12311 thuộc NCC 60. Cộng tất cả dòng nhập của PO này được 249 đơn vị và 4.051,23 USD. Hóa đơn 12311 thuộc NCC 1128. Hóa đơn 12342 là ứng viên khớp ba tiêu chí, nhưng ngày đặt khác. |
| DQ04.png | Nhà cung cấp giao dịch khác danh mục | purchase_prices.csv · 1881<br>purchases.csv · 1081684<br>sales.csv · 5817928 | Cùng Brand 11089, danh mục ghi NCC 9744, hai giao dịch ghi 10754. Bảng bán dùng VendorNo. |
| DQ05a.png | Danh mục nhà cung cấp chưa đầy đủ và tên thiếu nhất quán | purchase_prices.csv · 1522, 12186, 543, 11701 | Mỗi mã NCC có hai tên khác nhau trong cùng danh mục. |
| DQ05b.png | Danh mục nhà cung cấp chưa đầy đủ và tên thiếu nhất quán | vendor_invoice.csv · 3953 | Mã 201359 xuất hiện trong hóa đơn. Lọc VendorNumber = 201359 trên toàn bộ purchase_prices.csv cho 0 dòng. |
| DQ06.png | Cửa hàng hoạt động khác thời lượng | sales.csv · 6356060, 8169947 | Theo toàn bộ sales.csv, ngày bán cuối của Store 46 là 28/07 và ngày bán đầu của Store 81 là 30/08/2024. Đây là mốc quan sát giao dịch. |
| DQ07.png | Có lượng bán nhưng doanh thu bằng 0 | sales.csv · 1572294, 1572295 | Hai trong 55 dòng có SalesQuantity dương và SalesDollars bằng 0. Chưa xác định nguyên nhân. |
| DQ08.png | Cước bị cộng lặp | vendor_sales_summary.csv · 2, 40 | Tổng Freight của NCC 1128 trên vendor_invoice.csv là 68.601,68 USD. Cả hai Brand đều ghi lại toàn bộ khoản này. Toàn bộ bảng tổng hợp ghi 656.849.796,28 USD so với 1.640.474,69 USD trên hóa đơn, gấp 400,40 lần. |

## Lưu ý khi chụp

- DQ01 có một điểm cần đính chính trong tài liệu gốc. Có 4.785 mã chứa hai dấu gạch dưới liên tiếp, gồm 4.713 dòng của Store 46 và 72 dòng của Store 81. Riêng end_inventory.csv có 1.284 dòng thiếu City tại Store 46.
- DQ03 cần cộng Quantity và Dollars của mọi dòng purchases.csv có PONumber = 12311 trước khi so với hóa đơn.
- DQ05b nên kèm ảnh kết quả lọc danh mục trả về 0 dòng. DQ06 dùng MAX và MIN của SalesDate theo Store. DQ08 so tổng hai cột riêng trên hai tệp, không nối chi tiết.
- Các ảnh minh họa bản ghi cụ thể. Khi cần chứng minh số lượng toàn bộ, chụp thêm kết quả thống kê toàn tệp.
