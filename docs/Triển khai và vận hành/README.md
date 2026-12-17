[Kho dữ liệu](../README.md)　 /　 09

# Triển khai và vận hành · bản thiết kế v0.2

**Ghi chú thay đổi** · Bổ sung staging SQLite, chuyển đầu ra CSV sang Parquet, tách hóa đơn khỏi đơn mua, bổ sung trang D5. Chưa có bản dựng, môi trường đã khóa phiên bản hay lịch chạy thực tế. Chưa cấp quyền xuất bản.

## Điều kiện phát hành · TKVH-001–033

| Thứ tự | Người chịu trách nhiệm và đầu ra cần kiểm |
|---|---|
| 1 · Khóa bản | Người phụ trách dữ liệu ghi phiên bản, mã nguồn, bảng kê SHA-256 của 7 CSV, dung lượng trống và bản sao lưu đã kiểm |
| 2 · Dựng thử | Kỹ thuật tạo môi trường Python riêng từ requirements.txt đã khóa, xác nhận phiên bản Python, SQLite, DuckDB, thư viện đọc tệp và Power BI Desktop trên máy đích. Hiện tệp phụ thuộc chưa được điền |
| 3 · Đóng gói | Bàn giao tài liệu, mã, cấu hình đường dẫn tương đối, bảng kê 12 Parquet, PBIX mẫu và bằng chứng thử. Tách dữ liệu nội bộ, không đóng gói thông tin đăng nhập |
| 4 · Kiểm định | Đối chiếu T01–T11, xác nhận UAT, kiểm tra quyền và thử phục hồi. Chặn khi còn lỗi S1 hoặc S2 |
| 5 · Phát hành | Ghi phiên bản ở tài liệu và chân trang. Thay bản sử dụng sau khi mở lại trên máy khác, xác minh kỳ, tổng và quyền. Giữ cặp PBIX và thư mục dữ liệu trước đó |

Bản nội bộ mặc định mở cục bộ. Nếu dùng Power BI Service, tách không gian thử và phát hành, gán quyền theo vai trò đã duyệt. Nếu nguồn nằm trên máy nội bộ, kiểm chứng đường dẫn và kết nối phục vụ làm mới trước khi lập lịch. Publish to web cho phép người ngoài truy cập. Chỉ cân nhắc cho mô hình công khai đã lược dữ liệu và được duyệt theo [quy trình riêng](../Checklists/publish-to-web.md).

## Làm mới và giám sát · TKVH-034–046

Bộ 2024 chạy khi nhận bản nguồn mới. Kịch bản ban đêm T+1 chỉ áp dụng khi có luồng bàn giao mỗi ngày. Khóa một tác vụ ghi trên mỗi lô. Đọc đủ nguồn → staging.db → analytics.db → 12 Parquet → kiểm tổng → Import vào bản sao PBIX → kiểm quyền → đổi bản. Không bật nạp gia tăng trước khi phát hiện được sửa, xóa và chứng từ đến muộn.

Ghi run_id, phiên bản, thời gian bắt đầu và kết thúc, số dòng từng bước, lỗi, mã không khớp, tổng phí, ngày không quan sát, RAM đỉnh và dung lượng. So với lần chạy tốt trước trên cùng phạm vi. Báo người phụ trách ETL khi tổng sai hoặc thiếu tệp, báo người phụ trách BI khi vượt mục tiêu làm mới, hiển thị thời điểm dữ liệu tốt gần nhất cho người xem.

## Sự cố và bảo vệ · TKVH-047–069

| Dấu hiệu | Xử lý và điều kiện mở lại |
|---|---|
| CSV sai cột hoặc thiếu nguồn | Cô lập lô, yêu cầu cấp lại, so mã băm và chạy lại từ tệp nguyên vẹn |
| Phí tăng sau ghép | Kiểm tra khóa chứng từ và đơn dùng lại, đối chiếu tổng AP. Không sửa bản nguồn để ép khớp |
| Thiếu Parquet hoặc Import lỗi | Giữ bản đang phục vụ. Khôi phục đồng thời PBIX, bảng kê và dữ liệu trước, kiểm cùng run_id và chạy lại T11 |
| Lộ trường hạn chế | Ngừng chia sẻ, thu hồi liên kết, ghi phạm vi ảnh hưởng, báo chủ dữ liệu, dựng lại bộ đã lược và thử lại T10 |

Sao lưu raw, mã và bảng kê ở vị trí độc lập có kiểm soát truy cập. Lưu tối thiểu bản tốt hiện tại và bản tốt liền trước theo đề xuất. Kiểm tra khôi phục trước mỗi đợt phát hành. Thời hạn lưu, thời gian phục hồi và mức mất dữ liệu cho phép cần phê duyệt. Thay đổi lược đồ hoặc định nghĩa KPI phải ghi phiên bản, tác động và ca hồi quy.

## Bàn giao và mở rộng · TKVH-070–105

Hướng dẫn người quản lý chọn kỳ trên D1, phân rã trên D2, kiểm đơn và phí trên D3, tách hai mốc trên D4, đọc ngoại lệ trên D5. Khi bảo vệ, trình diễn một đơn nhiều dòng và một cửa hàng đổi InventoryId. Chuẩn bị bản ngoại tuyến đã duyệt. Sau buổi thử, ghi vướng mắc, thời gian trả lời và lỗi lọc.

Khi có nhiều năm, thử phân vùng theo năm, đo thời gian đọc và RAM, kiểm ngày đặt ngoài kỳ. Chỉ dự báo thiếu hàng khi có lịch sử tồn đủ dày, thông tin điều chỉnh và bộ kiểm định theo thời gian. Đây là hướng mở rộng theo slide “Một số vấn đề mở rộng”, trang 3.