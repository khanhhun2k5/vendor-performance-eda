# 400 việc khám phá dữ liệu Vendor Performance Analysis

**Dành cho Claude · Kỳ vận hành 2024 · 20 nhóm × 20 mục**

Mục tiêu là giúp người mua hàng quyết định nên rà soát NCC nào, giữ bao nhiêu tồn và tin được đến đâu vào các chỉ tiêu chi phí. Đây là kế hoạch chưa thực thi. Mọi con số đối chiếu lấy từ [từ điển dữ liệu](../data/data_dictionary.md) ngày 24/11/2026. Hãy ghi sai khác thực tế, tuyệt đối không sửa dữ liệu để khớp mốc.

<!-- PROGRESS:START -->
## Tiến độ thực thi

Cập nhật tự động bởi `eda_extension/run_all.py` lúc 2026-12-13 03:49. Nhật ký chi tiết: [eda_extension/progress.csv](../eda_extension/progress.csv).

**DONE 340 · BLOCKED 0 · NA 0 · TODO 60**

| Nhóm | DONE | BLOCKED | NA | Mã tiếp theo |
|---|---|---|---|---|
| 01 | 20/20 | — | — | — |
| 02 | 20/20 | — | — | — |
| 03 | 20/20 | — | — | — |
| 04 | 20/20 | — | — | — |
| 05 | 20/20 | — | — | — |
| 06 | 20/20 | — | — | — |
| 07 | 20/20 | — | — | — |
| 08 | 20/20 | — | — | — |
| 09 | 20/20 | — | — | — |
| 10 | 20/20 | — | — | — |
| 11 | 20/20 | — | — | — |
| 12 | 20/20 | — | — | — |
| 13 | 20/20 | — | — | — |
| 14 | 20/20 | — | — | — |
| 15 | 20/20 | — | — | — |
| 16 | 20/20 | — | — | — |
| 17 | 20/20 | — | — | — |
| 18 | 0/20 | — | — | E341 |
| 19 | 0/20 | — | — | E361 |
| 20 | 0/20 | — | — | E381 |
<!-- PROGRESS:END -->

## Lệnh khởi động cho Claude

> Đọc phần hướng dẫn và mục lục trước. Bắt đầu với E001–E020, sau đó thực hiện lần lượt theo phụ thuộc. Nếu đã có nhật ký, tiếp tục từ mục khả thi đầu tiên chưa hoàn thành. Tạo kết quả riêng, giữ nguyên dữ liệu gốc. Sau mỗi nhóm hãy chạy kiểm tra, cập nhật bằng chứng và ghi mã tiếp theo. Chỉ công bố phát hiện có thể tái lập. Nếu thiếu quyền hoặc thiếu dữ liệu, ghi rõ mục bị chặn và tiếp tục phần độc lập.

## Cách thực hiện

- **Phạm vi.** Tài liệu này chỉ dựa vào từ điển và giáo trình, chưa đánh giá phần triển khai hiện có. Khi thực thi trong phạm vi được cấp, dùng bảy nguồn mô tả tại §1 ở chế độ chỉ đọc. Ưu tiên SQLite cho bảng lớn. Khi chỉ được xem tài liệu, giữ các bước cần dữ liệu ở trạng thái chờ. Chỉ triển khai thay đổi dự án khi được phép.
- **Đầu ra đề xuất.** Dùng thư mục riêng `eda_extension/` với `evidence/NN/` cho bảng, biểu đồ, phép thử hoặc ghi chú của nhóm NN. Nhiều mục có thể chung tệp nếu chỉ rõ dòng, trang hoặc tên phép thử. Lưu truy vấn hay lệnh tái lập cùng kết quả.
- **Nhật ký.** Một dòng mỗi mã trong `progress.csv` gồm `id,status,run_id,input,method,expected,observed,delta,evidence,next_action`. Chọn `TODO` (chờ), `RUNNING` (đang làm), `BLOCKED` (bị chặn), `DONE` (đã kiểm chứng) hoặc `NA` (không áp dụng, nêu lý do). Chỉ đánh dấu [x] với DONE. Một phép kiểm tra phát hiện lỗi vẫn có thể hoàn thành nếu đã lưu lỗi và chặn đúng phần phụ thuộc.
- **Nghiệm thu từng dòng.** Với phép đo, lưu tập xét, số mẫu, đơn vị, kết quả và ngoại lệ. Với giả thuyết, ghi cách bác bỏ, độ nhạy và giới hạn diễn giải. Với thiết kế, lưu quyết định và ví dụ kiểm thử. Với thay đổi triển khai, chạy thử trên bản sao và lưu kết quả trước–sau.
- **Quy ước.** NCC là nhà cung cấp, PO là đơn mua, SKU là mã sản phẩm Brand, KPI là chỉ số đánh giá. Grain là ý nghĩa của một dòng. Chiều là trục phân tích. Bảng sự kiện lưu phép đo tại một grain. Ảnh tồn là số dư ở một thời điểm. p50 và p90 là phân vị 50% và 90%.
- **Độ chính xác.** Đối chiếu tiền nguồn theo cent sau khi kiểm tra phần lẻ. Với số thực dẫn xuất, ghi sai số cho phép trước khi so. Khóa và lượng nguyên phải khớp chính xác. Tỷ lệ dùng tổng thành phần trên cùng tập và để trống khi mẫu số bằng 0. Các cửa sổ thời gian, phân vị và ngưỡng ưu tiên là lựa chọn thử nghiệm.
- **Giới hạn.** Ngày vắng chưa chứng minh mất dữ liệu. Ngày nhận cuối chưa xác nhận giao đủ. Tồn ước tính bằng 0 chưa chứng minh mất doanh số. Chênh bán–mua chưa đo được lãi gộp kế toán. Không gọi phần còn lại sau thuế và cước là lãi ròng khi thiếu chi phí và chính sách ghi nhận thuế.

## Thứ tự và điều kiện chuyển bước

1. **01–07** xác lập phạm vi, chất lượng và khóa. Nếu grain chưa rõ, giữ nguyên dòng nguồn và hoãn phép nối liên quan.
2. **08–10** xử lý mua và hóa đơn. Chỉ phân bổ cước cho cặp đã phân giải. Vẫn có thể tổng hợp cước gốc theo NCC hóa đơn.
3. **11–12** làm độc lập với ghép hóa đơn sau khi đã kiểm tra nguồn bán, lịch và sản phẩm.
4. **13–15** dùng tổng mua và bán độc lập. Tách mã lệch cân đối trước khi suy ra tồn ngày. Báo tỷ lệ bao phủ trên tập còn lại.
5. **16–18** dùng kết quả đã đối soát. Tránh nối trực tiếp dòng mua với dòng bán. Tách số đo quan sát và ước tính trên mọi báo cáo.
6. **19–20** triển khai và nghiệm thu phần được phép. Có thể chuẩn bị mẫu thử từ đầu. Ghi riêng kiểm thử mô phỏng và kiểm thử trên dữ liệu thật.

## Mục lục

