# Tái cấu trúc kho dữ liệu, chỉ số đo lường và xử lý PO

Hồ sơ mô tả việc giữ hai phía của đơn mua (PO) và hóa đơn, chuẩn hóa chỉ số và đối soát số liệu sau khi dựng lại kho. Các thay đổi ở bước 1–4 đã được triển khai. Bản Power BI và luồng xuất Parquet đã có trong [thư mục dashboard](../../dashboard/README.md). Các mục đối chiếu liên công cụ và xác minh chứng từ tiếp tục theo kế hoạch bên dưới. Hồ sơ lập ngày 19/12/2026.

## 1. Tóm tắt

* **PO:** giữ số PO và ngày của cả hai phía, không sửa phía nào khi chưa có căn cứ. Giữ cách ghép hiện tại, vốn đã ghép đủ 5.543 cặp, đồng thời đánh dấu chỗ lệch, ghi trạng thái và ngày hiệu lực.
* **Chỉ số:** 1.409 cặp đang tranh chấp (91,7 triệu USD, 28,5% giá trị nhận hàng). Bình quân cả năm của toàn chuỗi gần như không đổi theo phía được chọn. Chỉ số của từng PO và một số nhà cung cấp thay đổi nhiều, nên phải có nhãn cảnh báo.
* **Hệ thống:** thêm bảng xác minh PO, hai bảng gom theo tháng và một lớp định nghĩa chỉ số dùng chung. Cấp chi tiết của các bảng sự kiện không đổi.

## 2. Hiện trạng trước khi tái cấu trúc

![Sơ đồ kiến trúc hiện trạng](hinh/5_1_hien_trang.png)

| Điểm nghẽn | Bằng chứng | Hệ quả |
|---|---|---|
| Cột cần rà (`needs_review`) đếm thiếu | Kiểm tra M03 báo 1.150 cặp; đếm đủ số PO và ba ngày là 1.409 cặp | Một phần cặp lệch được xem là đã khớp |
| `dim_po` lấy phía nhận hàng làm chuẩn | Số PO và ngày đặt đọc từ `purchases`, không có cột trạng thái | Người dùng không biết số đang xem còn tranh chấp |
| Tồn kho chỉ có hai mốc | 01/01 và 31/12/2024 | Vòng quay chỉ là ước tính, không theo dõi được trong năm |
| Mart 04 không có cửa hàng | Cấp chi tiết là tháng và SKU | Không tách được cửa hàng đủ 12 tháng |
| Công thức chỉ số nằm ở nhiều nơi | Tài liệu nghiệp vụ, view SQL và notebook | Cùng tên chỉ số có thể ra số khác nhau |

## 3. Kiến trúc đích

![Sơ đồ kiến trúc đích](hinh/5_2_kien_truc_dich.png)

![Ma trận bus](hinh/5_3_ma_tran_bus.png)

Tồn từng ngày có thể dựng lại từ tồn đầu, nhận và bán. Đã thử trên 273.774 cặp cửa hàng và SKU: không cặp nào có tồn âm vào cuối ngày. Vì vậy `agg_stock_month` dựng được mà không cần thêm nguồn. Còn 875 cặp chỉ có ở mốc cuối năm, đều có tồn bằng 0, nên không đưa vào bảng này. Đây là tồn tính toán, không phải kết quả kiểm đếm.

## 4. Chỉ số đo lường

Mô hình doanh thu theo cách trình bày ở slide 12, Bài 4 của học phần, đổi từ ngành bán lẻ ô tô sang chuỗi đồ uống.

![Mô hình doanh thu](hinh/6_1_mo_hinh_doanh_thu.png)

![Cây chỉ số tồn kho và mua hàng](hinh/6_2_cay_ton_kho.png)

### Chỉ số của ngành bán lẻ và khả năng đo

