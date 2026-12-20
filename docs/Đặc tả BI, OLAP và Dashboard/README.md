[Mục lục tài liệu](../README.md) · [Báo cáo Power BI bàn giao](../../dashboard/README.md)

# Đặc tả phân tích đa chiều và giao diện Power BI

Bản thiết kế v0.2 mô tả kịch bản lọc, phân rã, điều hướng và bố cục dự kiến. Mã D1–D5 trong tài liệu theo ảnh kiến trúc của phiên bản này. D2 mở ở chủ đề bán hàng, D5 chứa hướng dẫn và định nghĩa. Công thức, đơn vị, nguồn và chiều hợp lệ nằm ở [từ điển chỉ số K01–K18](../Khảo%20sát%20nghiệp%20vụ/README.md).

## Bốn chủ điểm phân tích · OLAP-001–035

Khối là góc nhìn logic trên dữ liệu Parquet đã nhập. Từng cạnh là một chiều, giao các thành viên cho ra một ô đo. Ví dụ ô giao tháng, cửa hàng, mặt hàng và NCC trả doanh thu K01 theo đúng bốn bộ lọc. Sau mỗi lô ETL đạt kiểm định, Power Query nhập đồng bộ toàn bộ 12 tệp cùng phiên bản trước khi làm mới mô hình.

| Chủ điểm | Nguồn và trục phân tích | Phép đo |
|---|---|---|
| Bán hàng | fact_ban_hang · ngày bán × cửa hàng × mặt hàng × NCC | K01–03, K10 và K18 khi đủ điều kiện |
| Mua hàng | fact_nhan_hang · ngày nhận × cửa hàng × mặt hàng × NCC. fact_don_mua · ngày đặt × NCC × đơn | K04 theo dòng nhận. K05–06, K11–15 theo quy tắc từng chỉ số, phí đã gán theo đơn |
| Tồn kho | fact_ton_kho · mốc chốt × cửa hàng × mặt hàng. audit_ton giải thích chênh lệch | K09, K16–17, trạng thái đủ mốc |
| NCC | Tổng hợp bán, nhận và audit_hoa_don **riêng** theo NCC và kỳ nghiệp vụ tương ứng trước so sánh | Tỷ trọng K01, K04, K07–08 |

Không cộng phí đã gán trên đơn với phí toàn bộ hóa đơn. Không suy giao dịch bán cụ thể xuất từ đơn mua nào. Mô hình chỉ truyền lọc từ chiều xuống sự kiện. Chọn đúng vai trò ngày cho từng chỉ số. Khi chỉ có một quan hệ ngày chính, dùng quan hệ phụ cho ngày trả thay cho ngày lập trong phép đo dòng tiền. D5 lấy kiểm định từ audit_dq và trạng thái hai bảng đối soát.

**Phân cấp.** Mỗi chiều có cấp Tất cả và nhóm Không xác định. Năm → quý → tháng → ngày, sắp theo năm và số tháng. Năm ISO → tuần → ngày là nhánh độc lập. Thành phố → cửa hàng. Classification → NCC → Brand là thứ tự khám phá trên ma trận bán hoặc nhận. Do một Brand có thể liên quan nhiều NCC, đếm phân biệt lại tại tổng, không gán Brand cố định vào một NCC. Tồn chỉ đi từ Classification xuống Brand.

**Đo theo thời gian.** Dùng lịch liên tục dim_lich. Với K01, cộng từ ngày đầu tháng, quý hoặc năm đến ngày chọn tương ứng MTD, QTD, YTD. So tháng trước theo tháng lịch liền kề với cùng độ phủ. Tháng 1 không có kỳ gốc thì trả trống. Chọn một thành viên để chia doanh thu của nó cho tổng cấp cha sau khi bỏ lọc riêng thành viên và giữ bộ lọc ngoài. Tính lại mọi tỷ lệ và số phân biệt ở cấp tổng. K09 yêu cầu một mốc, riêng biến động sử dụng cặp mốc xác định.

## Kịch bản tương tác · OLAP-036–102

