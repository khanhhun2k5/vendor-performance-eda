# Dashboard Vendor Performance 2024: thiết kế

> Lý thuyết: Kimball & Ross, *The Data Warehouse Toolkit*, 3rd ed. (2013), số trang theo bản in.
> Bản chạy được: `outputs/dashboard/olap/index.html`. Bản Power BI: `outputs/dashboard/powerbi/VPA_Dashboard.pbip`.

## 1. Mục tiêu phân tích

Bộ dashboard trả lời **một câu hỏi**: *nhà cung cấp (NCC) nào nên ưu tiên, NCC nào cần xử lý?*
EDA chỉ dùng để khám phá dữ liệu ở giai đoạn trước (notebook). Dashboard không lặp lại EDA.

| Câu hỏi con | Chỉ số | Trang |
|---|---|---|
| NCC nào tạo giá trị? | Doanh thu, biên bán – mua, nhóm ABC | Tổng quan |
| Giá trị đó tăng hay giảm? | Tăng trưởng MoM, QoQ, Δ biên | Xu hướng |
| Vì sao, ở đâu? | Pivot hàng × cột × chỉ số, drill, slice, dice | Khám phá OLAP |
| NCC nào gây rủi ro vận hành? | Lead time P90, số ngày cung ứng, cảnh báo | Vận hành |
| Cửa hàng nào bán tốt NCC nào? | Doanh thu, biên, vòng quay theo cửa hàng | Bản đồ cửa hàng |

### Ngưỡng cảnh báo (định dạng có điều kiện)

Chỉ xét NCC nhóm A và B (95% doanh thu). Mức cao nhất trong ba tiêu chí là mức của NCC.

| Tiêu chí | Theo dõi (vàng) | Cần xử lý (đỏ) | Cơ sở |
|---|---|---|---|
| Biên bán – mua | < 25% | < 20% | Trung vị NCC A–B ≈ 28% |
| Số ngày cung ứng | > 75 ngày | > 100 ngày | P75 ≈ 77, P90 ≈ 104 ngày |
| Lead time P90 | > 14 ngày | ≥ 16 ngày | P90 toàn chuỗi = 13 ngày |

Trạng thái luôn hiện bằng **icon + nhãn + màu**, không dùng màu đơn độc.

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

Ma trận bus là thiết kế của kho dữ liệu, ghi trong tài liệu này; dashboard không dành trang riêng cho nó.

### 2.4 Các kỹ thuật Kimball được áp dụng

| Kỹ thuật | Trang sách | Áp dụng trong dashboard |
|---|---|---|
| Conformed dimension, drill across | ch.2 tr.51 | Đặt Doanh thu (F_SALES) cạnh Tiền mua (F_RECV) và Tồn (F_INV) trong cùng một bảng. Mỗi fact được truy vấn riêng rồi ghép theo chiều chung. Chỉ số "Biên", "Tỷ lệ bán/nhận", "Vòng quay" là chỉ số drill-across |
| Shrunken dimension | ch.2 tr.51 | Nhóm ABC là bản thu gọn của chiều NCC; Quý là bản thu gọn của Tháng |
| Drill down = thêm thuộc tính vào GROUP BY | ch.2 tr.47 | Menu chuột phải → *Drill-down*: Quý → Tháng, Thành phố → Cửa hàng, ABC → NCC, Nhóm hàng → Phân khúc |
| Role-playing dimension (ngày) | ch.2 tr.48–49 | Trang Vận hành lọc PO theo **ngày đặt**. Power BI có field parameter `Vai trò ngày PO` đổi giữa Ngày đặt, Nhận đủ, Hóa đơn, Thanh toán (`USERELATIONSHIP`) |
| Junk dimension | ch.2 tr.49 | Gộp các cờ của PO (ghép hóa đơn, giao nhiều đợt, người duyệt) thành các thuộc tính lọc |
| Degenerate dimension | ch.2 tr.47 | Số PO nằm trong fact, dùng để tìm và drill-through |
| Aggregate fact / OLAP cube, aggregate navigation | ch.2 tr.45 | Mỗi fact có 1 bảng atomic và 3 cube tổng hợp. Engine tự chọn cube **nhỏ nhất đủ chiều** (`VPA.lastStats` ghi cube đã dùng, ví dụ `AGG_SALES_THÁNG×NCC×SP` 5.172/223.442 dòng) |
| Semi-additive fact (tồn kho) | ch.4 tr.114–115 | Tồn **không cộng qua thời gian**. Khi trục không có "Ảnh tồn kho", engine lấy tồn cuối kỳ; tồn bình quân = (đầu + cuối)/2 |
| Vòng quay, số ngày cung ứng | ch.4 tr.115 | Vòng quay = SL bán ÷ tồn bình quân, **quy về năm** (× 366 ÷ số ngày của kỳ lọc tháng/quý); Số ngày cung ứng = tồn cuối ÷ (SL bán ÷ số ngày của kỳ lọc) |
| Non-additive fact (tỷ lệ) | ch.2 tr.42 | Biên, giá bình quân, % phí vận chuyển luôn được **tính lại từ tổng các thành phần**, không cộng hay lấy trung bình các tỷ lệ |
| Vai trò của OLAP | ch.7 tr.226 | Trang OLAP là pivot tự phục vụ trên cube |

