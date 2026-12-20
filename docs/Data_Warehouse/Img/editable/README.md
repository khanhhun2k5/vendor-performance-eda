# Chỉnh sửa sơ đồ kho dữ liệu trong trình duyệt

Mở [sơ đồ pipeline](data-pipeline.html) hoặc [sơ đồ kho dữ liệu](data-warehouse.html) bằng Chrome. Mỗi tệp chạy độc lập khi ngoại tuyến. Các bản SVG, PNG và PDF gốc nằm trong [thư mục sơ đồ](../README.md).

- Chọn chữ để sửa nội dung, cỡ và màu. Kéo từng đối tượng hoặc dùng phím mũi tên để di chuyển. Chữ không tự xuống dòng. Dùng **Nhân đôi** để thêm một dòng rồi kéo đến vị trí mới.
- Chọn **Lưu bản HTML** trước khi đóng để tải xuống bản có thể mở và chỉnh tiếp.
- Dùng **Xuất SVG** để lưu hình vector kèm biểu tượng, **PNG ×3** để chèn vào slide hoặc **In / PDF** để lưu PDF.

## Sửa SVG và dựng lại trình chỉnh sửa

Sửa [data-pipeline.svg](data-pipeline.svg) hoặc [data-warehouse.svg](data-warehouse.svg). Đặt các biểu tượng PNG cạnh SVG để script nhúng ảnh. Thẻ `text` chứa một dòng chữ, `rect` tạo khung và `use` đặt biểu tượng. Tọa độ `x` tăng về bên phải và `y` tăng xuống dưới.

Ví dụ cho một dòng chữ mới trước thẻ đóng `</svg>`

```xml
<text x="52" y="570" font-size="16" fill="#17223c">Ghi chú</text>
```

Sau khi sửa mã SVG hoặc giao diện trong `editor.html.in`, chạy trong thư mục này

```sh
python3 build.py
```

Lệnh dùng thư viện chuẩn Python và ghi lại hai tệp HTML trong thư mục này. Lưu bản đã chỉnh tay dưới tên khác trước khi dựng lại.
