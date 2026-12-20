[Mục lục tài liệu](../README.md) · Bản 0.2, dự thảo chờ xác nhận

# Nghiệp vụ chuỗi bán lẻ đồ uống

Dùng tài liệu này để xác định câu hỏi nghiệp vụ, tra công thức KPI (chỉ số hiệu quả) và kiểm tra giới hạn diễn giải. Câu hỏi trung tâm là nên điều chỉnh thu mua ở đâu khi lượng bán, thời gian nhận và số dư tồn thay đổi. Để xem các phép đo đã đưa vào báo cáo, mở [hướng dẫn Power BI](../../dashboard/README.md).

Theo [từ điển nguồn](../../data/data_dictionary.md) và phép đếm phân biệt trên CSV, hợp hai mốc tồn có 80 cửa hàng và 68 giá trị City sau khi bỏ khoảng trắng và ô rỗng. Hợp purchases và sales có 129 mã nhà cung cấp (NCC) và 11.415 mã hàng. Đếm riêng từng mốc cho 67 City có tên như phạm vi ở báo cáo khảo sát. Đây là phạm vi quan sát, không đại diện toàn bộ danh mục đăng ký.

## Bốn nhu cầu theo khảo sát

Quy ước Q1–Q4 giữ thứ tự bốn chủ đề trong [Báo cáo khảo sát phần I](../Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf), trang PDF 14–21. Mã D1–D5 chỉ trang giao diện theo ảnh kiến trúc. Việc gom trang không mở rộng quyền xem dữ liệu.

| Chủ đề | Người xem và nhịp phân tích | Phạm vi và hành động | Trang |
|---|---|---|---|
| Q1 Thu mua và bổ sung hàng | Giám đốc thu mua, tuần/tháng | So nguồn cung và tiến độ, tìm SKU lệ thuộc NCC, rà đơn giá trị lớn | D1, D3 |
| Q2 Cước nhập và công nợ AP | Kế toán phải trả, ngày/tuần | Tách cỡ đơn, truy hóa đơn chậm. Thu mua chỉ xem tổng theo NCC | D3, ngoại lệ D5 |
| Q3 Tồn kho tại mốc | Ban giám đốc, tháng/quý và quản lý cửa hàng khi chốt | Kiểm vị trí hết tồn, luân chuyển chậm, xác định hàng cần kiểm đếm | D4, D5 |
| Q4 Sức bán và biên ước tính | Ban giám đốc, tháng/quý và điểm bán, ngày/tuần | So SKU theo quy cách, thời gian, cửa hàng. Chỉ cấp chuỗi được xem ước tính sau cước | D1, D2 → D4 |

Ban giám đốc xem cả bốn chủ đề. Kế toán không xem bán lẻ, cửa hàng chỉ xem Q3–Q4 tại đơn vị mình và không thấy giá vốn, biên NCC. Tách mô hình hoặc dùng bảo mật cấp đối tượng cho các trường hạn chế. Ẩn trang không đủ kiểm soát quyền. Tần suất trên là nhu cầu sử dụng, bộ CSV lịch sử chưa hỗ trợ vận hành trực tiếp.

## Quy trình và quyết định · NV-001–028

```mermaid
flowchart LR
 P[Đặt mua] --> R[Nhận hàng]
 R --> I[Đối soát hóa đơn] --> T[Thanh toán]
 R --> K[Tồn tại cửa hàng] --> S[Bán hàng]
 S --> C[Đối chiếu cuối kỳ]
 K --> C
 C --> X[Điều chỉnh kế hoạch mua]
```

Việc bán hàng không phụ thuộc vào thời điểm trả tiền NCC. Hai nhánh gặp nhau ở quyết định mua tiếp. Xem luồng dữ liệu để phân biệt quy trình thực với thứ tự nạp kho.

Vai trò dưới đây là giả thuyết khảo sát. Ưu tiên doanh thu và nhận hàng vì có giao dịch ngày. Tiếp theo là rà soát hóa đơn và hai mốc tồn. Chưa đủ lịch sử để suy quy luật mùa vụ hoặc thiếu hàng trong ngày.