| Nhóm | Mã | Chủ đề | Sản phẩm |
|---|---|---|---|
| 01 | E001–E020 | [Phạm vi và quyết định kinh doanh](#g1) | Ma trận câu hỏi và nguồn |
| 02 | E021–E040 | [Kiểm kê nguồn và khả năng tái lập](#g2) | Bảng kiểm kê và sai lệch |
| 03 | E041–E060 | [Chất lượng và miền giá trị](#g3) | Hồ sơ cột và sổ ngoại lệ |
| 04 | E061–E080 | [Khóa và quan hệ](#g4) | Ma trận bội số ghép |
| 05 | E081–E100 | [Lịch và khoảng trống quan sát](#g5) | Lịch dùng chung và bản đồ ngày thiếu |
| 06 | E101–E120 | [Sản phẩm và quy cách](#g6) | Bảng quy đổi SKU |
| 07 | E121–E140 | [Nhà cung cấp và cửa hàng](#g7) | Bảng mã dùng chung |
| 08 | E141–E160 | [Giao dịch mua và đợt nhận](#g8) | Hồ sơ PO và đợt giao |
| 09 | E161–E180 | [Ghép hóa đơn với PO](#g9) | Bảng ánh xạ và danh sách chưa phân giải |
| 10 | E181–E200 | [Cước và thanh toán](#g10) | Sổ cước và chu kỳ trả tiền |
| 11 | E201–E220 | [Bán hàng và nhịp tiêu thụ](#g11) | Báo cáo bán theo ngày |
| 12 | E221–E240 | [Giá bán, cơ cấu và thuế](#g12) | Phân rã doanh thu và kiểm tra thuế |
| 13 | E241–E260 | [Cân đối hai ảnh tồn](#g13) | Bảng cân đối từng InventoryId |
| 14 | E261–E280 | [Tái dựng tồn theo ngày](#g14) | Chuỗi tồn ước tính và cờ tin cậy |
| 15 | E281–E300 | [Giá trị tồn và hiệu quả sử dụng vốn](#g15) | Bảng giá trị và độ nhạy |
| 16 | E301–E320 | [Tái lập bảng KPI nguồn](#g16) | Bảng sai lệch từng KPI |
| 17 | E321–E340 | [Đánh giá nhà cung cấp](#g17) | Phiếu đánh giá NCC |
| 18 | E341–E360 | [Khám phá liên quy trình](#g18) | Hồ sơ giả thuyết và phản chứng |
| 19 | E361–E380 | [Mở rộng mô hình và quy trình nạp](#g19) | Mô hình đề xuất và kiểm thử nạp |
| 20 | E381–E400 | [Nghiệm thu và bàn giao](#g20) | Hồ sơ nghiệm thu và báo cáo quyết định |

## Cách đọc nguồn

[The Data Warehouse Toolkit, 3rd Edition (2013)](references/The%20Data%20Warehouse%20Toolkit%2C%203rd%20Edition%282013%29.pdf) của Ralph Kimball và Margy Ross cung cấp phương pháp mô hình chiều, tích hợp quy trình và kiểm soát nạp dữ liệu. Ký hiệu **3 · 106–115** nghĩa là chương 3, trang 106–115 theo bộ đếm PDF bắt đầu từ bìa. Ký hiệu § trỏ tới từ điển. Các phép phân tích thống kê, giả thuyết, ngưỡng và quy trình giao việc là đề xuất ứng dụng cho bộ dữ liệu này.

<a id="g1"></a>

## 01 · Phạm vi và quyết định kinh doanh

**Ma trận câu hỏi và nguồn** · Kimball 3 · 106–115, 4 · 159–166 · Từ điển §1–2, §5

- [x] E001 · Xác định quyết định chọn NCC bằng ba tiêu chí chi tiêu, tốc độ giao và độ phủ sản phẩm. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E001_vendor_3criteria.csv)
- [x] E002 · Lập danh sách câu hỏi bổ sung hàng mà hai ảnh tồn có thể hỗ trợ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E002_replenishment_questions.csv)
- [x] E003 · Phân biệt câu hỏi về giá bán thực thu và giá tham chiếu bằng hai phép đo riêng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E003_two_price_measures.csv)
- [x] E004 · Ghi các quyết định về cước có thể thay đổi khi đổi cách phân bổ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E001_E020_scope.md)
- [x] E005 · Xác định đối tượng đọc từng báo cáo và hành động dự kiến sau khi xem. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E005_audience_action.csv)
- [x] E006 · Vẽ luồng đặt hàng → nhận → xuất hóa đơn → trả tiền với cột ngày tương ứng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E006_flow_order_check.csv)
- [x] E007 · Vẽ luồng tồn đầu → nhập → bán → tồn cuối, đánh dấu sự kiện không quan sát được. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E001_E020_scope.md)
- [x] E008 · Lập bus matrix, mỗi hàng là một quy trình và mỗi cột là một chiều phân tích dùng chung. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E008_bus_matrix.csv)
- [x] E009 · Viết một câu mô tả grain của từng bảng trước khi chọn khóa. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E009_grain.csv)
- [x] E010 · Tách các chỉ tiêu cấp dòng mua khỏi chỉ tiêu cấp PO trong danh mục đo lường. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E010_measure_catalog.csv)
- [x] E011 · Đánh dấu số đo cộng được theo cửa hàng và trường hợp hóa đơn thiếu Store. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E011_store_additivity.csv)
- [x] E012 · Phân loại số dư tồn theo trục thời gian và quy định phép lấy cuối kỳ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E001_E020_scope.md)
- [x] E013 · Ghi tử số, mẫu số và đơn vị của từng tỷ lệ dự kiến công bố. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E013_ratio_definitions.csv)
- [x] E014 · Chốt phạm vi năm 2024 theo ngày bán và ngày nhận cho báo cáo vận hành. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E014_scope_2024.csv)
- [x] E015 · Liệt kê phân tích cần ngày trước hoặc sau năm tài chính. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E015_out_of_year.csv)
- [x] E016 · Ghi giới hạn phân tích giỏ hàng do thiếu mã hóa đơn bán lẻ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E001_E020_scope.md)
- [x] E017 · Ghi giới hạn đánh giá giao đúng hẹn do thiếu ngày cam kết. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E001_E020_scope.md)
- [x] E018 · Ghi dữ liệu cần bổ sung để phân biệt hàng tặng và lỗi giá bằng 0. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E018_zero_price_scale.csv)
- [x] E019 · Đặt tiêu chí ưu tiên câu hỏi theo tác động, độ tin cậy và công sức đo. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E019_priority_scoring.csv)
- [x] E020 · Chọn ba câu hỏi ưu tiên và gắn từng câu với bảng kết quả cùng điều kiện bác bỏ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/01/E020_top3_questions.csv)

<a id="g2"></a>

## 02 · Kiểm kê nguồn và khả năng tái lập

**Bảng kiểm kê và sai lệch** · Kimball 19 · 486–491, 20 · 539–548 · Từ điển §1, §3

- [x] E021 · Ghi đường dẫn tương đối, kích thước và dấu vân tay SHA-256 từng nguồn được phép dùng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E021_source_inventory.csv)
- [x] E022 · Liệt kê bảng SQLite và đối chiếu tên với bảy CSV dự kiến. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E022_sqlite_tables.csv)
- [x] E023 · Chọn một nguồn tính chính, ghi nguồn đối soát để tránh nạp hai lần. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E023_source_decision.md)
- [x] E024 · So khớp số cột theo thứ tự từ điển với dãy 9, 9, 9, 16, 14, 10, 18. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E024_E026_columns.csv)
- [x] E025 · Xuất chênh lệch số dòng từng bảng so với §1, kèm tỷ lệ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E025_row_counts.csv)
- [x] E026 · Đối chiếu tên cột phân biệt hoa thường, nhất là onHand và SalestoPurchaseRatio. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E024_E026_columns.csv)
- [x] E027 · So kiểu khai báo SQLite với kiểu giá trị thực lưu từng cột. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E027_sqlite_storage_types.csv)
- [x] E028 · Kiểm tra mã hóa CSV bằng mẫu tên có ký tự đặc biệt và ghi lỗi giải mã. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E028_encoding.csv)
- [x] E029 · Đếm dòng CSV lỗi phân tách khi Description chứa dấu phẩy hoặc ngoặc kép. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E029_delimiter_check.csv)
- [x] E030 · So số lượng null giữa CSV và SQLite sau khi thống nhất quy ước ô trống. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E030_null_compare.csv)
- [x] E031 · Đối chiếu tổng SalesDollars giữa hai bản bằng số nguyên cent. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E031_sales_cents.csv)
- [x] E032 · So tổng Quantity mua theo tháng nhận giữa hai nguồn để định vị sai lệch. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E032_qty_by_month.csv)
- [x] E033 · Đối chiếu tập PONumber hóa đơn hai chiều giữa hai bản. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E033_po_set_diff.csv)
- [x] E034 · So từng ảnh tồn theo InventoryId và ghi cặp onHand khác nhau. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E034_onhand_compare.csv)
- [x] E035 · Kiểm tra sự bảo toàn số 0 đầu và khoảng trắng của chuỗi nhận diện khi nhập. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E035_identifier_strings.csv)
- [x] E036 · Đo bộ nhớ và thời gian đọc một phần sales, ghi số dòng thử. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E036_read_probe.csv)
- [x] E037 · Chọn kích thước lô đọc dựa trên bộ nhớ đo được và ghi mức dự phòng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E037_chunk_choice.md)
- [x] E038 · Chứng minh tổng số dòng đọc theo lô bằng tổng nguồn kể cả lô cuối. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E038_E039_chunk_runs.csv)
- [x] E039 · So hai cách chia lô bằng tổng tiền và số khóa phân biệt toàn cục. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E038_E039_chunk_runs.csv)
- [x] E040 · Lưu phiên bản công cụ, tham số đọc và thời điểm chạy cùng bản kiểm kê. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/02/E040_environment.json)

<a id="g3"></a>

## 03 · Chất lượng và miền giá trị

**Hồ sơ cột và sổ ngoại lệ** · Kimball 19 · 491–499 · Từ điển §3–4

- [x] E041 · Đếm riêng null, chuỗi rỗng, toàn khoảng trắng và Unknown cho từng cột văn bản. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E041_text_missing_kinds.csv)
- [x] E042 · Tính số giá trị phân biệt và tỷ lệ duy nhất của từng mã. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E042_distinct_codes.csv)
- [x] E043 · Xuất min, trung vị, p95, p99 và max cho các cột tiền hữu hạn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E043_money_quantiles.csv)
- [x] E044 · Đếm lượng mua và bán không nguyên hoặc không dương theo nguồn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E044_quantity_domain.csv)
- [x] E045 · Kiểm tra onHand âm, giữ riêng nhóm tồn bằng 0. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E045_onhand_sign.csv)
- [x] E046 · Đếm giá âm theo loại giá và truy vết khóa nguồn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E046_negative_prices.csv)
- [x] E047 · Đối chiếu 153 dòng mua giá 0 và tổng lượng liên quan. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E047_purchase_zero_price.csv)
- [x] E048 · Đối chiếu 55 dòng bán giá 0 và thuế liên quan. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E048_sales_zero_price.csv)
- [x] E049 · Liệt kê Brand có Price danh mục bằng 0 nhưng phát sinh bán có tiền. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E049_catalog_zero_with_sales.csv)
- [x] E050 · Đo độ phủ Price bằng 0 ở tồn đầu theo Store và lượng tồn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E050_begin_price0_by_store.csv)
- [x] E051 · Kiểm tra miền Classification ngoài 1 và 2, tách giá trị thiếu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E051_classification_domain.csv)
- [x] E052 · Đối chiếu số bản ghi thiếu Description, Size và Volume trong danh mục. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E052_catalog_missing_rows.csv)
- [x] E053 · Truy vết ba dòng thiếu Size ở purchases đến Brand và PO. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E053_purchase_size_null.csv)
- [x] E054 · Đếm tiền nguồn có phần lẻ dưới cent sau khi loại nhiễu biểu diễn số. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E054_sub_cent.csv)
- [x] E055 · So Dollars với PurchasePrice × Quantity từng dòng, báo tổng trị tuyệt đối phần lệch. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E055_purchase_amount_check.csv)
- [x] E056 · So SalesDollars với SalesPrice × SalesQuantity, tách chênh đúng một cent. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E056_sales_amount_diff_dist.csv)
- [x] E057 · Phát hiện NaN và vô cực ở mọi chỉ tiêu dẫn xuất trước khi tính phân vị. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E057_nan_inf.csv)
- [x] E058 · Lập bảng đồng xuất hiện lỗi giá, quy cách và khóa để tránh đếm lặp dòng lỗi. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E058_error_cooccurrence.csv)
- [x] E059 · Gán mức chặn hoặc cảnh báo theo ảnh hưởng của từng lỗi tới KPI. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E059_severity.csv)
- [x] E060 · Lưu mã quy tắc, khóa dòng, trường, giá trị gốc và cách xử lý cho mỗi ngoại lệ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/03/E060_exception_register.csv)

