# Dashboard Vendor Performance 2024: thiết kế

> Lý thuyết: Kimball & Ross, *The Data Warehouse Toolkit*, 3rd ed. (2013), số trang theo bản in.
> Giao diện: Infocepts, *Guide to becoming a Data Storyteller* (`docs/references/Guide_to_becoming_a_data_storyteller.pdf`), đối chiếu ở mục 5.
> Bản chạy được: `outputs/dashboard/olap/index.html`.

## 1. Mục tiêu phân tích

Bộ dashboard trả lời **một câu hỏi**: *nhà cung cấp (NCC) nào nên ưu tiên, NCC nào cần xử lý?*
EDA chỉ dùng để khám phá dữ liệu ở giai đoạn trước (notebook). Dashboard không lặp lại EDA.

| Câu hỏi con | Chỉ số | Màn hình |
|---|---|---|
| NCC nào tạo giá trị? | Doanh thu, biên bán – mua, nhóm ABC | Tổng quan |
| Giá trị đó tăng hay giảm? | Tăng trưởng MoM, QoQ, Δ biên | Phân tích › Theo thời gian |
| Cửa hàng nào bán tốt NCC nào? | Doanh thu, biên, vòng quay theo cửa hàng | Phân tích › Theo cửa hàng |
| Vì sao, ở đâu? | Pivot hàng × cột × chỉ số, drill, slice, dice | Khám phá OLAP |
| NCC nào gây rủi ro vận hành? | Lead time P90, số ngày cung ứng, cảnh báo | Vận hành |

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
| Role-playing dimension (ngày) | ch.2 tr.48–49 | Trang Vận hành lọc PO theo **ngày đặt**. |
| Junk dimension | ch.2 tr.49 | Gộp các cờ của PO (ghép hóa đơn, giao nhiều đợt, người duyệt) thành các thuộc tính lọc |
| Degenerate dimension | ch.2 tr.47 | Số PO nằm trong fact, dùng để tìm và drill-through |
| Aggregate fact / OLAP cube, aggregate navigation | ch.2 tr.45 | Mỗi fact có 1 bảng atomic và 3 cube tổng hợp. Engine tự chọn cube **nhỏ nhất đủ chiều** (`VPA.lastStats` ghi cube đã dùng, ví dụ `AGG_SALES_THÁNG×NCC×SP` 5.172/223.442 dòng) |
| Semi-additive fact (tồn kho) | ch.4 tr.114–115 | Tồn **không cộng qua thời gian**. Khi trục không có "Ảnh tồn kho", engine lấy tồn cuối kỳ; tồn bình quân = (đầu + cuối)/2 |
| Vòng quay, số ngày cung ứng | ch.4 tr.115 | Vòng quay = SL bán ÷ tồn bình quân, **quy về năm** (× 366 ÷ số ngày của kỳ lọc tháng/quý); Số ngày cung ứng = tồn cuối ÷ (SL bán ÷ số ngày của kỳ lọc) |
| Non-additive fact (tỷ lệ) | ch.2 tr.42 | Biên, giá bình quân, % phí vận chuyển luôn được **tính lại từ tổng các thành phần**, không cộng hay lấy trung bình các tỷ lệ |
| Vai trò của OLAP | ch.7 tr.226 | Trang OLAP là pivot tự phục vụ trên cube |

## 3. Bộ dashboard: thống kê số lượng

Tài liệu Infocepts khuyên một dashboard **không quá 3–4 màn hình** (tr.11) và chia ứng dụng phân tích làm 3 loại (tr.6–9).
Vì vậy phần mô tả có 4 màn hình; *Bản đồ cửa hàng* trước đây là trang riêng, nay là panel con của *Phân tích* (secondary navigation, tr.11).
Màn hình thứ 5, *Tối ưu đặt hàng*, giải bài toán EOQ (mục 3.1) và 4 bài toán mở rộng (mục 3.3).
Màn hình *Vận hành* và *Tối ưu đặt hàng* cũng chia thành dashboard con (secondary navigation, tr.11) để mỗi trang không quá 6–7 phần. Đây là loại ứng dụng thứ tư (tối ưu, prescriptive), nằm ngoài 3 loại của tài liệu, nên được tách thành màn hình riêng.

