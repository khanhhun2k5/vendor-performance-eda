# Sơ đồ kiến trúc kho dữ liệu và pipeline năm 2024

Hai sơ đồ dùng để trình bày kiến trúc năm tầng và quy trình nạp sáu bước của Nhóm 12. Các mốc bên dưới thuộc bản minh họa của nhóm. Đối chiếu nghiệp vụ với [khảo sát Phần I](../../Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf), trang 15–23, 33–38, và [slide ETL](../../ETL_Nhom12_Hoan-chinh.pptx), slide 2–4, 14–19, 25–30. Phần OLAP được tóm tắt tại [nội dung slide](../../Data%20model%20OLAP/Noi_dung_slide.md).

Để chỉnh trong trình duyệt, mở [bản HTML có thể chỉnh sửa](editable/README.md). Để đưa vào slide hoặc báo cáo, chọn định dạng trong bảng dưới. Xem [hướng dẫn dashboard](../../../dashboard/README.md) để tra luồng làm mới báo cáo bàn giao.

| Hình | Chỉnh sửa | Chèn vào slide | In hoặc phóng to |
|---|---|---|---|
| Data Warehouse · 5 tầng | [SVG](data-warehouse.svg) | [PNG](data-warehouse.png) | [PDF](data-warehouse.pdf) |
| Data Pipeline · 6 bước | [SVG](data-pipeline.svg) | [PNG](data-pipeline.png) | [PDF](data-pipeline.pdf) |

## 1. Chuẩn bị nguồn và bản mẫu

Mở SVG bằng Inkscape để cập nhật chữ. Giữ nguyên khổ trang, vị trí cột, khung, màu, biểu tượng và mũi tên. Khi đối chiếu nguồn, tính trang bìa PDF là trang 1.

| Tệp CSV | Dòng dữ liệu | Cột | Nội dung đưa vào hình |
|---|---:|---:|---|
| begin_inventory | 206.529 | 9 | Tồn ngày 01/01 |
| end_inventory | 224.489 | 9 | Tồn ngày 31/12 |
| purchase_prices | 12.261 | 9 | Sản phẩm, giá và nhà cung cấp (NCC) |
| purchases | 2.372.474 | 16 | Dòng nhận hàng theo đơn mua (PO) |
| sales | 12.825.363 | 14 | Bán hàng tại điểm bán (POS) |
| vendor_invoice | 5.543 | 10 | Hóa đơn phải trả (AP), cước và phê duyệt |
| vendor_sales_summary * | 10.692 | 18 | Chỉ đối chiếu, loại khỏi phép tính KPI |
| **Tổng** | **15.657.351** | **85** | **15.646.659 dòng nghiệp vụ và 10.692 dòng đối chiếu** |

Số dòng trên đã trừ tiêu đề. Dấu * đánh dấu bảng tổng hợp có cước lặp. Các số liệu dưới đây là mốc đối chiếu từ tài liệu của nhóm.

## 2. Vẽ kiến trúc Data Warehouse

![Kiến trúc kho dữ liệu theo năm tầng](data-warehouse.svg)

Dùng trang **1608 × 720**. Điền lần lượt từ trái sang phải.

1. **Data Sources** — Ghi tên 7 bảng theo thứ tự trên, bỏ đuôi CSV. Đặt giải thích hai ký hiệu vào ô dưới danh sách.
2. **Staging Area** — Python kiểm tra tên cột, đọc tối đa 200.000 dòng mỗi khối và nạp 7 bảng vào SQLite `staging.db`. Tổng hợp lượng và tiền nhận theo PO trước khi ghép hóa đơn. Ghi kết quả vào `audit_po_match`.
3. **Data Warehouse** — Kho SQLite có 5 chiều và 4 bảng sự kiện. Lớp phân tích bổ sung 5 bảng `bi_dim_*` và 4 mart, trong đó `mart_ap_po` là một view.
4. **Data Marts** — Bốn chủ đề D1–D4 tương ứng với bốn CSV đối soát cho MySQL và Power Query.
5. **Business Intelligence** — Power BI Import đọc trực tiếp mô hình sao trong SQLite. Các mũi tên từ kho qua mart đến BI thể hiện thứ tự trình bày nghiệp vụ. Bốn CSV dành riêng cho kiểm chứng.

| Dashboard | Dữ liệu kết hợp | Mốc kiểm tra theo khảo sát |
|---|---|---|
| D1 · Thu mua và nhà cung cấp | Nhận hàng, đầu đơn PO, NCC | Giá trị PO có Approval chiếm 56,33%. Thời gian nhận trung bình 7,62 ngày/dòng. Thời gian nhận đủ trung bình 9,93 ngày/PO |
| D2 · Cước nhập hàng và công nợ AP | Hóa đơn, PO đối sánh, ngày lập và ngày trả | Cước khoảng 1,64 triệu USD. Thời gian thanh toán 35,47 ngày/PO |
| D3 · Quản trị tồn kho | Tồn hai mốc, nhập và bán theo cửa hàng × sản phẩm | 6.044 vị trí hết tồn đầu kỳ và 7.230 cuối kỳ. Tách cửa hàng 46 và 81 khi tính vòng quay đủ năm |
| D4 · Sức bán và biên lợi nhuận | POS, giá vốn theo sản phẩm và tổng cước AP | Doanh thu khoảng 452,06 triệu USD. Chỉ trừ tổng cước khi tính lãi toàn chuỗi |