| Chỉ số | Công thức | Đo được? |
|---|---|---|
| Doanh thu | Lượng bán nhân giá bình quân | Có |
| Biên gộp | (Doanh thu trừ giá vốn) chia doanh thu | Ước tính, dùng giá mua danh mục |
| Vòng quay tồn kho | Giá vốn chia tồn bình quân | Ước tính, từ hai mốc tồn |
| GMROI | Lãi gộp chia tồn bình quân theo giá vốn | Ước tính |
| Tỷ lệ tiêu thụ | Lượng bán chia (tồn đầu cộng lượng nhận) | Có, nhưng chưa được công bố |
| Thời gian nhận đủ hàng | Ngày nhận cuối trừ ngày đặt | Có, ngày đặt đang tranh chấp ở 1.139 PO |
| Số ngày trả tiền | Ngày trả trừ ngày hóa đơn | Có, ngày đang tranh chấp |
| Tăng trưởng cùng cửa hàng | Doanh thu của cửa hàng mở trên 12 tháng so cùng kỳ | Không, cần dữ liệu năm 2023 |
| Lượt khách, giá trị mỗi lần mua | Số giao dịch; doanh thu chia số giao dịch | Không, nguồn chỉ có tổng theo ngày |
| Doanh thu trên mỗi mét vuông | Doanh thu chia diện tích bán hàng | Không, cần diện tích cửa hàng |

Giá trị hiện tại nằm ở [5_1_chi_so_doanh_nghiep.csv](../../report/table/5_1_chi_so_doanh_nghiep.csv). Định nghĩa K01 đến K18 ở [tài liệu nghiệp vụ](../Khảo%20sát%20nghiệp%20vụ/README.md) vẫn là gốc.

* **Công bố:** mục A04 của tài liệu đó chưa cho công bố vòng quay theo giá vốn, ngày đủ bán, biên lợi nhuận và tỷ lệ bán hết. Các số này ở đây chỉ dùng nội bộ.
* **Vòng quay khác K17:** K17 tính theo lượng, chỉ cho cửa hàng đủ 12 tháng. Vòng quay ở đây tính theo giá vốn trên cả 80 cửa hàng, nên phải đặt tên riêng.
* **Hai cách tính tồn bình quân:** hai mốc đầu và cuối năm cho vòng quay 6,12 và GMROI 2,71. Mười ba mốc tháng cho 6,02 và 2,66. Đề xuất dùng 13 mốc làm số chính sau bước 3, và giữ số hai mốc với tên riêng để đối chiếu.

## 5. Quyết định về PO

**Trạng thái:** đã dựng vào kho theo phương án D; chưa chọn phía cho cặp nào. **Người duyệt chọn phía:** nhóm dự án và đầu mối công nợ.

### Bối cảnh

Từ PO 12252 (đặt ngày 23/09/2024), hai bảng gán phần đầu phiếu khác nhau cho cùng một nội dung hàng. Kiểm định ở mục đối soát PO của notebook không chỉ ra được phía sai. Ngày đặt, ngày hóa đơn và ngày trả đúng thứ tự ở cả hai bảng.

Độ nhạy của chỉ số khi đổi phía, ở cấp chuỗi và cả năm:

| Chỉ số (ngày) | Bình quân, phía nhận hàng | Bình quân, phía hóa đơn | Riêng 1.409 cặp, phía nhận hàng | Riêng 1.409 cặp, phía hóa đơn |
|---|---:|---:|---:|---:|
| Thời gian nhận đủ hàng | 9,93 | 9,94 | 10,09 | 10,13 |
| Số ngày trả tiền | 35,45 | 35,47 | 35,55 | 35,64 |
| Từ nhận cuối đến hóa đơn | 6,52 | 6,48 | 6,45 | 6,31 |

Ở cấp chi tiết, chênh lệch lớn hơn:

| Chỉ số (ngày) | PO lệch trên 1 ngày | Lệch lớn nhất, từng PO | NCC lệch trên 1 ngày, cả năm | Lệch lớn nhất, bình quân NCC |
|---|---:|---:|---:|---:|
| Thời gian nhận đủ hàng | 768 | 5 | 2 trên 126 | 2 |
| Số ngày trả tiền | 1.227 | 22 | 21 trên 126 | 12 |
| Từ nhận cuối đến hóa đơn | 996 | 8 | 4 trên 126 | 4 |