| # | Màn hình | Loại (tr.6) | Người xem | Số phần (giới hạn) | Visual | Biểu đồ dùng |
|---|---|---|---|---:|---:|---|
| 1 | Tổng quan | Chiến lược | Lãnh đạo | 4 (≤ 6–7) | 8 | 5 thẻ KPI (sparkline, 3 bullet chart, thanh trạng thái), bong bóng (ma trận NCC, trục log), thanh 100% xếp chồng ABC, thanh ngang Top 10 (NCC cần xử lý tô cam, trạng thái chi tiết ở tooltip) |
| 2a | Phân tích › Theo thời gian | Phân tích | Quản lý, kế hoạch | 4 (≤ 6–7) | 4 | Đường doanh thu – tiền mua, cột phân kỳ MoM, đường biên có ngưỡng, bảng quý QoQ |
| 2b | Phân tích › Xu hướng | Phân tích | Kế hoạch | 5 | 8 | 4 KPI, đường xu hướng và MA tùy chỉnh, bản đồ nhiệt tháng × thứ, cột bình quân ngày, bảng chuỗi tăng giảm |
| 2b' | Phân tích › Mùa vụ | Phân tích | Kế hoạch | 6 | 10 | 5 KPI (chu kỳ trội, F_S, F_T, Kruskal–Wallis, Ljung–Box), phân rã STL 3 tầng, ACF có dải ±1,96/√n, periodogram, chỉ số theo thứ, chỉ số theo tháng |
| 2c | Phân tích › Dự báo | Phân tích | Kế hoạch | 5 | 9 | 5 KPI, dự báo kèm khoảng 95% (chọn 1 trong 6 mô hình), kiểm định, bảng tháng và bảng sai số 6 mô hình |
| 2d | Phân tích › Bất thường | Phân tích | Vận hành | 4 | 9 | 4 KPI, chọn phương pháp (z bền vững hoặc S-H-ESD), đường thực tế và kỳ vọng, bảng ngày, 3 biểu đồ đóng góp |
| 2e | Phân tích › Theo cửa hàng | Phân tích | Quản lý, kế hoạch | 3 (≤ 6–7) | 4 | Bản đồ lục giác 80 cửa hàng, heat map (treemap) thành phố, thẻ chỉ số và thanh Top 5 NCC của cửa hàng |
| 3 | Khám phá OLAP | Phân tích | Nhà phân tích | 2 (≤ 6–7) | 3 | Khối 3D (Quý × Nhóm NCC × Nhóm hàng, xoay được), pivot tô nhiệt, cột nhóm |
| 4a | Vận hành › Nhận hàng | Vận hành | Bộ phận mua hàng | 6 | 12 | 6 KPI, cột nhận và bán theo tháng, chu trình PO, histogram lead time P50/P90, lead time P90/TB/lô đầu theo tháng đặt, bong bóng quy mô đơn × lead time, bảng giao hàng theo NCC (sắp xếp được) |
| 4b | Vận hành › Tồn kho | Vận hành | Bộ phận mua hàng | 4 | 10 | 6 KPI, waterfall cân đối tồn (cột tối đa 44 px), cột tồn theo phân khúc giá, thanh ngang số ngày cung ứng, đường bán trên nhận |
| 4c | Vận hành › Cảnh báo NCC | Vận hành | Bộ phận mua hàng | 2 | 7 | 5 KPI, bảng cảnh báo (threshold grid), cột số NCC theo tiêu chí |
| 5a | Tối ưu › Wilson cơ bản | Tối ưu (prescriptive) | Bộ phận mua hàng | 5 | 9 | 5 thẻ lời giải (q*, n*, t*, B, ΔF), bảng đầu vào, đồ thị F(q), răng cưa, bảng lời giải |
| 5b | Tối ưu › Chiết khấu theo lượng | Tối ưu | Bộ phận mua hàng | 3 | 8 | 5 KPI, đường chi phí 3 mức giá, bảng mức giá, bảng lời giải |
| 5c | Tối ưu › Giới hạn vốn, kho | Tối ưu | Bộ phận mua hàng | 3 | 7 | 4 KPI (có λ), đường đánh đổi giới hạn – chi phí, cột q* trước và sau, bảng lời giải |
| 5d | Tối ưu › Nhu cầu ngẫu nhiên | Tối ưu | Bộ phận mua hàng | 4 | 9 | 5 KPI, cột dự trữ bảo hiểm cũ và mới, đường chi phí theo mức phục vụ, thanh 100% nguồn phương sai, bảng lời giải |
| 5e | Tối ưu › Nhu cầu theo mùa | Tối ưu | Bộ phận mua hàng | 3 | 7 | 4 KPI, đường nhu cầu ngày và lượng đặt, bảng so sánh 3 chính sách, bảng lời giải |
| | **Tổng** | **4 loại** | | | **134** | |

**Tiêu đề và readme.** Tiêu đề thẻ là cụm danh từ mô tả loại visual (*Biểu đồ …*, *Bảng …*), kèm một icon theo loại biểu đồ. Câu kết luận (ví dụ NCC cần xử lý, mức tăng tồn kho) không đặt ở tiêu đề mà ở **readme** của thẻ: bấm ⓘ ở góc thẻ để xem *Nhận xét* (tính lại theo bộ lọc), *Cách tính* và, với thẻ phân tích, *Phương pháp, sai số và giới hạn*. Nhãn tên NCC trên biểu đồ bong bóng có viền nền và tự chọn 1 trong 8 vị trí ít bị che nhất, kèm đường dẫn khi nhãn đặt xa bong bóng.

**Bản đồ.** Dữ liệu chỉ có tên thành phố (nhiều tên là địa danh hư cấu), không có tọa độ.
Vì vậy bản đồ là *tile map* lục giác: mỗi ô là một cửa hàng, cửa hàng lớn nhất ở tâm, xếp xoắn ốc ra ngoài.
Bố cục chỉ để minh họa, không thể hiện vị trí thật (ghi trong mục Giới hạn).

**Khối 3D.** Khối thể hiện đúng khái niệm cube OLAP với 24 ô thật (4 quý × 3 nhóm NCC × 2 nhóm hàng).
Màu ô theo chỉ số đang chọn ở pivot. Kéo chuột để xoay. Bấm một ô để **dice** về ô đó.
Bấm nhãn trục (Q2, Nhóm A, Vang) để **slice** theo thành viên đó. Pivot bên cạnh cập nhật theo lát cắt.