<a id="g4"></a>

## 04 · Khóa và quan hệ

**Ma trận bội số ghép** · Kimball 2 · 77–89, 3 · 134–140 · Từ điển §2–3

- [x] E061 · Kiểm tra InventoryId duy nhất và có giá trị trong từng ảnh tồn độc lập. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E061_E062_snapshot_keys.csv)
- [x] E062 · Thử khóa Store × Brand trên từng ảnh và so với InventoryId. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E061_E062_snapshot_keys.csv)
- [x] E063 · Kiểm tra Brand duy nhất trong purchase_prices trước khi tra giá. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E063_brand_unique.csv)
- [x] E064 · Kiểm tra PONumber duy nhất ở vendor_invoice dù quan hệ với mua có thể sai. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E064_po_unique.csv)
- [x] E065 · Thử khóa InventoryId × SalesDate và xuất nhóm có nhiều dòng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E065_sales_key_dups.csv)
- [x] E066 · Đo số nhóm trùng còn lại khi bổ sung VendorNo vào khóa bán. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E066_sales_key_with_vendor.csv)
- [x] E067 · Thử PONumber × Store × Brand × ReceivingDate cho dòng mua và ghi va chạm. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E067_E068_purchase_key_collisions.csv)
- [x] E068 · Phân biệt dòng mua giống toàn bộ thuộc tính với dòng khác giá hoặc lượng trong cùng khóa. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E067_E068_purchase_key_collisions.csv)
- [x] E069 · Thiết lập mã truy vết dòng mua ổn định nếu thiếu số thứ tự dòng PO. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E069_trace_id_check.csv)
- [x] E070 · Kiểm tra cặp VendorNumber × Brand duy nhất trong bảng tổng hợp. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E070_vss_key.csv)
- [x] E071 · Kiểm tra mỗi PONumber mua gắn bao nhiêu VendorNumber và PODate. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E071_po_vendor_date.csv)
- [x] E072 · Tách Store và Brand ở hai đầu InventoryId rồi so với cột gốc. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E072_inventoryid_parts.csv)
- [x] E073 · Kiểm tra hai InventoryId khác nhau có cùng Store và Brand xuyên nguồn hay không. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E073_multi_inventoryid.csv)
- [x] E074 · Liệt kê Brand không có danh mục theo từng nguồn, kèm tiền bị ảnh hưởng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E074_orphan_brands.csv)
- [x] E075 · Tìm Brand trong danh mục vắng ở cả mua, bán và tồn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E075_catalog_unused.csv)
- [x] E076 · So tập vendor của hóa đơn và dòng mua bằng hiệu hai chiều. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E076_vendor_set_diff.csv)
- [x] E077 · Tìm cặp NCC × Brand chỉ có ở bán, tính tỷ trọng doanh thu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E077_pairs_sales_only.csv)
- [x] E078 · Tìm cặp NCC × Brand chỉ có ở mua, tính tỷ trọng chi phí. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E078_pairs_purchase_only.csv)
- [x] E079 · Ước lượng số dòng nhân lên nếu ghép mua và bán theo InventoryId bằng tích bội số. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E079_join_explosion.csv)
- [x] E080 · Lập hợp đồng ghép cho mỗi quan hệ gồm khóa, bội số, số dòng và tổng tiền phải bảo toàn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/04/E080_join_contracts.csv)

<a id="g5"></a>

## 05 · Lịch và khoảng trống quan sát

**Lịch dùng chung và bản đồ ngày thiếu** · Kimball 2 · 82–86, 3 · 115–130 · Từ điển §3.1–3.6, §4

- [x] E081 · Ép từng cột ngày theo YYYY-MM-DD và lưu chuỗi không chuyển đổi được. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E081_date_parse.csv)
- [x] E082 · So ngày nhỏ nhất và lớn nhất mỗi vai trò với mốc trong từ điển. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E082_E083_date_ranges.csv)
- [x] E083 · Kiểm tra startDate và endDate mỗi bảng chỉ có một ngày đúng kỳ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E082_E083_date_ranges.csv)
- [x] E084 · Tạo lịch liên tục bao trùm mọi ngày đặt, nhận, bán, hóa đơn và trả tiền. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E084_dim_date.csv)
- [x] E085 · Xác nhận lịch 2024 có 366 ngày và đúng một ngày 29/02. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E084_dim_date.csv)
- [x] E086 · Gắn năm tuần ISO đi cùng số tuần để tránh nhập nhầm tuần giao năm. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E086_iso_week_tests.csv)
- [x] E087 · Gắn tháng, quý, thứ và ngày cuối tháng, thử tại 29/02 và 31/12. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E087_calendar_attr_tests.csv)
- [x] E088 · Tạo các vai trò ngày riêng cho cùng một PO và kiểm thử lọc độc lập. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E088_role_filters.csv)
- [x] E089 · Đếm ngày bán phân biệt và đối chiếu mốc 364. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E089_sales_days.csv)
- [x] E090 · Dùng hiệu tập ngày để kiểm tra thiếu bán 27/03 và 24/11. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E090_missing_sales_days.csv)
- [x] E091 · Kiểm tra ngày không nhận hàng 27/03 và 25/12 trên toàn chuỗi. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E091_missing_receiving_days.csv)
- [x] E092 · Lập bảng ngày vắng đồng thời ở mua và bán, ghi các giả thuyết có thể kiểm tra. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E092_joint_missing_hypotheses.csv)
- [x] E093 · Đếm Store có hoạt động mỗi ngày để phát hiện thiếu dữ liệu cục bộ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E093_stores_active_daily.csv)
- [x] E094 · So số Store hoạt động ngày nghi vấn với các ngày cùng thứ lân cận. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E094_suspect_vs_neighbors.csv)
- [x] E095 · Gắn cờ ngày có dữ liệu, ngày vắng và ngày ngoài cửa sổ quan sát theo nguồn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E095_date_flags_by_source.csv)
- [x] E096 · Tính doanh thu bình quân theo ngày có ghi nhận và theo toàn lịch, nêu giả định từng mẫu số. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E096_avg_daily_revenue.csv)
- [x] E097 · Đo chênh lệch tăng trưởng tháng khi loại các tuần thiếu ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E097_growth_sensitivity.csv)
- [x] E098 · Đếm PO đặt năm 2023 nhưng nhận trong 2024 và tổng tiền liên quan. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E098_po_2023_recv_2024.csv)
- [x] E099 · Đếm hóa đơn và thanh toán sang 2025 của lô nhận năm 2024. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E099_invoice_pay_2025.csv)
- [x] E100 · Xuất bảng nối giữa kỳ đặt, kỳ nhận và kỳ trả tiền để giải thích khác biệt tổng kỳ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/05/E100_period_bridge.csv)

<a id="g6"></a>

## 06 · Sản phẩm và quy cách

**Bảng quy đổi SKU** · Kimball 3 · 115–130, 5 · 183–195 · Từ điển §3.3, §4

