# Hướng dẫn triển khai ETL cho bộ dữ liệu 2024

[Đặc tả](README.md) · [Hiện trạng](Hien_trang_truoc_ETL.md) · [Minh chứng](Before_Img/Minh_chung.html) · [Thiết kế vật lý](../Thiết%20kế%20vật%20lý/README.md)

Đây là kế hoạch triển khai. Phần đã chạy là [SQL đối soát nguồn](doi_soat_nguon.sql). Các bảng trung gian, kho và báo cáo BI bên dưới là đầu ra cần xây dựng.

![Sáu bước ETL](Tong_quan/Quy_trinh_ETL.png)

## Công cụ và phân công

| Công cụ | Việc giao cho công cụ | Lý do |
|---|---|---|
| Python, pathlib, hashlib, csv, logging | Điều phối sáu bước, xác thực tệp, ghi nhật ký và quản lý phiên bản | Một lệnh chạy theo yêu cầu, dễ xác định bước hỏng |
| pandas | Đọc chuỗi theo khối, chuẩn hóa cột, ghi cờ | Giới hạn lượng dữ liệu bán giữ trong RAM |
| SQLite qua sqlite3 | Lưu staging.db và analytics.db, giao dịch, chỉ mục, đối soát toàn lô | Hai tệp cục bộ dễ kiểm tra, một tiến trình ghi |
| DuckDB Python | Đo nguồn độc lập, dựng chiều và fact, xuất và đọc lại Parquet | Thực hiện phép nhóm và nối lớn bằng SQL |
| pytest và SQL | Kiểm thử quy tắc trên mẫu nhỏ và đối chiếu toàn bộ lô | Bắt lỗi khi thay quy tắc |
| Power Query và Power BI Desktop | Đọc cùng phiên bản Parquet, thiết lập quan hệ và thước đo | Dùng chung dữ liệu cho D1–D4 |

Có thể chạy ETL trên Mac và chuyển bộ Parquet sang máy Windows chạy Power BI Desktop. Dùng DBeaver nếu cần xem trực tiếp bảng SQLite. Bộ CSV tĩnh phù hợp với chạy toàn bộ theo yêu cầu. Chỉ lên lịch khi có tệp mới định kỳ.

### Chạy phép đo trước ETL

