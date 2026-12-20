[Mục lục tài liệu](../README.md) · [Vận hành](../Triển%20khai%20và%20vận%20hành/README.md)

# Kế hoạch kiểm thử và nghiệm thu · v0.2

Tài liệu v0.2 quy định ca thử, điều kiện đạt và trách nhiệm ký nghiệm thu. Chạy `python -m pytest test/warehouse` từ thư mục gốc để kiểm tra kho. Thêm `-m real_data` để chạy riêng với bộ CSV 2024. Biên bản nghiệm thu cần ghi thêm kết quả kiểm tra tuyến CSV → kho → Power BI và kết quả UAT (kiểm thử chấp nhận của người dùng).

## Điều kiện và trách nhiệm · KTNT-001–009

Bắt đầu khi có bộ nguồn khóa bằng mã băm, mô tả khóa và KPI có phiên bản, bản dựng kho và PBIX cùng lô, môi trường thử độc lập. Dùng bản sao trong test, không ghi đè raw hay processed đang dùng. Người xây ETL ghi số kiểm soát, người kiểm độc lập tính lại từ CSV, đại diện từng vai trò xác nhận quyết định nghiệp vụ. Chưa có biên bản duyệt.

Kết thúc khi mọi mục bắt buộc áp dụng đạt, số tiền khớp đến cent, lượng khớp tuyệt đối, không còn lỗi chặn hoặc nghiêm trọng, hiệu năng đạt mục tiêu và người dùng ký xác nhận. Lỗi S1 là lộ dữ liệu, mất dòng hoặc sai tổng. S2 là sai lọc, sai kỳ hoặc mất đường đi tới nghiệp vụ. S3 là lỗi trình bày không đổi kết luận. S1 dừng ngay và cô lập bản, S2 sửa trước nghiệm thu, S3 ghi người xử lý và thời hạn.

## Ma trận yêu cầu và ca thử

Mỗi dòng là một ca chưa chạy. Khi thực hiện, bổ sung run_id, phiên bản, người chạy, thời điểm, thực đo, kết quả, đường dẫn bằng chứng, mã lỗi và kết quả chạy lại. Giữ lịch sử từng lần.

| Mã · phạm vi | Dữ liệu và thao tác | Kỳ vọng |
|---|---|---|
| T01 · KTNT-010–015 | Đếm 7 CSV, bỏ header, so khóa và lược đồ | 15.657.351 dòng của bộ tham chiếu. Chỉ 6 tệp vào nghiệp vụ. Tệp thứ bảy tách kiểm tra |
| T02 · KTNT-016–034 | Đảo cột, chèn tiền sai kiểu, ngắt giữa các phần đọc rồi chạy lại | Chặn sai schema, cách ly dòng sai có lý do, không nhân đôi khi phục hồi |
| T03 · Q1, KTNT-035–045 | Đối chiếu NCC 4466, đơn 8137. Gom ba dòng trước khi ghép | 15 đơn vị, tiền 140,55 và phí 8,57 duy nhất ở chứng từ. Không nhân phí theo dòng nhận |
| T04 · Q2, KTNT-035–045 | Tạo hai hóa đơn cùng tranh một PO, lọc theo ngày lập rồi ngày trả năm sau | Không gán kép. Tổng phí AP bằng phần đã ghép cộng chưa ghép. Đổi vai trò ngày làm đổi đúng tập hóa đơn |
| T05 · KTNT-046–052 | Lọc một NCC tại D3, chuyển D4 và kiểm tuyến lọc | Không có đường truyền NCC đến tồn. Khóa chiều duy nhất, không có khóa ngoại ngoài miền |
| T06 · Q3, KTNT-053–061 | So Store 46 và Brand 10058 qua hai mốc. Thử tồn 10 → 7, sau đó bỏ mốc cuối | Mã gốc khác nhau vẫn truy vết được. Biến động −3 khi đủ mốc, để trống khi thiếu. Chỉ đếm hết tồn nếu thực có dòng bằng 0 |
| T07 · Q4, KTNT-053–065 | Bán 1 đơn vị giá 10, 3 đơn vị giá 20. Xoay cửa hàng × tháng và lên cấp quý | Giá bình quân 17,5. Tổng tiền 70 bất kể vị trí trục. Mẫu số 0 trả trống |
| T08 · KTNT-066–078 | Từ D1 mở D2–D5, thử lọc, quay lại, đặt lại, dùng bàn phím và kiểm tương phản | Nhãn kỳ, đơn vị, trạng thái thiếu dữ liệu rõ. D5 giải thích nguồn và điều kiện tính. Không mất bộ lọc ngoài chủ ý |
| T09 · KTNT-079–082 | Ghi cấu hình, chạy trọn lô, làm mới và đo 20 lượt mỗi trang | ETL ≤ 30 phút, Import ≤ 10 phút, p95 trang ≤ 5 giây. Ghi lần tải lạnh riêng |
| T10 · KTNT-083–086 | Thử quyền cửa hàng, AP, bản công khai và dữ liệu xuất | Cửa hàng không thấy AP và chi phí bí mật. Bản công khai không chứa Approval hoặc chi tiết chứng từ, kể cả cột ẩn |
| T11 · KTNT-087–093 | Dựng hai lần cùng đầu vào, so khóa, tổng và ngoại lệ, diễn tập quay lui | Không thay đổi kết quả nghiệp vụ. Bản cũ đọc được sau phục hồi |

## UAT và báo cáo · KTNT-094–106

Nghiệm thu người dùng (UAT) yêu cầu thu mua giải thích thời gian nhận một PO, kế toán chỉ ra phí chưa ghép, quản lý cửa hàng phân biệt thiếu mốc với bằng 0 và lãnh đạo giải thích phạm vi biên lợi nhuận. Ghi thời gian trả lời, số lần cần trợ giúp và phản hồi. Chưa có hạn mức thời gian do chủ nghiệp vụ duyệt.

Báo cáo theo phiên bản phải tách số ca đạt, không đạt, bị chặn và chưa chạy, liệt kê giới hạn còn lại và chữ ký theo vai trò. Đính kèm bảng so sánh khóa và tổng, nhật ký làm mới, ngữ cảnh lọc và quyền thử trong report. Không tự coi việc có đặc tả là nghiệm thu.
