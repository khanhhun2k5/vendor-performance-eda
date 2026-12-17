[Tài liệu hệ thống](README.md) · Phản biện vòng 3 · 17/12/2026

# Phản biện quy trình và kiến trúc · bản thiết kế 0.2

**Kết luận.** Hướng chung đúng: Kimball với ma trận bus, lô bất biến theo run_id, tách vùng đệm, kho và báo cáo, có ADR. Chưa nên viết code. Có sáu điểm chặn. Hai điểm nặng nhất là đường dựng kho bị nhân đôi và cùng một quy tắc được viết ở nhiều tài liệu theo những cách khác nhau. Các điểm này phải chốt trước khi tạo `src/`.

Phạm vi là bước làm, phân lớp, hợp đồng giữa các lớp và cách trình bày. Không xét số liệu. Ba góc nhìn được rà độc lập: thiết kế hướng đối tượng (SOLID, DRY), kiến trúc sạch (phân lớp, hướng phụ thuộc) và hợp đồng giao diện (tên, khóa, KPI). Kết quả gộp dưới đây ghi kèm mã gốc của từng góc nhìn: OO, CA, API.

![Phụ thuộc giữa các tài liệu](assets/phu-thuoc.svg)

## Điểm chặn · phải sửa trước khi code

| Mã | Vấn đề | Vị trí | Đề xuất |
|---|---|---|---|
| PB-01 | **Hai đường dựng kho.** ETL bước 5 và Thiết kế vật lý cho DuckDB đọc lại CSV, ngược với ADR A3. Luật R01–R06 vì thế phải cài hai lần, bằng Python và bằng SQL của DuckDB, rồi lại phải kiểm hai bản cho cùng kết quả. *OO C3, CA C1* | 05 bước 5 · 04 §Phân lớp · 02 A3 | Giữ một đường: DuckDB chỉ đọc staging.db và analytics.db đã duyệt. Nếu cần đường khác thì viết ADR mới thay A3 |
| PB-02 | **Ranh giới lớp tích hợp mờ.** analytics.db (lớp 2) đã chuẩn hóa danh mục và ghép đơn, trong khi DuckDB (lớp 3) dựng chiều. Quy tắc chọn Description, City, tên NCC không gắn với lớp nào. analytics.db chưa có danh sách bảng. *CA C2, OO W2* | 02 Layer 2–3 · 05 bước 4–5 | Lập bảng hợp đồng lớp gồm đầu vào, đầu ra và việc được phép làm. Staging chỉ làm kiểu, cách ly, row_no. Chỉ một lớp làm conform và sinh khóa. Kho chỉ chiếu và xuất. Liệt kê bảng analytics.db theo nhóm ánh xạ, kết quả ghép và tổng kiểm |
| PB-03 | **Cùng quy tắc, nhiều phiên bản mâu thuẫn.** Khóa đối soát tồn là InventoryId ở từ điển dữ liệu §4–5 nhưng là Store × Brand ở A6, 03 và K09. City của Store 46 được điền ở ETL (R03), ở chiều (SCD 1) và ở lớp hiển thị (A02). *OO C1–C2, API-003* | data_dictionary §4–5 · 05 R03 · 03 · 01 A02 | Từ điển dữ liệu chỉ mô tả nguồn (mục 1–3). Mỗi quy tắc có một nơi định nghĩa với mã riêng (ADR, R, K), các tài liệu khác chỉ dẫn mã đó. Viết ADR A8 cho City: điền ở dim_cua_hang qua bảng tra có hiệu lực, thêm cờ suy bổ |
| PB-04 | **Phân quyền không thực thi được.** Một PBIX Import mở cục bộ chứa toàn bộ dữ liệu, nên RLS và OLS không chặn được người cầm tệp. Ca T10 sẽ không bao giờ đạt. *CA C3* | 01 §Bốn nhu cầu · 02 A5 · 09 · 08 T10 | Thêm ADR về ranh giới bảo mật. Chọn Power BI Service kèm RLS/OLS, hoặc xuất bộ Parquet và PBIX riêng cho từng đối tượng như cơ chế public |
| PB-05 | **Hợp đồng tên gây hiểu sai.** `lich_key` mang năm nghĩa khác nhau tùy bảng. `hoa_don_key` trên dòng nhận là ngày, không phải khóa bảng hóa đơn. audit_hoa_don là fact nghiệp vụ của K07, K14, K15 nhưng mang tiền tố kiểm soát. Tên trộn Việt và Anh ngay trong một bảng. *API-001, 002, 004, OO W4, CA W8* | 04 bảng fact · 03 · doi-chieu | Đặt khóa ngày theo mẫu `ngay_<vai_trò>_key`. Đổi audit_hoa_don thành fact_hoa_don. Chỉ giữ `audit_` cho bảng kiểm soát. Viết một quy ước ngôn ngữ duy nhất cho lớp vật lý, tên hiển thị tiếng Việt đặt ở lớp ngữ nghĩa |
| PB-06 | **Một mã KPI gộp nhiều phép đo.** K02, K03, K07, K09 gộp các đại lượng khác đơn vị. K13 và K15 có hai biến thể. Ghi "K07" thì không biết đang nói phép đo nào. *API-003* | 01 §Từ điển KPI | Tách thành mã con. Mỗi mã có một dòng hợp đồng gồm measure, bảng gốc, vai trò ngày, đơn vị, cấp hợp lệ và cách xử lý mẫu số 0 |

