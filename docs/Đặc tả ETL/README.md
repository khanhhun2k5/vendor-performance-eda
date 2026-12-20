[Mục lục tài liệu](../README.md) · [Chất lượng dữ liệu](../Chất%20lượng%20dữ%20liệu/README.md)

# Đặc tả trích xuất, biến đổi và nạp dữ liệu

Đặc tả v0.2 ghi quy tắc đối soát và kiểm chất lượng theo trang 4 của bộ tiêu chí. Để chạy pipeline hiện tại, dùng [hướng dẫn dựng kho](../../README.md#dựng-và-kiểm-tra-kho-dữ-liệu). Để xem minh chứng và thực hành từng quy tắc với SQLite, bắt đầu từ các tài liệu bên dưới.

[Minh chứng trước ETL](Before_Img/Minh_chung.html) · [Minh chứng sau ETL](After_Img/Minh_chung.html) · [Tạo lại báo cáo sau khi chạy SQLite](After_Img/tao_minh_chung.py)

[Thực hành SQLite từng bước DQ01–DQ08](Thuc_hanh_SQLite.md)

[Hướng dẫn triển khai từng bước và công cụ](Thuc_hien_ETL.md) · [SQL đối soát nguồn](doi_soat_nguon.sql)

![Sáu bước ETL](Tong_quan/Quy_trinh_ETL.png)

[Kiến trúc năm tầng](Tong_quan/Kien_truc_ETL.png) · [Tổng quan và kiểm tra DQ01–DQ08](Tong_quan/README.md) · [PDF](Tong_quan/Quy_trinh_ETL.pdf) · [SVG](Tong_quan/Quy_trinh_ETL.svg) · [Sơ đồ kiến trúc](../assets/pipeline.svg)

Các mã ETL-001–107 tương ứng [bộ tiêu chí](../Checklists/Checklists%20-%20Dashboard%20Kho%20dữ%20liệu.xlsx).

[Khảo sát phần I](../Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf), trang PDF 26, 33, 35–37 đề xuất chạy theo lô ban đêm và giữ khóa cửa hàng × hàng. Theo Bài 2 của giảng viên, slide 35–37, vùng staging giữ bản sao phục vụ tiền xử lý trước khi xuất bản kho. Với bộ tĩnh, chạy theo yêu cầu. Với nguồn giao hằng ngày, có thể chuyển sang lô đêm cho ngày kế tiếp sau khi xác nhận đủ tệp.

## Trình tự chạy · ETL-001–023

1. **Chốt lô.** Cấu hình thư mục tương đối, kỳ, kích thước khối tối đa 200.000 dòng, phiên bản quy tắc và mã lô run_id. Chụp bảng kê gồm tên nguồn, SHA-256, số byte, thời điểm và số dòng tham chiếu từ [hồ sơ nguồn](../Chất%20lượng%20dữ%20liệu/README.md). Chỉ đọc data/raw. Không nạp thêm inventory.db.
2. **Trích xuất và kiểm tra.** Python đọc 7 CSV UTF-8, dấu phẩy, chuỗi bao bằng nháy kép. So tên, thứ tự, số cột với cấu trúc khai báo trước trong SQLite. Dừng nếu thiếu tệp, lệch tiêu đề hoặc hỏng cấu trúc. Gán row_no liên tục theo bản ghi CSV sau tiêu đề trước biến đổi, giữ cả giá trị thô để truy nguyên.
3. **Chuẩn hóa đầu vào.** Xử lý rỗng, định dạng, miền và kiểu theo R01–R06. Ghi từng khối vào giao dịch riêng cho cả tệp trong staging.db, xác nhận giao dịch khi tổng dòng khớp, hoàn tác cả tệp nếu lỗi. Mỗi bảng nguồn cùng tên tệp bỏ đuôi, thêm run_id và row_no. Chỉ mở lô cho bước sau khi đủ bảy bảng, kể cả các dòng bị đánh dấu.
4. **Hợp nhất sau nạp.** SQL chuẩn hóa danh mục, gom đơn và đối soát trên toàn lô, ghi kết quả trung gian, bảng ghép và tổng kiểm soát vào analytics.db. Không ghép từng khối vì một đơn có thể trải qua ranh giới khối.
5. **Dựng kho.** DuckDB đọc dữ liệu đã chuẩn hóa và kết quả ghép cùng lô. Nếu quét lại CSV để dựng chi tiết, phải kiểm băm, dùng đúng quy tắc và loại các khóa cách ly theo run_id, tệp và row_no. Chỉ chọn một đường cho mỗi dòng nguồn. Dựng năm chiều rồi tra khóa cho bốn bảng sự kiện, xuất thêm ba bảng hỗ trợ. Kiểm tra trước khi Power Query đọc 12 Parquet. Bốn mart là các góc phân tích dùng chung kho.
6. **Phát hành.** Lưu số liệu kiểm soát và mã băm đầu ra, chuyển cả bộ cùng phiên bản sau khi đạt yêu cầu. Khi lỗi, giữ bản đã duyệt trước đó.

## Hợp đồng biến đổi · ETL-024–046

| Mã | Luật áp dụng | Khi không đạt |
|---|---|---|
| R01 | Chuỗi rỗng sau cắt khoảng trắng → NULL. Volume có chữ Unknown → NULL kèm cờ riêng. Giá trị ±inf hoặc NaN trong tệp so KPI → NULL ở trường dẫn xuất | Giữ chuỗi gốc, ghi lý do, không thay bằng 0 |
| R02 | Store trong 1–81, Classification trong 1 hoặc 2 ở bộ 2024. Mã hàng, cửa hàng, NCC, đơn bắt buộc theo nghiệp vụ. Ngày ISO hợp lệ, ngày bán và nhận trong năm, ngày liên quan được ngoài kỳ | Cách ly khóa hoặc ngày chính lỗi. Khi đổi kỳ phải xét lại miền |
| R03 | Chuẩn City về chữ hoa, cắt khoảng trắng VendorName và Description. Dùng TYWARDREATH ở tồn đầu cho Store 46 khi bảng tra xác nhận còn hiệu lực tại mốc cuối | Ghi nguồn bổ sung, giữ InventoryId thô, không tự gộp |
| R04 | Tách Size thành dung tích mỗi đơn vị theo mL và số đơn vị mỗi lốc khi quy cách rõ. Số chai = lượng × hệ số đã xác minh | Thiếu hệ số thì để trống số chai, vẫn giữ lượng hàng |
| R05 | Số lượng nguyên, tính tiền bằng Decimal, làm tròn nửa lên đến cent ở thành tiền. SQLite lưu cent nguyên, giữ chính xác đơn giá thô, xuất kiểu thập phân | Đánh dấu giá 0, lệch tích lượng × đơn giá, ngày âm và cực trị. Tránh REAL khi so tiền |
| R06 | Kiểm trùng toàn dòng theo tệp và trùng khóa theo mức chi tiết. Ghi cảnh báo riêng cho dòng bán lặp thuộc tính | Không tự bỏ giao dịch. Chặn trùng khóa bắt buộc |

Lưu sự kiện lỗi theo run_id, tệp, row_no, cột, mã luật, giá trị thô, mức độ, lý do, xử lý và thời điểm. Cách ly trong bảng nội bộ. Một dòng có nhiều lỗi chỉ tính một lần khi đối chiếu số dòng. Đưa cờ chất lượng lên dòng liên quan và tổng hợp theo luật vào audit_dq.

## Ánh xạ nghiệp vụ · ETL-039–074

Trang PDF 37 phân loại 67 trường nghiệp vụ và 18 trường đối chiếu. Giữ đủ 85 trường trong staging. So với phương án giữ 47 trường của khảo sát, thiết kế này còn lưu InventoryId để truy nguyên, Price tại mốc để ước lượng theo giá bán, tên gốc và thuộc tính lặp để kiểm xung đột. Không đưa cột tổng hợp của tệp thứ bảy vào phép cộng giao dịch. Khóa thay thế sinh sau khi loại trùng mã chiều. Dành thành viên “Không xác định” cho trường hợp thiếu được phép, báo tỷ lệ tra thất bại riêng. Thuộc tính mô tả sửa sai theo SCD loại 1 (ghi đè), giữ bản gốc theo lô. Chỉ triển khai lịch sử loại 2 khi có thời điểm thay đổi đáng tin cậy.

| Nguồn và phép biến đổi | Đích và điều kiện |
|---|---|
| Hợp Store từ tồn đầu, cuối, mua, bán. Lấy City đã xác nhận theo Store | dim_cua_hang, phân cấp thành phố → cửa hàng |
| Hợp Brand từ bốn nguồn trên và purchase_prices. Ưu tiên Description, Size, Volume, Classification nhất quán từ danh mục, sau đó giá trị duy nhất đã biết tại kỳ. Giữ Brand thiếu danh mục | dim_san_pham. Xung đột chưa duyệt hiển thị mã. Bảng tra Classification nội bộ giữ mã khi chưa xác nhận nhãn |
| VendorNo của sales đổi về VendorNumber, hợp với purchases, purchase_prices, vendor_invoice. Dùng tên chuẩn được duyệt hoặc tên duy nhất sau chuẩn hóa | dim_ncc. Nếu còn nhiều tên, dùng mã và ghi xung đột |
| Sinh lịch ngày liên tục ít nhất từ 01/12/2023 đến 28/02/2025, mở rộng tới mọi ngày ngoài biên. Tách năm, quý, tháng và ngày | dim_lich. startDate và endDate xác định vai trò đầu và cuối trong dim_anh_ton |
| sales theo dòng, SalesDate, Store, Brand, VendorNo, InventoryId. Giữ SalesQuantity, SalesPrice, SalesDollars và ExciseTax | fact_ban_hang. Tổng theo ngày, cửa hàng, hàng và NCC chỉ phục vụ kiểm soát |
| purchases theo dòng, ReceivingDate, Store, Brand, VendorNumber, InventoryId, PONumber, PurchasePrice, Quantity, Dollars | fact_nhan_hang. PONumber giữ tại dòng, không phân bổ Freight |
| Gom purchases theo VendorNumber × PONumber, lấy PODate duy nhất, ngày nhận đầu và cuối, tổng Quantity, Dollars. Gắn phí và ngày từ hóa đơn đã ghép | fact_don_mua. Thời gian nhận = ngày nhận cuối − PODate. Ngày trả tiền trừ ngày hóa đơn trên dòng đủ ngày |
| begin_inventory và end_inventory nối dọc, giữ InventoryId, Store, Brand, ngày mốc, onHand, Price | fact_ton_kho. Ghép ngoài hai mốc chỉ ở audit_ton |
| vendor_invoice giữ từng dòng gồm VendorNumber, PONumber gốc, ngày đặt, hóa đơn, trả tiền, Quantity, Dollars, Freight, cờ có thông tin Approval, bổ sung mã đơn ghép, trạng thái và lý do | audit_hoa_don. Lưu ứng viên nhiều dòng riêng trong analytics.db |
| vendor_sales_summary kiểm duy nhất VendorNumber × Brand trước khi so tổng lượng, tiền mua và bán, thuế cùng phạm vi | audit_dq ghi sai lệch. Không nạp vào sự kiện, không xem FreightCost hay GrossProfit là chuẩn nếu thiếu quy tắc phân bổ và giá vốn |

## Ghép đơn và kiểm tồn · ETL-050–054

![Quyết định ghép đơn](../assets/ghep.svg)

Trước khi sửa lệch số đơn từ 25/09, giữ 15 cặp đã khớp trong 1.351 đơn giai đoạn này. Không dịch số đơn hàng loạt. Trang PDF 33 nêu 212 cặp cần gắn cờ. Đó là con số tham chiếu theo phương pháp của khảo sát, cần đối chiếu tập mã cụ thể trước khi áp dụng. Thứ tự PO chỉ phục vụ điều tra khi có nhiều ứng viên.

Khóa trước cặp trùng NCC, số đơn, ngày đặt, lượng và tiền cent, duy nhất cả hai chiều. Loại cả hai phía đã khóa. Với phần dư, so NCC, lượng và tiền, xếp theo khoảng cách tuyệt đối ngày đặt. Chỉ nhận cặp tốt nhất duy nhất hai chiều có ngày trùng. Thiếu hoặc mâu thuẫn ngày, lệch ngày, đồng hạng hay tranh chấp đơn đã khóa đều **cần xác minh**. Chỉ ghi **chưa tìm thấy** khi không có ứng viên trên toàn tập và đủ thông tin tìm. Cặp **khớp** giữ phương thức ghép. Không sửa số đơn nguồn.

Gom lượng nhận theo ReceivingDate và bán theo SalesDate cho từng Store × Brand trong kỳ. Ghép ngoài toàn phần với hai mốc đã kiểm duy nhất, giữ cờ hiện diện từng nguồn. Chênh lệch = tồn cuối − (tồn đầu + nhận − bán). Chỉ kết luận khi xác nhận thời điểm chốt, độ phủ, hoạt động không phát sinh và ánh xạ mã. Thiếu mốc khác tồn bằng 0. Lưu InventoryId gốc để điều tra thay đổi chuỗi.

## Kiểm soát, chạy lại và giới hạn · ETL-075–107

- Đối chiếu số dòng đọc = nạp hợp lệ + loại có lý do + cách ly tại bước trước tổng hợp. So tập mã riêng biệt với thành viên chiều bỏ dòng kỹ thuật. Đối chiếu tổng tiền bán, lượng và tiền nhận, tồn từng mốc, từng mã và ngày. Sai khóa hoặc lệch tổng chặn phát hành.
- ETL-078 cần tách hai phạm vi. Tổng Freight nguồn bằng tổng audit_hoa_don. Phí fact_don_mua cộng phần chưa ghép bằng tổng nguồn. Không cộng hai bảng toàn phần. Ví dụ NCC 4466, đơn 8137 có 15 đơn vị, tiền 140,55 và phí 8,57 ghi một lần.
- Dựng lại toàn bộ lô trong vùng mới, tạo chỉ mục sau nạp cho NCC × PO và Store × Brand × ngày. Thử lại từ giao dịch đã xác nhận khi băm và phiên bản quy tắc còn trùng. Khi nguồn sửa, dựng lại cả lô liên quan, kể cả đơn nhận nhiều kỳ và mốc tồn. Chưa chọn nạp tăng dần vì thiếu dấu thời gian sửa, xóa và khóa dòng xuyên phiên bản. Nếu bổ sung, đọc lại theo độ trễ đã đo, cập nhật theo khóa ổn định và chỉ tiến mốc đọc sau khi duyệt.
- Nhật ký từng bước lưu đầu vào, đầu ra, bảng phụ thuộc, thời điểm bắt đầu và kết thúc, số dòng, bộ nhớ đỉnh, lỗi, vị trí và người duyệt. Đối chiếu nguồn K33 theo nhóm trích xuất, làm sạch, tích hợp chiều, nạp sự kiện, kiểm soát và phục hồi. Chưa kiểm chứng đủ 34 phân hệ, hiệu năng thực tế hay nghiệm thu chạy lại.

## Trường dẫn xuất phục vụ K08, K12 và K15

Giữ Approval gốc tại staging có hạn chế truy cập. Sau khi bỏ khoảng trắng, chỉ xuất cờ co_thong_tin_duyet vào audit_hoa_don. Chép cờ sang fact_don_mua khi đã xác nhận ghép duy nhất, nếu chưa ghép để NULL. Tính K12 trên giá trị đơn theo ngày đặt. Dòng nhận giữ hoa_don_key gốc từ purchases, thêm ngay_lap_khop_key từ InvoiceDate của hóa đơn đã ghép để tính K15, dùng khóa 0 nếu chưa khớp. Chỉ chuyển ngày và trạng thái cần thiết, không chép tiền cước xuống dòng nhận.
