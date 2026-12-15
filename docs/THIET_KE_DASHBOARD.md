# Thiết kế giao diện dashboard Power BI · Vendor Performance 2024

> Mockup: [outputs/dashboard/mockup_dashboard.html](../outputs/dashboard/mockup_dashboard.html) (mở bằng trình duyệt) · ảnh từng trang trong [outputs/dashboard/png/](../outputs/dashboard/png/).
> Theme màu nhập thẳng vào Power BI: [outputs/dashboard/vpa_powerbi_theme.json](../outputs/dashboard/vpa_powerbi_theme.json) (View ▸ Themes ▸ Browse for themes).
> Mọi con số trên mockup lấy thật từ `data/processed/analytics.db`. Sinh lại: `python outputs/dashboard/build_mockup.py`.
> Tài liệu này mở rộng [mục 4 của KIEN_TRUC_KHO.md](KIEN_TRUC_KHO.md). Mục đó chỉ thiết kế bốn trang kho. Bản này bổ sung góc nhìn nhà cung cấp và sản phẩm.
> **Bản nâng cấp tương tác (OLAP, theo Kimball):** [THIET_KE_DASHBOARD_OLAP.md](THIET_KE_DASHBOARD_OLAP.md) · chạy [outputs/dashboard/olap/index.html](../outputs/dashboard/olap/index.html).

---

## 1. Có những loại dashboard nào? Chọn loại nào, vì sao?

| Loại | Người xem | Tần suất | Câu hỏi trả lời | Đặc điểm giao diện |
|---|---|---|---|---|
| **Chiến lược** (strategic / executive) | Ban giám đốc | Tuần, tháng | Kinh doanh có khỏe không? Rủi ro lớn nằm ở đâu? | Ít số, thẻ KPI lớn, xu hướng, cảnh báo ngắn |
| **Phân tích** (analytical) | Bộ phận mua hàng, quản lý ngành hàng | Khi cần ra quyết định | Vì sao? Nhà cung cấp hoặc sản phẩm nào gây ra? | Nhiều bộ lọc, drill-down, scatter, Pareto, ma trận |
| **Tác nghiệp** (operational) | Nhân viên mua hàng, quản lý kho | Hằng ngày | Hôm nay phải xử lý đơn nào, mặt hàng nào? | Bảng chi tiết, cờ ngưỡng, danh sách ưu tiên |
| **Chiến thuật** (tactical) | Quản lý cấp trung | Tháng, quý | Mục tiêu tháng đạt bao nhiêu? | So sánh với chỉ tiêu và kế hoạch |
| **Quản trị dữ liệu** (data quality) | Người dựng báo cáo, giảng viên | Mỗi lần nạp dữ liệu | Con số nào tin được? | Trạng thái kiểm tra, lịch phủ dữ liệu, nhật ký ngoại lệ |

**Chọn:** 1 trang chiến lược, 2 trang phân tích, 2 trang tác nghiệp và 1 trang quản trị dữ liệu. **Không làm** trang chiến thuật.

- **Có chiến lược.** Đề tài là *Vendor Performance Analysis*, nên người xem cuối cùng là cấp quản lý. Họ cần một màn hình trả lời ngay doanh thu, chênh lệch bán–mua và mức phụ thuộc vào nhà cung cấp.
- **Phân tích là trọng tâm.** Các phát hiện EDA đều là quan hệ cần lọc và so sánh: 18/129 NCC tạo 81 % doanh thu, biên giảm khi giá tăng, 1 280 sản phẩm bán chậm. Pareto, scatter và ma trận thể hiện những quan hệ này tốt hơn thẻ số.
- **Tác nghiệp có dữ liệu ở đúng mức chi tiết.** `mart_po` có một dòng cho mỗi PO. `mart_stock_flow` có một dòng cho mỗi mã tồn. Hai bảng này đủ cho danh sách xử lý từng đơn và từng mặt hàng.
- **Quản trị dữ liệu là bắt buộc.** EDA tìm ra lỗi nghiêm trọng: 1 336 hóa đơn mang sai số PO. Dữ liệu bán cũng thiếu hai ngày. Nếu không công khai những điểm này, người xem sẽ tin nhầm các số liên quan đến hóa đơn và doanh thu ngày.
- **Không làm chiến thuật.** Dữ liệu không có chỉ tiêu, kế hoạch hay ngày hẹn giao. Một trang “đạt bao nhiêu % kế hoạch” sẽ phải bịa mẫu số.

