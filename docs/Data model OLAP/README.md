# Thực hành OLAP cho chuỗi bán lẻ đồ uống năm 2024

**Mục tiêu thực hành** là dựng mô hình phân tích từ 5 chiều đã có và 4 nguồn nghiệp vụ, sau đó trả lời hai câu hỏi trên Power BI.

- Cửa hàng nào bán được bao nhiêu theo tháng, nhóm sản phẩm và nhà cung cấp?
- Tồn cuối năm có khớp với tồn đầu năm cộng nhập trừ bán không?

Hướng dẫn đi theo mô hình chi tiết trong [bàn giao Dimension](../Dimension/Tong_hop_Dimension.md). Bước 1–4 chạy được bằng SQLite CLI. Bước 5–7 dùng Power BI Desktop trên Windows. Nếu đang dùng macOS, có thể hoàn thành phần SQLite và chuyển các CSV sang máy chạy Power BI.

## Bước 1. Chuẩn bị đầu vào

Mở Terminal tại thư mục **BTL**, nơi có cả `src` và `vendor-performance-eda`. Kiểm tra ba đầu vào sau.

| Đầu vào | Việc cần làm |
|---|---|
| [staging.db](../../vendor-performance-eda/outputs/sqlite_dq/staging.db) | Lấy bốn view `ban_sach`, `nhap_sach`, `ton_sach`, `ap`. Không dùng bảng tổng hợp cũ vì bị lặp cước. |
| [dimension.db](../../vendor-performance-eda/outputs/dimension/dimension.db) | Tra khóa kho của ngày, cửa hàng, SKU, nhà cung cấp (NCC) và đơn mua (PO). |
| [validation_report.csv](../../vendor-performance-eda/outputs/dimension/validation_report.csv) | Kiểm tra mọi dòng đều PASS. Sử dụng đúng bộ CSV chiều được xuất cùng phiên bản DB. |

**Kết quả mong đợi** là một mô hình gồm nhiều hình sao dùng chung các chiều. Ví dụ, lọc cửa hàng 1 trên chiều cửa hàng sẽ lọc đồng thời bán, nhập và tồn. Hóa đơn không có trường cửa hàng nên không thể suy ra cước của riêng cửa hàng 1.

## Bước 2. Chốt mức chi tiết và các quan hệ

Đọc mỗi hàng dưới đây như định nghĩa một dòng Fact. Bộ trường trong cột thứ hai là khóa nghiệp vụ dùng để rà trùng. Giữ chi tiết ngày và từng đợt nhận để có thể phân tích cả tháng lẫn ngày.

| Fact | Một dòng tương ứng với | Số đo chính |
|---|---|---|
| `fact_sales_daily` | Ngày bán × cửa hàng × SKU | units_sold, sales_cent, tax_cent |
| `fact_purchase_receipt` | PO × ngày nhận × cửa hàng × SKU | units_received, purchase_cent, unit_price_cent |
| `fact_inventory_snapshot` | Ngày chốt × cửa hàng × SKU | on_hand tại DAU hoặc CUOI |
| `fact_ap_invoice` | Một hóa đơn nguồn, định danh bằng invoice_po trong bộ 2024 | units_invoiced, invoice_cent, freight_cent |

### Ma trận kết nối dùng cho cả SQL và Power BI

Mỗi ô ghi tên khóa ngoại trên Fact. Các cột tiêu đề ghi khóa phía chiều. Dấu — nghĩa là không tạo quan hệ. Với ngày, khóa đầu tiên trong ô là quan hệ hoạt động mặc định, các khóa sau là quan hệ không hoạt động.

| Fact | dim_date.date_key | dim_store.store_key | dim_brand_product.product_key | dim_vendor.vendor_key | dim_po_header.po_key |
|---|---|---|---|---|---|
| Bán | sales_date_key | store_key | product_key | vendor_key | — |
| Nhập | receipt_date_key, order_date_key | store_key | product_key | vendor_key | po_key |
| Tồn | snapshot_date_key | store_key | product_key | catalog_vendor_key | — |
| Hóa đơn | invoice_date_key, order_date_key, pay_date_key | — | — | vendor_key | po_key |