- [x] E101 · Lập danh sách Size theo nguồn, kèm số Brand và tần suất. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E101_size_by_source.csv)
- [x] E102 · Chuẩn hóa khoảng trắng và hoa thường của đơn vị, bảo lưu Size gốc. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E102_size_normalization.csv)
- [x] E103 · Thử quy đổi 1.5L, 1500mL và 1500ml về cùng 1.500 mL. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E103_1500ml_test.csv)
- [x] E104 · Kiểm thử Liter như trường hợp riêng với Volume đối chứng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E104_liter_vs_volume.csv)
- [x] E105 · Tách số chai từ 187mL 4 Pk và kiểm tra đơn vị bán vẫn là một lốc. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E105_4pk_unit.csv)
- [x] E106 · Đưa quy cách như 750mL + 3/ vào nhóm cần xác minh. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E106_size_verify_group.csv)
- [x] E107 · Chuyển Volume danh mục sang số và ghi lý do từng giá trị thiếu sau chuyển. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E107_volume_cast_missing.csv)
- [x] E108 · Kiểm tra dung tích ngoài miền 20–20.000 mL của danh mục. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E108_volume_out_of_range.csv)
- [x] E109 · So Volume bán với Volume danh mục theo Brand và lượng bán. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E109_sales_vs_catalog_volume.csv)
- [x] E110 · Kiểm tra Volume của lốc biểu thị một chai hay cả lốc bằng Size có cấu trúc rõ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E110_pack_volume_semantics.csv)
- [x] E111 · Đếm Brand khác chuỗi Size trước và sau chuẩn hóa, đối chiếu khoảng 1.400 mã. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E111_brand_size_variants.csv)
- [x] E112 · Truy vết mốc 33 mã khác dung tích thực với tiêu chí so cụ thể. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E112_true_volume_diff.csv)
- [x] E113 · Tính tỷ lệ lượng bán đủ thông tin để quy đổi ra lít. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E113_convertible_share.csv)
- [x] E114 · Đối chiếu 2.755 dòng tồn đầu khác Description với danh mục. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E114_begin_desc_diff.csv)
- [x] E115 · Nhóm tên trùng nhiều Brand theo dung tích để minh họa nguy cơ gộp sai. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E115_name_collisions.csv)
- [x] E116 · So phân bố 3.568 và 8.693 mã của hai nhóm Classification. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E116_class_profile.csv)
- [x] E117 · Kiểm tra Brand đổi Classification giữa mua, bán và danh mục. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E117_class_changes.csv)
- [x] E118 · Lập danh sách tên nhóm suy luận và bằng chứng cần có để xác nhận. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E118_class_names_inferred.csv)
- [x] E119 · Ghi quy tắc sửa lỗi chính tả ghi đè và trường hợp cần giữ lịch sử sản phẩm. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E119_overwrite_vs_history.md)
- [x] E120 · Tạo bảng tra một hàng mỗi Brand với cờ tin cậy quy cách và nguồn ưu tiên. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/06/E120_brand_lookup.csv)

<a id="g7"></a>

## 07 · Nhà cung cấp và cửa hàng

**Bảng mã dùng chung** · Kimball 4 · 166–175, 5 · 183–201 · Từ điển §2, §3, §4

- [x] E121 · Ánh xạ sales.VendorNo sang VendorNumber và kiểm tra số mã trước sau. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E121_vendor_rename.csv)
- [x] E122 · Đếm VendorName thay đổi sau khi bỏ khoảng trắng hai đầu theo bảng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E122_vendorname_trim.csv)
- [x] E123 · Đối chiếu 131 mã và 136 tên danh mục trước và sau chuẩn hóa. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E123_catalog_codes_names.csv)
- [x] E124 · Liệt kê mỗi mã có nhiều tên cùng tỷ trọng tiền theo biến thể. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E124_code_multi_names.csv)
- [x] E125 · Tìm một tên chuẩn ứng với nhiều mã và giữ riêng các mã chưa xác minh. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E125_name_multi_codes.csv)
- [x] E126 · Xác định tên hiển thị theo nguồn ưu tiên và quy tắc phá hòa ổn định. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E126_dim_vendor_display.csv)
- [x] E127 · Đối chiếu 126 NCC mua với 127 NCC bán, giải thích bằng tập mã chênh. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E127_vendor_set_diff.csv)
- [x] E128 · Đếm Brand gắn nhiều NCC mua trong năm. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E128_multi_vendor_brands.csv)
- [x] E129 · So NCC trên giao dịch bán với NCC danh mục, lượng hóa doanh thu lệch. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E129_sales_vs_catalog_vendor.csv)
- [x] E130 · Vẽ dòng thời gian giao dịch theo Brand đa NCC để phát hiện giai đoạn chồng lấn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E130_overlap_flags.csv)
- [x] E131 · Phân tách thay đổi tên có ngày hiệu lực đáng tin với biến thể chính tả. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E131_name_change_classify.csv)
- [x] E132 · Lập thử lịch sử phiên bản NCC khi có bằng chứng, kiểm tra khoảng hiệu lực không chồng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E132_vendor_scd2_trial.csv)
- [x] E133 · So tập Store đầu và cuối, đối chiếu 79 và 80 cửa hàng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E133_store_sets.csv)
- [x] E134 · Liệt kê Store chỉ xuất hiện giữa kỳ bằng tập mã mua và bán. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E134_mid_period_stores.csv)
- [x] E135 · Kiểm tra Store xác định duy nhất City trên các bản ghi có địa danh. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E135_store_city.csv)
- [x] E136 · Đối chiếu 1.284 City thiếu ở tồn cuối với Store 46. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E136_city_null.csv)
- [x] E137 · So City trích từ InventoryId với City quan sát được cùng Store. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E137_city_from_id.csv)
- [x] E138 · Chỉ điền City khi nguồn nhất quán, ghi số dòng đã điền và còn nghi vấn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E138_city_fill.csv)
- [x] E139 · Nhóm City có nhiều Store và kiểm tra phép tổng hợp không gộp mất cửa hàng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E139_multi_store_cities.csv)
- [x] E140 · Lập ngày hoạt động đầu, cuối quan sát của từng Store và ghi giới hạn suy ra ngày mở. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/07/E140_store_activity_window.csv)

<a id="g8"></a>

## 08 · Giao dịch mua và đợt nhận

**Hồ sơ PO và đợt giao** · Kimball 5 · 177–183, 6 · 204–223 · Từ điển §3.4, §5

- [x] E141 · Tổng hợp dòng mua thành PO, đối chiếu 5.543 đơn phân biệt. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E141_po_profile.csv)
- [x] E142 · Tính số dòng, Store và Brand phân biệt mỗi PO. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E142_po_shape.csv)
- [x] E143 · Đếm PO giao đến nhiều Store và tỷ trọng tiền mua của nhóm. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E143_multi_store_po.csv)
- [x] E144 · Định nghĩa đợt nhận theo PO × ReceivingDate, ghi hạn chế thiếu mã chuyến. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E144_batches_summary.csv)
- [x] E145 · Đối chiếu 5.000 PO nhận nhiều ngày với định nghĩa trên. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E145_recv_days_dist.csv)
- [x] E146 · Tách giao nhiều ngày cùng Store khỏi giao khác ngày giữa các Store. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E146_multi_day_kind.csv)
- [x] E147 · Tính tỷ lệ lượng nhận ngày đầu trên tổng lượng quan sát mỗi PO. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E147_first_day_share.csv)
- [x] E148 · Đo số ngày từ đợt nhận đầu tới đợt cuối, xuất p50 và p90. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E148_span_days.csv)
- [x] E149 · Tìm PO có hai đợt cách xa nhất, kèm diễn biến lượng nhận. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E149_longest_span_po.csv)
- [x] E150 · Tính số ngày đặt đến nhận cho từng dòng, kiểm tra giá trị âm. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E150_E153_line_lead.csv)
- [x] E151 · Tính thời gian đến lần nhận đầu theo PO, đối chiếu trung bình khoảng 6 ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E151_E152_po_lead.csv)
- [x] E152 · Tính thời gian đến lần nhận cuối quan sát theo PO, đối chiếu khoảng 9,9 ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E151_E152_po_lead.csv)
- [x] E153 · So trung bình theo dòng khoảng 7,7 ngày với bình quân trọng số Quantity. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E150_E153_line_lead.csv)
- [x] E154 · Kiểm tra tỷ lệ PO có nhiều InvoiceDate hoặc PayDate trên chi tiết mua. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E154_po_multi_inv_pay.csv)
- [x] E155 · So giá mua thực tế và danh mục theo Brand, tách dòng 0 USD. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E155_price_vs_catalog.csv)
- [x] E156 · Tính giá mua bình quân gia quyền từng NCC × Brand bằng tổng tiền chia tổng lượng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E156_wavg_price.csv)
- [x] E157 · Đếm mức PurchasePrice mỗi Brand trong cùng NCC và tháng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E157_price_levels.csv)
- [x] E158 · So đơn giá giữa các nhóm quy mô PO trong cùng Brand, ghi số quan sát. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E158_price_by_po_size.csv)
- [x] E159 · Tổng hợp giá trị nhận theo Store × tháng và đối chiếu tổng năm. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E159_store_month_receipts.csv)
- [x] E160 · Đánh dấu PO sát biên kỳ có nguy cơ chỉ quan sát một phần đợt giao. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/08/E160_boundary_pos.csv)

<a id="g9"></a>

## 09 · Ghép hóa đơn với PO

**Bảng ánh xạ và danh sách chưa phân giải** · Kimball 5 · 178–183, 19 · 491–499 · Từ điển §3.4–3.6, §4