### Các phương án

| Phương án | Ưu điểm | Nhược điểm |
|---|---|---|
| A. Sửa hóa đơn theo phía nhận hàng | Đơn giản, một số PO duy nhất | Chọn phía không có bằng chứng; có thể làm sai ngày công nợ |
| B. Sửa phía nhận hàng theo hóa đơn | Đơn giản, khớp hồ sơ thanh toán | Như A, và phải đổi phần đầu của các dòng nhận hàng |
| C. Loại các cặp tranh chấp | Không có số đáng ngờ | Mất 91,7 triệu USD giá trị nhận hàng, gồm toàn bộ quý IV |
| **D. Giữ cả hai phía, ghi trạng thái, chọn phía khi có căn cứ** | Không mất dữ liệu, đảo ngược được, tổng không đổi | Thêm một bảng và vài cột; báo cáo phải hiện cảnh báo |

**Đề xuất chọn D.**

![Lưu đồ xử lý PO](hinh/7_1_luong_xu_ly_po.png)

### Quy tắc

1. Không nối `vendor_invoice` với `purchases` bằng số PO. Luôn đi qua `audit_po_match`.
2. Giữ nguyên cách ghép hiện tại, vì nó đã ghép đủ 5.543 cặp. Khóa (nhà cung cấp, tuần đặt, lượng, tiền) dùng làm phép đối chứng. Tuần đặt chạy từ thứ Tư đến thứ Ba, mốc cố định 20/12/2023, **không phải tuần ISO**. Với mốc này khóa là duy nhất ở cả hai phía và cho đúng 5.543 cặp như cách ghép hiện tại. Với tuần ISO, khóa bị trùng và chỉ ra đúng 5.169 cặp.
3. Tiền, lượng và cước vẫn dùng bình thường vì hai phía khớp nhau.
4. Báo cáo chỉ đọc **ngày hiệu lực**:

| Trạng thái | Ngày đặt hiệu lực | Ngày hóa đơn, ngày trả hiệu lực |
|---|---|---|
| `da_khop` | Hai phía như nhau | Hai phía như nhau |
| `tranh_chap` | Phía nhận hàng (quy ước tạm) | Phía hóa đơn (quy ước tạm) |
| `da_xac_minh`, `suy_ra_tu_mau` | Phía được chọn | Phía được chọn |
| `chua_ghep` (2024: 0 cặp; khi đếm trạng thái trong `dim_po` phải lọc `po_key <> 0`, vì dòng kỹ thuật khóa 0 cũng mang trạng thái này) | Ngày của phía đang có | Ngày của phía đang có |

5. Quy ước tạm chỉ để báo cáo chạy ổn định, không phải kết luận về phía đúng.
6. Với phần còn tranh chấp, chỉ đọc chỉ số theo ngày ở cấp chuỗi, cả năm hoặc theo tháng, và luôn kèm số hóa đơn tranh chấp. Từ tháng 11/2024 mọi hóa đơn đều đang tranh chấp. Không xếp hạng PO, và không xếp hạng nhà cung cấp theo số ngày trả tiền, kể cả khi tính cả năm.

### Bảng `po_resolution`

Tệp `data/reference/po_resolution.csv` do người duyệt điền, hiện chỉ có dòng tiêu đề. Sau khi điền, chạy `python -m warehouse --steps warehouse`, không cần nạp lại CSV nguồn. Khóa là cặp (`receipt_po_number`, `invoice_po_number`). Các cột còn lại:

* `status`: `da_xac_minh` hoặc `suy_ra_tu_mau`.
* `chosen_side`: `nhan_hang` hoặc `hoa_don`.
* `evidence_ref`: mã chứng từ, hoặc mã đợt mẫu.
* `approver_role`, `decided_on`: vai trò duyệt và ngày. Không ghi tên người.

### Xác minh bằng chứng từ

