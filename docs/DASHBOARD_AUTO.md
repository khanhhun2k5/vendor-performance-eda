# Dashboard Vendor Performance 2024

Mở **Vendor Performance 2024** trên Desktop hoặc truy cập [dashboard](http://127.0.0.1:8765/). Windows khởi động tiến trình nền khi người dùng đăng nhập. Shortcut mở cửa sổ ứng dụng Edge và khởi động dịch vụ nếu cần. Máy cần bật và có phiên đăng nhập. Dữ liệu nằm trên máy, không cần Power BI.

## Luồng dữ liệu

```mermaid
flowchart LR
    A[7 CSV trong data/raw] --> B[Kiểm tra nguồn và schema]
    B --> C[SQLite staging tạm]
    C --> D[SQL 01 đến 08]
    D --> E[Chiều dùng chung và data mart]
    E --> F[DuckDB dựng cube]
    B -->|Giao dịch chi tiết| F
    F --> G[Đối soát với kho]
    G -->|Đạt| H[Đổi current.json]
    G -->|Lỗi| I[Giữ bản trước và ghi log]
    H --> J[HTTP nội bộ]
    J --> K[OLAP và 7 chỉ số DAX]
```

**Đầu vào.** Thay các tệp trong `data/raw` theo đúng tiêu đề và thứ tự cột gốc. Sáu nguồn nghiệp vụ gồm sales, purchases, purchase_prices, begin_inventory, end_inventory và vendor_invoice. vendor_sales_summary là nguồn đối chiếu. Phạm vi hiện tại là năm 2024. Việc lấy CSV từ bên ngoài chưa có kết nối nguồn. Nên chuẩn bị cả lô ở nơi khác rồi thay vào cùng lúc. Các tệp độc lập chưa có mã lô chung để phát hiện thiếu thành viên của một đợt cập nhật.

**Nạp và kiểm tra.** Mỗi 30 giây ứng dụng kiểm tra kích thước, thời điểm sửa và mã tệp. Nếu thay đổi, ứng dụng kiểm tra lại sau 5 giây rồi nạp toàn bộ vào kho riêng. SQLite lưu staging tạm và tạo các bảng phân tích bằng SQL. DuckDB đọc giao dịch gốc cùng các chiều và mart từ kho. Trước khi công bố, pipeline kiểm tra SQLite, kỳ bán và nhận, tổng tiền bán, hai tổng theo ngày, tiền nhập, tồn đầu và cuối cùng số đơn mua. Nếu nguồn thay đổi trong lúc chạy hoặc kết quả sai, ứng dụng bỏ bản đang dựng và tự thử lại. Các cảnh báo nghiệp vụ có sẵn vẫn được giữ lại để phân tích.

| Fact | Một dòng đại diện cho |
|---|---|
| F_SALES và F_RECEIPT | Một tháng × cửa hàng × nhà cung cấp × nhóm hàng × phân khúc giá |
| F_INV | Cùng các chiều trên với thời điểm đầu hoặc cuối năm thay cho tháng. Không cộng tồn qua hai thời điểm |
| F_PO | Một đơn mua với các mốc đặt, nhận, hóa đơn và thanh toán |

Các bảng tổng hợp ngày theo cửa hàng hoặc nhà cung cấp phục vụ phân tích chuỗi thời gian. Xem thêm [thiết kế kho](KIEN_TRUC_KHO.md).

**Công bố.** `data/processed/dashboard/current.json` trỏ tới thư mục chứa `analytics.db` và `data.js` cùng phiên bản. Khi chuyển bản, dashboard tự tải lại trong khoảng 10 giây nếu cửa sổ đang hoạt động. Trang hiện tại giữ theo URL, lựa chọn tạm có thể đặt lại. Bản ngay trước đó được giữ để phục hồi. Kho gốc của notebook được giữ riêng.

**DAX.** [measures.dax](../outputs/dashboard/olap/measures.dax) khai báo doanh thu, lượng bán, thuế, giá bán bình quân, tiền nhập, lượng nhập và giá nhập bình quân. Bộ tính JavaScript cục bộ hỗ trợ từng dòng MEASURE trong DEFINE, SUM, DIVIDE và số nguyên dương. Mỗi ô đã được OLAP lọc và nhóm. Tiền gốc theo cent, các tổng tiền hiển thị theo nghìn USD, đơn giá theo USD. Chia cho 0 trả về giá trị trống. Không hỗ trợ CALCULATE, ngữ cảnh DAX tùy ý hoặc engine Microsoft Tabular.

## Vận hành

Bản công khai đặt tại [Cloudflare Pages](https://vendor-performance-2024.pages.dev/). Tiến trình đồng bộ chạy khi đăng nhập Windows và kiểm tra bản đã đối soát mỗi phút. Khi bản mới đã được công bố trên Cloudflare, trang đang mở tự tải lại trong lần kiểm tra tiếp theo. Khi máy nguồn tắt, khách vẫn xem được bản công khai gần nhất.

- Nhật ký đồng bộ nằm tại `data/processed/dashboard/pages.log`. Khi cần chạy thủ công, dùng `python -X utf8 publish-dashboard.py --cloudflare vendor-performance-2024` trên máy đã đăng nhập Wrangler vào tài khoản có quyền quản lý dự án.

- [Trạng thái](http://127.0.0.1:8765/status) hiển thị phase, mã phiên bản và giờ công bố. Khi thấy error, xem `data/processed/dashboard/pipeline.log`, sửa nguồn rồi chờ tự nạp. Nếu nguồn không đổi mà cần dựng mới, cập nhật thời điểm sửa của một CSV.
- Trên máy mới, cài Python và các gói trong requirements.txt, đặt bảy CSV vào data/raw, chạy `./install-dashboard.ps1` trong PowerShell rồi mở shortcut. Lần đầu dựng toàn bộ nếu chưa có phiên bản. Có thể chạy trực tiếp `python -X utf8 dashboard.py`. Gỡ hai shortcut bằng `./install-dashboard.ps1 -Remove`, đăng xuất để dừng tiến trình nền.
- Tùy chọn `python -X utf8 dashboard.py --seed` chỉ dành cho khởi tạo trước khi chạy dịch vụ với staging và analytics gốc đã kiểm chứng cùng nguồn. Lệnh kiểm tra tuổi tệp, sao lưu SQLite, dựng lại cube và đối soát. Thời điểm sửa và tổng đối chiếu không chứng minh được mọi dòng đều giống nhau.
- Kiểm thử bằng `python -m pytest tests -q` và `node --test outputs/dashboard/olap/tests/*.test.js`. Để so ảnh khi dữ liệu cùng bản tham chiếu, dùng Python có Playwright và Edge, chạy `python tests/compare_dashboard.py`. So 16 trang ở 1600×900 và 390×844, tắt GPU và LCD text để kết xuất nhất quán.

## ADR 01 — Dịch vụ cục bộ cho một người dùng Windows

Chọn Python, SQLite, DuckDB và giao diện OLAP hiện có vì kho, SQL và giao diện đã sẵn sàng. Dịch vụ chỉ lắng nghe trên 127.0.0.1, không có tài khoản hay phân quyền. Người dùng khác trên cùng máy có thể truy cập, nên chỉ chạy trên máy tin cậy. Giải pháp máy chủ tập trung với PostgreSQL và lớp xác thực phù hợp khi cần nhiều người hoặc cập nhật cả lúc máy cá nhân tắt, đổi lại cần vận hành máy chủ và chuyển đổi SQL.

Với khoảng 2 GB CSV, cần đủ đĩa cho staging, kho ứng viên, hai bản dữ liệu và các tệp tạm. Khi dữ liệu tăng gấp 10, đo thời gian nạp và RAM trước, ưu tiên phân vùng theo kỳ và cập nhật tăng dần. Muốn thêm năm phải mở rộng khóa thời gian và lịch ở cả kho lẫn giao diện.

Skill đã dùng: system-design, engineering-system-design, architecture, code-workflow, sql-queries, testing-strategy. Dùng Mermaid, kiểm thử trực tiếp và review độc lập cho các bước dự phòng.