- [x] E161 · Tạo mã hóa đơn nguồn riêng, giữ nguyên PONumber trên cả hai phía. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E161_invoice_source.csv)
- [x] E162 · Chốt bảng đối chiếu một dòng mỗi PO mua gồm NCC, tổng lượng, tổng cent và ngày đặt. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E162_po_reconcile_base.csv)
- [x] E163 · Dùng số PO làm phép thử chẩn đoán, đếm sai NCC, lượng và tiền riêng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E163_diag_by_po.csv)
- [x] E164 · Đối chiếu hợp các sai lệch với mốc 1.336 trên 5.543 hóa đơn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E163_diag_by_po.csv)
- [x] E165 · Kiểm tra điểm bắt đầu sai tại số 12311 và ngày 25/09/2024 độc lập. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E165_breakpoint.csv)
- [x] E166 · Lập bảng tuần × tỷ lệ sai để tìm ngoại lệ trước và sau mốc. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E166_week_mismatch.csv)
- [x] E167 · Sinh ứng viên bằng VendorNumber, Quantity và Dollars tính theo cent. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E167_E169_candidates.csv)
- [x] E168 · Đếm hóa đơn có 0, 1 hoặc nhiều ứng viên trước khi xét ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E168_candidate_counts.csv)
- [x] E169 · Xếp ứng viên theo trị tuyệt đối chênh PODate và giữ cả độ lệch có dấu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E167_E169_candidates.csv)
- [x] E170 · Đo tỷ lệ ghép nằm trong ±5 ngày, xuất ngoại lệ ngoài khoảng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E170_outside_5d.csv)
- [x] E171 · Tách trường hợp đồng hạng gần nhất để rà soát riêng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E171_ties.csv)
- [x] E172 · Kiểm tra một PO mua được nhiều hóa đơn chọn làm ứng viên tốt nhất. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E172_po_conflicts.csv)
- [x] E173 · Thử ghép một-một trong cụm xung đột, tối đa số cặp rồi tối thiểu tổng lệch ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E173_clusters.csv)
- [x] E174 · Đánh dấu cụm có nhiều nghiệm tối ưu là chưa xác định. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E174_ambiguous_clusters.csv)
- [x] E175 · Lưu lý do ghép, số ứng viên, hạng và độ lệch ngày cho từng hóa đơn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E175_invoice_map.csv)
- [x] E176 · Đối chiếu độ phủ ghép chắc chắn với tuyên bố 100% trong từ điển. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E175_invoice_map.csv)
- [x] E177 · Chứng minh mỗi khóa hai phía xuất hiện tối đa một lần trong tập ghép được chấp nhận. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E175_invoice_map.csv)
- [x] E178 · So InvoiceDate và PayDate giữa hai nguồn sau ghép, giữ hai phiên bản. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E178_dates_two_versions.csv)
- [x] E179 · Cân tổng tiền hàng và cước nguồn với phần ghép được cộng phần treo. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E179_balance.csv)
- [x] E180 · So cước theo NCC gốc hóa đơn với cước quy về NCC mua trước và sau ghép, kiểm tra mốc 9 và 126 NCC khớp bảng tổng hợp. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/09/E180_freight_vendor_compare.csv)

<a id="g10"></a>

## 10 · Cước và thanh toán

**Sổ cước và chu kỳ trả tiền** · Kimball 2 · 94–98, 6 · 223–235 · Từ điển §3.6–3.7, §5

- [x] E181 · Kiểm tra Freight âm, bằng 0 hoặc thiếu theo hóa đơn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E181_freight_domain.csv)
- [x] E182 · Tính Freight chia Dollars từng hóa đơn, báo mẫu số không hợp lệ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E182_invoice_freight_ratio.csv)
- [x] E183 · So tỷ lệ cước từ tổng tiền với trung bình tỷ lệ hóa đơn theo NCC. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E183_vendor_freight_ratio.csv)
- [x] E184 · Phân nhóm PO theo giá trị và so trung vị tỷ lệ cước trong cùng NCC. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E184_ratio_by_value_band.csv)
- [x] E185 · Tìm hóa đơn có cước bất thường bằng khoảng tứ phân vị trong nhóm đủ mẫu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E185_freight_outliers.csv)
- [x] E186 · Phân bổ cước đã ghép theo tỷ trọng Dollars từng dòng mua trong PO. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E186_alloc_method.md)
- [x] E187 · Thử phương án theo Quantity, nêu giới hạn khi lốc khác quy cách. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E186_alloc_method.md)
- [x] E188 · Xử lý PO có tổng trọng số bằng 0 bằng sổ cước chưa phân bổ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E188_unallocated_ledger.csv)
- [x] E189 · Phân phối cent dư theo phần lẻ lớn nhất, dùng mã dòng ổn định khi hòa. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/queries.sql)
- [x] E190 · Kiểm tra tổng cước dòng bằng đúng cước từng hóa đơn đã phân bổ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E190_po_alloc_check.csv)
- [x] E191 · Đối chiếu tổng cước theo Store và Brand với tổng phần đã phân bổ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E191_store_brand_totals.csv)
- [x] E192 · Đo thay đổi thứ hạng chi phí Brand khi đổi trọng số cước. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E192_brand_rank_sensitivity.csv)
- [x] E193 · Tính chi phí nhập gồm tiền mua và cước trên mỗi đơn vị theo SKU. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E192_brand_rank_sensitivity.csv)
- [x] E194 · So ngày xuất hóa đơn với ngày nhận cuối quan sát, ghi nguồn ngày sử dụng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E194_invoice_vs_last_receipt.csv)
- [x] E195 · Tính PayDate trừ InvoiceDate theo hóa đơn và đối chiếu khoảng 35,5 ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E195_pay_days.csv)
- [x] E196 · So độ trễ thanh toán bình quân thường và trọng số Dollars. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E195_pay_days.csv)
- [x] E197 · Tổng hợp giá trị hóa đơn đã xuất nhưng có PayDate sau 31/12/2024. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E197_payable_2025.csv)
- [x] E198 · Đối chiếu 5.169 Approval thiếu, tách chuỗi trống và null. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E198_approval_missing.csv)
- [x] E199 · So phân bố tiền và cước theo tình trạng có ghi người duyệt, không suy diễn trạng thái duyệt. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E199_approval_profile.csv)
- [x] E200 · Lập bảng mốc thời gian một dòng mỗi PO với cờ ngày mâu thuẫn và ngày chưa biết. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/10/E200_po_timeline.csv)

<a id="g11"></a>

## 11 · Bán hàng và nhịp tiêu thụ

**Báo cáo bán theo ngày** · Kimball 3 · 108–134 · Từ điển §3.5, §4

- [x] E201 · Tổng hợp lượng và USD theo ngày × Store × Brand, giữ chi tiết NCC khi cần. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E201_daily_agg_summary.csv)
- [x] E202 · Đối soát doanh thu sau tổng hợp với tổng SalesDollars hợp lệ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E201_daily_agg_summary.csv)
- [x] E203 · Tính số Brand bán được mỗi Store mỗi tháng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E203_brands_per_store_month.csv)
- [x] E204 · Đo số Store phát sinh bán mỗi Brand theo quý. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E204_stores_per_brand_quarter.csv)
- [x] E205 · Tính doanh thu trên Store có bán từng ngày, kèm số Store mẫu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E205_rev_per_active_store.csv)
- [x] E206 · So doanh thu trên tập Store chung giữa hai tháng liên tiếp. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E206_E207_common_store_growth.csv)
- [x] E207 · Tách phần tăng trưởng từ Store gia nhập và rời tập quan sát. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E206_E207_common_store_growth.csv)
- [x] E208 · So tỷ trọng lượng và doanh thu của hai Classification theo quý. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E208_class_share_quarter.csv)
- [x] E209 · Lập phân bố SalesQuantity cấp dòng theo quy cách lẻ và lốc. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E209_qty_by_pack.csv)
- [x] E210 · Truy vết dòng có lượng gần cực đại 1.231 và đóng góp vào tổng ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E210_near_max_rows.csv)
- [x] E211 · So trung vị doanh thu theo thứ trong tuần trên các tuần đủ dữ liệu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E211_weekday_median.csv)
- [x] E212 · Tính trung bình trượt bảy ngày lịch với số ngày quan sát kèm theo. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E212_rolling7.csv)
- [x] E213 · Phát hiện đỉnh doanh thu theo độ lệch so với cùng thứ bốn tuần trước. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E213_peaks.csv)
- [x] E214 · Phân rã ngày đỉnh theo năm Store và Brand đóng góp nhiều nhất cùng phần còn lại. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E214_peak_decomposition.csv)
- [x] E215 · Tính khoảng cách giữa các ngày bán liên tiếp theo Store × Brand. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E215_gap_distribution.csv)
- [x] E216 · Tách sản phẩm chỉ bán một ngày khỏi phân bố khoảng cách tái bán. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E216_single_day_pairs.csv)
- [x] E217 · Đo tỷ lệ ngày có bán trong cửa sổ từ lần bán đầu đến cuối. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E217_sell_day_ratio.csv)
- [x] E218 · So thời gian gián đoạn bán với ngày thiếu toàn hệ thống. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E218_gaps_vs_missing.csv)
- [x] E219 · Xác định Brand có doanh thu tập trung vào một tháng và ghi độ phủ tháng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E219_month_concentration.csv)
- [x] E220 · Lập bảng phân vị tốc độ bán theo Store và nhóm hàng trên cùng cửa sổ lịch. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/11/E220_velocity_quantiles.csv)

<a id="g12"></a>

## 12 · Giá bán, cơ cấu và thuế

**Phân rã doanh thu và kiểm tra thuế** · Kimball 2 · 77–82, 3 · 110–115 · Từ điển §3.3–3.5, §4