**Quy tắc tra khóa**

- Tra SKU bằng Brand. Với bán và nhập, tra NCC bằng VendorNumber của chính giao dịch. Tồn chỉ có NCC suy từ danh mục. Khi cân đối kho, bỏ bộ lọc NCC để tránh sai lệch do đổi nhà cung cấp.
- Nhập dùng PONumber, còn hóa đơn dùng `ap.po_nhap` để tra `dim_po_header.po`. Chỉ gán −1 cho hóa đơn chưa ghép. Giữ `invoice_po` để phân biệt 1.139 hóa đơn có chung khóa −1.
- Đổi số tiền bán và mua từ USD sang cent bằng cách làm tròn từng dòng sau khi nhân 100. Hóa đơn ở staging đã dùng cent. Cộng tiền theo cent và chỉ chia 100 khi hiển thị. Không cộng đơn giá hoặc cộng tiền nhập với tiền hóa đơn để tính tổng mua.

## Bước 3. Dựng thử và kiểm tra bằng SQLite

[Tệp Mo_hinh.sql](Mo_hinh.sql) mở hai DB ở chế độ chỉ đọc, dùng LEFT JOIN để giữ dòng có khóa lỗi và tạo bốn view tạm. [Tệp Kiem_tra.sql](Kiem_tra.sql) đếm dòng, kiểm tra khóa thiếu và tính tổng trên chính các view đó. Chạy cả hai trong **cùng một phiên**.

```sh
sqlite3 :memory: <<'SQL'
.read "src/Data model OLAP/Mo_hinh.sql"
.read "src/Data model OLAP/Kiem_tra.sql"
SQL
```

Các view chỉ tồn tại đến khi đóng phiên. Lệnh này chưa tạo tệp kho hay báo cáo Power BI. Có thể chạy lại độc lập. Truy vấn bán hàng đọc hơn 12 triệu dòng nên sẽ lâu hơn truy vấn tồn kho.

### Kết quả đã kiểm tra trên dữ liệu dự án

| Phạm vi | Số dòng | Số lượng (chai) | Số tiền (USD) |
|---|---:|---:|---:|
| Bán | 12.825.363 | 32.917.876 | 452.062.952,02 doanh thu |
| Nhập | 2.372.474 | 33.584.377 | 321.900.765,53 tiền mua |
| Tồn đầu | 206.529 | 4.219.275 | — |
| Tồn cuối | 224.489 | 4.885.776 | — |
| Hóa đơn | 5.543 mã gốc khác nhau | — | 1.640.474,69 cước |

Tất cả cột `loi_khoa` phải bằng 0. Hóa đơn có `cho_xac_minh = 1139` và `cho_cent = 39010490`. Nếu số dòng tăng, rà khóa trùng ở chiều. Nếu có khóa NULL, tra dòng lỗi bằng `row_no` hoặc `invoice_po` trước khi xuất. Nếu lệch đúng 100 lần, kiểm tra đơn vị tiền.

## Bước 4. Xuất bốn Fact để nhập vào Power BI

Sau khi đạt mốc trên, chạy khối lệnh sau từ BTL. Mỗi lần chạy tạo thư mục mới và in đường dẫn khi xuất thành công. Cần đủ chỗ cho bốn CSV, đặc biệt là Fact bán. Không mở rồi lưu lại bằng Excel vì số dòng bán và nhập vượt giới hạn một trang tính.

