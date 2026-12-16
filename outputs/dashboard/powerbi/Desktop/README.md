# Vendor Performance 2024

Mở **Vendor.pbip** trong Power BI Desktop. Trang đầu **HTML · Tổng quan** chạy dashboard tương tác. 32 trang ban đầu được giữ lại với cùng mã trang. 16 trang “Gốc” cũ đã được thay bằng 16 trang HTML, 16 trang Power BI còn lại vẫn chỉnh sửa được từng biểu đồ.

## Sử dụng dashboard HTML

Dùng các nút trong thanh xanh của dashboard để chuyển mục và giữ bộ lọc trong cùng phiên. Bấm trực tiếp vào biểu đồ để lọc, rê chuột để xem chi tiết, chọn ⓘ để xem cách tính. Biểu thức toán được kết xuất bằng KaTeX. Chọn mục Tối ưu đặt hàng để thử thay đổi chi phí, hệ số lưu kho và mức phục vụ. Chọn Khám phá OLAP để thay đổi chiều hoặc hoán đổi hàng và cột.

Chọn một tab HTML ở cạnh dưới cửa sổ Power BI để mở thẳng mục đó với trạng thái ban đầu. Các tab Power BI là các phiên visual độc lập. Để dùng phím tắt trong dashboard, trước tiên bấm vào trong visual. Power BI có thể giữ một số phím tắt và giới hạn lưu cài đặt. Việc xuất CSV tùy thuộc quyền ExportContent của Desktop. Nếu Desktop từ chối yêu cầu xuất, visual có thể hiện vùng văn bản để sao chép CSV. Liên kết chia sẻ dẫn đến URL đã cấu hình trong bản web.

## Chỉnh sửa

- Chọn visual trên trang HTML, mở **Format visual → Dashboard → Giao diện** để sửa tên báo cáo, font, màu thanh trên ở dạng HEX và màn hình khởi động. Font mặc định là Be Vietnam Pro. Thay đổi áp dụng cho visual đang chọn. Màn hình khởi động có hiệu lực khi nạp lại visual.
- Các mã màn hình theo thứ tự là `overview`, `trend`, `ts`, `season`, `fc`, `ano`, `geo`, `olap`, `recv`, `stock`, `alert`, `eoq`, `disc`, `cap`, `risk`, `dyn`.
- Muốn sửa trường hoặc kiểu của từng biểu đồ Power BI, chọn một trong 16 tab cuối, rồi dùng **Build visual** hoặc **Format visual**. Measure DAX nằm trong Sales. Các trang này có một số bảng tính sẵn. Mọi thuật toán JavaScript gốc chạy trong nhóm trang HTML.
- Trong nhóm HTML, cả màn hình là một custom visual. Biểu đồ con được vẽ bằng mã SVG của dashboard. Muốn sửa chi tiết, chỉnh mã nguồn trong `../../olap` rồi chạy lệnh cập nhật bên dưới. Lớp tích hợp Power BI nằm trong `../Interactive/visual.ts`.

## Nguồn và cập nhật

Visual HTML đóng gói dữ liệu từ `../../olap/data.js`, font, KaTeX và mã dashboard để chạy tại máy. Trường Sales.Doanh thu liên kết visual với báo cáo. Sửa DAX, lọc ở ngăn Filters bên ngoài hoặc Refresh mô hình không tính lại dữ liệu nhúng của visual HTML. Dùng bộ lọc bên trong dashboard.

Để đóng gói lại phần HTML sau khi sửa nguồn, lưu và đóng Vendor.pbip. Từ thư mục Desktop chạy lệnh sau bằng PowerShell. Cần Node.js, npm, Python, Playwright, Pillow và Edge. Script biên dịch, so sánh với bản gốc và cập nhật 16 trang HTML hiện có.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ..\Interactive\rebuild.ps1
```

Nếu chỉ cần kiểm tra báo cáo, chạy `python validate.py`. Nếu máy thiếu cache của mô hình Power BI, dùng `Open.cmd` để nạp lại 54 bảng. Để kiểm tra DAX trên phiên Desktop đang mở, chạy `check.ps1 -Port PORT` với số cổng mà Open.cmd in ra.