## 3. Vẽ Data Pipeline

![Quy trình từ tệp nguồn đến Power BI](data-pipeline.svg)

Dùng trang **1740 × 890**. Giữ sáu cột và dải mũi tên phía dưới.

1. **Sources** — 6 CSV nghiệp vụ và 1 CSV tham chiếu. Cước trong `vendor_sales_summary` bị lặp khoảng 400,4 lần nên chỉ dùng bảng này để đối chiếu.
2. **Extract & Validate** — Python kiểm tra tên cột và đọc từng tệp theo khối.
3. **Load to Staging** — Nạp 15.657.351 dòng vào 7 bảng, giữ mã gốc để truy vết. Bảng tham chiếu mang tên `ref_vendor_sales_summary`.
4. **Transform & Match** — Chuẩn hóa mã, đối sánh hóa đơn theo quy tắc bên dưới và ghi nhật ký ghép.
5. **Model** — Nạp `dim_date`, `dim_store`, `dim_product`, `dim_vendor`, `dim_po` trước khi tra khóa cho bốn fact. Lịch gồm 428 ngày từ 20/12/2023 đến 19/02/2025. Tiền lưu theo cent USD.
6. **Check & Publish** — Kết quả ETL gồm 27 PASS, 4 WARN và 0 FAIL. Nếu có FAIL, dừng công bố. Bốn nhóm cảnh báo gồm 86 PO cần rà soát, 1.273 PO lệch ngày hóa đơn, 1.339 PO lệch ngày thanh toán và 5 dòng thiếu thuộc tính danh mục.

| Bảng sự kiện | Một dòng đại diện cho | Quy tắc kiểm tra |
|---|---|---|
| `fact_sales_daily` | Store × Brand × SalesDate | Giữ và gắn cờ 55 dòng có lượng bán dương nhưng doanh thu bằng 0 |
| `fact_purchase_receipt` | PO × Store × Brand × ReceivingDate | Giữ NCC thực tế trên giao dịch khi khác danh mục |
| `fact_inventory_snapshot` | Store × Brand × ngày chốt | Chỉ cộng trong cùng mốc, phân biệt thiếu dòng với tồn bằng 0 |
| `fact_ap_invoice` | Một PO đã ghép hóa đơn | 5.543 cặp, mỗi PO chỉ tính cước một lần |

**Quy tắc cần giải thích khi trình bày cột 4**

- Dùng cặp Store và Brand để đối soát tồn. Bổ sung TYWARDREATH cho 1.284 ô City thiếu của cửa hàng 46 sau khi kiểm tra với tồn đầu. Gắn cờ thời gian hoạt động của cửa hàng 46 và 81.
- Thống nhất VendorNo và VendorNumber, cắt khoảng trắng tên và hợp nhất 132 NCC, gồm mã 201359. Nối sản phẩm theo Brand, giữ NCC giao dịch cho 44 SKU nhập và 47 SKU bán đổi NCC.
- Đối sánh theo NCC, tổng lượng và tổng tiền đến cent. Ưu tiên mã PO trùng, sau đó xét độ lệch ngày đặt và mã PO. Chỉ ghép khi hai phía cùng xếp cặp đó đầu tiên. Trong 86 PO cần rà soát, 82 PO có một cách ghép trong khoảng ±5 ngày và 4 PO còn nhiều cách ghép.
- Ví dụ, PO 12311 khớp mã 12342 trên hóa đơn với 249 đơn vị, tiền hàng 4.051,23 USD và cước 19,04 USD.

### Bốn tệp kiểm chứng

| Chủ đề | Tệp CSV | Mức chi tiết | Số dòng |
|---|---|---|---:|
| D1 | `procurement_po.csv` | Một PO | 5.543 |
| D2 | `ap_po.csv` | Một PO đã ghép hóa đơn | 5.543 |
| D3 | `inventory_period.csv` | Cửa hàng × SKU trong kỳ | 274.649 |
| D4 | `sales_store_day_class.csv` | Cửa hàng × ngày × ngành hàng | 56.992 |

MySQL và Power Query tính lại cân đối trên từng cặp cửa hàng–SKU trong `inventory_period.csv`. Khi tính chênh lệch, quy ô tồn đầu hoặc cuối trống về 0. Kết quả có 0 cặp lệch. Khi đếm vị trí hết tồn, chỉ đếm bản ghi có `onHand = 0`.

## 4. Kiểm tra và xuất hình

1. Theo mũi tên từ trái sang phải. Kiểm tra cột nguồn của hai hình cùng số tệp, cột kho cùng 5 chiều và 4 bảng sự kiện, cột BI cùng thứ tự D1–D4.
2. Kiểm tra phép cân đối toàn chuỗi, gồm cả cửa hàng 46 và 81. **4.219.275 tồn đầu + 33.584.377 nhập − 32.917.876 bán = 4.885.776 chai tồn cuối.**
3. Lưu SVG với chữ còn chỉnh sửa được. Xuất PDF một trang theo khổ gốc, sau đó xuất PNG 300 dpi. Kiểm tra dấu tiếng Việt, nhãn dài `fact_inventory_snapshot`, ký hiệu * cùng bốn thẻ dashboard ở mức thu phóng 100%.
4. Khi chia sẻ hình, chỉ đưa số liệu tổng hợp lên slide. Giới hạn quyền đọc tệp nguồn và bảng đối sánh theo vai trò.
