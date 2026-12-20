# Sáu bước ETL cho kho dữ liệu quản trị tồn kho

Hai sơ đồ trình bày quy trình sáu bước và kiến trúc năm tầng của phương án ETL v0.2. Thiết kế tích hợp sáu nguồn nghiệp vụ cho thu mua, công nợ, tồn kho và bán hàng, cùng một nguồn tham chiếu để đối chiếu. Dùng các mốc bên dưới để đọc sơ đồ và rà soát DQ01–DQ08. Lệnh chạy phiên bản đã triển khai nằm ở [hướng dẫn dựng kho](../../../README.md#dựng-và-kiểm-tra-kho-dữ-liệu).

## Quy trình ETL theo sáu bước

![Từ chốt lô đến kiểm tra và phát hành](Quy_trinh_ETL.png)

[PNG 300 dpi](Quy_trinh_ETL.png) · [PDF cho báo cáo](Quy_trinh_ETL.pdf) · [SVG có thể sửa chữ](Quy_trinh_ETL.svg) · [Mã Matplotlib](ve_so_do.py)

## Kiến trúc dữ liệu theo năm tầng

Sơ đồ này cho thấy dữ liệu được lưu ở đâu và phục vụ bốn chủ đề phân tích nào. Các chủ đề cùng khai thác một bộ 12 tệp Parquet.

![Từ nguồn CSV qua vùng trung gian, kho dữ liệu và các chủ đề phân tích đến Power BI](Kien_truc_ETL.png)

[PNG 300 dpi](Kien_truc_ETL.png) · [PDF cho báo cáo](Kien_truc_ETL.pdf) · [SVG có thể sửa chữ](Kien_truc_ETL.svg)

Chạy `python3 ve_so_do.py` với Matplotlib để xuất lại cả hai sơ đồ. Thư mục `icons` chứa các biểu tượng CSV, Python, pandas và SQLite từ mẫu `PipeLine_2024.svg` của nhóm.

## Công việc và đầu ra

| Bước | Công việc | Đầu ra để chuyển bước |
|---|---|---|
| 01 · Chốt lô | Python gán run_id, ghi kỳ, phiên bản quy tắc, tên, dung lượng và SHA-256 của [7 tệp CSV](../../../data/readme.md). | Bảng kê nguồn đã xác nhận. Thiếu tệp thì dừng. |
| 02 · Đọc và kiểm tra | Pandas đọc tối đa 200.000 bản ghi mỗi khối. Kiểm tra tiêu đề, số cột và cấu trúc CSV. Gán row_no liên tục sau tiêu đề. | Các khối dữ liệu gốc kèm mã lô, tên tệp và số bản ghi. Với mỗi bản ghi một dòng, dòng trong ảnh minh chứng bằng row_no + 1. |
| 03 · Chuẩn hóa đầu vào | Kiểm tra kiểu, miền giá trị, mã, tên, ngày, tiền và ô trống. Giữ giá trị gốc và lý do đánh dấu. Ghi SQLite theo giao dịch cho từng tệp. | staging.db đủ 7 bảng. Hoàn tác tệp lỗi nếu số dòng ghi không khớp. |
| 04 · Đối soát toàn lô | SQL hợp nhất danh mục, gom đơn trước khi ghép hóa đơn và cân đối tồn theo Store × Brand. Một PO có thể trải qua nhiều khối đọc. | analytics.db chứa ánh xạ đơn, ứng viên chưa xác nhận, bảng trung gian và tổng kiểm soát. |
| 05 · Dựng kho | DuckDB đọc dữ liệu cùng lô, dựng chiều, tra khóa cho từng dòng sự kiện và xuất bảng kiểm tra. | 12 tệp Parquet ở thư mục phiên bản mới, chờ duyệt. |
| 06 · Kiểm tra và phát hành | Đọc lại Parquet, so khóa, số dòng và các tổng với nguồn. Ghi kết quả và mã băm đầu ra. | Đạt thì chuyển Power Query sang cả bộ mới. Nếu lỗi, ghi bước lỗi, giữ bản đã duyệt và chạy lại sau khi sửa. |

**Sau ETL**, Power BI dùng chung 5 chiều (lịch, ảnh tồn, cửa hàng, sản phẩm, nhà cung cấp), 4 bảng sự kiện (nhận hàng, đơn mua, tồn kho, bán hàng) và 3 bảng kiểm tra (hóa đơn, tồn kho, chất lượng). Xem [đặc tả nguồn và đích](../README.md) để tra tên cột, khóa và quy tắc chi tiết.

## Từ vấn đề đến phép kiểm tra

Đối chiếu [hiện trạng trước ETL](../Hien_trang_truoc_ETL.md) với [vị trí minh chứng](../Before_Img/README.md).

| Mã | Bước | Điều cần kiểm chứng |
|---|---|---|
| DQ01 | 03–04 | Ghép tồn theo Store và Brand. Chỉ điền City khi có căn cứ duy nhất. Giữ InventoryId gốc để truy vết. |
| DQ02 | 03 | Phân biệt Approval trống với thuộc tính thiếu của Brand 4202. Chỉ xuất cờ có thông tin duyệt, hạn chế quyền xem tên gốc. |
| DQ03 | 04 | So NCC, tổng lượng và tiền đến cent. Ghi riêng 54 PO có nhiều ứng viên theo ba trường này. Chỉ gán cước cho cặp đã xác nhận một–một. |
| DQ04 | 03–04 | Chuẩn hóa VendorNo thành VendorNumber, tra sản phẩm bằng Brand và giữ mã NCC giao dịch. Số dòng trước và sau tra cứu phải bằng nhau. |
| DQ05 | 04 | Hợp nhất mã từ danh mục, nhập, bán và hóa đơn. Kiểm tra 132 NCC, gồm 201359, ghi nhận xung đột tên. |
| DQ06 | 04–05 | Đánh dấu cửa hàng 46 và 81. Giữ cả hai khi cân đối toàn chuỗi, tách khi so vòng quay đủ năm. |
| DQ07 | 03, 06 | Giữ và đánh dấu 55 dòng bán có lượng dương, doanh thu bằng 0. Kiểm tra lại tổng sản lượng. |
| DQ08 | 04–06 | Chỉ dùng vendor_sales_summary để đối chiếu. Cước đã ghép cộng cước chưa ghép phải bằng tổng Freight nguồn. |

## Mốc nghiệm thu cho dữ liệu 2024

Các số sau là mốc nguồn để so với kết quả sau nạp. Nhóm cần ghi số thực tế và chênh lệch cho từng lần chạy.

- **Số dòng** trước tổng hợp phải thỏa mãn số đọc bằng số hợp lệ cộng số loại có lý do và số cách ly. Kiểm tra trùng khóa và khóa ngoại mồ côi.
- **Tồn kho** phải cân đối từng cặp cửa hàng–SKU và cả chuỗi. Tổng đầu kỳ 4.219.275 cộng nhập 33.584.377 trừ bán 32.917.876 bằng 4.885.776 chai cuối kỳ. Phân biệt ảnh tồn bị thiếu với dòng có số dư bằng 0.
- **Tiền** phải khớp doanh thu 452.062.952,02 USD và cước 1.640.474,69 USD. Kiểm tra riêng tổng hóa đơn và tổng đơn đã ghép cộng phần chưa ghép để tránh đếm đôi.
- **Chạy lại** cùng đầu vào và quy tắc phải giữ nguyên số dòng và KPI. Thử thiếu một tệp để xác nhận hệ thống giữ nguyên phiên bản đã duyệt.

## Quyết định kiến trúc đề xuất

| Mã | Bối cảnh và lựa chọn | Lợi ích và chi phí |
|---|---|---|
| ADR-01 | CSV tĩnh thiếu dấu thời gian cập nhật. Dựng lại toàn lô theo yêu cầu. | Dễ tái lập và xử lý bản sửa, tốn thêm thời gian đọc và dung lượng cho mỗi phiên bản. |
| ADR-02 | Tệp bán lớn và PO có thể trải nhiều khối. Dùng Pandas đọc theo khối, SQLite đối soát toàn lô, DuckDB xuất Parquet theo đặc tả hiện có. | Giới hạn RAM khi đọc. So với chỉ dùng Pandas, nhóm phải quản lý thêm thư viện và thống nhất kiểu tiền, ngày giữa các công cụ. |
| ADR-03 | Power BI cần cùng phiên bản cho 12 bảng. Kiểm tra cả bộ trước khi đổi đường dẫn đọc. | Có thể phục hồi khi lỗi, cần giữ thêm bản đã duyệt và giới hạn quyền ghi thư mục phát hành. |

Trước khi chốt thiết kế, nhóm ETL và BI cần thống nhất cách hiển thị đơn chưa ghép, xác nhận phạm vi cửa hàng đủ năm và đối chiếu kết quả hai lần chạy.