- [x] E221 · Tính đơn giá thực thu bằng tổng SalesDollars chia tổng SalesQuantity. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E221_E222_unit_price.csv)
- [x] E222 · So đơn giá thực thu với trung bình đơn giản SalesPrice theo SKU. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E221_E222_unit_price.csv)
- [x] E223 · Đối chiếu tỷ lệ khoảng 46% dòng bán lệch Price danh mục đến cent. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E223_E226_price_vs_catalog.csv)
- [x] E224 · Tính tỷ trọng lượng bán dưới, bằng và trên giá tham chiếu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E223_E226_price_vs_catalog.csv)
- [x] E225 · Tách Price danh mục bằng 0 khỏi phép tính phần trăm lệch giá. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E223_E226_price_vs_catalog.csv)
- [x] E226 · Đo chênh USD giữa doanh thu và lượng nhân giá danh mục trên tập khớp. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E223_E226_price_vs_catalog.csv)
- [x] E227 · Kiểm tra cùng Brand cùng ngày có bao nhiêu mức giá giữa các Store. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E227_price_levels_across_stores.csv)
- [x] E228 · Tìm lần đổi giá quan sát kế tiếp trong từng Store × Brand. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E228_price_changes.csv)
- [x] E229 · Đo độ dài chuỗi giữ giá trên các ngày có bán, ghi khoảng trống lịch. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E229_price_runs.csv)
- [x] E230 · So giá đầu và cuối ảnh tồn với danh mục, kiểm tra khoảng 43–50% khác giá. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E230_snapshot_price_vs_catalog.csv)
- [x] E231 · So giá bán gần ngày chụp nhất với giá ảnh tồn, báo khoảng cách ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E231_nearest_sale_vs_snapshot.csv)
- [x] E232 · Chọn hai tháng đủ quan sát và cố định tập Store × Brand chung. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E232_common_set.csv)
- [x] E233 · Tách tác động giá bằng lượng kỳ gốc nhân chênh đơn giá thực thu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E233_E235_revenue_bridge.csv)
- [x] E234 · Tách tác động lượng bằng đơn giá kỳ sau nhân chênh lượng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E233_E235_revenue_bridge.csv)
- [x] E235 · Cộng phần gia nhập và rời tập, kiểm tra các thành phần khớp biến động doanh thu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E233_E235_revenue_bridge.csv)
- [x] E236 · Tính ExciseTax trên đơn vị theo Classification và dung tích. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E236_tax_per_unit.csv)
- [x] E237 · Tính thuế trên lít cho dòng có quy cách chắc chắn, tách lốc khỏi chai lẻ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E237_tax_per_liter.csv)
- [x] E238 · Ước lượng mức thuế điển hình từng nhóm và kiểm tra sai số trên tháng giữ lại. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E238_tax_rate_holdout.csv)
- [x] E239 · Truy vết thuế dương khi doanh thu bằng 0, báo số dòng và tổng thuế. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E239_tax_without_revenue.csv)
- [x] E240 · Ghi hai kịch bản doanh thu đã gồm hoặc chưa gồm thuế để tránh trừ hai lần. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/12/E240_tax_scenarios.csv)

<a id="g13"></a>

## 13 · Cân đối hai ảnh tồn

**Bảng cân đối từng InventoryId** · Kimball 4 · 148–158, 166–174 · Từ điển §3.1–3.2, §4

- [x] E241 · Hợp tập InventoryId của hai ảnh, mua và bán, đối chiếu 276.389 mã. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E241_union_ids.csv)
- [x] E242 · Gắn bốn cờ hiện diện và đếm từng tổ hợp nguồn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E242_presence_combos.csv)
- [x] E243 · Phân biệt có hàng ghi onHand bằng 0 với thiếu hẳn dòng ảnh. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E243_zero_vs_missing.csv)
- [x] E244 · Tổng hợp lượng nhận trong năm theo InventoryId trước khi nối. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/queries.sql)
- [x] E245 · Tổng hợp lượng bán trong năm theo InventoryId trước khi nối. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/queries.sql)
- [x] E246 · Nối các tổng vào tập khóa hợp và kiểm tra số hàng không đổi. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/queries.sql)
- [x] E247 · Tính phần dư đầu cộng nhận trừ bán trừ cuối cho mã đủ hai ảnh. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E247_residual_both_snapshots.csv)
- [x] E248 · Thử giả định ảnh thiếu bằng 0 cho mã thiếu một đầu, lưu riêng kết quả. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E248_one_snapshot_assume0.csv)
- [x] E249 · Đối chiếu 20.347 mã không có ở cả hai ảnh với lượng mua và bán. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E249_no_snapshot_mismatch.csv)
- [x] E250 · Kiểm tra mã chỉ bán có lượng bán vượt tồn đầu hay không. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E250_sales_only_over_begin.csv)
- [x] E251 · Kiểm tra mã chỉ mua có lượng tăng tồn đúng lượng nhận hay không. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E251_purchase_only_check.csv)
- [x] E252 · Kiểm tra mã không giao dịch có tồn hai đầu bằng nhau hay không. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E252_no_tx_change.csv)
- [x] E253 · So hai quy ước tính giao dịch ngày 01/01 vào hoặc sau ảnh đầu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E253_E255_conventions.csv)
- [x] E254 · Thử biên 31/12 để xác định ảnh cuối phản ánh giao dịch nào. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E253_E255_conventions.csv)
- [x] E255 · Xuất số mã lệch, tổng lệch có dấu và tổng trị tuyệt đối theo quy ước. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E253_E255_conventions.csv)
- [x] E256 · Xếp hạng Store theo số mã lệch và lượng lệch tuyệt đối. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E256_store_ranking.csv)
- [x] E257 · Tách sai lệch có thể do đổi InventoryId bằng đối chiếu Store × Brand. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E257_store_brand_rebalance.csv)
- [x] E258 · Đối soát phương trình toàn chuỗi độc lập từ bốn tổng nguồn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E258_chain_equation.csv)
- [x] E259 · Lập danh sách mã cân đối chỉ khi giả định ảnh thiếu bằng 0. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E259_balanced_if_zero.csv)
- [x] E260 · Ghi kết luận về tuyên bố cân tuyệt đối, nêu phạm vi và ngoại lệ còn lại. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/13/E260_balance_conclusion.md)

<a id="g14"></a>

## 14 · Tái dựng tồn theo ngày

**Chuỗi tồn ước tính và cờ tin cậy** · Kimball 4 · 148–158, 3 · 133–134 · Từ điển §3.1–3.5, §4

- [x] E261 · Chọn mẫu gồm mã bán đều, bán thưa, chỉ mua và thiếu ảnh để thử dựng tồn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E261_sample_ids.csv)
- [x] E262 · Ước tính số dòng và dung lượng nếu mở rộng mọi mã ra 366 ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E262_dense_size.csv)
- [x] E263 · Tạo luồng biến động theo ngày với nhận dương và bán âm. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E263_E264_event_stream.csv)
- [x] E264 · Gộp sự kiện cùng ngày trước khi tính tồn cuối ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E263_E264_event_stream.csv)
- [x] E265 · Tính tồn cuối ngày từ số dư đầu đã xác định cộng biến động lũy kế. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/queries.sql)
- [x] E266 · Dựng ngược từ cuối kỳ để kiểm tra chuỗi trên các mã đủ ảnh. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/queries.sql)
- [x] E267 · So tồn tái dựng ngày cuối với end_inventory theo từng mã mẫu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E267_reconstruct_check.csv)
- [x] E268 · Gắn cờ số dư phụ thuộc vào giả định khởi đầu bằng 0. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E268_assume0_flag.csv)
- [x] E269 · Giữ cờ bất định từ ngày thiếu dữ liệu đến mốc kiểm chứng tiếp theo. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E269_uncertainty_flag.md)
- [x] E270 · Đếm ngày tồn cuối âm và mức âm sâu nhất theo Store. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E270_negative_by_store.csv)
- [x] E271 · Thử thứ tự nhận trước bán và bán trước nhận để đánh giá rủi ro âm trong ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E271_intraday_order.csv)
- [x] E272 · Lưu khoảng ngày số dư không đổi, đối chiếu mẫu với lịch dày từng ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E272_dense_vs_interval.csv)
- [x] E273 · Tính tồn bình quân theo số ngày mỗi khoảng có hiệu lực. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/queries.sql)
- [x] E274 · So bình quân ngày với trung bình hai ảnh và báo sai số theo SKU. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E274_avg_daily_vs_two_snapshots.csv)
- [x] E275 · Đếm ngày số dư ước tính bằng 0 trong cửa sổ có hoạt động. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E275_zero_days.csv)
- [x] E276 · Tìm chuỗi số dư 0 dài nhất, loại ngày thiếu khỏi kết luận chắc chắn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E276_longest_zero_streaks.csv)
- [x] E277 · Đo khoảng từ khi số dư về 0 tới lần nhận tiếp theo, ghi trường hợp chưa thấy nhận. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E277_zero_to_receipt.csv)
- [x] E278 · Tìm ngày không bán dù tồn ước tính dương và Store vẫn bán hàng khác. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E278_positive_no_sale.csv)
- [x] E279 · So số ngày có tồn dương với số ngày bán theo nhóm tốc độ tiêu thụ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E279_pos_days_vs_sale_days.csv)
- [x] E280 · Mở rộng theo lô Store và kiểm tra tổng tồn mỗi cuối tháng với biến động lũy kế. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/14/E280_store_batch_month_end.csv)

<a id="g15"></a>

## 15 · Giá trị tồn và hiệu quả sử dụng vốn

