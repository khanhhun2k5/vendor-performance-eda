# E119 Quy tắc ghi đè và lưu lịch sử thuộc tính sản phẩm
- **Ghi đè (SCD loại 1)**: sửa chính tả/viết tắt không đổi nghĩa (vd 'Ultimte'→'Ultimate', 'Glass Pack'↔'VAP'), khoảng trắng, hoa thường. Không có ngày hiệu lực đáng tin → ghi đè, lưu giá trị cũ trong bảng ánh xạ.
- **Giữ lịch sử (SCD loại 2)**: đổi dung tích thực/số chai mỗi lốc (E112), đổi Classification (E117: 0 Brand), đổi NCC danh mục — vì làm thay đổi phép đo lít/thuế. Chỉ áp dụng khi có ngày hiệu lực; dữ liệu hiện chỉ có 2 ảnh + giao dịch ngày → khoảng hiệu lực suy từ ngày giao dịch đầu/cuối.
- Số Brand có >1 Description giữa 5 nguồn: 289. Xem `E119_brand_desc_variants.csv`.
