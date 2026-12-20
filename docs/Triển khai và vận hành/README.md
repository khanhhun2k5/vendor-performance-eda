[Mục lục tài liệu](../README.md) · [Kiểm thử và nghiệm thu](../Kiểm%20thử%20và%20nghiệm%20thu/README.md)

# Triển khai và vận hành · bản thiết kế v0.2

Tài liệu v0.2 mô tả quy trình dự kiến để phát hành, giám sát và khôi phục hệ thống. Để vận hành bộ tệp hiện tại, dùng [lệnh dựng kho](../../README.md#dựng-và-kiểm-tra-kho-dữ-liệu) và [hướng dẫn làm mới Power BI](../../dashboard/README.md).

## Sơ đồ triển khai và vận hành

[PDF tổng hợp 3 trang](trien-khai-va-van-hanh.pdf) · [Mã nguồn Matplotlib](ve_trien_khai.py)

Các sơ đồ mô tả phương án v0.2 theo [kiến trúc đề xuất](../Kiến%20trúc%20dữ%20liệu/README.md). [Bài thực hành dựng lại từ CSV](../Chay_lai_tu_Raw.md) đi đến bước kiểm tra OLAP trong SQLite và có hướng dẫn xuất 9 CSV. Quy trình bên dưới giữ cấu hình báo cáo và điều kiện phát hành của phương án v0.2.

Hình thoi là điểm ra quyết định. Nhánh **Đạt** chuyển sang bước tiếp theo. Nhánh **Lỗi** hoặc **Chưa đạt** dừng phát hành và dẫn tới quy trình xử lý. Đối chiếu [T01–T11 và mức độ lỗi](../Kiểm%20thử%20và%20nghiệm%20thu/README.md) khi nghiệm thu.

| Quyết định vận hành đề xuất | Lợi ích và chi phí |
|---|---|
| Làm mới trên bản sao PBIX và giữ cặp dữ liệu cùng phiên bản | Có thể quay về bản tốt khi Import lỗi. Cần chỗ lưu hai phiên bản và thử T11 trước khi đổi bản. |
| Mở nội bộ tại máy theo mặc định | Giới hạn chia sẻ dữ liệu chứng từ. Muốn dùng Service cần kiểm tra quyền và kết nối riêng. |
| Chạy khi nhận nguồn mới | Phù hợp với bộ tĩnh năm 2024. Muốn chuyển sang T+1 cần luồng bàn giao hằng ngày. |

## Điều kiện phát hành · TKVH-001–033

![Các bước dựng thử, kiểm định và phát hành nội bộ](trien-khai.svg)

[PDF vector](trien-khai.pdf) · [PNG cho slide](trien-khai.png) · [SVG](trien-khai.svg)

| Thứ tự | Người chịu trách nhiệm và đầu ra cần kiểm |
|---|---|
| 1 · Khóa bản | Người phụ trách dữ liệu ghi phiên bản, mã nguồn, bảng kê SHA-256 của 7 CSV, dung lượng trống và bản sao lưu đã kiểm |
| 2 · Dựng thử | Kỹ thuật tạo môi trường Python riêng từ requirements.txt đã khóa, xác nhận phiên bản Python, SQLite, DuckDB, thư viện đọc tệp và Power BI Desktop trên máy đích. Hiện tệp phụ thuộc chưa được điền |
| 3 · Đóng gói | Bàn giao tài liệu, mã, cấu hình đường dẫn tương đối, bảng kê 12 Parquet, PBIX mẫu và bằng chứng thử. Tách dữ liệu nội bộ, không đóng gói thông tin đăng nhập |
| 4 · Kiểm định | Đối chiếu T01–T11, xác nhận UAT, kiểm tra quyền và thử phục hồi. Chặn khi còn lỗi S1 hoặc S2 |
| 5 · Phát hành | Ghi phiên bản ở tài liệu và chân trang. Thay bản sử dụng sau khi mở lại trên máy khác, xác minh kỳ, tổng và quyền. Giữ cặp PBIX và thư mục dữ liệu trước đó |

Bản nội bộ mặc định mở cục bộ. Nếu dùng Power BI Service, tách không gian thử và phát hành, gán quyền theo vai trò đã duyệt. Nếu nguồn nằm trên máy nội bộ, kiểm chứng đường dẫn và kết nối phục vụ làm mới trước khi lập lịch. Publish to web cho phép người ngoài truy cập. Chỉ cân nhắc cho mô hình công khai đã lược dữ liệu và được duyệt theo [quy trình riêng](../Checklists/publish-to-web.md).

## Làm mới và giám sát · TKVH-034–046

![Làm mới theo lô và kiểm tra trước khi đổi bản](lam-moi-giam-sat.svg)

[PDF vector](lam-moi-giam-sat.pdf) · [PNG cho slide](lam-moi-giam-sat.png) · [SVG](lam-moi-giam-sat.svg)

Bộ 2024 chạy khi nhận bản nguồn mới. Kịch bản ban đêm T+1 chỉ áp dụng khi có luồng bàn giao mỗi ngày. Khóa một tác vụ ghi trên mỗi lô. Đọc đủ nguồn → staging.db → analytics.db → 12 Parquet → kiểm tổng → Import vào bản sao PBIX → kiểm quyền → đổi bản. Không bật nạp gia tăng trước khi phát hiện được sửa, xóa và chứng từ đến muộn.

Ghi run_id, phiên bản, thời gian bắt đầu và kết thúc, số dòng từng bước, lỗi, mã không khớp, tổng phí, ngày không quan sát, RAM đỉnh và dung lượng. So với lần chạy tốt trước trên cùng phạm vi. Báo người phụ trách ETL khi tổng sai hoặc thiếu tệp, báo người phụ trách BI khi vượt mục tiêu làm mới, hiển thị thời điểm dữ liệu tốt gần nhất cho người xem.

## Sự cố và bảo vệ · TKVH-047–069

![Bốn nhánh xử lý sự cố và bàn giao báo cáo](khoi-phuc-ban-giao.svg)

[PDF vector](khoi-phuc-ban-giao.pdf) · [PNG cho slide](khoi-phuc-ban-giao.png) · [SVG](khoi-phuc-ban-giao.svg)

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

## Xuất lại sơ đồ

Chạy `python3 ve_trien_khai.py` với Matplotlib trong thư mục này để tạo lại PDF, SVG và PNG 16:9 ở 300 dpi. Mã vẽ chỉ dùng nội dung thiết kế, không truy cập dữ liệu nguồn hay thực hiện phát hành.
