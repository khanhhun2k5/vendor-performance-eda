[Tài liệu hệ thống](README.md) · Phiên bản 0.2

# Đối chiếu yêu cầu và phản biện thiết kế

Căn cứ gồm [PDF khảo sát 39 trang](Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf), hai ảnh kiến trúc do nhóm cung cấp, [slide giảng viên](Tài%20liệu%20tham%20khảo/Slides%20của%20thầy/), [chín nhóm checklist](Checklists/truy-vet.md) và CSV. Số trang ở đây tính từ trang đầu của tệp PDF. [Liên kết Canva](https://www.canva.com/design/DAHbIvXARf4/aDVR9KvJ8_7DbCNT1izkMQ/edit) chưa truy cập được, chưa thể xác nhận thay đổi ngoài các bản cung cấp.

## Giữ câu hỏi nghiệp vụ khi thay bố cục

Quy ước Q1–Q4 tương ứng D1–D4 trong khảo sát trang 3, 14–21. D1–D5 dưới đây là trang đích theo ảnh. Lãnh đạo xem tổng quan, kế toán theo dõi công nợ phải trả (AP), thu mua xem nhà cung cấp, cửa hàng xem phạm vi được giao. Điều hướng không thay thế phân quyền.

| Nhu cầu khảo sát | Trang đích và thao tác | Bằng chứng cần kiểm |
|---|---|---|
| Q1 · Bổ sung hàng | D1 chọn nhà cung cấp → D3 xem đơn và lần nhận | Phân biệt thời gian bình quân theo dòng với theo PO. Chưa có cam kết giao hàng thì chỉ so độ dài thời gian nhận |
| Q2 · Cước và công nợ | D3 đổi sang hóa đơn → D5 tra trạng thái ghép | Tách phí toàn bộ với phần đã ghép. Cho phép kỳ trả năm 2025 |
| Q3 · Quản trị tồn | D4 chọn mốc và cửa hàng → D5 xem độ phủ | Tồn thực bằng 0 khác thiếu vị trí. Hai ảnh chụp không đo số ngày hết hàng |
| Q4 · Sức bán | D2 phân rã cửa hàng và SKU → D1 xem tổng | Chi phí tham chiếu chỉ hỗ trợ ước tính. Phải nêu giả định về giá vốn và thuế, không chia cước cho SKU |

## Những điểm đã thay đổi qua phản biện

| Khác biệt | Kết luận và cách kiểm chứng |
|---|---|
| Bản đầu đọc 6 CSV và xuất CSV. Hai ảnh yêu cầu 7 đầu vào, SQLite, Parquet | Nhận thêm vendor_sales_summary vào staging. Cô lập 18 cột khỏi KPI. PDF tr.33 ghi cước tổng hợp cũ bị nhân khoảng 400 lần. Dùng tổng vendor_invoice làm chuẩn |
| Ảnh ghi mart SQLite và Power Query đọc Parquet | SQLite lưu tổng kiểm. Bốn mart là góc nhìn logic trên kho theo Bài 4 tr.24–25. Một đường phát hành Parquet tránh hai phiên bản KPI |
| Ảnh chưa đặt tên 3 bảng hỗ trợ | Đề xuất audit_hoa_don, audit_ton và audit_dq. Đây là lựa chọn thiết kế để giữ chứng từ, kiểm biến động và giải thích lỗi trên D5 |
| PDF tr.35–37 dùng fact_ap_invoice và dim_po_header. Ảnh dùng fact_don_mua và dim_anh_ton | Giữ bốn fact chính theo ảnh. Về nghiệp vụ audit_hoa_don vẫn là một fact giao dịch độc lập. Kiểm đơn theo NCC × PO. Không ép mỗi hóa đơn phải có một PO khớp |
| PDF tr.21, 33, 35 đề xuất dùng chữ ký và thứ tự | Từ 25/09 có 1.351 PO, 15 khớp trực tiếp, 1.336 cần hòa giải. Thứ tự chỉ là bằng chứng phụ. Nếu nhiều ứng viên cùng tốt nhất, giữ trạng thái cần xác minh |
| PDF tr.33 đề xuất vá City và phân loại Approval | Cặp Store × Brand là khóa so tồn sau kiểm duy nhất, InventoryId giữ nguyên. Chỉ bổ sung City từ tra cứu có hiệu lực. Tương quan với ngưỡng 250.000 chưa chứng minh quy định phê duyệt |
| Báo cáo tr.3, 19 và thống kê nguồn có phạm vi khác nhau | Ghi rõ 67 tên City từng mốc và 68 khi hợp hai mốc. Đếm danh mục hợp nhất cho 132 NCC và 12.261 SKU. Tách cửa hàng 46 và 81 khi tính chỉ số đòi hỏi đủ năm |

## Áp dụng slide giảng viên

| Tệp · slide | Quyết định có thể truy vết |
|---|---|
| Bài 1.1 · 21–22 | Tách nghiệp vụ ghi chứng từ và phân tích đọc theo lô |
| Bài 1.2 · 5–7 | Khám phá thiếu dữ liệu, phân bố và ngoại lệ trước khi định nghĩa phép điền |
| Bài 2 · 22, 32, 39 | Tách chủ điểm, sự kiện, số đo. Kiểm dữ liệu và chọn mô hình sao để giảm đường nối |
| Bài 3 · 13–15 | Định danh trang theo mục đích và vai trò, chỉ so kế hoạch khi có dữ liệu kế hoạch |
| Bài 4 · 16, 24–25 | Ánh xạ bốn lớp trong [kiến trúc](Kiến%20trúc%20dữ%20liệu/README.md), tách mart phụ thuộc khỏi nguồn độc lập |
| Một số vấn đề mở rộng · 3 | Đo hiệu năng nhiều năm trước khi mở rộng công nghệ hoặc dự báo |

**Giới hạn nghiệm thu.** Đây là bản thiết kế. Chưa có kết quả chạy pipeline, phép đo Power BI, phân quyền đã kiểm thử, bản công khai hoặc ký duyệt UAT. Những mục đòi hỏi bằng chứng này vẫn mở trong workbook.