## 3. Bộ dashboard: thống kê số lượng

| # | Dashboard | Loại | Visual | Biểu đồ dùng |
|---|---|---|---:|---|
| 1 | Tổng quan | Thống kê | 8 | 5 thẻ KPI có sparkline và mũi tên tăng trưởng, bong bóng (ma trận NCC, trục log), donut ABC, thanh ngang Top 10 có cột trạng thái |
| 2 | Xu hướng | Dòng thời gian | 4 | Đường/vùng doanh thu – tiền mua, cột phân kỳ MoM, đường biên có vùng ngưỡng và điểm tô màu, bảng quý QoQ |
| 3 | Khám phá OLAP | OLAP | 3 | Khối 3D (Quý × Nhóm NCC × Nhóm hàng, xoay được), pivot tô nhiệt, cột nhóm |
| 4 | Vận hành | Vận hành | 4 | Quy trình chu trình PO, histogram lead time có P50/P90, waterfall cân đối tồn, bảng cảnh báo có icon và thanh dữ liệu |
| 5 | Bản đồ cửa hàng | Địa lý | 3 | Bản đồ lục giác 80 cửa hàng, treemap thành phố, chi tiết cửa hàng |
| | **Tổng** | **5 loại** | **22** | **17 loại biểu đồ** |

Thanh menu bên trái hiện bảng thống kê này (số dashboard theo loại, số visual, số loại biểu đồ, số slicer).

**Bản đồ.** Dữ liệu chỉ có tên thành phố (nhiều tên là địa danh hư cấu), không có tọa độ.
Vì vậy bản đồ là *tile map* lục giác: mỗi ô là một cửa hàng, cửa hàng lớn nhất ở tâm, xếp xoắn ốc ra ngoài.
Bố cục chỉ để minh họa, không thể hiện vị trí thật. Trên trang có ghi chú điều này.

**Khối 3D.** Khối thể hiện đúng khái niệm cube OLAP với 24 ô thật (4 quý × 3 nhóm NCC × 2 nhóm hàng).
Màu ô theo chỉ số đang chọn ở pivot. Kéo chuột để xoay. Bấm một ô để **dice** về ô đó.
Bấm nhãn trục (Q2, Nhóm A, Vang) để **slice** theo thành viên đó. Pivot bên cạnh cập nhật theo lát cắt.

## 4. Slicer và thao tác

| Thành phần | Số lượng | Ghi chú |
|---|---:|---|
| Slicer toàn cục | 4 | Kỳ (Cả năm, Q1–Q4), Nhóm hàng, Nhóm NCC (ABC), tìm NCC |
| Lọc chéo | không giới hạn | Bấm bong bóng, thanh, dòng bảng, tháng, ô bản đồ, ô treemap. Bộ lọc hiện thành chip, có nút xóa |
| Ô chọn trong trang | 3 (OLAP), 1 (Vận hành, Bản đồ) | Chỉ số, chiều hàng, chiều cột của pivot. Bản cũ có 9 ô lọc và 8 ô chọn |

| Phép toán OLAP | Thao tác |
|---|---|
| Slice | Bấm nhãn trục của khối 3D; slicer đầu trang |
| Dice | Bấm một ô của khối 3D; kết hợp nhiều slicer |
| Drill-down | Bấm tên hàng trong pivot (Quý → Tháng, Nhóm NCC → NCC, Nhóm hàng → Phân khúc, Thành phố → Cửa hàng) |
| Roll-up | Nút **Roll-up** (phím U) |
| Pivot | Nút **Pivot** (phím X) đổi hàng ↔ cột |
| Drill-across | Bảng cảnh báo và ma trận NCC ghép 4 fact theo chiều NCC conformed |

6 câu hỏi nhanh dưới khối 3D dựng sẵn pivot chỉ với một lần bấm.

## 5. Giao diện