| Quyết định | Trình tự thao tác | Kiểm chứng |
|---|---|---|
| Quản lý vùng tìm nơi doanh thu giảm | D2 chọn một tháng (slice), chọn nhiều cửa hàng và nhóm hàng (dice). Đổi hàng từ thành phố sang NCC, cột từ tháng sang Brand (pivot) | So cùng tập cửa hàng, giữ nhãn lọc. Tổng doanh thu không đổi khi xoay |
| Tìm ngày và mặt hàng gây biến động | Đi sâu (drill-down) năm → quý → tháng → ngày và NCC → Brand. Cuộn lên (roll-up) ngày → tháng → quý, cửa hàng → thành phố | Giữ lọc ngoài và quay đúng cấp ban đầu |
| Thu mua kiểm tra thời gian nhận | D3 chọn NCC, tách nhóm đơn theo ngày đặt, mở đơn xem từng ngày nhận | Lượt nhận cuối tính trên cả đơn dù chọn một ngày nhận ở vùng chi tiết |
| Kho xem biến động | D4 chọn cửa hàng, đối chiếu hai mốc và mở mã thiếu mốc ở D5 | Chỉ so cùng tập mã có hai mốc. Không truyền bộ lọc NCC |

**Đối chiếu SQL.** Trên sales, nhóm theo năm, tháng của SalesDate và Store, cộng SalesDollars, SalesQuantity và đếm Brand phân biệt có bán. Đối chiếu ma trận D2 tại từng nhóm, chạy lại ở cấp tháng và toàn kỳ. Kiểm tổng con tiền với tổng lớn, tính lại giá bình quân từ hai tổng. Kiểm tháng 1, tháng 12, mã chưa xác định và dòng có ngày thanh toán năm sau. Đối chiếu D4 từng mốc với tệp tương ứng. Các phép kiểm cần lưu bộ lọc, phiên bản lô và kết quả thực đo.

## Bố cục dự kiến · GD-001–045

![Điều hướng năm trang](../assets/dieu-huong.svg)

![Khung trang D1](../assets/khung-trang.svg)

Khung chung 16:9, lưới 12 cột, lề 24 px, khoảng cách 16 px. Mỗi dòng dưới đây là sơ đồ vị trí, không chứa kết quả kinh doanh.

```text
┌─────────────────────────────────────────────────────────────────┐
│ D1   D2   D3   D4   D5       Tên trang         Đặt lại    Trợ giúp│
├─────────────────────────────────────────────────────────────────┤
│ Kỳ hoặc mốc        Thành phố / cửa hàng       NCC khi phù hợp    │
├─────────────────────┬─────────────────────┬─────────────────────┤
│ Chỉ số chính        │ Chỉ số giải thích   │ Cảnh báo độ phủ     │
├─────────────────────┴─────────────────────┼─────────────────────┤
│ Vùng phân tích chính                      │ Phân rã / ngoại lệ  │
├───────────────────────────────────────────┴─────────────────────┤
│ Nguồn   •   Đơn vị   •   Kỳ áp dụng   •   Lần cập nhật         │
└─────────────────────────────────────────────────────────────────┘
```

| Trang · người dùng | Chỉ số đầu trang | Nội dung và chuyển tiếp |
|---|---|---|
| D1 Tổng quan · giám đốc | Doanh thu, lượng bán, giá trị nhận | Xu hướng theo tháng và đóng góp cửa hàng. Chọn tháng để mở D2 |
| D2 Khám phá OLAP · vùng, bán hàng | Doanh thu, giá bán bình quân, tăng trưởng tháng | Ma trận xoay, xếp hạng Brand và nhóm Khác. Chuyển giữa doanh thu và lượng để tìm bán chậm |
| D3 Đơn mua và giao nhận · thu mua, kế toán | Số đơn, thời gian nhận, phí theo hóa đơn | Tách chế độ đơn, nhận và hóa đơn. Đổi nhãn ngày cùng chế độ, tắt lọc cửa hàng khi xem đơn hoặc hóa đơn. Mở ngoại lệ D5 |
| D4 Tồn kho · quản lý cửa hàng | Đầu kỳ, cuối kỳ, biến động đủ mốc | Chi tiết mặt hàng, mã thiếu mốc và chênh nhập – bán. Chú thích khác biệt tập tính trước khi so |
| D5 Ma trận bus và chất lượng · quản trị | Trạng thái lô, độ phủ, tỷ lệ khớp | Ma trận quy trình × chiều, danh sách ngoại lệ và ngăn hướng dẫn K01–18. Nút quay lại giữ ngữ cảnh |

## Ánh xạ khảo sát vào giao diện

Trong [khảo sát phần I](../Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf), trang PDF 14–21, bốn chủ đề dùng nhãn D1–D4. Đổi nhãn chủ đề thành Q để tránh nhầm trang mới. Mỗi chế độ thay vùng phân tích hiện có, giữ giới hạn thành phần trên trang.