```sh
(
set -e
out=$(mktemp -d vendor-performance-eda/outputs/olap.XXXXXX)
sqlite3 :memory: <<SQL
.read "src/Data model OLAP/Mo_hinh.sql"
.headers on
.mode csv
.once "$out/fact_sales_daily.csv"
SELECT * FROM fact_sales_daily;
.once "$out/fact_purchase_receipt.csv"
SELECT * FROM fact_purchase_receipt;
.once "$out/fact_inventory_snapshot.csv"
SELECT * FROM fact_inventory_snapshot;
.once "$out/fact_ap_invoice.csv"
SELECT * FROM fact_ap_invoice;
SQL
cp vendor-performance-eda/outputs/dimension/dim_*.csv "$out/"
echo "$out"
)
```

Thư mục in ra cần có **9 CSV**. Chuyển cả thư mục nếu đổi máy. Không cần nạp `validation_report.csv` hay các bảng nguồn vào Power BI.

## Bước 5. Thiết lập mô hình trong Power BI Desktop

1. Tạo báo cáo mới. Dùng **Get data → Text/CSV** cho từng tệp, chọn UTF-8 và dấu phẩy. Trong **Transform Data**, đặt tên truy vấn đúng tên tệp bỏ đuôi `.csv` để dùng được công thức bên dưới.
2. Đặt các khóa `*_key`, số lượng và tiền cent thành **Whole Number**, `full_date` thành **Date**, `year_month` và `moc` thành **Text**. Kiểm tra khóa −1 trong đầu đơn vẫn tồn tại kể cả khi cột po trống. Chọn **Close & Apply**.
3. Trong **Model view**, kiểm tra quan hệ tự sinh. Xóa quan hệ sai trong báo cáo mới, sau đó nối theo ma trận bước 2. Đặt phía chiều là **1**, phía Fact là **\***, lọc **Single** từ chiều sang Fact. Riêng PO và hóa đơn, chọn một–nhiều vì khóa −1 lặp ở Fact. Không nối trực tiếp hai Fact.
4. Kiểm lại **16 quan hệ hoạt động và 3 quan hệ không hoạt động** theo ma trận. Ngày đặt của nhập, ngày đặt của hóa đơn và ngày trả của hóa đơn là ba quan hệ không hoạt động. Không nối thêm NCC hoặc lịch qua bảng đầu đơn vì có thể tạo đường lọc thứ hai.
5. Tạo phân cấp lịch `year → quarter → year_month → full_date`, cửa hàng `city → Store`, sản phẩm `Classification → Brand`. Hiển thị tên sản phẩm bên cạnh Brand để phân biệt mã trùng tên. Ẩn các khóa kỹ thuật khỏi danh sách trường báo cáo.

## Bước 6. Tạo chỉ số DAX

Chọn **New measure** và nhập từng công thức riêng. Định dạng tiền với hai chữ số thập phân. Nếu thiết lập vùng dùng dấu chấm phẩy để tách tham số, thay dấu phẩy phân cách trong công thức tương ứng.

```dax
Doanh thu USD = DIVIDE(SUM(fact_sales_daily[sales_cent]), 100)

Chai bán = SUM(fact_sales_daily[units_sold])

Chai nhập = SUM(fact_purchase_receipt[units_received])

Tiền mua USD = DIVIDE(SUM(fact_purchase_receipt[purchase_cent]), 100)

Cước USD = DIVIDE(SUM(fact_ap_invoice[freight_cent]), 100)

Cước theo ngày trả USD =
CALCULATE(
    [Cước USD],
    USERELATIONSHIP(dim_date[date_key], fact_ap_invoice[pay_date_key])
)

Số hóa đơn chờ =
CALCULATE(COUNTROWS(fact_ap_invoice), fact_ap_invoice[po_key] = -1)

Tồn đầu 2024 =
CALCULATE(SUM(fact_inventory_snapshot[on_hand]),
    REMOVEFILTERS(dim_date), fact_inventory_snapshot[moc] = "DAU")

Tồn cuối 2024 =
CALCULATE(SUM(fact_inventory_snapshot[on_hand]),
    REMOVEFILTERS(dim_date), fact_inventory_snapshot[moc] = "CUOI")

Lệch tồn năm 2024 =
[Tồn đầu 2024]
    + CALCULATE([Chai nhập], REMOVEFILTERS(dim_date), dim_date[year] = 2024)
    - CALCULATE([Chai bán], REMOVEFILTERS(dim_date), dim_date[year] = 2024)
    - [Tồn cuối 2024]
```