| Yêu cầu · người dùng | Câu hỏi và hành động | KPI · trang |
|---|---|---|
| R1 · Ban giám đốc, tổng kết | Tháng nào doanh thu thay đổi? Chọn vùng cần giải trình sau khi kiểm độ phủ | K01–02, K10 · D1 → D2 |
| R2 · Quản lý vùng, phân tích | Cửa hàng, NCC, nhóm hàng nào đóng góp thay đổi? Xem **cùng tập cửa hàng** theo thành phố, tháng và thứ để điều chỉnh cơ cấu bán | K01–03, K10 · D2 |
| R3 · Thu mua, vận hành | NCC nào thường nhận muộn hơn nhóm khác? Rà các đơn có thời gian nhận dài trước khi thương lượng | K04–06 · D3 |
| R4 · Kế toán phải trả, vận hành | Cước và ngày thanh toán biến động ra sao? Tách trường hợp cần xác minh trước khi gán phí | K07–08 · D3, D5 |
| R5 · Quản lý cửa hàng, phân tích | Mã nào tồn cuối cao nhưng bán ít? Đối chiếu thứ hạng bán và tồn cùng Store × Brand trước khi giảm đặt | K02, K09 · D4 |
| R6 · Quản trị dữ liệu, vận hành | Nguồn nào thiếu ngày, thiếu mốc hoặc chưa ghép được? Xác minh trước phát hành | K08–09 · D5 |

## Từ điển KPI · NV-029–062, 097–098

Ký hiệu chiều hợp lệ và cấp chi tiết của mỗi dòng tính được quy định dưới đây. Các chiều ngoài tập này không được truyền bộ lọc. Mỗi trường số lấy từ tệp nguồn ghi trong bảng hoặc theo ánh xạ sau.

- **B** — dòng sales theo SalesDate, cửa hàng, Brand, VendorNo.
- **N** — dòng purchases theo ReceivingDate, cửa hàng, Brand, VendorNumber.
- **Đ** — một VendorNumber × PONumber, quy kỳ theo PODate, lấy toàn bộ lượt nhận của đơn.
- **H** — một dòng vendor_invoice theo InvoiceDate và NCC. Phân tích dòng tiền trả theo PayDate phải đổi nhãn kỳ.
- **T** — một cặp Store × Brand tại một mốc begin_inventory hoặc end_inventory, theo cửa hàng và Brand.

| Mã · tên và ý nghĩa | Định nghĩa | Cấp · đơn vị · tổng hợp |
|---|---|---|
| K01 Doanh thu (Sales) | SUM(SalesDollars) | B · USD · cộng |
| K02 Lượng bán, độ rộng danh mục bán | SUM(SalesQuantity), đếm Brand phân biệt có bán | B · đơn vị hàng, mã · chỉ lượng cộng được |
| K03 Giá bán bình quân, thuế tiêu thụ | K01 / lượng bán, SUM(ExciseTax), tổng thuế / K01 | B · USD/đơn vị, USD, % · chỉ tiền thuế cộng được |
| K04 Giá trị và lượng nhận | SUM(Dollars), SUM(Quantity) của purchases | N · USD và đơn vị hàng · cộng |
| K05 Số đơn mua | Đếm khóa đơn phân biệt, đối chiếu số PONumber phân biệt trong từng NCC | Đ · đơn · tính lại |
| K06 Thời gian nhận | MAX(ReceivingDate) − PODate duy nhất trên đơn. Bình quân đều theo đơn hợp lệ | Đ · ngày · tính lại |
| K07 Phí, tỷ lệ phí và thời gian thanh toán | SUM(Freight), tổng phí / SUM(Dollars) hóa đơn, bình quân PayDate − InvoiceDate đủ hai ngày hợp lệ | H · USD, %, ngày · chỉ phí cộng được |
| K08 Chất lượng ghép và phê duyệt | Số dòng khớp / toàn bộ hóa đơn trong kỳ, số dòng có Approval sau làm sạch / cùng mẫu. Có thông tin chưa chứng minh đã duyệt | H · % · tính lại trước lọc trạng thái |
| K09 Số dư, giá trị theo giá bán, biến động | SUM(onHand), SUM(onHand × Price) tại từng mốc. Cuối trừ đầu chỉ trên giao mã đủ hai mốc, kèm số mã loại | T · đơn vị hàng, USD · bán cộng dồn, cấm cộng các mốc |
| K10 Tăng trưởng và đóng góp | (K01 hiện tại − trước) / trước, K01 thành viên / K01 cấp cha trong lựa chọn | B · % · tính lại |

