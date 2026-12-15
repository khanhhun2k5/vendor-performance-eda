# VPA 2024 · Dashboard OLAP
Giải nén toàn bộ thư mục, sau đó mở VPA_Dashboard_HTML.pbip trong Power BI Desktop. Giữ hai thư mục .Report và .SemanticModel cạnh tệp .pbip. Visual đã được nhúng sẵn. Tệp .pbiviz đi kèm dành cho trường hợp cần nhập riêng.

Trong trang báo cáo, dùng menu bên trái để chuyển giữa Tổng quan, Xu hướng, Khám phá OLAP, Vận hành và Bản đồ cửa hàng. Chọn chế độ vừa trang (Fit to page) để thấy trọn khung 1440 × 900.

Dữ liệu là bản chụp từ olap/data.js. Các bộ lọc và biểu đồ chạy trong một custom visual, độc lập với slicer và Refresh của Power BI. Việc hiển thị custom visual và xuất CSV phụ thuộc quyền trong Power BI. Dữ liệu nằm trong gói, nên chỉ chia sẻ cho người được phép đọc dữ liệu.

Muốn lưu thành .pbix, dùng File → Save As trong Power BI Desktop. Để cập nhật từ HTML, đóng dự án rồi chạy từ thư mục outputs/dashboard/powerbi với Python và Node.js đã cài đặt.

    python build_html_powerbi.py --out olap_current

Lệnh này tạo lại báo cáo từ mã nguồn. Sao lưu chỉnh sửa thủ công trước khi chạy lại.

Trong thư mục mã nguồn, sau khi build, chạy python verify_olap_powerbi.py để so ảnh và tạo ZIP. Cần Microsoft Edge và hai gói Python playwright, Pillow.