![KPI theo mức chi tiết](assets/kpi.svg)

## Cảnh báo · sửa trong lần thiết kế tới

| Mã | Vấn đề | Đề xuất |
|---|---|---|
| PB-07 | Pipeline được mô tả theo ba trình tự khác nhau: văn bản ETL, sơ đồ cũ và chuỗi làm mới ở 09. *OO W1, CA W2* | Lấy sáu bước của 05 làm chuẩn, đặt mã S1–S6 kèm cổng kiểm và điểm chạy lại. Tài liệu 09 chỉ dẫn mã. Sơ đồ mới đã vẽ theo đúng 05 |
| PB-08 | Thứ tự đánh số khác thứ tự phụ thuộc. Luật ETL và khóa ghép rút ra từ kết quả chất lượng (06), mô hình (03) dựa vào ADR A6 lấy từ 06, kiến trúc (02) và mô hình (03) tham chiếu lẫn nhau. *CA W1* | Đánh số lại: khảo sát → chất lượng nguồn → kiến trúc → mô hình → vật lý → ETL → BI → kiểm thử → vận hành. Vòng phản hồi đi qua ADR mới có phiên bản |
| PB-09 | Kết quả ghép hóa đơn được chép xuống fact_nhan_hang, fact_don_mua và audit_hoa_don. Fact nhận hàng vốn ổn định lại phụ thuộc vào thuật toán ghép dễ đổi. *OO W3, CA W3* | Thêm bảng cầu nối đơn ↔ hóa đơn gồm trạng thái, phương thức và phiên bản luật làm nguồn duy nhất. K12 và K15 tính qua cầu nối |
| PB-10 | Có hai cách xử lý ngày nhiều vai trò: nhân bản bảng lịch (03) và quan hệ phụ (07). *OO W5, API-011* | Lập bảng vai trò ngày → cách hiện thực. Thêm cột vai trò ngày vào từ điển KPI |
| PB-11 | Lớp "data mart" vẽ như một lớp lưu trữ nhưng không có đối tượng nào tương ứng. Lớp ngữ nghĩa, nơi giữ KPI dùng chung, lại không có trên sơ đồ. Số nhóm measure là bốn ở A5 nhưng thành năm thư mục ở 04. *OO W5b, CA W4, API-012* | Định nghĩa mart là nhóm measure. Thống nhất số nhóm giữa A5 và 04. Sơ đồ mới đã thay lớp mart bằng mô hình ngữ nghĩa |
| PB-12 | Cổng chặn nằm rải rác ở 02, 04, 05, 08, 09. Chỉ R01–R06 có mã, và mỗi mã chứa nhiều phép kiểm, nên audit_dq không ghi được phần lớn phép kiểm. *OO W6, API-010* | Lập một danh mục luật có phiên bản gồm mã con, bước chạy, mức chặn ánh xạ S1–S3 và hành động. Định nghĩa trạng thái lô, bảng tham số chạy, bảng lỗi dòng |
| PB-13 | Khóa 0 vừa nghĩa là thiếu mã, vừa nghĩa là chưa xảy ra. Dòng 0 của dim_lich buộc mọi cột lịch phải cho phép NULL, trong khi Power BI lại loại dòng này. *API-005, 015* | Dành các thành viên đặc biệt riêng cho không rõ, không áp dụng, chưa xảy ra. Hoặc để khóa ngày phụ là NULL và giữ dim_lich NOT NULL |
| PB-14 | Khóa thay thế và `*_id` phụ thuộc thứ tự xử lý. Ca chạy lại T11 sẽ báo sai. audit_ton thiếu khóa kỳ. *CA W6, API-006–007, OO S4* | Sinh khóa tất định theo khóa tự nhiên. Định danh dòng bằng mã tệp và row_no. Thêm khóa kỳ ngay từ đầu |
| PB-15 | Chưa định nghĩa checkpoint, khóa ghi, con trỏ phát hành, cũng không có bước nào tạo `data/processed/public`. *CA W5, W7* | Thêm bảng trạng thái bước theo run_id. Thêm con trỏ `current` làm tham số Power Query, đổi bản bằng cách đổi con trỏ. Thêm bước xuất bộ theo đối tượng |
| PB-16 | Kiểm thử chỉ có tầng tích hợp. Thuật toán ghép và R01–R06 chưa có ca kiểm riêng. `src/` chưa có ranh giới module. *CA W9, OO W7* | Thêm tầng kiểm luật dùng tệp mẫu nhỏ và kết quả vàng. Mỗi bước là một module nhận RunContext |
| PB-17 | Truy vết chỉ đi từ checklist sang tài liệu. *CA W10* | Thêm bảng dọc: yêu cầu → KPI → measure → bảng, cột → luật → ca kiểm → trang |
| PB-18 | Ở tài liệu 09, bước Đóng gói đứng trước bước Kiểm định. *CA W11* | Đổi thứ tự thành khóa bản, dựng thử, kiểm định, đóng gói, phát hành |
| PB-19 | Mã nghiệp vụ đổi từ INTEGER sang VARCHAR mà không có quy tắc chuẩn hóa. Volume mất kiểu số. Trạng thái ghép là chuỗi tự do và trùng tên giữa hai bảng. *API-008–009* | Giữ mã số nguyên hoặc khai báo hàm chuẩn hóa kèm cột sắp xếp. Thêm cột dung tích mL. Dùng bộ mã trạng thái cố định kèm bảng nhãn |