| Chủ đề | Điểm vào và chi tiết | Chốt kiểm soát |
|---|---|---|
| Q1 Thu mua | D1 mở D3 theo NCC, xem Top 5/10, tỷ trọng giá trị có cờ duyệt, thời gian nhận K11–K13 | Đổi cấp dòng và đơn phải đổi cả nhãn bình quân |
| Q2 Công nợ | D3 chuyển chế độ hóa đơn, xem K07, K14–15 theo cỡ đơn, kỳ lập và kỳ trả. D5 giải thích chưa ghép | Giới hạn quyền AP, tách phí trên toàn bộ hóa đơn với phí theo đơn đã ghép |
| Q3 Tồn | D4 phân rã K16–K17 theo địa bàn, cửa hàng, quy cách. D5 rà thiếu mốc | Hiện rõ tập cửa hàng đủ năm và tập toàn chuỗi, không suy hết hàng từng ngày |
| Q4 Sức bán | D2 xếp đầu/cuối SKU, xoay thứ × tuần, kiểm lượng bán so tồn D4. D1 dành vùng giải thích K18 nếu đủ căn cứ | Chưa gán tên cho mã nhóm hàng hoặc phân khúc giá khi thiếu bảng quy ước. Không phân bổ cước cho SKU |

Theo **Bài 3, slide 13–15 và 27**, mỗi trang có 3–4 trọng tâm và tối đa 6–8 thành phần, căn thẳng theo nhiệm vụ. Với so sánh hỗn hợp, đặt thời gian ngang, dùng cột cho lượng phát sinh và đường cho tỷ lệ hoặc kế hoạch đã phê duyệt. Ghi riêng đơn vị mỗi trục. Chưa có kế hoạch thì so kỳ trước hoặc nhóm tương đồng. Mã quản trị kết hợp vai trò, mục đích và chủ đề, ví dụ KT-V-Q2 cho kế toán vận hành, CE-P-Q3 cho lãnh đạo phân tích tồn.

## Hành vi và khả năng tiếp cận · GD-046–107

- Duy trì tối đa tám thành phần phân tích mỗi trang. Gom bộ lọc, có tìm kiếm danh sách dài. Đồng bộ lọc chỉ khi cùng vai trò ngày. Chọn thành viên tô sáng phần đóng góp trong cùng khối. Không lọc chéo qua bảng sự kiện. Nút đặt lại phục hồi phạm vi 2024 và cấp tổng.
- Thẻ có tên tiếng Việt, giá trị, đơn vị và mốc so sánh. Nếu dùng K hoặc M phải cho xem số đầy đủ. Ngày dd/mm/yyyy. Chân trang ghi USD giả định, Classification chưa xác nhận, kỳ, nguồn và thời điểm làm mới. Trống có giải thích, phân biệt chưa xác nhận với số 0.
- Dùng đường cho xu hướng với thời gian nằm ngang, cột giảm dần từ 0 để so nhóm, thanh tỷ trọng cho cơ cấu, ma trận cho xoay trục. Top N cộng nhóm Khác phải bảo toàn tổng. Không dùng 3D, bỏ lưới thừa, ghi đơn vị trục và chỉ chú thích điểm cần giải thích.
- Đặc tả màu cho dashboard/assets/theme.json gồm nền trắng, chữ #0D2E52, xanh #27517C, nhấn #679FCD và cảnh báo #82143D. Dùng màu ổn định giữa trang. Nhấn nhẹ chỉ làm nền hoặc hình khối. Cảnh báo luôn kèm chữ và ký hiệu. Arial 12 pt cho nội dung, 18 pt tiêu đề, 24 pt thẻ. Yêu cầu tương phản chữ tối thiểu 4,5:1, thứ tự Tab theo chiều đọc, mô tả thay thế và bố cục điện thoại một cột.
- Không đặt InventoryId lên trục hay tải bảng mọi dòng. Giới hạn theo lựa chọn trước khi mở chi tiết. Đo tải trang và đi sâu bằng Performance Analyzer, ghi thiết bị, kỳ và bộ lọc. Mục tiêu đi sâu dưới 3 giây, chưa có kết quả đo.
- Đối chiếu Bài 2 về phân tích vùng, Bài 3 về phân cấp thị giác và Guide trang PDF 12–18 trước phát hành. Lưu ảnh bản đã duyệt tại report/figure. Chỉ khi quyền công khai được xác nhận và bản xuất đã loại dữ liệu nhạy cảm mới thử URL ẩn danh và ghi vào dashboard/README.md. Chưa phát hành báo cáo.