* **Bước A, 14 chứng từ:** mỗi tuần đặt lấy cặp giá trị lớn nhất. Đây là bước sàng lọc, không dùng để suy ra tỷ lệ. Nếu chúng chỉ về hai phía khác nhau thì dừng và rà theo tuần.
* **Bước B, 57 cặp ngẫu nhiên:** rút từ 1.409 cặp. Nếu cả 57 cùng một phía, có thể bác bỏ ở mức 5% giả thuyết có từ 5% cặp thuộc phía kia.
* **Bước C, ghi kết quả:** cặp có chứng từ nhận `da_xac_minh`. Các cặp còn lại chỉ nhận `suy_ra_tu_mau` khi bước B không có ngoại lệ **và** người duyệt chấp nhận rủi ro: vẫn có thể còn tới khoảng 70 cặp thuộc phía kia.
* **Không lấy được chứng từ:** giữ `tranh_chap`. Hệ thống vẫn chạy đủ.

## 6. Kế hoạch thực hiện

![Thứ tự công việc và cổng nghiệm thu](hinh/7_2_ke_hoach.png)

| Bước | Việc làm | Tệp trong `src/warehouse` | Nghiệm thu |
|---|---|---|---|
| 1. Đánh dấu chỗ lệch và trạng thái (xong) | Thêm vào `audit_po_match` ngày trả của hai phía và các cột đánh dấu chỗ lệch: `diff_po_number`, `diff_order_date`, `diff_invoice_date`, `diff_pay_date`, `has_diff`; nạp `po_resolution`, ban đầu chỉ có tiêu đề. Giữ ba giá trị `method` và cột `needs_review` | `sql/staging.sql`, `sql/match.sql`, `sql/schema.sql`, `config.py`, `build.py`, tệp mới `resolution.py`; tạo `data/reference/po_resolution.csv` ở gốc dự án. Thiếu tệp thì dừng và báo lỗi | `match_exact` 4.207, `match_unique_group` 1.282, `match_date_order` 54 không đổi. Số cặp lệch số PO 1.336, ngày đặt 1.139, ngày hóa đơn 1.273, ngày trả 1.339, có ít nhất một chỗ lệch 1.409 |
| 2. Kho và mart (xong) | `dim_po` có số PO và ba ngày của hai phía, ba ngày hiệu lực, trạng thái. Mart 01 và 02 tính số ngày từ ngày hiệu lực. Ngày gốc trong hai bảng sự kiện giữ nguyên | `sql/schema.sql`, `sql/load.sql`, `sql/marts.sql` | Tổng lượng, tiền, cước không đổi đến cent. Kiểm thử trên dữ liệu nhỏ: đổi phía được chọn thì `days_to_full_receipt` và `days_to_pay` đổi đúng theo phía đó; hóa đơn chưa ghép vẫn có `days_to_pay` |
| 3. Bảng tháng và chỉ số (xong) | `agg_stock_month` cho 273.774 cặp có phát sinh hoặc có tồn đầu; `agg_sales_store_month` (2.117.636 dòng); `agg_store_month`; bảng `kpi_sales_stock`, `kpi_purchasing`; từ điển `kpi_definition`. Cột `is_full_period` tách cửa hàng 46 và 81 vì không bán đủ 12 tháng; không xếp hạng chung hai cửa hàng này. Mart 04 giữ nguyên vì số ngày bán không cộng được qua cửa hàng | `sql/marts.sql`, tệp mới `sql/kpi.sql`, `build.py` | Tồn tháng 12 bằng 4.885.776 và khớp mốc cuối năm ở từng cặp; không dòng âm; bảng bán tháng cộng lại bằng tổng doanh thu |
| 4. Kiểm tra chất lượng (xong) | **Chặn:** phía được chọn mà thiếu `evidence_ref`; cặp trong `po_resolution` không có trong bảng ghép; `status` hoặc `chosen_side` ngoài danh sách; PO thiếu ngày hiệu lực. **Cảnh báo:** tồn tháng âm, tồn tháng 12 khác mốc cuối năm (hai mục này chặn với bộ 2024 vì số đối chiếu bằng 0); số cặp có chỗ lệch (M04) và số cặp còn tranh chấp (W16, giảm dần khi có chứng từ); số ngày âm theo ngày hiệu lực; tuần có trên 5% cặp lệch số PO; khóa đối chứng bị trùng hoặc cho cặp khác | `quality.py`, `reference_2024.toml` | Dữ liệu lỗi cố ý bị chặn; kho cũ được giữ. Số chỉ số gốc ghi cố định trong `reference_2024.toml`, không lấy từ bảng chỉ số; câu truy vấn ở `test/warehouse/doi_chieu_2024.py`. Tệp này chỉ nhận số nguyên nên ghi số gốc bằng cent, như giá vốn và tổng tồn 13 mốc, không ghi tỷ lệ |
| 5. Báo cáo | Đã có PBIX và trình xuất Parquet. Đối chiếu chỉ số công bố với SQL và notebook theo cùng bộ lọc. | `dashboard/KhoDuLieu.pbix`, `dashboard/build/export_data.py`, `src/eda/kpi.py` | So doanh thu và lượng bán ở toàn chuỗi, một cửa hàng và một tháng. So số ngày trả tiền ở toàn chuỗi và theo tháng của ngày hóa đơn hiệu lực. Vòng quay chỉ đối chiếu trong phạm vi phân tích nội bộ vì chưa được công bố theo A04. |
| A đến C. Chứng từ (chưa làm) | Lấy 14 chứng từ, rồi 57 cặp ngẫu nhiên, rồi ghi phía | `data/reference/po_resolution.csv` | Mỗi dòng có `evidence_ref`; dựng lại kho thì chỉ các cặp đó đổi trạng thái và ngày hiệu lực |