Tiền USD giả định, hiển thị 2 chữ số thập phân, % và bình quân ngày 1 chữ số, lượng nguyên. Mẫu không dương hoặc số liệu chưa biết trả trống kèm lý do. So kỳ trước cùng độ phủ. Chi phí và thời gian thấp hơn chỉ có ý nghĩa với cùng dịch vụ. Chưa đặt ngưỡng kinh doanh khi chưa có mục tiêu được duyệt.

## Bổ sung phép đo từ khảo sát · K11–K18

| Chủ đề · phép đo | Công thức và giới hạn |
|---|---|
| Q1 · K11 Tập trung nguồn cung | Xếp NCC theo K04 giá trị nhận giảm dần, phá hòa bằng mã. Tổng Top 5 hoặc Top 10 chia tổng cùng lựa chọn trước khi lọc Top. Trong từng Brand, xem thêm tỷ trọng NCC đứng đầu |
| Q1 · K12 Tỷ trọng giá trị có thông tin duyệt | Tổng giá trị đơn có hóa đơn ghép duy nhất và Approval có dữ liệu / tổng giá trị tất cả đơn cùng kỳ đặt. Báo riêng giá trị đơn chưa ghép. Cờ có thông tin chưa đủ kết luận được duyệt hay suy ngưỡng duyệt |
| Q1 · K13 Lead Time | Trung bình ngày nhận trừ ngày đặt theo dòng N. Bản theo Đ lấy trung bình trong từng đơn rồi trung bình giữa các đơn. K06 đo lần nhận cuối, là chỉ số khác |
| Q2 · K14 Tỷ lệ cước theo cỡ đơn | Chỉ trên các đơn ghép, chia tổng cước đã gán cho tổng giá trị đơn. Đề xuất các khoảng USD dưới 1.000, từ 1.000 đến dưới 10.000, từ 10.000 đến dưới 100.000 và từ 100.000. Dùng K07 cho cước toàn bộ và PayLag |
| Q2 · K15 InvoiceLag | Ngày lập hóa đơn khớp trừ ngày nhận từng dòng. Công bố riêng bình quân dòng và bình quân các trung bình từng đơn, kèm số đơn loại. Lưu ngày trả đến 02/2025 theo khảo sát cho lứa hóa đơn liên quan, tách khỏi dòng tiền 2024 |
| Q3 · K16 Hết tồn và tỷ lệ tiêu thụ | Đếm cặp Store × Brand có onHand = 0 ở mốc chọn, không tính thiếu mốc. Tổng lượng bán / (tổng tồn đầu + lượng nhận) trên cùng tập mã và kỳ đủ độ phủ |
| Q3 · K17 Vòng quay lượng ước tính | Lượng bán năm / ((tồn đầu + tồn cuối) / 2). Chỉ áp dụng cho cửa hàng đủ 12 tháng và mặt hàng đủ mốc. Tách 46 và 81 theo khảo sát, vẫn giữ cả hai khi đối soát toàn chuỗi. Hai số dư không phản ánh trung bình từng ngày |
| Q4 · K18 Biên trước cước, kịch bản | Lãi ước tính = K01 trừ tổng lượng bán × đơn giá vốn tương ứng từng dòng, trừ thuế chỉ khi đã xác nhận doanh thu bao gồm thuế. Biên = lãi / K01. Chỉ tại tổng chuỗi đủ kỳ mới trừ thêm đúng một lần cước hóa đơn cùng phạm vi. Chặn công bố khi chưa xác nhận giá vốn hoặc cơ sở thuế |

