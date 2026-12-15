# Dashboard OLAP tương tác: Vendor Performance Analysis 2024

> Bản nâng cấp của [THIET_KE_DASHBOARD.md](THIET_KE_DASHBOARD.md), dựa trên lý thuyết của Kimball & Ross,
> *The Data Warehouse Toolkit*, 3rd ed. (2013). Tệp sách: `docs/references/`. Số trang ghi trong tài liệu
> là số trang in của sách.
> Bản chạy được: `outputs/dashboard/olap/index.html`, ảnh chụp ở `outputs/dashboard/olap/png/`.

## 1. Mục tiêu và nguyên tắc

Kimball đặt ra hai yêu cầu cho hệ DW/BI: dữ liệu phải **dễ hiểu, truy cập nhanh** ("simple and fast")
và phải **nhất quán** (ch.1, tr.3–4). Người dùng cần tự **cắt lát và xoay** dữ liệu ("slice and dice")
mà không phải nhờ người viết SQL. Từ đó, dashboard được thiết kế theo bốn nguyên tắc:

| # | Nguyên tắc | Hiện thực |
|---|---|---|
| 1 | **Ít biểu đồ, nhiều câu hỏi** | Mỗi trang có 1–3 visual "linh hoạt": người dùng đổi chỉ số, chiều phân tích, kiểu biểu đồ thay vì phải có thêm visual mới |
| 2 | **Chỉ số phải đúng bản chất cộng dồn** | Fact cộng được, bán cộng dồn và không cộng được xử lý riêng (mục 3.2) |
| 3 | **Mọi thứ đều thao tác được** | Bấm, bấm chuột phải hoặc bấm đúp lên cột, thanh, dòng, ô đều mở được slice, dice, drill-down, roll-up, drill-through |
| 4 | **Tùy chỉnh giao diện** | Theme sáng/tối, thanh menu có 3 trạng thái, ẩn/hiện thanh lọc, phím tắt; lựa chọn được lưu giữa các lần mở |

## 2. Mô hình chiều (dimensional model)

### 2.1 Quy trình 4 bước (ch.2, tr.38; chi tiết ch.3)

| Bước | Quyết định |
|---|---|
| 1. Quy trình nghiệp vụ | Bán hàng, Nhận hàng (mua), Tồn kho, Đơn mua (PO) |
| 2. Grain (hạt) | xem bảng 2.2 |
| 3. Chiều | Thời gian, Cửa hàng, Nhà cung cấp, Sản phẩm, Ảnh tồn kho, các ngày của PO, đặc điểm PO |
| 4. Fact | Doanh thu, số lượng, thuế, tiền mua, tồn, số ngày, phí vận chuyển… (29 chỉ số) |

### 2.2 Bốn bảng fact và ba loại fact table (ch.2, tr.43–44)

| Fact | Loại (Kimball) | Grain trong cube | Số dòng | Ghi chú |
|---|---|---|---:|---|
| `F_SALES` | Transaction (gộp theo tháng) | tháng × cửa hàng × NCC × nhóm hàng × phân khúc giá | 223.442 | Tổng hợp từ `sales.csv` |
| `F_RECV` | Transaction (gộp theo tháng nhận) | như trên | 171.270 | Từ `purchases.csv`, theo **ngày nhận** |
| `F_INV` | **Periodic snapshot** | ảnh (đầu kỳ/cuối kỳ) × cửa hàng × NCC × nhóm × phân khúc | 41.883 | Tồn là **semi-additive** |
| `F_PO` | **Accumulating snapshot** | 1 dòng / đơn mua | 5.543 | 4 mốc ngày: đặt → nhận đủ → hóa đơn → thanh toán (ch.6, tr.194–196) |

### 2.3 Ma trận bus (ch.2, tr.52–53; ch.4)

| Chiều chung (conformed) | F_SALES | F_RECV | F_INV | F_PO |
|---|:-:|:-:|:-:|:-:|
| Thời gian (Quý ⊃ Tháng) | ✓ | ✓ | – (ảnh tồn) | ✓ *role-playing* |
| Cửa hàng (Thành phố ⊃ Cửa hàng) | ✓ | ✓ | ✓ | – (số cửa hàng là thuộc tính) |
| Nhà cung cấp (Nhóm ABC ⊃ NCC) | ✓ | ✓ | ✓ | ✓ |
| Sản phẩm (Nhóm hàng ⊃ Phân khúc giá) | ✓ | ✓ | ✓ | – |
| Ảnh tồn kho (đầu/cuối kỳ) | – | – | ✓ | – |
| Ngày của PO: đặt / nhận đủ / hóa đơn / thanh toán | – | – | – | ✓ |
| Đặc điểm PO (ghép hóa đơn, số đợt giao, người duyệt) | – | – | – | ✓ *junk dimension* |