### 3.1 Dashboard Tối ưu đặt hàng: mô hình quản lý dự trữ

**Cơ sở lý thuyết.** Chương *Mô hình quản lý dự trữ* trong *Giáo trình Mô hình toán kinh tế* (Nguyễn Quang Dong, Ngô Văn Thứ, Hoàng Đình Tuấn, NXB Thống kê, 2006).
Dùng **mô hình Wilson** (tiêu thụ đều, bổ sung tức thời) cho từng nhà cung cấp, mở rộng bằng **mô hình dự trữ có bảo hiểm** vì nhu cầu thực tế dao động.

| Ký hiệu | Nghĩa | Lấy từ |
|---|---|---|
| Q | Tổng nhu cầu năm (chai) | Σ SL bán 2024, fact Bán hàng |
| C | Đơn giá mua (USD/chai) | Tiền mua / SL nhận, fact Nhận hàng |
| I | Hệ số chi phí dự trữ (IC = chi phí giữ 1 chai/năm) | Tham số: 0,15 / 0,20 / **0,25** / 0,30 |
| A | Chi phí mỗi lần đặt hàng (USD) | Tham số: 50 / **100** / 200 |
| T₀ | Thời gian đặt hàng (năm) | TB (ngày nhận đủ − ngày đặt) / 366, fact Đơn mua |
| q̄, n̄ | Lượng đặt TB và số lần đặt thực tế | fact Đơn mua |
| σ | Độ lệch chuẩn nhu cầu ngày = σ tháng / √30,5 | 12 tháng, fact Bán hàng |
| z | Hệ số mức phục vụ 90 / **95** / 99% | 1,282 / 1,645 / 2,326 |

**Lời giải.**

    F(q) = CQ + AQ/q + ICq/2                  (tổng chi phí năm)
    q*  = √(2AQ / IC)                          (từ F′(q) = 0; tại q*: AQ/q* = ICq*/2)
    n*  = Q / q*,   t* = 1 / n*                (số lần đặt, chu kỳ dự trữ)
    F(q*) = CQ + √(2AQIC)
    B*  = Q [T₀ − t* × int(T₀ / t*)]           (điểm đặt hàng; T₀ có thể dài hơn t*)
    D_bh = z × σ × √T₀(ngày),   B = B* + D_bh  (mô hình dự trữ có bảo hiểm)
    ΔF  = F(q̄) − F(q*)                         (chi phí giảm được; CQ triệt tiêu)

**Bố cục (theo Infocepts: summary trên cùng, tiêu đề là câu kết luận, ≤ 6–7 phần).**
1. Thanh tham số A, I, z.
2. Năm thẻ lời giải của NCC đang chọn: q* (thẻ chính), n*, t*, B (kèm B* và D_bh), ΔF; mỗi thẻ có giá trị thực tế để so sánh.
3. *Đầu vào*: bảng Q, C, I, A, T₀, σ, z.
4. *Đồ thị chi phí F(q)*: AQ/q, ICq/2 và F(q) − CQ; vạch q* (xanh lá) và q̄ (cam). Đồ thị giáo trình: hai thành phần cắt nhau tại q*.
5. *Đồ thị mức dự trữ*: răng cưa theo thời gian; đường B, mức D_bh, một lần đặt hàng (chấm cam tại B) và lúc hàng về sau T₀ (chấm xanh), chu kỳ t*.
6. *Bảng lời giải* cho mọi NCC: Q, C, T₀, q̄, q*, n̄, n*, t*, B, ΔF; bấm dòng để chọn NCC.

**Công thức khi rê chuột.** Công thức hiển thị dạng LaTeX bằng MathML (trình duyệt tự dàn trang phân số, căn, chỉ số; một font toán duy nhất, theo khuyến nghị hạn chế số loại font của Infocepts tr.19). Tooltip theo Infocepts: tên chỉ số, rồi giá trị. Phép nhân viết ×, giao diện không dùng dấu chấm giữa. Mọi ký hiệu (thẻ, ô đầu vào, tiêu đề cột, ô bảng, nhãn q*, q̄, B, D_bh, T₀, t* trên đồ thị) hiện tooltip gồm công thức tổng quát, phép thế số của NCC đó và kết quả. Không dùng thư viện ngoài: phân số và căn vẽ bằng HTML/CSS.

**Vì sao A là tham số.** Phí vận chuyển trong dữ liệu xấp xỉ 0,5% giá trị PO ở mọi NCC, tức tỷ lệ với lượng mua, nên không đổi theo q và không thuộc A.

**Phạm vi.** Cả năm 2024, mọi cửa hàng; trang chỉ theo bộ lọc Nhóm NCC. Mô hình gộp ở cấp NCC, chưa xét hàng trưng bày ở 80 cửa hàng. Bốn giả định của Wilson được nới lỏng ở mục 3.3.

### 3.3 Mở rộng: nới lỏng giả định của mô hình Wilson