**Bảng giá trị và độ nhạy** · Kimball 4 · 148–155, 174–175 · Từ điển §3.1–3.4, §5

- [x] E281 · Tính giá trị tồn đầu theo onHand nhân Price cùng ảnh. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E281_begin_value.csv)
- [x] E282 · Tính giá trị tồn cuối theo giá niêm yết, báo riêng phần thiếu giá. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E282_end_value.csv)
- [x] E283 · Định giá lại hai ảnh theo cùng Price danh mục để cô lập thay đổi lượng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E283_revalue_catalog.csv)
- [x] E284 · Tách tác động đổi giá và đổi lượng tồn trên mã có đủ hai ảnh. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E284_E285_value_bridge.csv)
- [x] E285 · Đo đóng góp của mã chỉ có ở một ảnh vào thay đổi giá trị. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E284_E285_value_bridge.csv)
- [x] E286 · Ước tính giá vốn tồn đầu bằng PurchasePrice danh mục, gắn nhãn giả định. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E286_begin_cost.csv)
- [x] E287 · Ước tính giá vốn tồn cuối bằng giá mua gia quyền trong kỳ nếu đủ dữ liệu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E287_E288_end_cost.csv)
- [x] E288 · So chi phí ước tính khi dùng giá danh mục thay giá gia quyền trên cùng tập. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E287_E288_end_cost.csv)
- [x] E289 · Tính tỷ trọng lượng tồn chưa định giá được theo Store. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E289_unpriced_share_store.csv)
- [x] E290 · Ước tính giá vốn hàng bán từ tồn đầu theo giá vốn cộng tiền mua trừ tồn cuối theo giá vốn. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E290_E291_cogs.csv)
- [x] E291 · So kết quả với lượng bán nhân đơn giá vốn cố định trên tập giá không đổi. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E290_E291_cogs.csv)
- [x] E292 · Tách cước vốn hóa vào hàng tồn khỏi phương án ghi nhận hết trong kỳ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E292_freight_capitalized.csv)
- [x] E293 · Tính vòng quay giá trị bằng giá vốn bán ước tính chia tồn bình quân cùng cơ sở giá. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E293_value_turnover.csv)
- [x] E294 · Tính vòng quay lượng theo SKU bằng lượng bán chia tồn bình quân ngày. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E294_qty_turnover_sku.csv)
- [x] E295 · Đánh dấu trường hợp tồn bình quân bằng 0 nhưng có bán trong ngày nhận. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E295_zero_avg_with_sales.csv)
- [x] E296 · Ước tính số ngày đủ bán từ tồn cuối và tốc độ bán 28 ngày cuối. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E296_E297_days_of_cover.csv)
- [x] E297 · So kết quả với cửa sổ 56 ngày và nêu số ngày quan sát hợp lệ. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E296_E297_days_of_cover.csv)
- [x] E298 · Tách tồn dương không bán trong 90 ngày cuối và tổng vốn ước tính liên quan. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E298_no_sale_90d.csv)
- [x] E299 · Đo tỷ trọng vốn trong nhóm bán chậm theo ngưỡng phân vị từng Classification. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E299_slow_capital_share.csv)
- [x] E300 · Xếp hạng SKU cần rà soát theo vốn và độ ổn định kết quả qua các kịch bản. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/15/E300_review_rank.csv)

<a id="g16"></a>

## 16 · Tái lập bảng KPI nguồn

**Bảng sai lệch từng KPI** · Kimball 2 · 77–82, 4 · 166–175 · Từ điển §3.7, §4

- [x] E301 · Dựng tập NCC × Brand mua có PurchasePrice dương và so với 10.692 dòng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E301_pair_set_diff.csv)
- [x] E302 · Đối chiếu 10.663 Brand trong bảng tổng hợp với 10.664 Brand mua. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E302_missing_brand.csv)
- [x] E303 · Kiểm tra một cặp có cả giá mua 0 và dương để xác định thời điểm lọc. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E303_zero_price_pairs.csv)
- [x] E304 · Đối chiếu VendorName và Description sau chuẩn hóa trên khóa số. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E304_name_desc_diff.csv)
- [x] E305 · So PurchasePrice tổng hợp với các giá mua ứng viên, báo cặp không duy nhất. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E305_price_candidates.csv)
- [x] E306 · Kiểm tra ActualPrice bằng Price danh mục và đối chiếu Volume đã chuyển kiểu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E306_price_volume_diff.csv)
- [x] E307 · So TotalPurchaseQuantity và TotalPurchaseDollars với tổng mua theo cặp. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E320_kpi_field_diff.csv)
- [x] E308 · So TotalSalesQuantity và TotalSalesDollars với tổng bán độc lập theo cặp. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E320_kpi_field_diff.csv)
- [x] E309 · Tách cặp vắng bán được gán 0 khỏi cặp bán có doanh thu 0. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E309_nosale_vs_zero.csv)
- [x] E310 · Đối chiếu TotalExciseTax với tổng thuế cùng khóa và phạm vi. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E320_kpi_field_diff.csv)
- [x] E311 · Tái lập TotalSalesPrice bằng tổng đơn giá, đánh dấu cấm dùng làm doanh thu. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E320_kpi_field_diff.csv)
- [x] E312 · Kiểm tra FreightCost bất biến trong từng NCC trước khi lấy một giá trị đại diện. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E312_freight_per_vendor.csv)
- [x] E313 · Đo số tiền bị cộng thừa nếu cộng FreightCost qua mọi Brand. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E313_freight_overcount.csv)
- [x] E314 · Tái tính GrossProfit bằng doanh thu trừ tiền mua, đối chiếu 2.127 dòng âm. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E320_kpi_field_diff.csv)
- [x] E315 · Tái tính ProfitMargin theo phần trăm trên dòng có doanh thu dương. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E320_kpi_field_diff.csv)
- [x] E316 · Đối chiếu 178 giá trị âm vô cực, chuyển sang thiếu có lý do ở lớp phân tích. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E316_neg_inf_reason.csv)
- [x] E317 · Kiểm tra StockTurnover bằng lượng bán chia lượng mua và gắn tên tỷ lệ bán/mua. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E320_kpi_field_diff.csv)
- [x] E318 · Tái tính SalestoPurchaseRatio từ tổng doanh thu và tổng tiền mua. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E320_kpi_field_diff.csv)
- [x] E319 · Lập bảng giải thích chênh doanh thu toàn nguồn với phần nằm trong bảng tổng hợp. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E319_revenue_bridge.csv)
- [x] E320 · Xuất số cặp khớp, số lệch, sai số lớn nhất và khóa ví dụ cho từng trường. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/16/E320_kpi_field_diff.csv)

<a id="g17"></a>

## 17 · Đánh giá nhà cung cấp

**Phiếu đánh giá NCC** · Kimball 5 · 177–183, 6 · 230–235 · Từ điển §3.4–3.7, §5

- [x] E321 · Xếp NCC theo tỷ trọng chi tiêu mua toàn chuỗi và tính tỷ trọng lũy kế. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E321_vendor_spend_pareto.csv)
- [x] E322 · Xác định số NCC nhỏ nhất chiếm 80% tiền mua, xử lý đồng hạng rõ ràng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E321_vendor_spend_pareto.csv)
- [x] E323 · Tính chỉ số tập trung HHI bằng tổng bình phương thị phần mua dạng 0–1. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E323_hhi.csv)
- [x] E324 · So mức tập trung theo Classification và quý nhận hàng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E324_hhi_segments.csv)
- [x] E325 · Liệt kê Brand chỉ có một NCC mua quan sát được và doanh thu liên quan. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E325_single_vendor_brands.csv)
- [x] E326 · Đo tỷ trọng tiền mua từ NCC lớn nhất từng Store. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E326_store_top_vendor_share.csv)
- [x] E327 · Tính độ phủ Store nhận hàng từng NCC trên tập Store có nhận. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E327_E328_store_coverage.csv)
- [x] E328 · So độ phủ Store bán với độ phủ Store nhận cùng NCC. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E327_E328_store_coverage.csv)
- [x] E329 · Tính tỷ trọng doanh thu của Brand lớn nhất trong từng NCC. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E329_top_brand_share.csv)
- [x] E330 · So p50 và p90 thời gian đến lần nhận cuối, ghi số PO mỗi NCC. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E330_E333_vendor_lead.csv)
- [x] E331 · Đo độ phân tán thời gian giao bằng khoảng tứ phân vị. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E330_E333_vendor_lead.csv)
- [x] E332 · Tính tỷ lệ PO giao nhiều đợt từng NCC và so trong nhóm quy mô tương đương. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E330_E333_vendor_lead.csv)
- [x] E333 · Đo tỷ trọng PO vượt ngưỡng ngày nội bộ, công bố ngưỡng thử nghiệm. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E330_E333_vendor_lead.csv)
- [x] E334 · So chi phí cước trên 100 USD mua giữa các NCC cùng nhóm quy mô. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E334_freight_per_100.csv)
- [x] E335 · Đo mức phụ thuộc thứ hạng cước vào hóa đơn chưa phân giải. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E335_freight_rank_sensitivity.csv)
- [x] E336 · So thứ hạng theo chênh bán–mua với thứ hạng theo lãi gộp ước tính trên phần quy được NCC. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E336_gap_vs_gp_rank.csv)
- [x] E337 · Tách hàng tồn không xác định được NCC và công bố tỷ lệ bao phủ trước xếp hạng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E337_inventory_vendor_coverage.csv)
- [x] E338 · Lập nhóm NCC có thời gian giao dài và mức phụ thuộc cao để rà soát. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E338_review_long_dependent.csv)
- [x] E339 · Thử bỏ từng PO lớn nhất của mỗi NCC và đo dịch chuyển thứ hạng. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E339_drop_largest_po.csv)
- [x] E340 · Xuất phiếu từng NCC gồm quy mô, tốc độ, độ phủ, độ tin cậy và vấn đề cần xác minh. ⟶ **DONE** · [bằng chứng](../eda_extension/evidence/17/E340_vendor_scorecard.csv)

