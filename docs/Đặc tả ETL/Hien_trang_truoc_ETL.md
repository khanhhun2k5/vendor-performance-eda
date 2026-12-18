# Hiện trạng dữ liệu trước ETL

Nguồn là [Báo cáo khảo sát Phần I](../../../Data/Interim/Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf). Số trang dưới đây tính theo trình đọc PDF. Bảng đánh giá chất lượng ở trang 33 mang số slide 34.

Bộ dữ liệu gồm 6 tệp nghiệp vụ và 1 tệp tổng hợp, với 15.657.351 bản ghi và 85 cột tính gộp. Theo khảo sát, SQLite chưa khai báo khóa chính và khóa ngoại vật lý. Khi kiểm tra riêng từng bảng nghiệp vụ, cả 6 bảng đều có khóa ứng viên duy nhất và không thiếu thành phần khóa. Rủi ro lớn nhất xuất hiện khi liên kết các bảng và cộng số liệu ở các mức chi tiết khác nhau.

## Tám vấn đề được ghi nhận trong khảo sát

[Xem vị trí dòng CSV và tên ảnh đề xuất](Before_Img/README.md).

| Minh chứng | Vấn đề | Bằng chứng trước ETL | Hệ quả nếu dùng trực tiếp | Trang PDF |
|---|---|---|---|---|
| [DQ01](Before_Img/Minh_chung.html#DQ01) | Khóa tồn kho phụ thuộc tên thành phố | 4.785 dòng có InventoryId chứa `__`, gồm 4.713 dòng của cửa hàng 46 và 72 dòng của cửa hàng 81 theo kiểm tra CSV. Riêng tồn cuối kỳ có 1.284 dòng thiếu City tại cửa hàng 46. | Nối hai kỳ bằng InventoryId làm mất 1.207 cặp cửa hàng–SKU so với nối bằng Store và Brand. D3 có thể báo sai biến động tồn. | 13, 33, 35 |
| [DQ02a](Before_Img/Minh_chung.html#DQ02a) · [DQ02b](Before_Img/Minh_chung.html#DQ02b) | Giá trị trống có ý nghĩa khác nhau | 5.169 hóa đơn trống Approval thuộc nhóm đơn không quá 250.000 USD theo khảo sát. Riêng Brand 4202 thiếu 3 ô thuộc tính và có Price bằng 0. | Xóa mọi dòng trống sẽ làm mất hóa đơn hợp lệ ở D1–D2. Giá bằng 0 làm sai phép định giá dùng trường này. | 33 |
| [DQ03](Before_Img/Minh_chung.html#DQ03) | Mã đơn mua lệch giữa phiếu nhập và hóa đơn | Từ 25/09/2024, 1.336 trong 1.351 PO từ mã 12311 không khớp trực tiếp. Có 54 PO có nhiều ứng viên cùng nhà cung cấp, tổng lượng và tổng tiền. | Ghép chỉ bằng PONumber có thể gán nhầm cước, ngày hóa đơn và trạng thái duyệt. Chưa thể xác nhận duy nhất 54 PO chỉ từ ba thuộc tính trên. | 18, 21, 33, 35 |
| [DQ04](Before_Img/Minh_chung.html#DQ04) | Nhà cung cấp giao dịch khác danh mục | 44 SKU nhập với 5.880 dòng và 47 SKU bán với 39.933 dòng có nhà cung cấp khác danh mục. Bảng bán dùng VendorNo, các bảng khác dùng VendorNumber. | Nối trong theo cả Brand và mã nhà cung cấp có thể loại 45.813 dòng, trong đó phần bán tương ứng khoảng 1,18 triệu USD doanh thu. | 33, 35 |
| [DQ05a](Before_Img/Minh_chung.html#DQ05a) · [DQ05b](Before_Img/Minh_chung.html#DQ05b) | Danh mục nhà cung cấp chưa đầy đủ và tên thiếu nhất quán | Danh mục có 131 mã. Mã 201359 chỉ xuất hiện ngoài danh mục. Mã 1587 và 2000 có biến thể tên hoặc khoảng trắng thừa. | Lấy danh mục làm nguồn duy nhất sẽ bỏ sót một trong 132 nhà cung cấp. Nhóm theo tên có thể tách một nhà cung cấp thành nhiều nhóm. | 22, 33, 35 |
| [DQ06](Before_Img/Minh_chung.html#DQ06) | Cửa hàng hoạt động khác thời lượng | Có 80 cửa hàng, mã 1–79 và 81. Cửa hàng 46 dừng bán ngày 28/07, cửa hàng 81 bắt đầu ngày 30/08. | So sánh vòng quay cả năm giữa các cửa hàng thiếu đồng nhất. Mã 80 khuyết trong dãy số chưa đủ để kết luận mất dữ liệu. | 19, 22, 33 |
| [DQ07](Before_Img/Minh_chung.html#DQ07) | Có lượng bán nhưng doanh thu bằng 0 | 55 dòng POS có SalesQuantity dương và SalesDollars bằng 0. | Xóa dòng làm giảm sản lượng và sai cân đối tồn. Cần xác minh nguyên nhân trước khi kết luận là khuyến mãi hoặc giao dịch thử. | 33, 38 |
| [DQ08](Before_Img/Minh_chung.html#DQ08) | Cước bị cộng lặp | Bảng vendor_sales_summary có 10.692 dòng, tổng FreightCost khoảng 656,85 triệu USD, gấp 400,40 lần tổng Freight khoảng 1,64 triệu USD từ hóa đơn. | Dùng bảng tổng hợp để tính cước làm tăng chi phí D2 và giảm lợi nhuận D4. Cước chỉ có ở cấp hóa đơn PO. | 21, 33, 35 |

## Giới hạn của kết luận phân tích

- **Tồn kho (trang 19, 21).** Hai ảnh ngày 01/01 và 31/12 cho biết tình trạng hết tồn lúc chốt. Không có quan sát trực tiếp về số ngày hết hàng trong năm. Một dòng vắng mặt khác với một dòng có onHand bằng 0.
- **Lợi nhuận (trang 20–21).** Nguồn không ghi nhận cước thực tế cho từng SKU hay cửa hàng. Báo cáo phân biệt biên trước cước ở cấp chi tiết và lãi ước tính sau cước toàn chuỗi.
- **Phạm vi thời gian (trang 22, 38).** Nghiệp vụ tập trung vào 2024 nhưng ngày đặt sớm nhất là 20/12/2023 và ngày thanh toán muộn nhất là 19/02/2025. Lọc mọi cột ngày theo năm 2024 sẽ làm mất một phần chu kỳ mua hàng.
- **Phạm vi danh mục (trang 19, 35).** 846 SKU trong danh mục không phát sinh mua hoặc bán. Chúng vẫn có thể có số dư tồn kho. Chỉ lấy sản phẩm từ giao dịch sẽ thu hẹp phạm vi phân tích D3.

## Mốc đối chiếu

Theo trang 35, toàn chuỗi cân đối khi đối chiếu theo Store và Brand. Tồn đầu 4.219.275 cộng nhập 33.584.377 trừ bán 32.917.876 bằng tồn cuối 4.885.776 chai. Mốc này bao gồm cả cửa hàng 46 và 81. Phạm vi cửa hàng hoạt động đủ năm chỉ áp dụng khi so sánh vòng quay năm.