| Dashboard con | Giả định bị nới lỏng | Mô hình | Lời giải |
|---|---|---|---|
| Chiết khấu theo lượng | Đơn giá C không đổi | Nhiều mức giá (giáo trình): C_j = C(1 − d_j) khi q ≥ b_j | Với mỗi mức tính q_j* = √(2AQ / IC_j); nếu q_j* < b_j thì q_j = b_j; loại mức nếu q_j* vượt mức kế tiếp; chọn F_j(q_j) nhỏ nhất. Mức giảm (2/4%, 3/6%, 5/8%) và ngưỡng b₁ = 1,5 / 2 / 3 × q*, b₂ = 2b₁ là tham số giả định vì dữ liệu không có bảng giá NCC |
| Giới hạn vốn, kho | Các NCC độc lập, kho và vốn không giới hạn | Nhiều mặt hàng có ràng buộc, nhân tử Lagrange | Vốn: Σ C_i q_i / 2 ≤ V cho q_i = √(2AQ_i / ((I + λ)C_i)), I + λ = (Σ√(AQ_iC_i/2) / V)². Kho: Σ q_i / 2 ≤ W cho q_i = √(2AQ_i / (IC_i + λ)), λ tìm bằng chia đôi. Giới hạn 100 / 80 / 60 / 40% mức không ràng buộc |
| Nhu cầu ngẫu nhiên | Nhu cầu đều, thời gian chờ cố định, z cho trước | (q, B) Hadley–Whitin có chi phí thiếu hàng π | σ_d đo trên phần dư sau khi khử mùa vụ tháng × thứ; σ_DL = √(L̄σ_d² + d̄²σ_L²); lặp z* = Φ⁻¹(1 − ICq / (πQ)) và q = √(2Q[A + πσ_DL G(z)] / IC), G(z) = φ(z) − z[1 − Φ(z)]; tỷ lệ đáp ứng β = 1 − σ_DL G(z) / q. π = 25 / 50 / 100 / 200% giá mua |
| Nhu cầu theo mùa | Nhu cầu đều trong năm | Lô hàng động Wagner–Whitin trên 366 ngày | f(j) = min_i [f(i − 1) + A + h Σ_{k=i..j}(k − i)D_k], h = IC/366; so với EOQ mô phỏng theo ngày và quy tắc Silver–Meal. Giả định hồ sơ nhu cầu 2025 giống 2024 |

Mỗi dashboard con dùng chung thanh tham số (NCC, A, I; z chỉ hiện khi cần) và có bảng lời giải cho mọi NCC (bấm dòng để chọn NCC).

### 3.2 Phân tích chuỗi thời gian

**Danh sách kỹ thuật đã xét và lựa chọn theo EDA.** EDA cho thấy chuỗi doanh thu ngày 2024 có 366 điểm, mùa vụ tuần rất mạnh (ACF tại độ trễ 7 bằng 0,71; F_S = 0,78), xu hướng vừa (F_T = 0,56), đuôi phải dày do ngày lễ và chỉ có một năm (không ước lượng được mùa vụ năm).

| Nhóm | Kỹ thuật | Dùng | Lý do |
|---|---|---|---|
| Phát hiện mùa vụ | STL (LOESS, có trọng số bền vững) | Có | Tách T, S, R mà không bị ngày lễ kéo lệch |
| | ACF và Ljung–Box | Có | Kiểm định chu kỳ 7 ngày và tính không phải nhiễu trắng |
| | Periodogram (phổ Fourier) | Có | Tìm chu kỳ trội không cần giả định trước |
| | Kruskal–Wallis theo thứ | Có | Kiểm định khác biệt giữa các thứ, không cần phân phối chuẩn |
| | Độ mạnh F_S, F_T (Wang–Smith–Hyndman) | Có | Một con số 0–1 cho mùa vụ và xu hướng |
| | Mùa vụ năm, X-13 | Không | Cần ít nhất 2–3 năm |
| Bất thường | z bền vững (median, MAD) | Có, mặc định | Đơn giản, đã có |
| | S-H-ESD (Generalized ESD trên phần dư STL) | Có | Chuẩn của Twitter cho chuỗi có mùa vụ, kiểm soát số điểm bất thường |
| | Isolation Forest, autoencoder | Không | Một chuỗi đơn biến 366 điểm, khó giải thích hơn mà không thêm thông tin |
| Dự báo | Naive mùa vụ, Holt, Holt-Winters | Có (đã có) | Đường cơ sở và mô hình cổ điển |
| | Ridge với đặc trưng lịch và độ trễ 7–28 | Có | ML tuyến tính, ổn định với ít dữ liệu |
| | Gradient Boosting trên phần dư Ridge | Có | Bắt tương tác phi tuyến (thứ × ngày lễ); cây không ngoại suy được nên khởi đầu từ Ridge |
| | NNAR (mạng 1 lớp ẩn, như `nnetar`) | Có | DL nhỏ nhất hợp lý cho 366 điểm |
| | ARIMA/SARIMA, Prophet, LSTM, Transformer | Không | SARIMA gần với HW đã có; Prophet cần mùa vụ năm; LSTM/Transformer quá nhiều tham số cho 366 điểm |

**Kết quả kiểm định cuốn chiếu (WAPE, doanh thu toàn chuỗi).** Holt-Winters 22,2% (tốt nhất), naive mùa vụ 23,8%, NNAR 24,2%, Ridge 32,0%, Boosting 35,6%, Holt 38,0%. Với một năm dữ liệu, mô hình cổ điển vẫn tốt nhất; ba mô hình ML/DL được giữ để so sánh và chọn trong ô *Mô hình*. Khoảng 95% của mô hình ML dùng bootstrap phần dư, nhân với tỷ lệ RMSE kiểm định / σ huấn luyện để không quá hẹp. Mã: `outputs/dashboard/olap/tsml.js`.