## 2. Có mấy dashboard? Là những dashboard nào? Dựa vào đâu?

Một file Power BI có **6 trang**. Thanh điều hướng nằm bên trái.

| # | Trang | Loại | Người dùng chính |
|---|---|---|---|
| 1 | Tổng quan điều hành | Chiến lược | Ban giám đốc |
| 2 | Hiệu quả nhà cung cấp | Phân tích | Bộ phận mua hàng |
| 3 | Sản phẩm & phân khúc giá | Phân tích | Quản lý ngành hàng |
| 4 | Mua hàng & giao nhận | Tác nghiệp | Nhân viên mua hàng |
| 5 | Tồn kho cửa hàng | Tác nghiệp | Quản lý kho, cửa hàng |
| 6 | Kiểm chứng chất lượng dữ liệu | Quản trị dữ liệu | Người dựng báo cáo, giảng viên |

**Căn cứ để chia trang.** Bốn căn cứ dưới đây phải cùng khớp:

1. **Quy trình nghiệp vụ trong ma trận bus** ([KIEN_TRUC_KHO.md §3.1](KIEN_TRUC_KHO.md)). Dữ liệu có bốn quy trình: bán, mua và nhận hàng, hóa đơn, tồn kho. Trang 4 phục vụ mua, nhận và hóa đơn. Trang 5 phục vụ tồn kho. Trang 1–3 phục vụ bán trong quan hệ với mua.
2. **Chiều phân tích dùng chung.** Nhà cung cấp, sản phẩm, cửa hàng và thời gian là bốn chiều chính. Trang 2 xoay quanh nhà cung cấp. Trang 3 xoay quanh sản phẩm. Trang 5 xoay quanh cửa hàng. Thời gian xuất hiện trên mọi trang.
3. **Phát hiện EDA** ([reports/eda_findings.md](../reports/eda_findings.md)). Mỗi phát hiện chính có trang hiển thị riêng:

   | Phát hiện | Trang |
   |---|---|
   | Doanh thu tập trung vào ít NCC | 2 |
   | Biên theo phân khúc giá | 3 |
   | 1 280 sản phẩm bán chậm, 524 ứng viên khuyến mãi | 3 |
   | Lead time 9,9 ngày | 4 |
   | Tồn kho tăng 17 % | 5 |
   | Lỗi hóa đơn, ngày thiếu dữ liệu | 6 |

4. **Mức chi tiết của bảng mart.** Hai bảng có mức chi tiết khác nhau thì không đặt chung bộ lọc trên một trang. Trang 4 dùng `mart_po`, một dòng cho mỗi PO, nên không lọc theo cửa hàng. Trang 5 dùng tồn kho theo Store × Brand, nên không lọc theo tháng đặt.

## 3. Mỗi dashboard tối thiểu hiển thị gì? Dùng biểu đồ nào?

Màu cố định trên mọi trang: **mua/nhập = xanh lam đậm**, **bán/doanh thu = cam**, **chênh lệch, biên = xanh ngọc**.

### Trang 1 · Tổng quan điều hành