![Ma trận bus](assets/bus.svg)

## Gợi ý

- Các quy tắc như Freight một lần, tiền cent và ba trạng thái ghép đang lặp ở bốn đến bảy tài liệu. Nên định nghĩa một nơi và các nơi khác chỉ dẫn mã. *OO S1*
- Các khoảng mã ETL-024–046, 039–074 và 050–054 chồng lên nhau, nên truy-vet.md tra ra nhiều nghĩa. *OO S2*
- Thành viên tạm cho chiều đến muộn là thừa khi mỗi lô dựng lại toàn bộ. Nên ghi đây là hướng mở rộng cho nạp tăng dần. *OO S3*
- ADR A3 nên ghi phương án đơn giản hơn: chỉ dùng DuckDB cho cả staging, kèm lý do không chọn. *OO S5, CA S3*
- Chốt mốc đóng băng yêu cầu v1.0 trước khi viết ETL. Sau mốc đó, mọi thay đổi đi qua ADR mới. *CA S7*
- Lớp ngữ nghĩa cần quy ước tên measure: tên DAX, tên hiển thị, thư mục và mô tả lấy từ từ điển KPI. *API-013*

## Phản biện trình bày theo Guide to becoming a Data Storyteller

| Nguyên tắc của Guide | Hiện trạng thiết kế | Đề xuất |
|---|---|---|
| Tr.11: mỗi dashboard tối đa 3–4 màn hình | Năm trang D1–D5 | Gộp D5 thành ngăn quản trị có phân quyền, hoặc coi D5 là ứng dụng vận hành riêng. Khi đó bộ báo cáo nghiệp vụ còn bốn trang |
| Tr.7–9: tách Chiến lược, Phân tích, Vận hành vì mỗi loại cần biểu đồ khác | Tài liệu 07 chưa phân loại trang | Ghi loại cho từng trang như hình điều hướng. D1 dùng thanh, sparkline, bullet. D2–D4 dùng xu hướng, ma trận, heat map. D5 dùng lưới ngưỡng |
| Tr.7: chiến lược ưu tiên bullet và ngưỡng | Chưa có mục tiêu được duyệt | Bullet chỉ dùng khi có mục tiêu. Trước đó so kỳ trước, đúng như tài liệu 01 đã ghi |
| Tr.10: thanh đầu ghi mốc dữ liệu và tiền tệ, tránh tiêu đề HOA | Sơ đồ cũ có tiêu đề HOA, khung trang chưa có mốc dữ liệu trên đầu | Đã sửa trong sơ đồ mới. Thêm "Dữ liệu đến … · USD" vào thanh đầu trang |
| Tr.12–14, 20: màu theo vai trò, một màu cho thanh, cảnh báo chỉ cho trạng thái | Sơ đồ cũ dùng sáu màu đậm cho sáu bước, audit_* tô màu cảnh báo | Đã dùng một màu chính, một màu nhấn và một màu cảnh báo cho trạng thái chặn hoặc cần xác minh |

![Điều hướng năm trang](assets/dieu-huong.svg)

![Khung trang](assets/khung-trang.svg)

## Thứ tự xử lý đề xuất

1. PB-01, PB-02: chốt hợp đồng lớp và một engine tích hợp.
2. PB-03, PB-06, PB-05: mỗi quy tắc và KPI một nguồn duy nhất, chốt quy ước tên.
3. PB-04: viết ADR bảo mật.
4. PB-07, PB-08, PB-12: danh sách bước chuẩn, đánh số lại, danh mục luật.
5. PB-09, PB-13, PB-14, PB-15: cầu nối, thành viên đặc biệt, khóa tất định, checkpoint.
6. PB-16 đến PB-19, sau đó các gợi ý.

Phản biện này chưa thay cho buổi duyệt với giảng viên và người dùng. Các sơ đồ trong tài liệu vẫn vẽ theo thiết kế 0.2. Những chỗ đề xuất đổi khác được ghi chú ngay trên hình.