Trang **"Ma trận bus & chất lượng"** hiển thị đúng ma trận này. Bấm vào một ô ✓ để mở trang OLAP
với chiều và fact tương ứng.

### 2.4 Các kỹ thuật Kimball được áp dụng

| Kỹ thuật | Trang sách | Áp dụng trong dashboard |
|---|---|---|
| Conformed dimension, drill across | ch.2 tr.51 | Đặt Doanh thu (F_SALES) cạnh Tiền mua (F_RECV) và Tồn (F_INV) trong cùng một bảng. Mỗi fact được truy vấn riêng rồi ghép theo chiều chung. Chỉ số "Biên", "Tỷ lệ bán/nhận", "Vòng quay" là chỉ số drill-across |
| Shrunken dimension | ch.2 tr.51 | Nhóm ABC là bản thu gọn của chiều NCC; Quý là bản thu gọn của Tháng |
| Drill down = thêm thuộc tính vào GROUP BY | ch.2 tr.47 | Menu chuột phải → *Drill-down*: Quý → Tháng, Thành phố → Cửa hàng, ABC → NCC, Nhóm hàng → Phân khúc |
| Role-playing dimension (ngày) | ch.2 tr.48–49 | Bộ chọn **"Tháng của đơn mua ="** đổi vai ngày giữa Ngày đặt, Nhận đủ, Hóa đơn, Thanh toán |
| Junk dimension | ch.2 tr.49 | Gộp các cờ của PO (ghép hóa đơn, giao nhiều đợt, người duyệt) thành các thuộc tính lọc |
| Degenerate dimension | ch.2 tr.47 | Số PO nằm trong fact, dùng để tìm và drill-through |
| Aggregate fact / OLAP cube, aggregate navigation | ch.2 tr.45 | Mỗi fact có 1 bảng atomic và 3 cube tổng hợp. Engine tự chọn cube **nhỏ nhất đủ chiều**. Thanh trạng thái ghi cube đã dùng, ví dụ `AGG_SALES_THÁNG×NCC×SP 5.172/223.442 dòng` |
| Semi-additive fact (tồn kho) | ch.4 tr.114–115 | Tồn **không cộng qua thời gian**. Khi trục không có "Ảnh tồn kho", engine lấy tồn cuối kỳ; tồn bình quân = (đầu + cuối)/2 |
| Vòng quay, số ngày cung ứng | ch.4 tr.115 | Vòng quay = SL bán ÷ tồn bình quân, **quy về năm** (× 366 ÷ số ngày của kỳ lọc tháng/quý); Số ngày cung ứng = tồn cuối ÷ (SL bán ÷ số ngày của kỳ lọc) |
| Non-additive fact (tỷ lệ) | ch.2 tr.42 | Biên, giá bình quân, % phí vận chuyển luôn được **tính lại từ tổng các thành phần**, không cộng hay lấy trung bình các tỷ lệ |
| Vai trò của OLAP | ch.7 tr.226 | Trang OLAP là pivot tự phục vụ trên cube |

## 3. Cấu trúc dashboard: 5 trang, 9 visual chính

| # | Trang | Loại dashboard | Visual | Số câu hỏi trả lời được |
|---|---|---|---|---|
| 1 | **Tổng quan** | Chiến lược | 6 KPI bấm được · 1 biểu đồ linh hoạt · 1 bảng drill-across | 29 chỉ số × 16 chiều × 5 kiểu × tách theo 9 chiều |
| 2 | **Khám phá OLAP** | Phân tích, tự phục vụ | 1 bảng pivot · 1 biểu đồ của khối | Bất kỳ tổ hợp hàng × cột × giá trị × bộ lọc nào |
| 3 | **Đơn mua & giao nhận** | Tác nghiệp | 1 biểu đồ chu trình 4 chặng · 1 histogram độ trễ · 1 bảng PO | 4 độ trễ × 13 chiều nhóm × 4 vai trò ngày |
| 4 | **Tồn kho** | Tác nghiệp | 1 waterfall cân đối tồn · 1 biểu đồ đầu/cuối kỳ · 1 bảng vòng quay | 9 chỉ số tồn × 8 chiều |
| 5 | **Ma trận bus & chất lượng** | Quản trị dữ liệu | Ma trận bus · bảng kiểm tra chất lượng · lịch phủ dữ liệu | Fact nào có chiều nào? Dữ liệu có tin được không? |

