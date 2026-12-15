# VPA Dashboard OLAP trong Power BI

Mở [VPA_Dashboard_HTML.pbip](html/VPA_Dashboard_HTML.pbip) bằng Power BI Desktop. Dùng menu bên trái trong báo cáo để chuyển giữa năm màn hình. Dự án dùng khung 1440 × 900 như ảnh tham chiếu của dashboard HTML.

Báo cáo chạy giao diện và bộ máy OLAP từ [dashboard HTML tương tác](../olap/index.html) trong một custom visual, tức một thành phần hiển thị tự viết cho Power BI. Các biểu đồ, thẻ KPI, bảng và bộ lọc dùng chung dữ liệu 2024 đóng gói trong visual. Vì giao diện nằm trong một visual, việc sửa từng biểu đồ được thực hiện ở mã nguồn OLAP. Khi dữ liệu thay đổi, tạo lại `olap/data.js` và sinh lại dự án. Nút CSV dùng quyền tải tệp của custom visual trong Power BI. [Tài liệu Microsoft về xuất tệp](https://learn.microsoft.com/en-us/power-bi/developer/visuals/file-download-api)

## Sinh lại dự án

Cần Python 3.10 trở lên và Node.js 20 trở lên kèm npm. Chạy từ thư mục gốc của repo.

```powershell
python outputs/dashboard/powerbi/build_html_powerbi.py
```

Lệnh tạo dự án PBIP và gói [VPA_Dashboard_HTML.pbiviz](html/VPA_Dashboard_HTML.pbiviz) từ nguồn HTML, CSS, JavaScript và dữ liệu OLAP. Lần chạy đầu cài công cụ vào thư mục tạm. Có thể thêm `--out <thư-mục-mới>` để thử bản sinh mới trong một thư mục khác.