Kiểm thử của bước 1 đến 4 nằm ở `test/warehouse/test_po_status.py`. Chạy bằng `pytest test/warehouse` và `pytest -m real_data`. Nhánh chứng từ chạy song song, không chặn các bước còn lại.

Khi dựng lỗi, `warehouse.db` cũ được giữ nguyên, nhưng `staging.db` có thể đã là bản mới. Vì vậy mọi mã đọc cả hai tệp phải so `staging_run_id` của kho với `run_id` của staging trước khi tính.

## 7. Rủi ro

| Rủi ro | Cách xử lý |
|---|---|
| Khóa đối chứng chỉ được kiểm trên dữ liệu 2024; năm khác có thể trùng | Chỉ cảnh báo, không chặn và không đổi kết quả ghép |
| Quy ước tạm bị hiểu là kết luận | Nhãn trạng thái đi kèm mọi chỉ số theo ngày |
| Giá vốn danh mục khác giá thực tế | Giữ chữ "ước tính"; chỉ công bố khi kế toán xác nhận |
| Không có chứng từ gốc | `tranh_chap` là trạng thái hợp lệ, không phải việc dở dang |

## 8. Nguồn và cách dựng lại

* Slide 12, Bài 4, Phân tích thiết kế xây dựng kho dữ liệu. Slide dẫn nguồn Visible Alpha.
* Định nghĩa tăng trưởng cùng cửa hàng (cửa hàng mở trên 12 tháng), tách lượt khách và giá trị mỗi lần mua: [S&P Global, Retail KPI guide](https://www.spglobal.com/market-intelligence/en/news-insights/resources/kpi-guides/retail). Trang chặn truy cập tự động, nên phần này lấy từ trích dẫn của công cụ tìm kiếm và cần đối chiếu lại với trang gốc.
* Công thức vòng quay tồn kho: [Shopify, Retail metrics](https://www.shopify.com/ca/blog/retail-metrics). Doanh thu trên diện tích: [Tableau, Retail KPIs](https://www.tableau.com/learn/articles/retail-industry-metrics-kpis).
* Số liệu: `python -m eda.kpi` với `PYTHONPATH=src`. Sơ đồ: `bash hinh/dung_hinh.sh`, cần XeLaTeX.