Ngoài các visual, dashboard còn có các thành phần dùng chung:

- **Thanh lọc toàn cục**: tháng (Shift để chọn khoảng), quý, nhóm hàng, phân khúc giá, thành phố, cửa hàng, nhóm NCC, NCC, vai trò ngày PO.
- **Chip bộ lọc** đang áp dụng.
- **Thanh trạng thái**: thời gian truy vấn và cube đã dùng.

### 3.1 Các phép toán OLAP và cách thao tác

| Phép toán | Định nghĩa | Thao tác trên dashboard |
|---|---|---|
| **Slice** | Cố định một thành viên của một chiều | Bấm vào cột/thanh/dòng → *Lọc chỉ …*; hoặc dùng thanh lọc; hoặc kéo trường vào vùng **Bộ lọc** của trang OLAP |
| **Dice** | Chọn một khối con trên nhiều chiều | Kết hợp nhiều bộ lọc; menu → *Loại bỏ …* để chọn phần bù |
| **Drill-down** | Xuống mức chi tiết hơn của phân cấp | Menu → *Drill-down*; bấm danh mục trên biểu đồ của khối |
| **Roll-up** | Gộp lên mức cao hơn | Nút **↑ Roll-up** (phím U); bấm vào đường drill để quay lại |
| **Pivot (xoay)** | Đổi hàng ↔ cột | Nút **⇄ Xoay hàng/cột** (phím X); kéo trường giữa các vùng |
| **Drill-across** | Ghép nhiều fact theo chiều chung | Đặt chỉ số của các fact khác nhau cùng vùng Giá trị; bảng "So sánh" ở trang Tổng quan và Tồn kho |
| **Drill-through** | Xem dòng chi tiết phía sau một con số | Bấm đúp ô pivot; menu → *Xem dòng chi tiết*; modal có xuất CSV |
| **Top N / sắp xếp** | Xếp hạng | Bấm tiêu đề hàng/cột; ô chọn Top N |
| **% tổng / hàng / cột** | Cơ cấu | Ô chọn "Hiển thị" trong trang OLAP; kiểu biểu đồ cột chồng 100% |
| **Cross-filter** | Visual này lọc visual khác | Bấm cột trên biểu đồ, cột trên histogram, dòng trong bảng |

Hàng và cột của pivot có thể lồng nhiều cấp, ví dụ Nhóm hàng › Phân khúc ở hàng và Quý ở cột.
Pivot có dòng/cột tổng, tô màu nhiệt và xuất CSV.

### 3.2 Xử lý tính cộng dồn

| Loại | Ví dụ | Cách gộp |
|---|---|---|
| Cộng được | Doanh thu, SL bán, tiền mua, thuế, phí vận chuyển, số PO | SUM theo mọi chiều |
| Bán cộng dồn | Tồn kho (SL, giá trị) | SUM theo cửa hàng/NCC/sản phẩm; **không** SUM theo thời gian, lấy ảnh cuối kỳ hoặc bình quân |
| Không cộng được | Biên %, giá bình quân, % phí VC, lead time TB, P90, vòng quay | Tính lại từ tổng thành phần, ví dụ biên = (ΣDT − Σtiền mua) ÷ ΣDT. P90 tính từ phân phối gốc, nội suy tuyến tính như PERCENTILE.INC |
| Cần đủ hai ảnh tồn | Tồn đầu/cuối, tồn bình quân, thay đổi tồn, vòng quay, ngày cung ứng | Trả *n/a* nếu “Ảnh tồn kho” nằm trên trục. Nếu lọc “Ảnh tồn kho”, bộ lọc chỉ chọn ảnh cho chỉ số “Tồn kho (theo ảnh)”, không cắt các chỉ số này |