<a id="g18"></a>

## 18 · Khám phá liên quy trình

**Hồ sơ giả thuyết và phản chứng** · Kimball 3 · 133–134, 4 · 158–175 · Từ điển §2–5

- [ ] E341 · Gộp mua và bán riêng theo tháng × Store × Brand rồi nối ngoài toàn phần.
- [ ] E342 · Chứng minh tổng tiền từng quy trình giữ nguyên sau khi nối các bảng đã gộp.
- [ ] E343 · Tạo ma trận có nhận và có bán, báo lượng của cả bốn nhóm trên tập đủ điều kiện.
- [ ] E344 · Xây tập Store × Brand có bằng chứng hiện diện từ ảnh hoặc giao dịch cho phân tích vắng bán.
- [ ] E345 · Tìm SKU có mặt đầu kỳ và không bán cả năm dù Store hoạt động.
- [ ] E346 · Tìm SKU nhận cuối năm chưa bán, đo số ngày còn lại trước khi kết luận chậm bán.
- [ ] E347 · So tỷ lệ bán/mua trên 1 với tồn đầu từng mã để kiểm tra nguồn bù.
- [ ] E348 · Lập bảng giải thích chênh bán–mua âm theo biến động giá trị tồn và giá vốn ước tính.
- [ ] E349 · Đối chiếu nhóm chênh âm với nhóm giá thực thu dưới giá mua cùng SKU.
- [ ] E350 · Tách đóng góp của thuế và cước vào kịch bản chênh lệch sau chi phí đã biết.
- [ ] E351 · So thời gian giao với số ngày tồn ước tính bằng 0 trong nhóm tốc độ bán tương tự.
- [ ] E352 · Kiểm tra kết quả trên khi loại các mã thiếu ảnh đầu hoặc cuối.
- [ ] E353 · So lượng bán bảy ngày trước và sau lần nhận trên cửa sổ đủ lịch.
- [ ] E354 · Loại cửa sổ có nhiều đợt nhận chồng nhau và đo thay đổi kết quả.
- [ ] E355 · So biến động lượng quanh lần đổi giá với Store giữ giá cùng Brand và cùng tuần.
- [ ] E356 · Kiểm tra xu hướng hai nhóm trước đổi giá và ghi nguy cơ sai lệch chọn mẫu.
- [ ] E357 · Chia sáu tháng đầu để tìm mẫu hình, sáu tháng cuối để kiểm tra độ ổn định.
- [ ] E358 · Ước lượng khoảng bất định cho trung vị thời gian giao bằng lấy mẫu lại theo PO trong NCC.
- [ ] E359 · Ghi số giả thuyết đã thử và đánh dấu phát hiện thăm dò cần xác nhận độc lập.
- [ ] E360 · Viết mỗi kết luận kèm một cách giải thích khác và dữ liệu cần để phân biệt.

<a id="g19"></a>

## 19 · Mở rộng mô hình và quy trình nạp

**Mô hình đề xuất và kiểm thử nạp** · Kimball 18 · 470–477, 19 · 499–523, 20 · 539–556 · Từ điển §1–4

- [ ] E361 · Vẽ sơ đồ sao bán hàng với chiều ngày, Store, Brand và NCC ở grain đã kiểm chứng.
- [ ] E362 · Định nghĩa bảng sự kiện nhận hàng giữ mã dòng nguồn và PONumber để truy vết.
- [ ] E363 · Tách bảng hóa đơn có Freight gốc khỏi bảng phân bổ cấp dòng.
- [ ] E364 · Định nghĩa ảnh tồn định kỳ với khóa ngày chụp, Store và Brand.
- [ ] E365 · Tách tồn tái dựng khỏi ảnh quan sát bằng trường phương pháp và phiên bản giả định.
- [ ] E366 · Mô hình hóa ảnh tích lũy PO gồm ngày đặt, nhận đầu, nhận cuối, hóa đơn và trả tiền.
- [ ] E367 · Chỉ định nguồn chính và nguồn đối chiếu cho từng mốc thời gian PO.
- [ ] E368 · Định nghĩa khóa thay thế nội bộ và khóa nghiệp vụ bền vững cho mỗi chiều.
- [ ] E369 · Tạo thành viên chiều riêng cho chưa biết và không áp dụng, thử truy vấn tổng.
- [ ] E370 · Kiểm tra mỗi giao dịch khớp đúng một phiên bản chiều tại ngày sự kiện nếu có lịch sử.
- [ ] E371 · Ghi thứ tự nạp chiều trước sự kiện và phụ thuộc riêng của bước phân bổ.
- [ ] E372 · Thiết kế đối chiếu thay đổi bằng dấu vân tay dòng khi thiếu thời điểm cập nhật.
- [ ] E373 · Thử nạp lại cùng lô hai lần, so số dòng, tổng tiền và mã ánh xạ.
- [ ] E374 · Mô phỏng hóa đơn đến muộn và kiểm tra PO cùng cước được cập nhật đúng một lần.
- [ ] E375 · Mô phỏng sửa lượng nhận quá khứ và xác định dải ngày tồn phải tính lại.
- [ ] E376 · Thử thêm Brand chưa có danh mục rồi bổ sung thông tin và kiểm tra truy vết.
- [ ] E377 · Dừng thử giữa bước nạp trên bản sao và kiểm tra khởi động lại không nhân dòng.
- [ ] E378 · Đo thời gian truy vấn tổng bán tháng trước và sau tối ưu trên cùng dữ liệu.
- [ ] E379 · Đối chiếu bảng tổng hợp tăng tốc với chi tiết ở tháng, quý và năm.
- [ ] E380 · Lưu sơ đồ nguồn tới đích cho từng KPI kèm quy tắc lọc và phiên bản chạy.

<a id="g20"></a>

## 20 · Nghiệm thu và bàn giao

**Hồ sơ nghiệm thu và báo cáo quyết định** · Kimball 17 · 439–464, 19 · 519–532, 20 · 548–556 · Từ điển §1–5

- [ ] E381 · Tạo bộ mẫu nhỏ có một PO nhiều Store, nhiều đợt và nhiều Brand với tổng tính tay.
- [ ] E382 · Bổ sung mẫu hai hóa đơn đồng hạng và xác nhận cước không tự gán.
- [ ] E383 · Thử mẫu lốc bốn chai để kiểm tra lượng bán và lít không bị nhân hai lần.
- [ ] E384 · Thử mẫu ngày thiếu xen giữa hai ngày có bán để kiểm tra đường biểu diễn không tự về 0.
- [ ] E385 · Thử tỷ lệ có mẫu số 0 và kiểm tra bản xuất không chứa vô cực.
- [ ] E386 · Thử lọc hai tháng để xác nhận tồn cuối lấy đúng ngày và không cộng hai số dư.
- [ ] E387 · Kiểm tra tổng biên phần trăm trên báo cáo được tính lại từ tổng tử số và mẫu số.
- [ ] E388 · Đối chiếu báo cáo NCC khi lọc Brand để phát hiện cước toàn NCC lặp lại.
- [ ] E389 · Chọn một Store × Brand truy ngược từ KPI năm tới ngày và dòng nguồn.
- [ ] E390 · Chọn một PO sai số hóa đơn để minh họa mọi bước ghép và phân bổ.
- [ ] E391 · Vẽ đồ thị ngày thiếu theo nguồn với chú giải phân biệt vắng dữ liệu và số 0.
- [ ] E392 · Vẽ biểu đồ tích lũy chi tiêu theo NCC có đường ngưỡng 80%.
- [ ] E393 · Vẽ phân bố thời gian giao theo NCC kèm cỡ mẫu và nhóm ít quan sát.
- [ ] E394 · Vẽ biểu đồ cầu nối từ tiền mua tới giá vốn bán ước tính qua biến động tồn.
- [ ] E395 · Gắn đơn vị, kỳ, phạm vi lọc và nguồn cho mọi biểu đồ xuất bản.
- [ ] E396 · Viết tóm tắt ba phát hiện ưu tiên, mỗi phát hiện có số đo và mã bằng chứng nếu đủ dữ liệu.
- [ ] E397 · Xếp đề xuất mở rộng theo lợi ích dự kiến, chi phí kiểm chứng và phụ thuộc dữ liệu.
- [ ] E398 · Chạy lại từ đầu trên đầu vào cố định, so kết quả với lần trước và giải thích mọi sai khác.
- [ ] E399 · Đối chiếu trạng thái đủ 400 mã với tệp bằng chứng và danh sách mục còn chặn.
- [ ] E400 · Bàn giao hướng dẫn chạy lại, giới hạn kết luận và bước tiếp theo cho từng quyết định ở nhóm 01.
