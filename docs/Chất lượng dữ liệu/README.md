[Mục lục tài liệu](../README.md) · [Từ điển dữ liệu](../../data/data_dictionary.md)

# Khám phá và chất lượng dữ liệu nguồn

Hồ sơ này ghi kết quả quét CSV năm 2024 theo trang 3 của [bộ tiêu chí](../Checklists/Checklists%20-%20Dashboard%20Kho%20dữ%20liệu.xlsx). Dùng các mốc dưới đây để kiểm tra đầu vào và truy vết ngoại lệ. Để xem phân tích đã thực hiện, mở [notebook EDA](../../notebooks/EDA.ipynb) và [bảng kết quả](../../report/table/). Các phép kiểm kho đích nằm trong [bộ kiểm thử warehouse](../../test/warehouse/).

## Kết quả quét nguồn · EDA-008–041, 076–093

Quét toàn bộ tệp tại data/raw bằng DuckDB 2.0.1, đọc các cột dạng chuỗi, đếm bản ghi sau tiêu đề và lấy số dòng trừ số giá trị khác NULL theo từng cột. Cách đếm này chưa coi chuỗi toàn dấu cách hoặc chữ Unknown là ô rỗng. Sáu nguồn nghiệp vụ khớp [từ điển](../../data/data_dictionary.md) về kích thước. Tệp thứ bảy dùng để so sánh độc lập.

| Nguồn CSV | Dòng | Cột | Ô rỗng và quyết định |
|---|---:|---:|---|
| begin_inventory | 206.529 | 9 | Không ghi nhận |
| end_inventory | 224.489 | 9 | 1.284 City, toàn bộ tại Store 46. Xác minh lịch sử địa danh |
| purchase_prices | 12.261 | 9 | Description, Size, Volume mỗi cột thiếu 1. Giữ Brand, không suy dung tích |
| purchases | 2.372.474 | 16 | 3 Size. Chỉ bổ sung quy cách có căn cứ cùng thời điểm |
| sales | 12.825.363 | 14 | Không ghi nhận |
| vendor_invoice | 5.543 | 10 | 5.169 Approval. Chưa rõ trạng thái duyệt |
| vendor_sales_summary | 10.692 | 18 | Không ghi nhận ô rỗng. 178 ProfitMargin không hữu hạn, loại khỏi so sánh tỷ lệ và ghi lý do |

Tổng 15.646.659 dòng nghiệp vụ và 10.692 dòng tham chiếu. Chưa có bằng chứng xác nhận nguồn thứ bảy được tính độc lập với sáu nguồn. Khớp tổng chỉ là một phép đối chiếu.

### D4 · Có thể so tồn trên cùng mã hàng qua hai mốc không?

Từng mốc duy nhất theo InventoryId và theo Store × Brand. Ghép theo mã gốc có 174.976 cặp đủ mốc. Ghép theo cặp có 176.183. Chênh 1.207 cặp tại cửa hàng 46, ví dụ `46_TYWARDREATH_10058` và `46__10058`. Số cặp này khác số ô City thiếu vì không phải mặt hàng cuối kỳ nào cũng có mặt đầu kỳ. Thiếu có liên hệ rõ với cửa hàng, chưa thể coi là thiếu hoàn toàn ngẫu nhiên. Theo [khảo sát, trang PDF 33–35](../Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf), chọn Store × Brand cho kỳ 2024 sau khi kiểm duy nhất. Giữ InventoryId để truy vết. Khi ghép ngoài cả bốn nguồn theo cặp có 274.649 cặp phân biệt. Phép thử tạm coi phần vắng bằng 0 không tìm thấy cặp lệch cân đối. Kết quả có điều kiện này chưa chứng minh mọi mốc thiếu đều có tồn bằng 0.

### D1–D2 · Ngày trống có đồng nghĩa không bán hàng?

So tập ngày phân biệt với lịch 366 ngày năm 2024. SalesDate vắng 27/03 và 24/11, ReceivingDate vắng 27/03 và 25/12. Kiểm tra nhật ký giao nhận dữ liệu trước khi giải thích xu hướng. Ghi ba trạng thái theo ngày và quy trình gồm có ghi nhận, xác nhận không phát sinh, chưa rõ. Dừng kết luận cân đối kỳ khi chưa đủ bằng chứng.

### D3–D5 · Đơn và hóa đơn có thể nối trực tiếp?