Một biện pháp chống nhiễu: khi xếp hạng theo chỉ số tỷ lệ, các hạng mục có quy mô < 1% hạng mục lớn
nhất được ẩn khỏi biểu đồ (có ghi chú số lượng đã ẩn). Trong bảng, chúng được đẩy xuống cuối và làm mờ.
Nhờ vậy một NCC chỉ bán vài USD không "đứng đầu" với biên 100%.

## 4. Câu hỏi ↔ thao tác

Trang OLAP có sẵn 23 câu hỏi mẫu (ô "Câu hỏi mẫu"). Mỗi câu chỉ cần **một lần chọn** để dựng khối.
Tất cả dùng chung **hai** visual: bảng pivot và biểu đồ của khối.

| # | Câu hỏi | Hàng × Cột | Giá trị | Kỹ thuật |
|---|---|---|---|---|
| 1 | Doanh thu, tiền mua, biên theo quý? | Quý | DT, tiền mua, chênh lệch, biên | drill-across |
| 2 | Tháng nào doanh thu cao nhất, theo nhóm hàng? | Tháng × Nhóm hàng | DT | cột chồng |
| 3 | Nhóm NCC A/B/C chiếm bao nhiêu % doanh thu? | ABC | DT, tỷ trọng, biên | shrunken dim |
| 4 | NCC nào lớn nhưng biên thấp? | NCC (Top 20) | DT, biên, tỷ lệ bán/nhận | sắp xếp |
| 5 | Biên theo phân khúc giá × nhóm hàng? | Phân khúc × Nhóm | Biên | non-additive |
| 6 | Phân khúc nào bán chạy hơn lượng nhập? | Nhóm › Phân khúc | SL nhận, SL bán, tỷ lệ | drill-across |
| 7 | Doanh thu từng NCC lớn theo quý? | NCC × Quý | DT | pivot, đường |
| 8 | Cơ cấu doanh thu theo phân khúc mỗi quý (%)? | Quý × Phân khúc | DT (% hàng) | cột chồng 100% |
| 9 | Thành phố nào bán nhiều nhất? | Thành phố | DT, SL, giá bán TB | Top N |
| 10 | Cửa hàng nào tồn tăng mạnh nhất? | Cửa hàng × Ảnh tồn | Tồn | periodic snapshot |
| 11 | Vòng quay và số ngày cung ứng theo nhóm hàng? | Nhóm › Phân khúc | Tồn TB, SL bán, vòng quay, ngày cung ứng | ch.4 |
| 12 | Tồn đầu và cuối kỳ theo nhóm NCC? | ABC × Ảnh tồn | Tồn | semi-additive |
| 13 | NCC nào giao hàng chậm nhất (P90)? | NCC | Số PO, lead TB, P90, lô đầu | accumulating |
| 14 | Lead time theo tháng đặt hàng? | Tháng đặt | Số PO, lead, P90 | role-playing |
| 15 | Tháng nào thanh toán nhiều nhất? | Tháng thanh toán | Số PO, giá trị, ngày trả | role-playing |
| 16 | Hóa đơn ghép lại tập trung ở tháng nào? | Tháng đặt × Ghép HĐ | Số PO | junk dim |
| 17 | Phí vận chuyển có tỷ lệ với giá trị PO? | ABC › NCC | Giá trị, phí VC, % phí | non-additive |
| 18 | Tỷ lệ PO giao nhiều đợt theo nhóm NCC? | ABC × Số đợt | Số PO (% hàng) | junk dim |
| 19 | Thuế tiêu thụ theo nhóm hàng và quý? | Quý × Nhóm | Thuế | pivot |
| 20 | Giá bán và giá mua bình quân theo phân khúc? | Phân khúc | Giá bán TB, giá mua TB, biên | drill-across |
| 21 | Doanh thu – tiền mua theo tháng? | Tháng | DT, tiền mua, chênh lệch | drill-across |
| 22 | NCC nào nhập nhiều nhưng bán ít (tồn chậm)? | NCC | SL nhận, SL bán, tỷ lệ, vòng quay | sắp xếp tăng |
| 23 | Thành phố × nhóm hàng: giá trị tồn cuối? | Thành phố × Nhóm | Giá trị tồn cuối | semi-additive |

Từ bất kỳ câu nào ở trên, mỗi thao tác tiếp theo sinh thêm câu hỏi mới mà không cần visual mới:

- Drill-down vào một hàng: "Trong Q3 thì tháng nào?"
- Xoay: "Nhìn theo quý thay vì theo NCC?"
- Slice: "Chỉ rượu vang?"
- Drill-through: "Những dòng nào tạo ra con số này?"

Trang Tổng quan cũng vậy: 1 biểu đồ có 29 chỉ số × 16 chiều × 9 chiều tách × 5 kiểu.
Nó thay thế hàng chục biểu đồ tĩnh trong bản thiết kế đầu.

## 5. Menu, thao tác, giao diện

| Chức năng | Cách dùng |
|---|---|
| Menu điều hướng | Thanh trái có 3 trạng thái: đầy đủ → thu gọn (chỉ biểu tượng) → ẩn. Nút ☰ hoặc phím **M** |
| Thanh lọc | Nút **Bộ lọc** hoặc phím **F** để ẩn/hiện; chip bộ lọc luôn hiển thị trên thanh trên |
| Theme sáng/tối | Nút ☾/☀ hoặc phím **T**. Màu lấy từ CSS variables nên biểu đồ đổi màu theo |
| Xóa bộ lọc | Nút ↺ hoặc phím **R** |
| Chuyển trang | Phím **1–5** |
| OLAP | **X** xoay, **U** roll-up, **Esc** đóng menu/modal |
| Trợ giúp | Phím **?**: danh sách phím tắt và bảng thuật ngữ OLAP |

Lựa chọn theme, menu và thanh lọc được lưu trong `localStorage`.

**Bảng màu** giữ nguyên từ bản đầu để hai bản đồng bộ. Màu ở theme tối là biến thể sáng hơn.

| Vai trò | Màu |
|---|---|
| Bán | `#E07B39` |
| Mua | `#0F4D92` |
| Chênh lệch/biên | `#42949E` |
| Rượu vang | `#9A4D8E` |
| Rượu mạnh | `#3775BA` |
| Tốt / cảnh báo / xấu | `#2E8B57` / `#C99A06` / `#B64342` |

## 6. Bản Power BI chỉnh sửa được (PBIP)

Thư mục `outputs/dashboard/powerbi/` chứa một **Power BI Project** (PBIP, định dạng project dạng thư mục văn bản của
Power BI Desktop). Mô hình viết bằng TMDL, report viết bằng PBIR. Mọi visual, measure và quan hệ đều sửa được trực
tiếp trong Power BI Desktop. Toàn bộ project sinh lại được bằng script:

```bash
python outputs/dashboard/powerbi/build_powerbi.py            # xuất Parquet (~27 MB) + sinh model + report
python outputs/dashboard/powerbi/build_powerbi.py --no-data  # chỉ sinh lại model + report
```

### 6.1 Mở lần đầu

1. Mở `outputs/dashboard/powerbi/VPA_Dashboard.pbip` bằng Power BI Desktop (đã thử với bản 2.160, tháng 12/2026).
2. Bấm **Refresh**. Project không kèm dữ liệu đã nạp; lần refresh đầu đọc 12 file Parquet trong `powerbi/data/`.
3. Nếu chuyển thư mục: **Transform data ▸ Edit parameters ▸ DataFolder**, trỏ tới thư mục `data` mới.
4. **File ▸ Save** để lưu. Desktop ghi lại thay đổi vào chính các file `.tmdl` và `visual.json`.

### 6.2 Mô hình

| Thành phần | Nội dung |
|---|---|
| Fact | `Bán hàng` (2,117,636 dòng), `Nhận hàng` (1,177,294), `Tồn kho` (431,018, 2 ảnh), `Đơn mua` (5,543 PO, accumulating snapshot) |
| Chiều conformed | `Lịch` (đánh dấu Date table), `Nhà cung cấp` (kèm nhóm ABC), `Cửa hàng`, `Sản phẩm`, `Ảnh tồn` |
| Hierarchy (drill) | Quý › Tháng › Ngày; Nhóm NCC › NCC; Thành phố › Cửa hàng; Nhóm hàng › Phân khúc › Sản phẩm |
| Role-playing date | `Đơn mua`→`Lịch`: Ngày đặt active; Ngày nhận đủ, Ngày hóa đơn, Ngày thanh toán inactive, gọi bằng `USERELATIONSHIP` |
| Measure | Khoảng 40 measure trong bảng `Chỉ số`, chia theo display folder. Tồn dùng `CALCULATE(…, 'Ảnh tồn'[Mã ảnh]=0/1)` (semi-additive); vòng quay quy năm; P50/P90 dùng `PERCENTILEX.INC` |
| Field parameter | `Chọn chỉ số`, `Chọn chiều`, `Chiều hàng`, `Chiều cột`, `Vai trò ngày PO` |
| Bảng phụ | `Ma trận bus`, `Kiểm tra nhất quán` (39 kiểm tra), `Bước cân đối tồn` (waterfall) |

