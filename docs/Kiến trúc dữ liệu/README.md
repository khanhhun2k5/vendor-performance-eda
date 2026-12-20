[Mục lục tài liệu](../README.md) · [Sơ đồ tổng quan](../data-warehouse.html)

# Kiến trúc quản trị tồn kho chuỗi bán lẻ đồ uống

**Quyết định thiết kế v0.2 · KT-001–102.** Dữ liệu vận hành (OLTP) được tái dựng từ tệp xuất của thu mua, kho, điểm bán và công nợ. Hệ phân tích (OLAP) đọc bản chụp theo lô để so sánh các kỳ, không sửa chứng từ. Tác nhân nhập liệu và hệ thống ERP/POS trong PDF trang 31 là bối cảnh mô phỏng.

Tài liệu lưu phương án v0.2 và đối chiếu với bản thực hành SQLite ở thời điểm thiết kế. Xem [hướng dẫn dựng kho](../../README.md#dựng-và-kiểm-tra-kho-dữ-liệu) để chạy pipeline hiện tại và [hồ sơ tái cấu trúc](../Tái%20cấu%20trúc%20hệ%20thống/README.md) để tra các thay đổi sau đó.

## Sơ đồ kiến trúc đề xuất v0.2

![Năm khối chức năng trên ba tầng kỹ thuật của thiết kế v0.2](kien-truc-de-xuat.svg)

[PDF vector](kien-truc-de-xuat.pdf) · [PNG cho slide](kien-truc-de-xuat.png) · [SVG](kien-truc-de-xuat.svg) · [Hình tham chiếu ban đầu](../assets/luong.svg)


Các khối màu là trách nhiệm xử lý. Mũi tên chỉ hướng chuyển giao dữ liệu đã kiểm định. DQ là kiểm soát chất lượng. Năm khối chức năng triển khai trên ba tầng kỹ thuật gồm lưu trữ và xử lý, mô hình ngữ nghĩa Power BI, giao diện báo cáo. Việc tách riêng ngữ nghĩa giúp các trang dùng chung định nghĩa chỉ số.

| Đặc điểm | OLTP bán lẻ | OLAP trong dự án |
|---|---|---|
| Ghi nhận | Từng lần bán, nhận và lập hóa đơn | Lô bất biến, có phiên bản |
| Truy vấn | Tra cứu chứng từ, cập nhật giao dịch | Tổng hợp nhiều kỳ theo cửa hàng, SKU và nhà cung cấp |

## Đối chiếu với bản đã chạy trên SQLite

![Luồng đã chạy đến kiểm tra OLAP và phương án nhập CSV vào Power BI](kien-truc-hien-trang.svg)

[PDF vector](kien-truc-hien-trang.pdf) · [PNG cho slide](kien-truc-hien-trang.png) · [SVG](kien-truc-hien-trang.svg)

[Luồng chạy lại từ CSV](../Chay_lai_tu_Raw.md) [tạo năm chiều](../../sql/dimension/build.py) trong `dimension.db`. [Mã OLAP](../Data%20model%20OLAP/Mo_hinh.sql) tra khóa từ hai cơ sở dữ liệu SQLite và tạo bốn view tạm. Khóa PO kỹ thuật −1 giữ 1.139 hóa đơn chờ xác minh trong tổng cước. [Kết quả kiểm tra](../Data%20model%20OLAP/Ket_qua_kiem_tra.txt) ghi số dòng, tổng tiền và lỗi khóa.

| Điểm phân biệt | Thiết kế v0.2 theo A1–A7 | Hiện trạng và phương án bàn giao |
|---|---|---|
| Đầu đơn và tồn | Chiều mốc tồn, Fact đơn mua, bảng kiểm toán hóa đơn | Chiều đầu đơn, Fact hóa đơn, mốc tồn nằm trong Fact tồn |
| Lưu trữ | 12 Parquet có phiên bản, cần lưu và kiểm định cả bộ | View tạm tiết kiệm dung lượng nhưng phải xuất trong phiên đang mở |
| BI | Bốn mart logic và năm trang theo [đặc tả BI](../Đặc%20tả%20BI,%20OLAP%20và%20Dashboard/README.md) | Chín CSV tùy chọn và bốn chủ đề theo [khảo sát Phần I](../Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf). Chưa phát hành Power BI |

Hai hình dùng số liệu cố định của bộ 2024. Để xuất lại PDF, SVG và PNG 300 dpi, chạy `python3 ve_kien_truc.py` với Matplotlib trong thư mục này. [Mã vẽ](ve_kien_truc.py) không đọc dữ liệu cấp dòng.

## Đối chiếu Bài 4, slide 16, 24–25

| Lớp trong bài giảng | Thành phần Kimball và vị trí đề xuất | Hợp đồng đầu ra |
|---|---|---|
| Layer 1 · Nguồn | Tệp vận hành tại data/raw, chỉ đọc | 6 CSV nghiệp vụ và 1 tệp đối chứng. inventory.db chỉ dùng kiểm tra bản sao |
| Layer 2 · ODS, Stage | Python và SQLite trong data/interim/{run_id} | staging.db giữ từng dòng. analytics.db lưu ánh xạ, tổng kiểm và kết quả ghép. Không cần ODS độc lập vì không có tác nghiệp trực tuyến |
| Layer 3 · Warehouse | DuckDB dựng vùng trình bày tại data/processed/{run_id} | 12 Parquet cùng phiên bản. Kho hướng chủ đề, tích hợp theo chiều chuẩn, giữ các vai trò ngày và bất biến theo lô |
| Layer 4 · Marts và BI | Bốn góc nhìn phụ thuộc kho, Power Query và mô hình Power BI tại dashboard | D1–D5. Bản công khai nếu có chỉ đọc data/processed/public sau duyệt |

Mã lớp raw, stg, dw, mart tương ứng nguồn, vùng đệm, kho và góc nhìn. Tách notebooks cho khám phá, src cho xử lý, test cho kiểm định, report cho bằng chứng. Không cho báo cáo truy cập raw. Khóa lô và danh mục tệp phải đồng nhất trước khi chuyển sang bản mới.

![Sáu bước pipeline](../assets/pipeline.svg)

## Hồ sơ quyết định kiến trúc (ADR)

Trạng thái A1–A7 là đề xuất chờ duyệt.

| Mã và bối cảnh | Lựa chọn | Hệ quả và phương án đã cân nhắc |
|---|---|---|
| A1 · Nhiều quy trình chia sẻ cửa hàng, SKU | Kimball với ma trận bus, mỗi quy trình khai báo mức chi tiết | Inmon chuẩn hóa tốt khi tích hợp nhiều hệ nguồn nhưng cần thêm tầng chuyển sang báo cáo. Mart độc lập triển khai nhanh nhưng dễ sai khác mã và cước |
| A2 · Bản nguồn tĩnh | ETL theo lô, chuẩn hóa trước nạp kho. Tách phần SQL sau nạp staging | Có thể chạy lại từ CSV. Chưa có luồng thay đổi để cần xử lý thời gian thực. T+1 theo PDF tr.26 là mục tiêu tương lai |
| A3 · Hai ảnh mô tả SQLite và DuckDB | Python ghi SQLite. DuckDB đọc dữ liệu staging đã duyệt cùng kết quả analytics của chính lô đó, xuất Parquet | Tránh đọc lại CSV có thể đã đổi. SQLite thêm dung lượng và thời gian ghi, đổi lấy khả năng truy vết. Không coi tổng trong analytics là giao dịch mới |
| A4 · Ảnh dùng đơn mua, PDF tr.37 dùng hóa đơn | Giữ fact_don_mua theo nhà cung cấp và PO. audit_hoa_don giữ đầy đủ nghiệp vụ hóa đơn | Có hai phép đo cước khác phạm vi. Không phân bổ phí tùy ý cho SKU. dim_anh_ton theo ảnh thay cho chiều đầu đơn, thuộc tính đơn đặt tại fact_don_mua |
| A5 · Một mô hình cho năm trang | Import Parquet qua Power Query. Dùng nhóm measure (phép đo) theo bốn mart | Không cần máy chủ DirectQuery. Đo dung lượng PBIX, bộ nhớ và độ trễ làm mới trước phát hành |
| A6 · Khóa ghép chứa City | Đối soát theo Store × Brand đã kiểm duy nhất tại mốc, giữ InventoryId thô | Khôi phục đối chiếu tại cửa hàng 46. Kiểm tra lại khi cửa hàng đổi mã hoặc tái sử dụng mã |
| A7 · Giá và ngày | Tiền cent nguyên ở SQLite, thập phân chính xác trong kho. Ngày ISO, khóa ngày YYYYMMDD | Phải kiểm số lẻ trước quy đổi. Tránh sai số khi ghép tiền hoặc so tổng bằng số thực |

## Bốn mart logic và đường đi của số liệu

| Mart | Nguồn chuẩn | Phép đo → nơi dùng |
|---|---|---|
| Bán hàng | sales → fact_ban_hang | SalesDollars, SalesQuantity, ExciseTax → D1, D2 |
| Mua hàng | purchases → fact_nhan_hang và fact_don_mua, vendor_invoice → audit_hoa_don | Tiền nhận, thời gian theo đơn, phí AP theo hóa đơn → D3 |
| Tồn kho | begin_inventory, end_inventory → fact_ton_kho, audit_ton | Số dư một mốc, vị trí bằng 0 và cầu đối soát → D4 |
| Nhà cung cấp | dim_ncc lọc độc lập bán, nhận, đơn và hóa đơn | Tỷ trọng mua, bán và phí theo cùng nhà cung cấp → D1–D3 |

Các tổng SQLite chỉ dùng kiểm độc lập. Trong BI, tính từng đại lượng tại đúng bảng rồi kết hợp ở chiều chung. D5 đọc audit_dq, siêu dữ liệu quan hệ và trạng thái đối chiếu. Mỗi phép đo phải tra được nguồn, trường, ngày lọc, công thức, chủ nghiệp vụ và quy tắc loại trừ.

## Mục tiêu phi chức năng và rủi ro

Mục tiêu thử nghiệm đề xuất trên cùng máy, cùng tệp và cùng cấu hình, chưa phải kết quả đo. ETL toàn bộ ≤ 30 phút, làm mới Import ≤ 10 phút, p95 mở trang ≤ 5 giây qua 20 lượt mỗi trang. Ghi cấu hình CPU, RAM, đĩa, phiên bản và thời điểm. Đo lần lạnh riêng. Khi vượt mục tiêu, xác định bước chậm trước khi giảm chi tiết.

Dự toán sơ bộ theo 1,86 GiB CSV trong PDF trang 23. Dành 2 GiB cho CSV, thêm dung lượng thực của inventory.db, 6 GiB cho hai SQLite và chỉ mục, 2 GiB cho một bộ Parquet, 4 GiB tạm. Giữ thêm một bản trước. Đây là ngân sách thử, cần so với kích thước thật. Một phần 200.000 dòng sales chiếm xấp xỉ 24 MiB văn bản trung bình. Dự trù gấp 5 lần cho dữ liệu giải mã của phần đó, cộng riêng bộ nhớ phép nối và Power BI. Theo dõi RAM đỉnh, giảm phần đọc khi thiếu bộ nhớ.

Bản nội bộ chứa chứng từ. Approval là trường hạn chế, chỉ xuất cờ đã ẩn danh nếu được duyệt. Kho công khai chỉ chứa tổng được phép công bố. Lỗi lộ cột, sai khóa, thiếu tệp hoặc trộn lô đều chặn phát hành. [Quy trình khôi phục](../Triển%20khai%20và%20vận%20hành/README.md) quy định cách quay lại bản tốt.

## Phạm vi thư mục và phân loại trường

A3 lấy CSV làm nguồn chuẩn khi khác inventory.db. Lưu chênh lệch để điều tra, không trộn hai bản. [Ma trận bus](../Mô%20hình%20chiều/README.md) là cơ sở xác định các chiều mà mỗi mart được phép dùng.

| Thành phần | Thư mục | Giới hạn |
|---|---|---|
| Nguồn, trung gian, đầu ra | data/raw, data/interim, data/processed | Nguồn chỉ đọc, vùng còn lại phân theo run_id |
| Thiết kế và truy vết | docs, graphify-out | Không chứa thông tin xác thực |
| Phân tích và xử lý | notebooks, src | Notebook chỉ đọc nguồn, xuất thử ngoài processed |
| Kiểm thử và bằng chứng | test, report | Tách khỏi bản công khai |
| Mô hình báo cáo | dashboard | Chỉ nhập bộ tệp đã duyệt |
| Công khai có điều kiện | data/processed/public | Loại Approval, cờ duyệt, mã chứng từ, tên nhà cung cấp, giá hợp đồng, giá vốn và dữ liệu cấp dòng. Chỉ giữ tổng đã được chủ dữ liệu cho phép |