- **Xu hướng, mùa vụ** cho phép chọn quý, tháng, tuần hoặc ngày. Hồi quy và trung bình trượt (MA) có thể bật riêng. Nút **Tham số** cho phép chọn số kỳ MA (mặc định 3) và số lần biến động cùng chiều tối thiểu (mặc định 2). Khi không đủ kỳ liên tiếp, MA tạm ẩn. Cột theo thứ dùng bình quân ngày trong kỳ chọn. Bản đồ nhiệt giữ cả năm để so sánh các tháng.
- **Dự báo** dùng toàn bộ năm 2024 cho từng nhóm hàng, NCC hoặc cửa hàng. Bộ lọc thời gian đánh dấu đoạn lịch sử cần đối chiếu. Đường dự báo nối liền từ điểm thực tế cuối cùng, phân biệt bằng màu và chú giải. Trong **Tham số**, có thể cố định riêng từng hệ số $\alpha$ (mức), $\beta$ (xu hướng), $\gamma$ (mùa vụ tuần, riêng Holt-Winters) và $\phi$ (hệ số tắt dần). Yêu cầu $\beta\le\alpha$ và $\alpha+\gamma\le1$. Mỗi lần kiểm định, hệ số tự động được chọn lại theo sai số bình phương trên tập huấn luyện. Dùng **Mặc định → Áp dụng** để trở lại chế độ tự động. Mô hình mặc định có WAPE thấp nhất qua 5 lần kiểm định cuốn chiếu. Biểu đồ kiểm định chỉ thể hiện lần cuối. Khoảng 95% dựa trên mô phỏng. Một năm quan sát chưa đủ để suy ra mùa vụ năm.
- **Bất thường** ước lượng kỳ vọng trên cả năm rồi lọc ngày theo kỳ chọn. Chọn một điểm cam hoặc dòng trong bảng để xem chênh lệch theo NCC, cửa hàng và nhóm hàng. Các chênh lệch này so với cùng thứ trong 4 tuần trước và sau, không xác định nguyên nhân.
- Giá trị rút gọn dùng tối đa 3 chữ số có nghĩa, số đếm giữ nguyên. Chỉ làm tròn khi hiển thị. Hướng dẫn ⓘ dùng LaTeX kết xuất bằng KaTeX. Nút ⓘ trên biểu đồ chính mở công thức, cách kiểm định và giới hạn. Kiểm tra các phép tính bằng `node outputs/dashboard/olap/tests/ts.test.js`.

## 4. Slicer và thao tác

| Thành phần | Số lượng | Ghi chú |
|---|---:|---|
| Slicer toàn cục | 4 | Kỳ (Cả năm, Q1–Q4), Nhóm hàng, Nhóm NCC (ABC), tìm NCC. Nằm ở thanh lựa chọn ngay dưới header (vùng *Selection* của tài liệu, tr.16) |
| Lọc chéo | không giới hạn | Bấm bong bóng, thanh, dòng bảng, tháng, ô bản đồ, ô treemap, đoạn thanh ABC. Bộ lọc hiện thành chip; nút **Xóa lọc** chỉ hiện khi đang lọc |
| Ô chọn trong trang | 4 (OLAP), 1 (Vận hành, Bản đồ) | Chỉ số, Hàng, Hàng 2 (lồng trong Hàng), Cột của pivot. Bản cũ có 9 ô lọc và 8 ô chọn |

| Phép toán OLAP | Thao tác |
|---|---|
| Slice | Bấm nhãn trục của khối 3D; slicer đầu trang |
| Dice | Bấm một ô của khối 3D; kết hợp nhiều slicer |
| Drill-down | Bấm tên hàng trong pivot (Quý → Tháng, Nhóm NCC → NCC, Nhóm hàng → Phân khúc, Thành phố → Cửa hàng). Bấm ở cột Hàng 2 thì giữ lát cắt của cả hai cấp và chỉ xuống cấp con của Hàng 2 |
| Pivot 3 chiều (A × B × C) | Hàng × Hàng 2 × Cột, ví dụ Nhóm NCC × Nhóm hàng × Quý. Mỗi nhóm A có dòng tổng phụ; tổng phụ bằng đúng pivot 2 chiều A × C |
| Roll-up | Nút **Roll-up** (phím U) |
| Pivot | Nút **Pivot** (phím X) đổi hàng ↔ cột |
| Drill-across | Bảng cảnh báo và ma trận NCC ghép 4 fact theo chiều NCC conformed |

6 *câu hỏi gợi ý* (call to action, tr.11) dưới khối 3D dựng sẵn pivot chỉ với một lần bấm; 3 câu dùng dạng A × B × C.

## 5. Giao diện theo *Guide to becoming a Data Storyteller*

Toàn bộ giao diện lấy từ tài liệu của Infocepts. Số trong ngoặc là trang của tài liệu.
Tinh thần chung (tr.2–3): *data story = data + visual + narrative*. Mỗi báo cáo kể một kết luận, không chỉ bày số.

