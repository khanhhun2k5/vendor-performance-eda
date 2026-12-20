# Checklist giao diện dashboard Power BI

Dựa trên [yêu cầu của thầy](yeu-cau-cua-thay.md), mục 9 và phần nghiệp vụ ở mục 2.1–2.2. **★** đánh dấu tiêu chí từng bị góp ý đỏ ở ít nhất một nhóm.

Rà từng trang theo mục 1, sau đó chạy thử toàn bộ báo cáo theo mục 2. Chỉ tích khi đã kiểm tra. Các thao tác thử và ví dụ dưới đây là gợi ý áp dụng cho dự án.

## 1. Kiểm tra trên từng trang

**Tên trang** __________ · **Người kiểm tra** __________ · **Ngày** __________

### Nội dung và bố cục

- [ ] Đối chiếu với cây phân tích của trang. Các chỉ số và chiều phân tích trả lời đúng câu hỏi nghiệp vụ.
- [ ] Tiêu đề trang nêu rõ chủ đề. Mỗi biểu đồ có tiêu đề cho biết đang so sánh chỉ số nào, theo chiều nào.
- [ ] Người xem thấy kết quả chính trước, sau đó có thể tìm nhóm đóng góp và xem chi tiết.
- [ ] Các khối thẳng hàng, có khoảng cách rõ. Khi trình chiếu, nhãn, chú giải và số liệu không bị cắt hoặc chồng lên nhau.
- [ ] Màu chữ dễ đọc trên nền. Cùng một trạng thái dùng cùng màu trên các trang.
- [ ] Biểu tượng minh họa đúng nội dung. Menu cho biết trang đang mở và dẫn đến đúng trang khi bấm.

### Số liệu và cảnh báo

- [ ] ★ Thẻ KPI, trục biểu đồ, bảng và tooltip ghi rõ đơn vị phù hợp như USD, chai, ngày hoặc %.
- [ ] ★ Dùng dấu phẩy để phân cách hàng nghìn, ví dụ **1000 → 1,000**. Kiểm tra trên thẻ KPI, nhãn biểu đồ, bảng, dòng tổng và tooltip.
- [ ] ★ Khi hiển thị, làm tròn số thập phân đến số nguyên gần nhất, ví dụ **12.39% → 12%**. Riêng số liệu tính bằng **ngày hoặc giờ** thì giữ phần thập phân, ví dụ **1,5 ngày** hoặc **2,5 giờ**.
- [ ] ★ Với chỉ số cần cảnh báo, dùng DAX và định dạng có điều kiện. Thử giá trị dưới, bằng và trên ngưỡng để kiểm tra màu hoặc biểu tượng.

## 2. Chạy thử toàn bộ báo cáo

### Luồng phân tích và tương tác

- [ ] Từ menu, mở được đầy đủ các trang dự kiến. Phiếu nhận xét không quy định số dashboard tối thiểu.
- [ ] Với từng dashboard, chỉ ra được bước trong quy trình và phần của mô hình kinh doanh mà dashboard hỗ trợ. Có thể trình bày trong tài liệu hoặc khi demo.
- [ ] ★ Chọn một kỳ hoặc một nhà cung cấp bằng slicer. Kiểm tra các KPI và biểu đồ liên quan cùng phản ánh lựa chọn. Xóa lọc để đối chiếu số ban đầu.
- [ ] ★ Thử drill-down từ năm xuống quý, tháng rồi quay lên. Kiểm tra đúng cấp thời gian và phạm vi đã lọc.
- [ ] Chọn một điểm dữ liệu. Dùng **drill-through hoặc tooltip** để xem chi tiết đúng đối tượng và kỳ đang chọn.
- [ ] ★ Kiểm tra biểu đồ thời gian có thứ tự kỳ đúng và cho phép nhận ra xu hướng tăng, giảm.
- [ ] ★ So sánh cùng kỳ giữa các chu kỳ để xem có mùa vụ và đánh giá khả năng dự báo. Nếu thiếu lịch sử, ghi rõ giới hạn khi trình bày.

### Gợi ý demo theo các trang trong VPA_Dashboard

- [ ] **Tổng quan** — Chọn một KPI biến động và xác định kỳ cần xem kỹ.
- [ ] **Đơn mua & giao nhận** — Lọc theo nhà cung cấp để xem thời gian giao nhận trong kỳ đó.
- [ ] **Tồn kho** — Chọn cửa hàng và sản phẩm, kiểm tra ngày chốt của số tồn hiển thị.
- [ ] **Khám phá OLAP** — Đổi chiều phân tích, kiểm tra tiêu đề và đơn vị còn khớp với chỉ số đã chọn.
- [ ] **Ma trận bus & chất lượng dữ liệu** — Đọc chú giải và xác định chiều nào áp dụng cho nghiệp vụ vừa phân tích.

### Trước khi nộp

- [ ] ★ Xác nhận dữ liệu được phép chia sẻ công khai trước khi dùng Publish to web.
- [ ] ★ Với báo cáo được phép công khai, mở liên kết bằng cửa sổ ẩn danh. Kiểm tra có thể xem, chuyển trang và lọc mà không cần đăng nhập.

**Lỗi cần sửa** — Ghi tên trang, thành phần, thao tác gây lỗi và kết quả mong đợi.

| Trang | Thành phần | Thao tác và lỗi gặp phải | Kết quả mong đợi | Đã kiểm tra lại |
|---|---|---|---|---|
| | | | | ☐ |