| Hạng mục | Lựa chọn |
|---|---|
| Màn hình | ≥ 1200 px (16:9): menu đầy đủ, mỗi trang vừa một màn hình. 760–1199 px (4:3): menu thu thành thanh icon. < 760 px (điện thoại): thanh tab dưới đáy, slicer mở bằng nút lọc, các khối xếp dọc |
| Chữ | Be Vietnam Pro (thiết kế cho tiếng Việt), số dạng tabular. Tiêu đề là từ khóa ngắn, không câu hướng dẫn |
| Icon | 37 icon nét mảnh SVG nội tuyến (`icons.js`), không cần mạng |
| Đơn vị | Tiền: `452,1 tr USD`, `420 nghìn USD`. Số lượng: `4,9 tr chai`. Thời gian: `13 ngày`. Tỷ lệ: `28,8%`. Trục dùng một đơn vị chung |
| Màu dữ liệu | Doanh thu `#257DE0`, tiền mua `#F47230`, biên/tồn `#00B894`. Đã chạy `validate_palette.js` (skill dataviz): PASS ở cả theme sáng và tối, gồm kiểm tra mù màu |
| Màu trạng thái | Ổn `#0AAC23`, theo dõi `#FBB315`, cần xử lý `#DC3C3D`, luôn đi kèm icon |
| Theme | Sáng/tối (phím T), lưu trong `localStorage` |
| Phím tắt | 1–5 chuyển trang, R xóa lọc, M thu menu, X pivot, U roll-up, Esc đóng |

## 5b. Đối chiếu checklist của giảng viên

| Yêu cầu | Đáp ứng |
|---|---|
| Thống kê số lượng dashboard | Mục 3; khối "Bộ dashboard" trên menu |
| Đa dạng biểu đồ | 17 loại (mục 3), kể cả bản đồ và khối 3D |
| Slicer để đi sâu một vấn đề | 4 slicer + lọc chéo + slice/dice/drill trên khối 3D và pivot |
| Định dạng có điều kiện, DAX | Bảng cảnh báo, bảng quý, pivot tô nhiệt, điểm biên tô màu theo ngưỡng. Nút **ƒx** trên mỗi KPI/visual hiện measure DAX tương ứng; các measure có thật trong `VPA_Dashboard.pbip` |
| Public dashboard lên web | Trang tĩnh, đưa lên GitHub Pages hoặc host bất kỳ; bản Power BI dùng *Publish to web*. Nút **Xuất bản** trên menu ghi các bước |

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
| Measure | Khoảng 53 measure trong bảng `Chỉ số`, chia theo display folder. Tồn dùng `CALCULATE(…, 'Ảnh tồn'[Mã ảnh]=0/1)` (semi-additive); vòng quay quy năm; P50/P90 dùng `PERCENTILEX.INC` |
| Field parameter | `Chọn chỉ số`, `Chọn chiều`, `Chiều hàng`, `Chiều cột`, `Vai trò ngày PO` |
| Tăng trưởng, cảnh báo | Nhóm *8 Tăng trưởng* (QoQ, MoM, Δ biên bằng `DATEADD`), *9 Cảnh báo* (`SWITCH` theo ngưỡng), *10 Định dạng có điều kiện* (`Màu biên`, `Màu cảnh báo`, `Nhãn tăng trưởng`). Cột Biên của ma trận trang Tổng quan đổi màu chữ theo `Màu biên` (field value) |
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
python outputs/dashboard/olap/build_cube.py        # dựng cube, sinh data.js (~11 MB)
cd outputs/dashboard/olap && python -m http.server 8766   # mở http://127.0.0.1:8766
```

Mở trực tiếp `index.html` cũng chạy được; khi không có mạng, chữ dùng font hệ thống thay cho Be Vietnam Pro.
Khi nạp, trang tự đối chiếu tổng doanh thu, tiền mua, tồn đầu/cuối và số PO với tổng kiểm soát lúc dựng cube (`window.VPA_SELFTEST`).

## 8. Giới hạn

- Cube ở grain **tháng**. Câu hỏi theo ngày dùng `analytics.db` hoặc Power BI.
- Fact Đơn mua không có chiều Cửa hàng/Sản phẩm. Khi lọc theo các chiều này, chỉ số đơn mua bỏ qua bộ lọc và trang ghi rõ.
- Tồn kho chỉ có 2 ảnh (đầu và cuối năm), nên vòng quay là xấp xỉ theo tồn bình quân 2 điểm.
- Chỉ có dữ liệu 2024: tăng trưởng khi chọn "Cả năm" so Q4 với Q3; Q1 không có kỳ trước.
- Bản đồ là bố cục minh họa (mục 3).
