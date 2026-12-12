# E260 Kết luận về tuyên bố "tồn kho cân tuyệt đối" (từ điển §4)

- Phương trình toàn chuỗi (E258): 4 219 275 + 33 584 377 − 32 917 876 − 4 885 776 = **0**.
- Mã đủ hai ảnh (E247): 174 976 mã, phần dư ≠ 0 ở **0** mã.
- Mã thiếu ≥1 ảnh: chỉ cân khi **giả định** ảnh thiếu = 0 (E248, E249); 101 413 mã thuộc diện này. Đây là giả định, không phải quan sát.
- Tổng theo InventoryId: 276 389/276 389 mã cân với giả định trên; lệch: 0.
- Theo Store×Brand (gộp hai dạng mã của Store 46/81, E257): lệch 0.
- Quy ước biên khớp dữ liệu: C0: ảnh đầu trước mọi GD 01/01, ảnh cuối sau mọi GD 31/12 (E253–E254).

**Kết luận**: tuyên bố đúng **trong phạm vi**: (1) mã đủ hai ảnh, (2) mã thiếu ảnh chỉ khi chấp nhận ảnh thiếu = 0, (3) quy ước ảnh đầu trước GD 01/01 và ảnh cuối sau GD 31/12.
Ngoại lệ còn lại: xem bảng E247/E248/E249 (rỗng nếu không có). Không có sự kiện điều chuyển/hao hụt trong dữ liệu (E007), nên phần dư = 0 không chứng minh không có hao hụt — chỉ chứng minh dữ liệu được sinh nhất quán.