K11–K18 là định nghĩa thiết kế. Tính lại ở từng cấp, không cộng tỷ lệ. Ngày giao dịch không chứng minh ngày mở hoặc đóng cửa. Mốc 28/07 của cửa hàng 46 và 30/08 của cửa hàng 81 theo khảo sát cần xác minh với hồ sơ hoạt động. Bảng vendor_sales_summary chỉ dùng làm đối chứng vì FreightCost có thể lặp theo SKU. Kết quả mẫu trong PDF không thay thế kết quả đối soát.

## Quy ước, giả định và giới hạn · NV-063–105

**A01 · Lịch.** Năm dương lịch từ 01/01 đến hết 31/12/2024 theo ngày của từng chỉ số. Tuần ISO bắt đầu thứ Hai, có năm tuần riêng. Thứ Bảy và Chủ nhật là cuối tuần. Chưa có lịch nghỉ được duyệt. Giữ mốc ngoài năm để đo thời lượng, không tính thanh toán năm sau vào dòng tiền 2024. Kỳ thiếu ngày khác kỳ xác nhận không phát sinh. Không so cùng kỳ năm trước.

**A02 · Định danh.** Brand chỉ mặt hàng, Description có thể trùng. Đối chiếu VendorNo với VendorNumber bằng mã, cắt khoảng trắng tên. Giữ Classification dạng mã. City của Store 46 chỉ điền ở lớp hiển thị khi có một địa danh đã xác minh cho kỳ đó, gắn cờ suy bổ và giữ nguyên mã gốc.

**A03 · Giá và phí.** Lấy đơn giá giao dịch để kiểm thành tiền sau làm tròn cent. Lệch từ một cent đưa vào ngoại lệ. Giữ giá 0 và đánh dấu để xác minh. Không thay bằng giá danh mục. Không phân bổ Freight xuống hàng. Giữ ba trạng thái khớp, cần xác minh, chưa tìm thấy theo ETL. Đơn mẫu 8137 của NCC 4466 phải có 15 đơn vị, 140,55 tiền hàng và phí 8,57 đúng một lần.

**A04 · Tồn.** So đầu + nhận − bán với cuối trên mã đủ điều kiện. Mã một mốc giữ riêng, thiếu không tự đổi thành 0. Lốc là đơn vị hàng đến khi có bảng quy đổi. Chưa công bố vòng quay theo giá vốn, ngày đủ bán, biên lợi nhuận hay tỷ lệ bán hết khi chưa xác nhận chi phí, độ phủ và các điều chỉnh. Không có chiều khách hàng, nhân viên hay khuyến mãi.

**A05 · Quyền và duyệt.** Đề xuất bán hàng phụ trách sales, kho giữ hai ảnh tồn, thu mua giữ purchases và purchase_prices, kế toán giữ vendor_invoice và đối chiếu bản tổng hợp NCC. Loại tên trong Approval khỏi đầu ra, chỉ giữ cờ có thông tin. Giới hạn quản lý vùng theo cửa hàng bằng bảo mật cấp dòng trong môi trường xác thực. Chưa đủ bằng chứng giấy phép công khai. Trước duyệt, hỏi từng chủ nguồn về ngày nghỉ, mã thay đổi, giá 0 và đơn nhiều hóa đơn. Ban giám đốc duyệt mục tiêu, kế toán duyệt chỉ số tiền. Ghi phản hồi kèm phiên bản, ngày, người xác nhận và quyết định. Chưa có biên bản xác nhận.

**Điều kiện thành công.** Tổng tiền theo cùng bộ lọc khớp đến cent, lượng khớp tuyệt đối, phí không lặp, không cộng tồn qua mốc, truy được ngoại lệ và thao tác đi sâu dưới 3 giây trong môi trường đo đã ghi nhận.

## Ngoài phạm vi · NV-104

Không ghi nhận hay sửa giao dịch, không tự phê duyệt đơn, không điều phối bổ sung hàng theo thời gian thực. Chưa triển khai dự báo, đo hết hàng theo ngày, phân bổ cước từng SKU hoặc xác nhận lợi nhuận kế toán.