Hai chỉ số tồn và phép cân đối cố định theo năm 2024. Đặt trên trang tổng kết năm, tránh lặp hai số dư ở từng tháng. Chỉ có hai ảnh chụp nên chưa đo được tồn thực tế hằng ngày. Khi xem cước, dùng bộ lọc NCC, PO hoặc ngày chứng từ. Cước không phân bổ theo SKU hay cửa hàng.

## Bước 7. Thực hành phân tích và nghiệm thu

| Thao tác | Cách làm | Điều cần quan sát |
|---|---|---|
| Tổng hợp | Tạo Card cho doanh thu, lượng mua bán, cước và số hóa đơn chờ. Xóa mọi bộ lọc. | Khớp bước 3. Lọc ngày hóa đơn năm 2024 có thể loại chứng từ năm 2025. |
| Slice và drill-down | Tạo Matrix với hàng là phân cấp lịch, cột là thành phố, giá trị là doanh thu. Lọc năm 2024 và mở quý IV xuống tháng. | Tổng ba tháng 10–12 bằng tổng quý IV. |
| Dice và pivot | Lọc thêm Store = 50 và tháng 12/2024. Đổi vị trí hai trục của Matrix. | Tổng giữ nguyên khi đổi trục. Lọc bằng mã Store gốc. |
| Roll-up | Thu từ tháng lên quý rồi năm, bỏ lọc cửa hàng và tháng. | Doanh thu năm trở về 452.062.952,02 USD. |
| Cân đối | Xóa bộ lọc, đặt ba Card cho tồn đầu, tồn cuối và lệch tồn năm. | 4.219.275 + 33.584.377 − 32.917.876 − 4.885.776 = 0 chai. |
| Đối chiếu AP | Lọc po_key = −1 từ chiều PO và xem cước, số hóa đơn chờ. | 1.139 hóa đơn và 390.104,90 USD cước. |

**Bàn giao** gồm thư mục 9 CSV, báo cáo Power BI đã lưu, ảnh Model view và bảng đối chiếu số liệu bước 3 với các Card. Ghi lại mọi chênh lệch trước khi chuyển sang thiết kế dashboard.

### Đối chiếu với mô hình đã có của nhóm

[Slide 18–20](Noi_dung_slide.md) và [quan hệ của dự án Power BI hiện có](../../vendor-performance-eda/data/processed/powerbi/VPA_Dashboard.SemanticModel/definition/relationships.tmdl) mô tả lớp báo cáo gộp tháng. Hướng dẫn này xây dựng mô hình mới ở mức chi tiết theo bàn giao Dimension. Hai mô hình khác nhau ở ba điểm cần lưu ý nếu tái sử dụng báo cáo cũ.

- **Bán và nhập** trong báo cáo cũ gộp theo tháng × cửa hàng × SKU × NCC. Nếu cần xuất theo mức này, cộng lượng và tiền theo tháng bán hoặc nhận. Bỏ khóa PO khỏi Fact nhận đã gộp khi nhóm không còn phân biệt PO.
- **Tồn** trong báo cáo cũ dùng chiều Ảnh tồn riêng. Mô hình thực hành dùng ngày chốt và thuộc tính moc.
- **Đơn mua** trong báo cáo cũ theo dõi vòng đời PO. Fact AP ở đây giữ từng hóa đơn. Để theo dõi vòng đời, tổng hợp ngày nhận đầu và cuối theo PO trước, rồi nối hóa đơn đã đối soát. Giữ riêng hóa đơn chờ khi tính toàn bộ cước.

Không thay trực tiếp nguồn của báo cáo cũ bằng chín CSV mới khi chưa ánh xạ lại khóa, mức chi tiết và công thức.