### 5.1 Cấu trúc màn hình (Dashboard Anatomy, tr.10–11)

| Thành phần trong tài liệu | Áp dụng |
|---|---|
| Corporate branding: logo góc trên trái | Logo và tên *Vendor Performance 2024* ở góc trên trái thanh header; bấm vào để về Tổng quan |
| Dashboard header ở đầu mọi màn hình | Thanh header navy cố định ở cả 5 màn hình |
| Date and currency ở thanh trên cùng | Dòng dưới tên: *Dữ liệu tính đến 31/12/2024 · Mọi giá trị tính bằng USD* |
| Primary navigation: button bar, không quá 3–4 màn hình | Button bar 5 nút trong header: Tổng quan · Phân tích · Khám phá OLAP · Vận hành · Tối ưu đặt hàng (phím 1–5). Trên điện thoại chuyển thành thanh tab dưới đáy |
| Secondary navigation: radio / link bar cho panel con | Màn hình Phân tích có 5 mục gồm *Theo thời gian*, *Xu hướng, mùa vụ*, *Dự báo*, *Bất thường* và *Theo cửa hàng* |
| Home icon, Info icon, Menu icon | Ba nút tròn bên phải header. Home về Tổng quan. Info mở *luồng thông tin* (dữ liệu → khối OLAP → 5 màn hình), cách đọc màu, ngưỡng, phím tắt. Menu mở danh sách dashboard và dashboard con, kèm công tắc **Chế độ tối** và mục *Chia sẻ dashboard* |
| Summary section: phần dễ thấy nhất, chứa KPI chính | Hàng 5 thẻ KPI trên cùng màn hình Tổng quan |
| Report header: tiêu đề thu hút, không nền tối, không viết hoa toàn bộ | Mỗi báo cáo có tiêu đề là **câu kết luận tính từ dữ liệu đang lọc**, ví dụ *"Cần xử lý: Perfecta Wines, Stoli (vòng cam)"*, *"4 tháng doanh thu giảm so tháng trước"*, *"90% đơn mua được giao trong 13 ngày"*. Không có dòng chú thích phụ dưới tiêu đề; cách tính xem qua icon ⓘ. Nền trắng ở chế độ sáng, chữ thường |
| Info icon cạnh báo cáo: cách tính chỉ số | Icon ⓘ trên mỗi KPI và báo cáo mở mô tả cách tính |
| Call to action: Learn more, Drill, View more | Nút *Xem danh sách* (KPI cảnh báo), *Xem cảnh báo* (Top 10), *Câu hỏi gợi ý* (OLAP), tên hàng có dấu › để drill |
| Footer: copyright, ngày chạy | Nguồn: tên bộ dữ liệu kèm link ([Vendor Performance Analysis, Kaggle](https://www.kaggle.com/datasets/harshmadhavan/vendor-performance-analysis)); thời điểm trang chạy |
| Report area linh hoạt theo kích thước | Lưới CSS co giãn theo 16:9, 4:3, điện thoại |

### 5.2 Loại dashboard (tr.6–9)

| Loại | Yêu cầu của tài liệu | Màn hình | Áp dụng |
|---|---|---|---|
| Chiến lược | Bullet chart, bar, sparkline, heat grid · tổng quan, KPI chính · ít tương tác · ngưỡng, tô giá trị tốt/xấu · tránh biểu đồ nâng cao | Tổng quan | KPI có sparkline (doanh thu) và **bullet chart** (biên, số ngày cung ứng, lead time P90) với dải ngưỡng xám. Bong bóng và thanh là biểu đồ chuẩn. Thẻ "NCC cần xử lý" là tâm điểm |
| Phân tích | Trend line, time series, scatter, heat map, micro chart · so sánh theo kỳ · drill-down · lọc nhiều tham số | Phân tích, Khám phá OLAP | Đường theo tháng, cột phân kỳ MoM, bảng QoQ, heat map thành phố, khối OLAP + pivot với slice/dice/drill/pivot/roll-up |
| Vận hành | Heat grid / threshold grid, deviation graph, mũi tên lên-xuống, heat map · không quá 3–4 phần · tập trung vào ngoại lệ | Vận hành | Đúng 4 phần. Bảng cảnh báo là threshold grid (icon ✓ ! ✕ theo ngưỡng), waterfall là deviation graph, histogram có vạch P50/P90 |

### 5.3 Màu (tr.12–14)

| Vai trò (tr.12) | Màu | Dùng ở |
|---|---|---|
| Sequential | `#D6ECF2 → #9CC9E0 → #5B9FCC → #1F6FAE → #003A70` | Khối 3D, bản đồ cửa hàng, heat map thành phố, pivot tô nhiệt, chu trình PO, nhóm A/B/C (A đậm nhất) |
| Diverging | Xanh `#0067A5` ↔ cam `#E8710A` | Cột tăng trưởng MoM, waterfall (tăng / giảm) |
| Categorical | `#0067A5` `#6B8E3A` `#7B4F9D` `#D9962B` `#6AA6CF` | Doanh thu – tiền mua, cột nhóm của pivot. Khác nhau cả sắc độ nên in đen trắng vẫn phân biệt (tr.14 mục 3) |
| Highlight | Cam `#E8710A` | NCC cần xử lý trên ma trận và Top 10, tháng có biên dưới ngưỡng |
| Alert | Đỏ `#D93025` (cần xử lý), vàng `#F2A900` (theo dõi), xanh lá `#1E8E3E` (ổn) | Chỉ trên thẻ KPI và bảng, luôn kèm ▲▼ hoặc icon ✓ ! ✕ |

- *Use of color code* (tr.14 mục 1): không dùng cặp đỏ – xanh lá để phân nhóm dữ liệu. Nhóm dùng sắc độ xanh dương.
- *Use of thresholds* (tr.14 mục 2, tr.20 mục 10): xanh lá = tốt, đỏ = xấu, như ví dụ *29% ▲ / 26% ▼* của tài liệu. Không tô màu ngưỡng lên biểu đồ: trên biểu đồ chỉ dùng màu highlight cam.
- *Avoid bright background and flashy colors* (tr.14 mục 4): nền trang xám rất nhạt, thẻ trắng.
- *Don't overrule day-to-day semantics* (tr.42): đỏ = cảnh báo, vàng = chú ý, xanh lá = ổn.
- Giao diện sáng là mặc định theo hướng dẫn (tr.19 mục 7). Trong **Menu → Chế độ tối**, bật để dùng nền tối hoặc tắt để trở lại nền sáng. Trình duyệt lưu lựa chọn trên thiết bị khi cho phép lưu trữ cục bộ. Thay đổi giao diện giữ nguyên bộ lọc và tham số.

### 5.4 Top 10 best practice (tr.16–20)

| # | Nguyên tắc | Áp dụng |
|---|---|---|
| 1 | Không vượt khung màn hình | Ba trang chuỗi thời gian vừa khung 1600×900 và 1280×720. Ở 1024×768 và trên điện thoại, các khối xếp thành nhiều hàng và cuộn dọc |
| 2 | Phân cấp thông tin: tổng quan ở góc trên trái, nhóm thông tin liên quan | KPI ở hàng trên cùng, thẻ quan trọng nhất (NCC cần xử lý) ở ô đầu tiên bên trái. Mỗi màn hình có một báo cáo tâm điểm với viền trên đậm |
| 3 | Làm nổi thông tin quan trọng | Thẻ cảnh báo lớn nhất, số to màu đỏ có icon; tiêu đề báo cáo là kết luận |
| 4 | Tránh chi tiết thừa: `$3.8 M` thay `$3848305.93` | Số rút gọn: `452,1 tr USD`, `68,7 tr USD`, `4,9 tr chai` |
| 5 | Dùng đúng loại biểu đồ | Chọn theo bảng *Choose the right chart type* (tr.21), xem 5.5 |
| 6 | Không phóng to biểu đồ để lấp chỗ trống | Thanh ABC và thẻ nhỏ giữ chiều cao thấp; biểu đồ lớn dành cho báo cáo tâm điểm |
| 7 | Bỏ non-data ink: không nền biểu đồ, không viền chú thích, lưới chỉ khi cần | Bỏ toàn bộ đường lưới; chỉ giữ trục, vạch tick và đường gốc 0. Thẻ không đổ bóng |
| 8 | Ít font | Be Vietnam Pro cho giao diện, KaTeX cho công thức toán |
| 9 | Bảng: header khác thân, bỏ nền và lưới, thuộc tính canh trái, số canh phải, tổng nổi rõ | Header chữ đậm có gạch dưới đậm; thân bảng không kẻ dòng, không tô nền; số canh phải; dòng tổng chữ đậm có gạch trên |
| 10 | Màu: xanh lá tốt, đỏ xấu; không tô màu ngưỡng lên biểu đồ | Xem 5.3 |

### 5.5 Quy tắc từng loại biểu đồ (tr.22–48)

| Biểu đồ | Quy tắc của tài liệu | Áp dụng |
|---|---|---|
| Bar (tr.27–28) | Nhãn ngang · trục bắt đầu từ 0 · khoảng cách giữa cột = nửa bề rộng cột · một màu, màu nhấn cho điểm đáng chú ý · màu dễ phân biệt cho âm/dương · không nền | Mọi cột/thanh rộng 2/3 khe; Top 10 một màu xanh, NCC cần xử lý màu cam; cột MoM xanh/cam; nhãn ngang |
| Line (tr.29–30) | Chỉ nét liền · không làm mượt · có pointer đặc · ghi chú thích | Đường gấp khúc nét liền, chấm đặc ở mỗi tháng, tên chuỗi ghi ở cuối đường; đường ngưỡng cũng nét liền |
| Pie / donut (tr.31–32) | Dùng thanh xếp chồng thay pie/donut | Donut ABC thay bằng **thanh 100% xếp chồng** |
| Bubble / scatter (tr.33–36) | Nhãn ngang · scale theo diện tích · một màu nhiều sắc độ · có tick trục · không nền | Bán kính ∝ √(tồn) nên diện tích ∝ tồn; nhóm A/B/C là 3 sắc độ xanh; có tick trục x, y; trục y (biên) luôn chứa 0. Ngoại lệ có chủ đích: trục x (doanh thu) dùng thang log vì doanh thu NCC trải từ vài chục nghìn tới gần 70 tr USD |
| Area (tr.38) | Tránh gradient và tô trong suốt | Bỏ phần tô vùng dưới đường doanh thu |
| Histogram (tr.45) | Bin liền kề, bằng nhau · không khe giữa cột · ghi nhãn trục | Mỗi bin 1 ngày, các cột liền nhau |
| Waterfall (tr.50) | Tăng / giảm từng bước tới tổng | Tồn đầu → nhận → bán → chênh lệch → tồn cuối; tổng màu navy, tăng xanh, giảm cam |
| Heat map (tr.54) | Diện tích = trọng số, màu = biến thứ hai | Treemap thành phố: diện tích = doanh thu, màu tuần tự = biên |
| Map / image layout (tr.53, 61) | Tô màu vùng theo chỉ số | Bản đồ lục giác 80 cửa hàng, màu tuần tự 5 bậc theo chỉ số chọn |
| Bullet, micro chart (tr.7, 59) | Xem xu hướng và so với ngưỡng trong một cái nhìn | Sparkline doanh thu; bullet chart cho biên, ngày cung ứng, lead time |

### 5.6 Kích thước và thao tác

| Hạng mục | Lựa chọn |
|---|---|
| Màn hình | ≥ 1200 px (16:9): button bar có icon. 760–1199 px (4:3): button bar chỉ chữ. < 760 px (điện thoại): thanh tab dưới đáy, slicer mở bằng nút lọc, các khối xếp dọc |
| Icon | 40 icon nét mảnh SVG nội tuyến (`icons.js`), không cần mạng |
| Đơn vị | Tiền: `452,1 tr USD`, `420 nghìn USD`. Số lượng: `4,9 tr chai`. Thời gian: `13 ngày`. Tỷ lệ: `28,8%`. Trục dùng một đơn vị chung |
| Phím tắt | 1–5 chuyển màn hình, M mở menu, I mở trang thông tin, R xóa lọc, X pivot, U roll-up, Esc đóng |
| Đường dẫn | `#overview`, `#trend`, `#geo`, `#olap`, `#ops` (giữ tương thích đường dẫn cũ) |

## 5b. Đối chiếu checklist của giảng viên

| Yêu cầu | Đáp ứng |
|---|---|
| Thống kê số lượng dashboard | Mục 3 của tài liệu này (đã bỏ khối thống kê trên menu để menu chỉ còn điều hướng) |
| Đa dạng biểu đồ | Xem mục 3, gồm bản đồ, khối 3D và biểu đồ chuỗi thời gian |
| Slicer để đi sâu một vấn đề | 4 slicer + lọc chéo + slice/dice/drill trên khối 3D và pivot |
| Định dạng có điều kiện | Bảng cảnh báo (threshold grid), bảng quý, pivot tô nhiệt, bullet chart có dải ngưỡng, điểm biên dưới ngưỡng tô cam. Icon **ⓘ** trên mỗi KPI/báo cáo hiện cách tính |
| Public dashboard lên web | [GitHub Pages](https://khanhhun2k5.github.io/vendor-performance-eda/) cho phép xem không cần đăng nhập. Mở menu › **Chia sẻ dashboard** để lấy liên kết |

## 6. Đối chiếu số liệu

Các giá trị tham chiếu trong `analytics.db` dùng để kiểm tra dashboard HTML.

| Chỉ số | Giá trị |
|---|---|
| Doanh thu | 452,062,952 |
| Tiền mua | 321.9M |
| Tồn đầu kỳ / cuối kỳ | 4,219,275 / 4,885,776 |
| Vòng quay tồn | 7.23 |
| Lead time TB / P90 | 9.9 / 13.0 ngày |
| Doanh thu nhóm A / B / C | 366.3M / 65.4M / 20.4M |

## 7. Cách chạy

```bash
python outputs/dashboard/olap/build_cube.py        # dựng cube, sinh data.js (~12,5 MB)
cd outputs/dashboard/olap && python -m http.server 8766   # mở http://127.0.0.1:8766
```

Có thể mở trực tiếp `index.html`. Giữ thư mục `vendor/` đi kèm để nạp Be Vietnam Pro và KaTeX khi ngoại tuyến.
Khi nạp, trang tự đối chiếu tổng doanh thu, tiền mua, tồn đầu/cuối và số PO với tổng kiểm soát lúc dựng cube (`window.VPA_SELFTEST`).

## 8. Giới hạn

- Khối OLAP chính tổng hợp theo tháng. Ba trang chuỗi thời gian dùng doanh thu và số chai theo ngày. Hai khối ngày tách chiều NCC và cửa hàng nên không thể lọc đồng thời hai chiều này.
- Fact Đơn mua không có chiều Cửa hàng/Sản phẩm. Khi lọc theo các chiều này, chỉ số đơn mua bỏ qua bộ lọc và trang ghi rõ.
- Tồn kho chỉ có 2 ảnh (đầu và cuối năm), nên vòng quay là xấp xỉ theo tồn bình quân 2 điểm.
- Chỉ có dữ liệu 2024: tăng trưởng khi chọn "Cả năm" so Q4 với Q3; Q1 không có kỳ trước.
- Bản đồ là bố cục minh họa (mục 3).
- Dashboard Tối ưu dùng mô hình Wilson (tiêu thụ đều) cộng dự trữ bảo hiểm; A và I là giả định nên ΔF là ước lượng theo tham số chọn. σ suy từ biến động theo tháng nên gồm cả yếu tố mùa vụ, làm D_bh lớn.