| Thông tin tối thiểu | Biểu đồ | Lý do chọn |
|---|---|---|
| Doanh thu 452,1 tr USD; tiền mua 321,9 tr; chênh lệch bán–mua 130,2 tr; biên 28,8 %; phí vận chuyển 1,64 tr | **Thẻ KPI** (card), có sparkline 12 tháng | Đọc được trong 5 giây. Sparkline cho thấy xu hướng mà không tốn chỗ |
| Doanh thu và tiền mua theo tháng | **Cột ghép** (clustered column) | So sánh hai đại lượng cùng đơn vị trong từng tháng. Thấy rõ đỉnh T7 và T12 |
| Top 10 NCC theo doanh thu, kèm tỷ trọng | **Thanh ngang** đã sắp xếp | Tên NCC dài nên đọc theo chiều ngang dễ hơn. Bấm vào một thanh để lọc cả trang |
| Cơ cấu rượu mạnh và rượu vang theo tháng | **Cột chồng** (stacked column) | Thấy cả tổng lẫn phần của từng nhóm. Không dùng biểu đồ tròn vì khó so 12 tháng |
| 3–5 điểm cần chú ý | **Hộp chữ** (smart narrative hoặc thẻ chữ từ measure) | Biến số liệu thành việc cần làm |

### Trang 2 · Hiệu quả nhà cung cấp

| Thông tin tối thiểu | Biểu đồ | Lý do chọn |
|---|---|---|
| Mức tập trung doanh thu | **Pareto**: cột doanh thu và đường lũy kế, có ngưỡng 80 % | Cho thấy NCC thứ bao nhiêu thì đạt 80 % doanh thu |
| Quy mô so với biên của từng NCC | **Scatter góc phần tư**: X là doanh thu thang log, Y là biên, cỡ điểm là số sản phẩm, hai đường trung vị | Chia NCC thành bốn nhóm hành động. Nhóm “lớn, biên thấp” là đối tượng đàm phán giá và được tô đỏ |
| Bảng điểm NCC: doanh thu, tỷ trọng, biên, tỷ lệ bán/mua, % phí vận chuyển, lead time, ngày trả tiền, số sản phẩm không bán | **Bảng có định dạng điều kiện**: data bar và nhãn màu theo ngưỡng | Đủ chi tiết để so sánh. Drill-through sang trang chi tiết của từng NCC |

### Trang 3 · Sản phẩm & phân khúc giá

| Thông tin tối thiểu | Biểu đồ | Lý do chọn |
|---|---|---|
| Số sản phẩm bán chậm (1 280), vốn kẹt (3,32 tr USD), ứng viên khuyến mãi (524), số cặp lỗ gộp (2 127) | **Thẻ KPI** | Cho biết quy mô vấn đề |
| Biên theo phân khúc giá × nhóm hàng | **Ma trận nhiệt** (matrix có tô màu nền) | Hai chiều phân loại, mỗi ô một giá trị, nên ma trận nhiệt là dạng phù hợp nhất |
| Phân phối biên của các cặp NCC × sản phẩm | **Histogram**: cột âm màu đỏ, kèm vạch trung vị | Cho thấy biên lệch và có đuôi lỗ. Một số trung bình sẽ che mất điều này |
| Danh sách hàng chôn vốn | **Bảng xếp hạng** theo vốn kẹt | Đây là danh sách việc cần làm |
| Ứng viên khuyến mãi | **Bảng** | Như trên |

### Trang 4 · Mua hàng & giao nhận

| Thông tin tối thiểu | Biểu đồ | Lý do chọn |
|---|---|---|
| Số PO; lead time trung bình, trung vị và P90; ngày trả tiền; số PO có phí vận chuyển > 1 %; số hóa đơn ghép lại | **Thẻ KPI** | Lead time phân bố lệch nên phải có P50 và P90, không chỉ trung bình |
| Phân phối lead time | **Histogram** có vạch P50 và P90, tô đỏ từ P90 trở lên | Tìm phần đuôi chậm |
| Lead time của từng NCC so với trung bình chuỗi | **Thanh ngang** có đường tham chiếu | Thấy ngay NCC nào chậm hơn mặt bằng |
| Số PO và giá trị đặt theo tháng | **Combo**: cột giá trị và đường số PO, hai trục | Hai đại lượng khác đơn vị nhưng cùng nhịp thời gian |
| PO nhận chậm nhất | **Bảng chi tiết**, có nhãn khớp hoặc ghép lại | Nhân viên mở thẳng từng đơn |

### Trang 5 · Tồn kho cửa hàng