### 6.3 Thao tác OLAP trong Power BI

| Phép toán | Cách làm |
|---|---|
| Slice / dice | Slicer đầu trang, Filters pane, hoặc bấm điểm dữ liệu để cross-filter |
| Drill-down / roll-up | Nút ⊕ / mũi tên drill trên Matrix và biểu đồ (theo hierarchy) |
| Pivot (xoay) | Trang **Khám phá OLAP**: chọn trường ở slicer `Chiều hàng` / `Chiều cột`; đổi chỗ hai lựa chọn là xoay. Chọn nhiều trường thì thành nhiều cấp |
| Đổi chỉ số | Slicer `Chọn chỉ số` (Tổng quan) và `Chỉ số (giá trị)` (Khám phá OLAP) |
| Drill-across | Matrix Tổng quan đặt doanh thu, tiền mua, tồn, lead time cạnh nhau trên chiều NCC chung |
| Drill-through | Chuột phải ô ▸ *Drill through* hoặc *Show as table* |
| Phân rã nguyên nhân | Decomposition tree: bấm **+** để chọn chiều phân rã tiếp |

**Menu:** thanh điều hướng bên trái là visual *Page navigator*. Có thể ẩn hoặc hiện Pages pane và Filters pane bằng
nút thu gọn của Power BI. Bản này chưa làm bookmark bật/tắt menu.

**Theme:** report dùng sẵn theme sáng `VPA_sang.json`. Muốn đổi sang tối, chọn **View ▸ Themes ▸ Browse for themes**
rồi chọn `outputs/dashboard/powerbi/themes/VPA_toi.json`.

### 6.4 Đối chiếu số liệu

Sau khi Refresh, số liệu trùng với bản HTML và `analytics.db`:

| Chỉ số | Giá trị |
|---|---|
| Doanh thu | 452,062,952 |
| Tiền mua | 321.9M |
| Tồn đầu kỳ / cuối kỳ | 4,219,275 / 4,885,776 |
| Vòng quay tồn | 7.23 |
| Lead time TB / P90 | 9.9 / 13.0 ngày |
| Doanh thu nhóm A / B / C | 366.3M / 65.4M / 20.4M |

Report đã qua `powerbi-report-authoring-cli validate` với 0 lỗi, 0 cảnh báo.

## 7. Cách chạy

```bash
# 1. Dựng cube từ data/raw/*.csv và data/processed/analytics.db (~9 giây, sinh data.js ~11 MB)
python outputs/dashboard/olap/build_cube.py

# 2a. Mở trực tiếp (không cần mạng, không thư viện ngoài)
start outputs/dashboard/olap/index.html

# 2b. Hoặc chạy qua HTTP
cd outputs/dashboard/olap && python -m http.server 8766   # rồi mở http://127.0.0.1:8766
```

Khi nạp, dashboard tự kiểm tra tổng doanh thu, tiền mua, tồn và số PO so với tổng kiểm soát lúc dựng
cube (`window.VPA_SELFTEST`). Giải mã cube mất khoảng 50 ms, mỗi truy vấn 8–75 ms.

## 8. Giới hạn

- Grain của cube là **tháng**, không phải ngày. Câu hỏi theo ngày cần dùng `analytics.db` hoặc Power BI ở grain ngày.
- Fact Đơn mua không có chiều Cửa hàng/Sản phẩm (một PO phục vụ nhiều cửa hàng). Khi lọc theo các chiều này, trang PO hiện cảnh báo bộ lọc không áp dụng.
- Tồn kho chỉ có 2 ảnh (đầu năm, cuối năm), nên vòng quay là xấp xỉ theo tồn bình quân 2 điểm.
- Thiếu dữ liệu bán ngày 27/03 và 24/11; thanh bên luôn hiển thị cảnh báo này.
