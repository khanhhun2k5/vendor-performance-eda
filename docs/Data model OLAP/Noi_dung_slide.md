# 09 · Data model OLAP

## Slide 18 · Bốn bảng fact trả lời bốn câu hỏi

| Fact | Một dòng biểu diễn | Thước đo | Số dòng |
|---|---|---|---:|
| Bán hàng | Tháng bán × cửa hàng × sản phẩm × NCC | Chai bán, doanh thu | 2.117.636 |
| Nhận hàng | Tháng nhận × cửa hàng × sản phẩm × NCC | Chai nhận, tiền mua | 1.177.294 |
| Tồn kho | Ảnh × cửa hàng × sản phẩm × NCC | Số dư, giá trị tồn | 431.018 |
| Đơn mua | Một PO qua 5 mốc ngày | Thời gian giao đủ, cước | 5.543 |

**Lời dẫn** · “Hai fact giao dịch đã được gộp tháng. Tồn kho là ảnh định kỳ. Đơn mua là ảnh tích lũy theo vòng đời, có ngày đặt, nhận đầu, nhận đủ, hóa đơn và thanh toán. Nối trực tiếp PO với các dòng bán có thể lặp cước.”

## Slide 19 · Ma trận bus xác định chiều nào lọc được fact nào

| Fact | Lịch | Cửa hàng | Sản phẩm | NCC | Ảnh tồn |
|---|---|:---:|:---:|:---:|:---:|
| Bán | Tháng bán | ✓ | ✓ | ✓ | — |
| Nhận | Tháng nhận | ✓ | ✓ | ✓ | — |
| Tồn | — | ✓ | ✓ | ✓ | ✓ |
| PO | Ngày đặt mặc định | — | — | ✓ | — |

**Hình** · [Sơ đồ mô hình của nhóm](../../vendor-performance-eda/docs/Data_Warehouse/Data_WareHouse_2024.png). Khi diễn giải bộ lọc, dùng [quan hệ TMDL thực tế](../../vendor-performance-eda/outputs/dashboard/powerbi/VPA_Dashboard.SemanticModel/definition/relationships.tmdl) làm chuẩn.

**Lời dẫn** · “Mô hình gồm nhiều hình sao dùng chung chiều. Có 14 quan hệ hoạt động và 3 quan hệ ngày PO dự phòng. DAX dùng `USERELATIONSHIP` để chuyển sang ngày nhận đủ, ngày hóa đơn hoặc ngày thanh toán. Ngày nhận lô đầu chỉ là thuộc tính của PO.”

## Slide 20 · Cùng một thao tác cộng có thể cho kết quả sai

| Loại chỉ số | Cách tính đúng | Ví dụ |
|---|---|---|
| Cộng được | Cộng doanh thu theo cửa hàng, tháng | Tháng 12 toàn chuỗi đạt 52,31 triệu USD |
| Bán cộng được | Cộng giữa cửa hàng ở cùng một ảnh | 4.885.776 chai tại 31/12 |
| Không cộng được | Tính tỷ lệ từ tổng tử và tổng mẫu | Biên bán–mua toàn năm 28,79% |

```dax
Doanh thu = SUM('Bán hàng'[Doanh thu (USD)])
Biên bán – mua = DIVIDE([Doanh thu] - [Tiền mua], [Doanh thu])
```

**Demo OLAP** · Chọn doanh thu → lọc năm 2024 (slice) → đi từ quý IV xuống tháng 12 (drill-down) → chọn cửa hàng 50 (dice) → đọc **2.692.333,45 USD**. Đổi hàng và cột để so các cửa hàng (pivot), trở về quý để tổng hợp (roll-up).

**Lời dẫn** · “Biên bán–mua dùng tiền mua phát sinh trong kỳ. Để tính biên lợi nhuận gộp kế toán cần giá vốn hàng đã bán. Lượng tồn tăng là một lý do hai đại lượng khác nhau.”

**Nguồn** · [DAX](../../vendor-performance-eda/outputs/dashboard/powerbi/VPA_Dashboard.SemanticModel/definition/tables/Chỉ%20số.tmdl) · [Cách tạo fact](../../vendor-performance-eda/outputs/dashboard/powerbi/build_powerbi.py) · [Ảnh pivot HTML](../../vendor-performance-eda/outputs/dashboard/olap/png/02_olap_pivot.png)