Từ thư mục vendor-performance-eda, dùng môi trường Python riêng. Lệnh sau chỉ cần DuckDB phiên bản đã thử. Khi triển khai các bước còn lại, bổ sung pandas và pytest rồi lưu phiên bản đã kiểm thử.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install duckdb==2.0.1
.venv/bin/python "docs/Đặc tả ETL/kiem_tra_nguon.py"
```

Truy vấn đọc trực tiếp các tệp liên quan để tạo mốc độc lập cho bước 4 và 6. Các cột có hậu tố _cent cần chia 100 để ra USD. Phép đo này chưa kiểm hết các luật DQ.

## 01. Chốt lô và cấu hình

1. Dùng thư mục [data/raw](../../data/raw/) trong dự án. Sáu tệp liên kết tới Data/raw của bài tập, riêng sales.csv nằm tại dự án. Kiểm tra liên kết còn đọc được khi chuyển máy. Bỏ qua inventory.db để tránh nhập hai lần.
2. Tạo mã lô run_id mới. Lưu kỳ 2024, phiên bản mã và bộ quy tắc, giới hạn 200.000 bản ghi mỗi khối vào outputs/runs/<code>run_id</code>/manifest.json. Tách work/ chứa dữ liệu trung gian, candidate/ chứa đầu ra chờ duyệt và checks/ chứa kết quả kiểm tra.
3. Đọc tệp ở chế độ chỉ đọc. Ghi tên, số byte, SHA-256 và cấu trúc chuẩn. Kiểm tra dung lượng đĩa bằng một lần nạp thử rồi dự trù cả chỉ mục, tệp tạm và phiên bản trước. Dừng nếu thiếu nguồn hoặc sai phiên bản đã duyệt.

## 02. Trích xuất và xác nhận cấu trúc

| CSV | Dòng dữ liệu | Cột | Khóa kiểm tra trước biến đổi |
|---|---:|---:|---|
| purchase_prices | 12.261 | 9 | Brand |
| vendor_invoice | 5.543 | 10 | PONumber |
| begin_inventory | 206.529 | 9 | Store, Brand |
| end_inventory | 224.489 | 9 | Store, Brand |
| purchases | 2.372.474 | 16 | PONumber, Store, Brand, ReceivingDate |
| sales | 12.825.363 | 14 | Store, Brand, SalesDate |
| vendor_sales_summary | 10.692 | 18 | VendorNumber, Brand, chỉ đối chiếu |

1. Khai báo danh sách cột theo đúng thứ tự cho từng tệp. Dùng csv.reader với UTF-8, dấu phẩy và nháy kép để kiểm tra tiêu đề, số trường từng bản ghi và lỗi đóng nháy. Dừng khi sai cấu trúc, ghi tệp và vị trí.
2. Đọc bằng pandas.read_csv với dtype=str, na_filter=False, skip_blank_lines=False, chunksize=200000. Gán row_no từ 1 sau tiêu đề, cộng dồn qua các khối trước mọi thao tác lọc. Với bản ghi chiếm một dòng, DQ02b dòng 7917 tương ứng row_no 7916.
3. Chuyển từng khối sang bước 03 ngay khi đọc. Kiểm lại SHA-256 trước khi xác nhận tệp. Mốc 15.657.351 dòng và 85 cột tính gộp chỉ áp dụng cho phiên bản khảo sát.

## 03. Làm sạch và ghi staging.db

1. Tạo bảy bảng theo tên tệp, khóa kỹ thuật (run_id, row_no). Giữ trường thô và cột đã chuẩn hóa riêng. Mở một giao dịch cho mỗi tệp, ghi theo khối bằng executemany. Hoàn tác cả tệp khi ghi lỗi hoặc lệch số dòng.
2. Cắt khoảng trắng hai đầu, chuẩn hóa City chữ hoa. Chuyển chuỗi trắng về NULL. Volume bằng Unknown có cờ riêng. Kiểm tra mã nguyên, Classification thuộc 1 hoặc 2, ngày ISO hợp lệ. Giữ ngày đặt và thanh toán ngoài năm 2024. Kiểm tra riêng ngày bán và nhận trong kỳ.
3. Chuyển thành tiền qua Decimal, làm tròn nửa lên tới cent, lưu cent nguyên. Giữ độ chính xác đơn giá. So lượng nhân đơn giá với thành tiền, ghi chênh lệch để kiểm tra. Giữ lượng gốc để cân đối, chỉ quy đổi lốc sang chai khi xác minh hệ số.
4. Ghi lỗi vào dq_event gồm run_id, tệp, row_no, cột, luật, giá trị gốc, lý do, xử lý và mức độ. Thiếu khóa hay ngày chính thì cách ly, trùng khóa bắt buộc thì chặn phát hành. Đếm riêng số dòng bị ảnh hưởng và số lỗi. Không tự loại trùng.
5. Kiểm tra khóa trên toàn tệp sau khối cuối. Tạo chỉ mục theo mã đơn và theo Store, Brand, ngày. Chỉ chuyển bước khi đủ bảy bảng của cùng lô.

### Quy tắc xuyên suốt bước 03–05

| Mã | Xử lý và phép thử |
|---|---|
| DQ01 | Giữ InventoryId làm dấu vết. Tra City theo Store, chỉ bổ sung TYWARDREATH cho 1.284 dòng Store 46 sau khi xác nhận hiệu lực. Kiểm riêng 72 dòng chứa hai dấu gạch dưới ở Store 81. Nối hai mốc theo Store, Brand phải thu được 176.183 cặp. |
| DQ02 | Giữ 5.169 hóa đơn thiếu tên người duyệt. Xuất cờ có thông tin duyệt cho 374 hóa đơn, hạn chế truy cập tên gốc. Với Brand 4202, tra mô tả, Size, Volume từ giao dịch nếu nhất quán. Đánh dấu Price bằng 0, giữ PurchasePrice 11,19 USD riêng. |
| DQ03 | Dùng bảng ghép tại bước 04. Giữ cả hai mã PO và ngày gốc, lưu lý do cho từng kết quả. |
| DQ04 | Đổi VendorNo thành VendorNumber. Tra sản phẩm bằng Brand và tra NCC bằng mã giao dịch riêng. Kiểm tra còn đủ 5.880 dòng nhập và 39.933 dòng bán khác NCC danh mục. |
| DQ05 | Hợp mã từ danh mục, mua, bán và hóa đơn. Kiểm đủ 132 mã gồm 201359. Lưu biến thể tên 1587 và 2000, dùng mã hiển thị khi chưa duyệt tên. |
| DQ06 | Ghi ngày bán quan sát đầu và cuối. Đánh dấu 46 và 81 để tách khi so vòng quay đủ năm. Giữ cả hai trong tổng toàn chuỗi. |
| DQ07 | Giữ 55 dòng bán bằng 0 USD, tổng 123 đơn vị. Gắn cờ, để nguyên nguyên nhân chưa xác định. |
| DQ08 | Cô lập vendor_sales_summary. So tổng FreightCost 656.849.796,28 USD với Freight 1.640.474,69 USD để minh họa lỗi. Tuyệt đối không cộng cước theo dòng nhận hoặc SKU. |

## 04. Đối soát toàn lô trong analytics.db

### 4.1. Ghép đơn mua với hóa đơn

1. Đọc staging.db ở chế độ chỉ đọc. Gom purchases theo VendorNumber và PONumber. Lấy tổng lượng, tổng tiền cent, ngày nhận đầu và cuối. Yêu cầu một ngày đặt duy nhất mỗi đơn. Kiểm 5.543 đơn và 5.543 hóa đơn.
2. Tạo po_candidate bằng cách so cùng NCC, lượng, tiền. Khóa trước các cặp cùng mã PO và ngày đặt, duy nhất hai phía. Giữ cả 15 cặp đúng trong 1.351 đơn từ 25/09.
3. Loại cả hai phía đã khóa. Trong phần dư chỉ nhận cặp cùng ngày đặt và duy nhất theo cả hai phía. Với các cặp còn lại, lưu độ lệch ngày, số ứng viên và lý do. Chỉ ghi chưa tìm thấy nếu không có ứng viên trên toàn tập. Ghi kết quả vào po_match với ràng buộc mỗi phía dùng tối đa một lần.
4. Xuất danh sách cần xác minh. Ví dụ PO nhập 12311 có 21 dòng, NCC 60, tổng 249 đơn vị và 4.051,23 USD. Hóa đơn 12342 khớp ba tiêu chí nhưng ngày đặt 27/09 lệch hai ngày. Giữ chờ xác minh. Nếu có chứng từ bổ sung, lưu người duyệt, phiên bản và lý do trước khi chạy lại.

**Kết quả đo trên CSV với quy tắc trên**

| Trạng thái | Số hóa đơn | Cước USD |
|---|---:|---:|
| Khớp trực tiếp | 4.207 | 1.189.000,26 |
| Khớp bổ sung | 197 | 61.369,53 |
| Chưa ghép | 1.139 | 390.104,90 |
| Tổng | 5.543 | 1.640.474,69 |

54 PO có nhiều ứng viên khi giới hạn cả hai phía từ mã 12311 và so ba tiêu chí. Con số 1.139 phản ánh thêm điều kiện trùng ngày và duy nhất hai chiều. Báo riêng độ phủ ghép 4.404/5.543 cho KPI cần cả hai nguồn. D2 tính tổng cước và thời gian trả từ toàn bộ hóa đơn. Cước của đơn chưa ghép để NULL.

### 4.2. Cân đối tồn

Gom riêng lượng nhận và bán trong kỳ theo Store, Brand. Tạo tập khóa bằng UNION của hai bảng tổng và hai ảnh tồn. LEFT JOIN từng nguồn vào tập khóa, lưu cờ hiện diện. Tính chênh lệch bằng tồn cuối trừ tồn đầu, trừ nhập, cộng bán.

Phép thử số học khi tạm quy phần vắng về 0 cho thấy 0/274.649 cặp lệch. Trong đó 98.466 cặp thiếu ít nhất một mốc. Giữ NULL trong dữ liệu xuất và ghi trạng thái thiếu mốc cho các cặp này. Chỉ tính hết tồn khi có dòng tại mốc và onHand bằng 0.

## 05. Dựng kho và xuất 12 bảng Parquet

Theo [đặc tả vật lý](../Thiết%20kế%20vật%20lý/README.md), dùng dim_anh_ton làm chiều thứ năm và giữ mã PO tại fact_don_mua. Đây là thay đổi so với dim_po_header và fact_ap_invoice trong Phần I. audit_hoa_don bảo toàn mọi hóa đơn, kể cả chưa ghép.

1. Dùng DuckDB đọc hai SQLite cùng run_id qua kết nối chỉ đọc. Lọc dòng cách ly theo khóa kỹ thuật. Dựng bảng chiều trước, cấp khóa thay thế theo thứ tự mã ổn định, dành khóa 0 cho trường hợp chưa biết được phép. Sửa mô tả theo SCD loại 1, lưu bản cũ theo lô.
2. Tra khóa bằng LEFT JOIN và kiểm số dòng trước và sau mỗi phép nối. Chặn khóa bắt buộc không tra được. Giữ ngày theo từng vai trò. Xuất tiền từ cent sang DECIMAL, ngày sang DATE.
3. Xuất mỗi bảng thành một Parquet trong candidate/. Đọc lại từng tệp bằng DuckDB để kiểm lược đồ, khóa, số dòng và tổng. Số dòng dưới đây là mốc dự kiến nếu không cách ly giao dịch.

| Bảng | Mỗi dòng và trường cần giữ | Mốc |
|---|---|---:|
| dim_lich | Một ngày liên tục từ 01/12/2023 tới 28/02/2025, năm, quý, tháng | 456 ngày |
| dim_cua_hang | Một Store, City và cờ hoạt động | 80 mã |
| dim_san_pham | Một Brand, mô tả, quy cách, phân loại, giá danh mục | 12.261 mã |
| dim_ncc | Một mã NCC hợp nhất | 132 mã |
| dim_anh_ton | Đầu kỳ, cuối kỳ, chưa biết | 3 |
| fact_nhan_hang | Một dòng nhận theo PO, Store, Brand, ReceivingDate. Giữ lượng, đơn giá, tiền, ngày đặt, hóa đơn và trả | 2.372.474 |
| fact_ban_hang | Một Store, Brand, SalesDate. Giữ NCC giao dịch, lượng, giá, doanh thu và thuế | 12.825.363 |
| fact_ton_kho | UNION ALL hai ảnh, một Store, Brand, ngày chốt. Giữ onHand và Price tại mốc | 431.018 |
| fact_don_mua | Một NCC, PO nhập. Giữ tổng lượng, tiền, mốc nhận, trạng thái ghép và cước đã khớp | 5.543 |
| audit_hoa_don | Một hóa đơn gốc, cước, ngày, mã ghép và lý do | 5.543 |
| audit_ton | Một Store, Brand trong kỳ, bốn lượng và trạng thái | 274.649 |
| audit_dq | Một luật và phạm vi kiểm tra, số kiểm, số lỗi, trạng thái | Theo lô |

Các mốc mã chiều nghiệp vụ chưa tính dòng kỹ thuật. Với Power BI, nối chiều tới fact theo quan hệ một–nhiều, lọc một chiều. Chọn ngày nhận, bán, chốt và đặt làm ngày chính tương ứng. Dùng quan hệ phụ cho vai trò ngày khác. Tránh nối trực tiếp giữa các fact.

## 06. Kiểm thử, duyệt và phát hành

| Phép thử | Điều kiện đạt |
|---|---|
| Đủ dữ liệu | Từng tệp có số đọc bằng hợp lệ cộng loại có lý do cộng cách ly, mỗi dòng tính một lần. Không trùng khóa hoặc mồ côi bắt buộc. |
| D1 | Tổng nhận 33.584.377 đơn vị và 321.900.765,53 USD. So thêm theo NCC và ngày nhận. Kiểm riêng số đơn trước và sau ghép. |
| D2 | Cước khớp cộng cước chưa ghép bằng 164.047.469 cent. Tổng audit_hoa_don bằng cùng mốc. Không cộng hai kết quả với nhau. |
| D3 | 4.219.275 + 33.584.377 − 32.917.876 = 4.885.776. Đối chiếu theo từng cặp, báo riêng thiếu mốc. Không cộng tồn qua hai ngày. |
| D4 | Doanh thu 452.062.952,02 USD, lượng bán 32.917.876, còn đủ 55 dòng DQ07. Chỉ tính sau cước ở cấp chuỗi. |
| Phục hồi | Chạy lại cùng dữ liệu và quy tắc phải giữ nguyên khóa nghiệp vụ, số dòng và KPI. Thử tệp thiếu, trùng khóa và lỗi giữa khối trên bản sao. Phiên bản đã duyệt vẫn đọc được. |

Ghi checks/results.csv gồm mã kiểm, giá trị kỳ vọng, thực tế, chênh lệch và trạng thái. Lưu thời gian, số dòng, mã băm đầu ra và phiên bản quy tắc. Chặn phát hành khi sai tổng, khóa hoặc thiếu bảng. Với PO chưa ghép, chỉ công bố KPI phụ thuộc ghép sau khi duyệt phạm vi và hiển thị tỷ lệ bao phủ.

Sau duyệt, chuyển cả bộ vào thư mục phiên bản bất biến. Đổi một tham số thư mục chung trong Power Query, làm mới và so lại các tổng D1–D4. Nếu lỗi, trỏ lại phiên bản trước và làm mới. Lưu kết quả đối chiếu, mẫu trước và sau DQ01–DQ08 cùng biên bản duyệt cho báo cáo.