| Thông tin tối thiểu | Biểu đồ | Lý do chọn |
|---|---|---|
| Tồn đầu 4 219 275, nhận +33 584 377, bán −32 917 876, tồn cuối 4 885 776 chai; số cặp cần rà soát | **4 thẻ xếp theo phép cân đối** đầu + nhận − bán = cuối, thêm 1 thẻ cảnh báo | Người xem tự kiểm được phép cộng trừ |
| Nhận và bán theo tháng | **Cột ghép** dùng đúng màu mua/bán | Thấy tháng nào nhập nhiều hơn bán |
| Cửa hàng có giá trị tồn cuối lớn nhất, kèm % thay đổi | **Thanh ngang** | Bấm để lọc |
| Mặt hàng cần rà soát | **Bảng**: tồn đầu, nhận, bán, tồn cuối, tỷ lệ bán/nhận, cờ cân đối | Danh sách kiểm kê |

### Trang 6 · Kiểm chứng chất lượng dữ liệu

| Thông tin tối thiểu | Biểu đồ | Lý do chọn |
|---|---|---|
| Kiểm tra chéo: 22 đạt, 16 cảnh báo, 1 lỗi; 2 ngày thiếu dữ liệu; 0 mã tồn lệch | **Thẻ trạng thái** dùng màu xanh, vàng, đỏ | Cho biết dữ liệu có đủ sạch để dùng không |
| Lịch phủ dữ liệu 2024 | **Calendar heatmap**: ô đỏ là ngày không có dòng bán | Ngày thiếu dữ liệu hiện ngay trên lịch. Không vẽ những ngày này thành doanh thu 0 |
| Nhật ký kiểm tra | **Bảng**: tên kiểm tra, bảng, số dòng bị ảnh hưởng, tỷ lệ, cách xử lý | Dùng để truy vết |

**Quy tắc chung khi chọn biểu đồ**

- So sánh các hạng mục thì dùng **thanh hoặc cột**, đã sắp xếp. Xu hướng theo thời gian thì dùng **cột hoặc đường**. Phân phối thì dùng **histogram**. Quan hệ giữa hai số đo thì dùng **scatter**. Hai chiều phân loại thì dùng **ma trận nhiệt**. Mục cần xử lý thì dùng **bảng**.
- Không dùng biểu đồ tròn khi có hơn 3 phần. Không dùng 3D, gauge hay biểu đồ trang trí.
- Mỗi biểu đồ có tiêu đề, đơn vị (tr USD, chai, ngày, %) và nguồn mart. Thiếu dữ liệu thì hiện “—” kèm lý do.

## 4. Bảng màu

Bảng màu kế thừa palette của hình EDA (skill scientific-figure-making). Phông chữ là Arial.

| Vai trò | Màu | Dùng cho |
|---|---|---|
| Mua / nhập | `#0F4D92` xanh lam đậm | Tiền mua, số lượng nhận, PO |
| Bán / doanh thu | `#E07B39` cam đất | Doanh thu, số lượng bán |
| Chênh lệch, biên | `#42949E` xanh ngọc | Chênh lệch bán–mua, biên %, giá trị tồn |
| Rượu mạnh / rượu vang | `#3775BA` / `#9A4D8E` | Chỉ dùng khi tách theo nhóm hàng |
| Trạng thái | `#2E8B57` tốt · `#C99A06` cảnh báo · `#B64342` xấu | Luôn đi kèm chữ hoặc ký hiệu, không chỉ dựa vào màu |
| Nền | `#F3F5F8` trang · `#FFFFFF` thẻ · `#0D2B4E` thanh điều hướng | |

**Vì sao các màu này hài hòa**

- Xanh lam và cam là cặp màu bổ túc, nên hai đại lượng chính tách nhau rõ. Người mù màu đỏ–lục vẫn phân biệt được cặp này.
- Các màu còn lại là xanh ngọc và tím, độ bão hòa thấp hơn. Chúng làm màu phụ và không tranh chú ý với hai màu chính.
- Màu đỏ chỉ dùng cho trạng thái xấu, không dùng cho dữ liệu thường. Nhờ vậy cảnh báo luôn nổi bật.
