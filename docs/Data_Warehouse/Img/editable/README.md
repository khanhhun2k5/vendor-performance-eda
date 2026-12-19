# Chỉnh sơ đồ Pipeline và Warehouse

Mở `data-pipeline.html` hoặc `data-warehouse.html` bằng Chrome. Mỗi tệp chạy độc lập, kể cả khi ngoại tuyến.

- Chọn chữ để sửa nội dung, cỡ và màu. Kéo từng đối tượng hoặc dùng phím mũi tên để di chuyển. Chữ không tự xuống dòng. Dùng **Nhân đôi** để thêm một dòng rồi kéo đến vị trí mới.
- Chọn **Lưu bản HTML** trước khi đóng để tải bản có thể chỉnh tiếp. Thao tác trong trình duyệt không tự ghi vào mã nguồn.
- Dùng **Xuất SVG** để lưu hình vector kèm biểu tượng, **PNG ×3** để chèn vào slide hoặc **In / PDF** để lưu PDF.

## Chỉnh bằng mã

Sửa tệp `.svg` cùng tên trong thư mục này. Giữ ba tệp PNG bên cạnh mã SVG. Mỗi thẻ `text` là một dòng, `rect` là khung, `use` đặt biểu tượng. Giá trị `x` tăng về bên phải, `y` tăng xuống dưới. Đổi `fill` cho màu nền hoặc chữ, `stroke` cho màu viền và `font-size` cho cỡ chữ.

Ví dụ cho một dòng chữ mới trước thẻ đóng `</svg>`

```xml
<text x="52" y="570" font-size="16" fill="#17223c">Ghi chú</text>
```

Sau khi sửa mã SVG hoặc giao diện trong `editor.html.in`, chạy trong thư mục này

```sh
python3 build.py
```

Lệnh chỉ dùng thư viện chuẩn Python và ghi lại hai tệp HTML cùng tên. Hãy giữ bản đã chỉnh tay dưới tên khác. Các bản gốc trong thư mục cha vẫn được giữ nguyên.