PONumber riêng trong vendor_invoice có 5.543 giá trị phân biệt. Tuy vậy, chỉ 4.207/5.543 dòng khớp ban đầu theo nhà cung cấp, số đơn, ngày, lượng và tiền. Cụ thể, từ 25/09/2024 có 1.351 đơn mỗi phía, trong đó 15 cặp vẫn khớp đủ năm tiêu chí. Do đó số đơn phải hòa giải là 1.336, không phải toàn bộ 1.351 nêu ở trang PDF 26. Sau khi loại các cặp khớp, 1.336 hóa đơn còn lại sinh 1.490 ứng viên theo nhà cung cấp, lượng và tiền. Đây là số cặp ứng viên, chưa phải số hóa đơn khớp. Xem luật ghép. Kiểm tra riêng cực đại Price của purchase_prices ở mức 13.999,90 và Quantity hóa đơn 141.660. Giá trị lớn tự nó chưa chứng minh có lỗi. Brand trong danh mục có 12.261 giá trị phân biệt, bằng số dòng.

### D5 · Quan hệ danh mục và ngưỡng phê duyệt

Đối chiếu trang PDF 33, 35 và 37 của khảo sát. Hợp mã NCC trong danh mục, mua, bán và hóa đơn cho đúng 132 mã. Theo khảo sát, 44 mã hàng mua và 47 mã hàng bán có thay đổi NCC. Tra sản phẩm theo Brand và NCC theo từng giao dịch để giữ cả các trường hợp này. Brand 4202 có Price bằng 0 và thiếu Description, Size, Volume. Chưa dùng giá này để thay giá bán thực tế. Trong vendor_invoice, toàn bộ Approval trống đi cùng Dollars ≤ 250.000 và ngược lại. Có thể phân nhóm theo ngưỡng để kiểm tra, nhưng cần quy chế duyệt trước khi gán nhãn “Thường”.

## Phương pháp phân tích đề xuất · EDA-001–007, 011–016, 022–075, 094–107

| Câu hỏi | Phương pháp và điều kiện diễn giải |
|---|---|
| D5 · Dữ liệu đã đủ điều kiện nạp? | Lập hồ sơ từng cột gồm kiểu dự kiến và thực tế, số hợp lệ, lỗi, rỗng, số phân biệt, giá trị chỉ xuất hiện một lần, min/max và miền ngày. So trùng toàn dòng và trùng InventoryId × SalesDate riêng. Kiểm tên theo mã, Description theo Brand, Brand theo NCC, Store theo City, quy cách theo Volume và độ phủ danh mục trên cả mua lẫn bán. |
| D3 · Thời gian giao có bất thường? | Đo khoảng cách từng mốc đặt, nhận, hóa đơn, trả tiền. Kiểm ngày âm và cước trên tiền hàng dương. Tính trung bình, trung vị, độ lệch chuẩn, tứ phân vị, độ lệch và độ nhọn theo nhóm đủ mẫu. Gắn cờ ngoài khoảng Q1 − 1,5 IQR đến Q3 + 1,5 IQR, kiểm lại bằng trung vị và độ lệch tuyệt đối trung vị khi mẫu số dương. |
| D1–D2 · Mức độ tập trung có đổi theo thời gian? | Xếp hạng doanh thu theo NCC, tỷ trọng tích lũy theo Brand, tần suất theo cửa hàng, Size và Classification. So ngày trong tuần, tháng và độ trễ trên đoạn lịch đủ dữ liệu. Tách giá 0, giá thực bán và giá tham chiếu. Một năm quan sát chưa đủ xác nhận mùa vụ năm. |
| D4 · Quan hệ bán và tồn có thay đổi theo nhóm? | Tổng hợp cùng cửa hàng, mặt hàng và kỳ trước khi so với tồn. So Pearson và Spearman trên lượng, giá, tiền và thuế với dung tích quy đổi hợp lệ. Quan hệ tiền với lượng bị chi phối bởi công thức giá × lượng. Không suy nhân quả. |

Phân biệt thiếu phụ thuộc thông tin quan sát được (MAR), thiếu hoàn toàn ngẫu nhiên (MCAR) và thiếu phụ thuộc chính giá trị bị khuyết (MNAR). Với Approval, cần hỏi quy trình ghi nhận trước khi phân loại. Không tự điền bằng thông tin tương lai. Phân cụm, PCA và kiểm định mô hình chỉ đặt ra khi có câu hỏi dự báo riêng.

Tính thống kê kiểm soát trên toàn bộ nguồn. Khi lấy mẫu điều tra, phân tầng theo tháng và cửa hàng, lưu hạt giống ngẫu nhiên, cỡ mẫu và phiên bản thư viện. Với mỗi phát hiện, ghi câu hỏi, bằng chứng, tác động, quy tắc ETL và nội dung cần xác minh.
