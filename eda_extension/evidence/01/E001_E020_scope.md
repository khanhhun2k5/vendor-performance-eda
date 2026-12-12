# Nhóm 01 · Phạm vi và quyết định kinh doanh

Nguồn: 7 CSV `data/raw/` (chỉ đọc). Số đo trong tệp này sinh bởi `groups/g01.py`, truy vấn ở `queries.sql`.

## E001 Quyết định chọn NCC
Quyết định: **NCC nào cần rà soát** (đàm phán giá, điều kiện giao, thay thế). Ba tiêu chí:
1. Chi tiêu = ΣDollars mua (USD) trên 2024 theo ReceivingDate.
2. Tốc độ giao = p50 số ngày từ PODate tới ngày nhận cuối quan sát của PO (không có ngày cam kết, xem E017).
3. Độ phủ sản phẩm = số Brand và số Store nhận hàng của NCC.
Bảng đo thử: `E001_vendor_3criteria.csv` (126 NCC).

## E004 Quyết định nhạy với cách phân bổ cước
1. Xếp hạng chi phí nhập theo Brand/SKU (đổi trọng số Dollars ↔ Quantity) → đo ở E192.
2. Biên sau cước theo Store (hóa đơn thiếu Store, mọi phân bổ là giả định) → E191.
3. Xếp hạng cước/100 USD theo NCC khi còn hóa đơn chưa phân giải → E335.
4. Chi phí nhập/đơn vị dùng cho định giá tồn (vốn hóa cước hay không) → E292.
Nguồn cước duy nhất: `vendor_invoice.Freight` (5 543 hóa đơn, 1,640,474.69 USD).

## E006 Luồng chứng từ mua
```
PODate ──(lead)──► ReceivingDate (1..n đợt / PO, mỗi đợt có Store) ──► InvoiceDate ──(pay_days)──► PayDate
 purchases, vendor_invoice   purchases               purchases, vendor_invoice   purchases, vendor_invoice
```
Vi phạm thứ tự đếm được: 0 (xem `E006_flow_order_check.csv`).

## E007 Luồng tồn
```
onHand(2024-01-01) + Σ nhận (purchases.Quantity) − Σ bán (sales.SalesQuantity) [± sự kiện KHÔNG quan sát] = onHand(2024-12-31)
```
Không quan sát được: điều chuyển giữa Store, trả hàng NCC, hao hụt/vỡ/mất, kiểm kê điều chỉnh, hàng tặng xuất kho. Mọi phần dư của phương trình cân đối là tổng các sự kiện này + lỗi dữ liệu, không tách được.

## E012 Số dư tồn
onHand là số đo **bán cộng**: cộng theo Store/Brand tại cùng ngày chụp; theo thời gian lấy giá trị ảnh cuối cùng trong kỳ lọc (LAST), hoặc bình quân theo ngày (E273). Không SUM hai ảnh.

## E016–E018 Giới hạn
- E016: `sales` là tổng theo ngày × Store × Brand, không có mã hóa đơn → không phân tích giỏ; chỉ đồng xuất hiện cùng Store-ngày.
- E017: không có ngày hẹn giao → không đo "đúng hẹn"; dùng ngưỡng nội bộ thử nghiệm (E333).
- E018: cần bổ sung: mã/lý do khuyến mãi, cờ hàng tặng (free goods), nhật ký sửa giá, giá niêm yết hiệu lực theo ngày.

## E020 Ba câu hỏi ưu tiên
| cau_hoi                                            | bang_ket_qua                          | dieu_kien_bac_bo                                                 |
|:---------------------------------------------------|:--------------------------------------|:-----------------------------------------------------------------|
| Q1 NCC nào cần rà soát (chi tiêu, tốc độ, độ phủ)? | evidence/17/E340_vendor_scorecard.csv | bác bỏ nếu thứ hạng top-10 dịch >3 bậc khi bỏ PO lớn nhất (E339) |
| Q3 Tin chỉ tiêu chi phí (cước, KPI nguồn) đến đâu? | evidence/16/E320_kpi_field_diff.csv   | bác bỏ nếu tái lập KPI nguồn lệch >0,01 USD ở >1% cặp (E320)     |
| Q2 Giữ bao nhiêu tồn: SKU nào vốn đọng / sắp hết?  | evidence/15/E300_review_rank.csv      | bác bỏ nếu danh sách không ổn định qua ≥2/3 kịch bản giá (E300)  |
