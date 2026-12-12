# Graph Report - Kho dữ liệu  (2026-12-13)

## Corpus Check
- 192 files · ~312,623 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 311 file(s) not represented in the graph (top: .csv 298, .log 7, .ipynb 4)
- WARNING: 311 of 503 files seen (62%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 1352 nodes · 2404 edges · 66 communities (56 shown, 10 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 341 edges (avg confidence: 0.9)
- Token cost: không có số liệu token thực từ tác nhân. Số 0 trong cost.json là giá trị giữ chỗ.
- Kiểm tra trước khi dựng đồ thị ghi nhận 198 cạnh tới 32 thư viện hoặc mô-đun ngoài. Graphify đã tạo nút ngoài cho các đích này. Đồ thị vô hướng gộp 18 cạnh trùng cặp và bỏ một cạnh tự trỏ ở src/__init__.py.
- Đã đối chiếu thêm 99 tham chiếu SQL theo tên bảng. PDF được kiểm tra theo trang, PNG theo ảnh. Các liên kết bổ sung từ SQL và JSON có thể cần dựng lại sau khi cập nhật bằng AST.

## Community Hubs (Navigation)
- Đối soát tồn kho
- Nạp dữ liệu SQLite
- Điều phối kiểm tra EDA
- Phạm vi và tồn ngày
- Tiền xử lý dữ liệu
- Đánh giá nhà cung cấp
- Trực quan hóa Python
- Phân tích bằng pandas
- Chiều trong bán lẻ
- Thiết kế ETL
- Đối chiếu hóa đơn
- Kho và bảng fact
- Quy trình mô hình chiều
- Chiều khách hàng
- Nhịp bán hàng
- Nhà cung cấp và cửa hàng
- Thời gian nhận hàng
- Biến động doanh thu
- Giáo trình Kimball
- Hiệu quả thương hiệu
- Nguồn và môi trường
- Định dạng biểu đồ
- Chất lượng từng cột
- Ngày và lịch
- Chuẩn hóa dung tích
- Kiểm thử nghiệm thu
- Doanh số theo kỳ
- Fact đơn hàng
- Khóa và tính duy nhất
- Ghép hóa đơn mua
- Đối chiếu đa quy trình
- Giá trị tồn kho
- Mở rộng mô hình
- Quan hệ cấp cửa hàng
- Mô hình chiều Kimball
- Từ điển và EDA
- Dashboard Power BI
- Kiểm tra chất lượng
- KPI tổng hợp nguồn
- Phân tích kích thước
- Cước và thanh toán
- KPI nhà cung cấp
- Danh mục và giá
- Phân cấp chiều
- Trường giao dịch mua
- Thuật toán ghép cụm
- Chỉ số đơn mua
- Tập trung nhà cung cấp
- Thư viện Python
- Kiến trúc DuckLake
- Trường hóa đơn
- Trường giao dịch bán
- Phân phối mua hàng
- Truy vết KPI
- Bảng giá mua
- Phân phối bán hàng
- Phân bổ cước
- Cước và kỳ hạn
- Mã phân bổ cước
- Độ nhạy phân bổ
- Quy tắc ghép chứng từ

## God Nodes
Retail Sales (48), ETL Subsystems and Techniques (46), Báo cáo EDA 2024 (44), Insurance (44), Order Management (36), Customer Relationship Management (35), fmt() (34), Procurement (33), Inventory (32), Accounting (29).

## Surprising Connections
Cả 5 liên kết dưới đây đều là suy luận cần kiểm chứng.

- Biểu đồ cửa hàng hoạt động theo ngày → E093, phát hiện thiếu dữ liệu cục bộ.
- Biểu đồ sai lệch hóa đơn theo tuần → E166, tìm tuần bất thường.
- Biểu đồ biến động giá trị tồn kho → E284, tách ảnh hưởng của giá và lượng.
- Hai biểu đồ về khoảng nhận hàng theo nhà cung cấp và thời gian nhận đơn → bảng `purchases`.

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Chiều dùng chung cho bán hàng** — kien_truc_kho_fact_sales, kien_truc_kho_dim_store, kien_truc_kho_dim_date, kien_truc_kho_dim_product, kien_truc_kho_dim_vendor [EXTRACTED 1.00]
- **Đối chiếu bốn nguồn tồn** — kien_truc_kho_balance, kien_truc_kho_fact_stock_snapshot, kien_truc_kho_fact_sales, kien_truc_kho_fact_receipt [EXTRACTED 1.00]
- **Nguồn tạo KPI theo NCC và Brand** — data_data_dictionary_vendor_sales_summary, data_data_dictionary_purchases, data_data_dictionary_sales, data_data_dictionary_purchase_prices, data_data_dictionary_vendor_invoice [EXTRACTED 1.00]

## Communities (66 total, 10 thin omitted)

### Community 0 - "Đối soát tồn kho"
Cohesion: 0.06
Nodes (55): E241 · Hợp tập InventoryId của hai ảnh, mua và bán, đối chiếu 276.389 mã, E242 · Gắn bốn cờ hiện diện và đếm từng tổ hợp nguồn, E243 · Phân biệt có hàng ghi onHand bằng 0 với thiếu hẳn dòng ảnh, E244 · Tổng hợp lượng nhận trong năm theo InventoryId trước khi nối, E245 · Tổng hợp lượng bán trong năm theo InventoryId trước khi nối, E246 · Nối các tổng vào tập khóa hợp và kiểm tra số hàng không đổi, E247 · Tính phần dư đầu cộng nhận trừ bán trừ cuối cho mã đủ hai ảnh, E248 · Thử giả định ảnh thiếu bằng 0 cho mã thiếu một đầu, lưu riêng kết quả (+47 more)

### Community 1 - "Nạp dữ liệu SQLite"
Cohesion: 0.06
Nodes (27): Vendor Performance Analysis 2024, analytics.db, Pipeline SQLite phục vụ notebook, staging.db, build_marts(), build_profile(), build_staging(), _check_name() (+19 more)

### Community 2 - "Điều phối kiểm tra EDA"
Cohesion: 0.07
Nodes (16): run(), sq(), connect(), Ctx, Item, _s(), sha256(), write_progress() (+8 more)

### Community 3 - "Phạm vi và tồn ngày"
Cohesion: 0.05
Nodes (45): E001 · Xác định quyết định chọn NCC bằng ba tiêu chí chi tiêu, tốc độ giao và độ phủ sản phẩm, E002 · Lập danh sách câu hỏi bổ sung hàng mà hai ảnh tồn có thể hỗ trợ, E003 · Phân biệt câu hỏi về giá bán thực thu và giá tham chiếu bằng hai phép đo riêng, E004 · Ghi các quyết định về cước có thể thay đổi khi đổi cách phân bổ, E005 · Xác định đối tượng đọc từng báo cáo và hành động dự kiến sau khi xem, E006 · Vẽ luồng đặt hàng → nhận → xuất hóa đơn → trả tiền với cột ngày tương ứng, E007 · Vẽ luồng tồn đầu → nhập → bán → tồn cuối, đánh dấu sự kiện không quan sát được, E009 · Viết một câu mô tả grain của từng bảng trước khi chọn khóa (+37 more)

### Community 4 - "Tiền xử lý dữ liệu"
Cohesion: 0.07
Nodes (24): add_class_name(), describe_distribution(), fmt_money(), gini(), hhi(), iqr_bounds(), month_label(), n_to_reach_share() (+16 more)

### Community 5 - "Đánh giá nhà cung cấp"
Cohesion: 0.05
Nodes (43): E300 · Xếp hạng SKU cần rà soát theo vốn và độ ổn định kết quả qua các kịch bản, E301 · Dựng tập NCC × Brand mua có PurchasePrice dương và so với 10.692 dòng, E302 · Đối chiếu 10.663 Brand trong bảng tổng hợp với 10.664 Brand mua, E303 · Kiểm tra một cặp có cả giá mua 0 và dương để xác định thời điểm lọc, E304 · Đối chiếu VendorName và Description sau chuẩn hóa trên khóa số, E305 · So PurchasePrice tổng hợp với các giá mua ứng viên, báo cặp không duy nhất, E306 · Kiểm tra ActualPrice bằng Price danh mục và đối chiếu Volume đã chuyển kiểu, E307 · So TotalPurchaseQuantity và TotalPurchaseDollars với tổng mua theo cặp (+35 more)

### Community 6 - "Trực quan hóa Python"
Cohesion: 0.06
Nodes (13): bar(), barh(), boxplot(), fit_line(), fmt_axis(), heatmap(), hist(), lines() (+5 more)

### Community 7 - "Phân tích bằng pandas"
Cohesion: 0.13
Nodes (13): cols_exist(), run(), run(), run(), run(), run(), run(), run() (+5 more)

### Community 8 - "Chiều trong bán lẻ"
Cohesion: 0.09
Nodes (3): Retail Sales, Telecommunications, Transportation

### Community 9 - "Thiết kế ETL"
Cohesion: 0.11
Nodes (4): Big Data Analytics, ETL Subsystems and Techniques, ETL System Design and Development Process and Tasks, Procurement

### Community 10 - "Đối chiếu hóa đơn"
Cohesion: 0.08
Nodes (23): Cân đối 276.389 mã tồn, Kiểm tra nhất quán (PDF), Kiểm tra nhất quán (PNG), Nhóm hóa đơn có một kiểm tra báo lỗi, Phạm vi ngày dữ liệu (PDF), Phạm vi ngày dữ liệu (PNG), Ngày đặt hàng bắt đầu năm 2023 và thanh toán kéo sang năm 2025, Ghép lại hóa đơn (PDF) (+15 more)

### Community 12 - "Quy trình mô hình chiều"
Cohesion: 0.09
Nodes (3): Data Warehousing, Business Intelligence, and Dimensional Modeling Primer, Dimensional Modeling Process and Tasks, Kimball DW/BI Lifecycle Overview

### Community 13 - "Chiều khách hàng"
Cohesion: 0.09
Nodes (3): Customer Relationship Management, Financial Services, Kimball Dimensional Modeling Techniques Overview

### Community 14 - "Nhịp bán hàng"
Cohesion: 0.08
Nodes (25): E201 · Tổng hợp lượng và USD theo ngày × Store × Brand, giữ chi tiết NCC khi cần, E202 · Đối soát doanh thu sau tổng hợp với tổng SalesDollars hợp lệ, E203 · Tính số Brand bán được mỗi Store mỗi tháng, E204 · Đo số Store phát sinh bán mỗi Brand theo quý, E205 · Tính doanh thu trên Store có bán từng ngày, kèm số Store mẫu, E206 · So doanh thu trên tập Store chung giữa hai tháng liên tiếp, E207 · Tách phần tăng trưởng từ Store gia nhập và rời tập quan sát, E208 · So tỷ trọng lượng và doanh thu của hai Classification theo quý (+17 more)

### Community 15 - "Nhà cung cấp và cửa hàng"
Cohesion: 0.08
Nodes (25): E121 · Ánh xạ sales.VendorNo sang VendorNumber và kiểm tra số mã trước sau, E122 · Đếm VendorName thay đổi sau khi bỏ khoảng trắng hai đầu theo bảng, E123 · Đối chiếu 131 mã và 136 tên danh mục trước và sau chuẩn hóa, E124 · Liệt kê mỗi mã có nhiều tên cùng tỷ trọng tiền theo biến thể, E125 · Tìm một tên chuẩn ứng với nhiều mã và giữ riêng các mã chưa xác minh, E126 · Xác định tên hiển thị theo nguồn ưu tiên và quy tắc phá hòa ổn định, E127 · Đối chiếu 126 NCC mua với 127 NCC bán, giải thích bằng tập mã chênh, E128 · Đếm Brand gắn nhiều NCC mua trong năm (+17 more)

### Community 16 - "Thời gian nhận hàng"
Cohesion: 0.08
Nodes (25): E141 · Tổng hợp dòng mua thành PO, đối chiếu 5.543 đơn phân biệt, E142 · Tính số dòng, Store và Brand phân biệt mỗi PO, E143 · Đếm PO giao đến nhiều Store và tỷ trọng tiền mua của nhóm, E144 · Định nghĩa đợt nhận theo PO × ReceivingDate, ghi hạn chế thiếu mã chuyến, E145 · Đối chiếu 5.000 PO nhận nhiều ngày với định nghĩa trên, E146 · Tách giao nhiều ngày cùng Store khỏi giao khác ngày giữa các Store, E147 · Tính tỷ lệ lượng nhận ngày đầu trên tổng lượng quan sát mỗi PO, E148 · Đo số ngày từ đợt nhận đầu tới đợt cuối, xuất p50 và p90 (+17 more)

### Community 17 - "Biến động doanh thu"
Cohesion: 0.08
Nodes (25): E221 · Tính đơn giá thực thu bằng tổng SalesDollars chia tổng SalesQuantity, E222 · So đơn giá thực thu với trung bình đơn giản SalesPrice theo SKU, E223 · Đối chiếu tỷ lệ khoảng 46% dòng bán lệch Price danh mục đến cent, E224 · Tính tỷ trọng lượng bán dưới, bằng và trên giá tham chiếu, E225 · Tách Price danh mục bằng 0 khỏi phép tính phần trăm lệch giá, E226 · Đo chênh USD giữa doanh thu và lượng nhân giá danh mục trên tập khớp, E227 · Kiểm tra cùng Brand cùng ngày có bao nhiêu mức giá giữa các Store, E228 · Tìm lần đổi giá quan sát kế tiếp trong từng Store × Brand (+17 more)

### Community 18 - "Giáo trình Kimball"
Cohesion: 0.11
Nodes (6): Education, Healthcare, Human Resources Management, The Data Warehouse Toolkit (3rd ed.), Margy Ross, Ralph Kimball

### Community 19 - "Hiệu quả thương hiệu"
Cohesion: 0.11
Nodes (19): 524 ứng viên khuyến mãi, 1.280 sản phẩm chậm luân chuyển, Phân phối chỉ số sản phẩm (PDF), Phân phối chỉ số sản phẩm (PNG), Biên lợi nhuận gộp trung vị 30,78%, Tương quan Spearman theo sản phẩm (PDF), Tương quan Spearman theo sản phẩm (PNG), Lượng mua và lượng bán tương quan thuận mạnh (+11 more)

### Community 20 - "Nguồn và môi trường"
Cohesion: 0.09
Nodes (21): E021 · Ghi đường dẫn tương đối, kích thước và dấu vân tay SHA-256 từng nguồn được phép dùng, E022 · Liệt kê bảng SQLite và đối chiếu tên với bảy CSV dự kiến, E024 · So khớp số cột theo thứ tự từ điển với dãy 9, 9, 9, 16, 14, 10, 18, E025 · Xuất chênh lệch số dòng từng bảng so với §1, kèm tỷ lệ, E026 · Đối chiếu tên cột phân biệt hoa thường, nhất là onHand và SalestoPurchaseRatio, E027 · So kiểu khai báo SQLite với kiểu giá trị thực lưu từng cột, E028 · Kiểm tra mã hóa CSV bằng mẫu tên có ký tự đặc biệt và ghi lỗi giải mã, E029 · Đếm dòng CSV lỗi phân tách khi Description chứa dấu phẩy hoặc ngoặc kép (+13 more)

### Community 21 - "Định dạng biểu đồ"
Cohesion: 0.13
Nodes (10): run(), hhi(), run(), annotate_bars(), apply_publication_style(), FigureStyle, make_grouped_bar(), make_heatmap() (+2 more)

### Community 22 - "Chất lượng từng cột"
Cohesion: 0.10
Nodes (21): E041 · Đếm riêng null, chuỗi rỗng, toàn khoảng trắng và Unknown cho từng cột văn bản, E042 · Tính số giá trị phân biệt và tỷ lệ duy nhất của từng mã, E043 · Xuất min, trung vị, p95, p99 và max cho các cột tiền hữu hạn, E044 · Đếm lượng mua và bán không nguyên hoặc không dương theo nguồn, E045 · Kiểm tra onHand âm, giữ riêng nhóm tồn bằng 0, E046 · Đếm giá âm theo loại giá và truy vết khóa nguồn, E047 · Đối chiếu 153 dòng mua giá 0 và tổng lượng liên quan, E048 · Đối chiếu 55 dòng bán giá 0 và thuế liên quan (+13 more)

### Community 23 - "Ngày và lịch"
Cohesion: 0.10
Nodes (21): E081 · Ép từng cột ngày theo YYYY-MM-DD và lưu chuỗi không chuyển đổi được, E082 · So ngày nhỏ nhất và lớn nhất mỗi vai trò với mốc trong từ điển, E083 · Kiểm tra startDate và endDate mỗi bảng chỉ có một ngày đúng kỳ, E084 · Tạo lịch liên tục bao trùm mọi ngày đặt, nhận, bán, hóa đơn và trả tiền, E085 · Xác nhận lịch 2024 có 366 ngày và đúng một ngày 29/02, E086 · Gắn năm tuần ISO đi cùng số tuần để tránh nhập nhầm tuần giao năm, E087 · Gắn tháng, quý, thứ và ngày cuối tháng, thử tại 29/02 và 31/12, E088 · Tạo các vai trò ngày riêng cho cùng một PO và kiểm thử lọc độc lập (+13 more)

### Community 24 - "Chuẩn hóa dung tích"
Cohesion: 0.10
Nodes (20): E101 · Lập danh sách Size theo nguồn, kèm số Brand và tần suất, E102 · Chuẩn hóa khoảng trắng và hoa thường của đơn vị, bảo lưu Size gốc, E103 · Thử quy đổi 1.5L, 1500mL và 1500ml về cùng 1.500 mL, E104 · Kiểm thử Liter như trường hợp riêng với Volume đối chứng, E105 · Tách số chai từ 187mL 4 Pk và kiểm tra đơn vị bán vẫn là một lốc, E106 · Đưa quy cách như 750mL + 3/ vào nhóm cần xác minh, E107 · Chuyển Volume danh mục sang số và ghi lý do từng giá trị thiếu sau chuyển, E108 · Kiểm tra dung tích ngoài miền 20–20.000 mL của danh mục (+12 more)

### Community 25 - "Kiểm thử nghiệm thu"
Cohesion: 0.10
Nodes (21): E381 · Tạo bộ mẫu nhỏ có một PO nhiều Store, nhiều đợt và nhiều Brand với tổng tính tay, E382 · Bổ sung mẫu hai hóa đơn đồng hạng và xác nhận cước không tự gán, E383 · Thử mẫu lốc bốn chai để kiểm tra lượng bán và lít không bị nhân hai lần, E384 · Thử mẫu ngày thiếu xen giữa hai ngày có bán để kiểm tra đường biểu diễn không tự về 0, E385 · Thử tỷ lệ có mẫu số 0 và kiểm tra bản xuất không chứa vô cực, E386 · Thử lọc hai tháng để xác nhận tồn cuối lấy đúng ngày và không cộng hai số dư, E387 · Kiểm tra tổng biên phần trăm trên báo cáo được tính lại từ tổng tử số và mẫu số, E388 · Đối chiếu báo cáo NCC khi lọc Brand để phát hiện cước toàn NCC lặp lại (+13 more)

### Community 26 - "Doanh số theo kỳ"
Cohesion: 0.11
Nodes (16): Đỉnh doanh thu tháng 7 và 12, Doanh thu theo tháng và loại rượu (PDF), Doanh thu theo tháng và loại rượu (PNG), Tháng 12 dẫn đầu doanh thu, tiếp theo là tháng 7, Doanh thu theo ngày trong tuần (PDF), Doanh thu theo ngày trong tuần (PNG), Thứ Ba có doanh thu trung bình cao nhất, So sánh mua và bán theo tháng (PDF) (+8 more)

### Community 28 - "Khóa và tính duy nhất"
Cohesion: 0.10
Nodes (20): E061 · Kiểm tra InventoryId duy nhất và có giá trị trong từng ảnh tồn độc lập, E062 · Thử khóa Store × Brand trên từng ảnh và so với InventoryId, E063 · Kiểm tra Brand duy nhất trong purchase_prices trước khi tra giá, E064 · Kiểm tra PONumber duy nhất ở vendor_invoice dù quan hệ với mua có thể sai, E065 · Thử khóa InventoryId × SalesDate và xuất nhóm có nhiều dòng, E066 · Đo số nhóm trùng còn lại khi bổ sung VendorNo vào khóa bán, E067 · Thử PONumber × Store × Brand × ReceivingDate cho dòng mua và ghi va chạm, E068 · Phân biệt dòng mua giống toàn bộ thuộc tính với dòng khác giá hoặc lượng trong cùng khóa (+12 more)

### Community 29 - "Ghép hóa đơn mua"
Cohesion: 0.10
Nodes (19): E161 · Tạo mã hóa đơn nguồn riêng, giữ nguyên PONumber trên cả hai phía, E162 · Chốt bảng đối chiếu một dòng mỗi PO mua gồm NCC, tổng lượng, tổng cent và ngày đặt, E163 · Dùng số PO làm phép thử chẩn đoán, đếm sai NCC, lượng và tiền riêng, E164 · Đối chiếu hợp các sai lệch với mốc 1.336 trên 5.543 hóa đơn, E165 · Kiểm tra điểm bắt đầu sai tại số 12311 và ngày 25/09/2024 độc lập, E166 · Lập bảng tuần × tỷ lệ sai để tìm ngoại lệ trước và sau mốc, E167 · Sinh ứng viên bằng VendorNumber, Quantity và Dollars tính theo cent, E168 · Đếm hóa đơn có 0, 1 hoặc nhiều ứng viên trước khi xét ngày (+11 more)

### Community 30 - "Đối chiếu đa quy trình"
Cohesion: 0.10
Nodes (20): E342 · Chứng minh tổng tiền từng quy trình giữ nguyên sau khi nối các bảng đã gộp, E343 · Tạo ma trận có nhận và có bán, báo lượng của cả bốn nhóm trên tập đủ điều kiện, E344 · Xây tập Store × Brand có bằng chứng hiện diện từ ảnh hoặc giao dịch cho phân tích vắng bán, E345 · Tìm SKU có mặt đầu kỳ và không bán cả năm dù Store hoạt động, E346 · Tìm SKU nhận cuối năm chưa bán, đo số ngày còn lại trước khi kết luận chậm bán, E347 · So tỷ lệ bán/mua trên 1 với tồn đầu từng mã để kiểm tra nguồn bù, E348 · Lập bảng giải thích chênh bán–mua âm theo biến động giá trị tồn và giá vốn ước tính, E349 · Đối chiếu nhóm chênh âm với nhóm giá thực thu dưới giá mua cùng SKU (+12 more)

### Community 31 - "Giá trị tồn kho"
Cohesion: 0.11
Nodes (19): E281 · Tính giá trị tồn đầu theo onHand nhân Price cùng ảnh, E282 · Tính giá trị tồn cuối theo giá niêm yết, báo riêng phần thiếu giá, E283 · Định giá lại hai ảnh theo cùng Price danh mục để cô lập thay đổi lượng, E284 · Tách tác động đổi giá và đổi lượng tồn trên mã có đủ hai ảnh, E285 · Đo đóng góp của mã chỉ có ở một ảnh vào thay đổi giá trị, E286 · Ước tính giá vốn tồn đầu bằng PurchasePrice danh mục, gắn nhãn giả định, E287 · Ước tính giá vốn tồn cuối bằng giá mua gia quyền trong kỳ nếu đủ dữ liệu, E288 · So chi phí ước tính khi dùng giá danh mục thay giá gia quyền trên cùng tập (+11 more)

### Community 32 - "Mở rộng mô hình"
Cohesion: 0.11
Nodes (19): E361 · Vẽ sơ đồ sao bán hàng với chiều ngày, Store, Brand và NCC ở grain đã kiểm chứng, E362 · Định nghĩa bảng sự kiện nhận hàng giữ mã dòng nguồn và PONumber để truy vết, E363 · Tách bảng hóa đơn có Freight gốc khỏi bảng phân bổ cấp dòng, E364 · Định nghĩa ảnh tồn định kỳ với khóa ngày chụp, Store và Brand, E365 · Tách tồn tái dựng khỏi ảnh quan sát bằng trường phương pháp và phiên bản giả định, E367 · Chỉ định nguồn chính và nguồn đối chiếu cho từng mốc thời gian PO, E368 · Định nghĩa khóa thay thế nội bộ và khóa nghiệp vụ bền vững cho mỗi chiều, E369 · Tạo thành viên chiều riêng cho chưa biết và không áp dụng, thử truy vấn tổng (+11 more)

### Community 33 - "Quan hệ cấp cửa hàng"
Cohesion: 0.13
Nodes (16): Tồn kho và doanh thu cửa hàng (PDF), Tồn kho và doanh thu cửa hàng (PNG), Giá trị tồn trung bình tương quan thuận với doanh thu năm, Mùa vụ của 20 cửa hàng lớn (PDF), Mùa vụ của 20 cửa hàng lớn (PNG), Tỷ trọng doanh thu thường tăng trong tháng 7 và 12, Mùa vụ của tám nhà cung cấp lớn (PDF), Mùa vụ của tám nhà cung cấp lớn (PNG) (+8 more)

### Community 34 - "Mô hình chiều Kimball"
Cohesion: 0.21
Nodes (14): E008 · Lập bus matrix, mỗi hàng là một quy trình và mỗi cột là một chiều phân tích dùng chung, E119 · Ghi quy tắc sửa lỗi chính tả ghi đè và trường hợp cần giữ lịch sử sản phẩm, E366 · Mô hình hóa ảnh tích lũy PO gồm ngày đặt, nhận đầu, nhận cuối, hóa đơn và trả tiền, E119 · Lịch sử thuộc tính sản phẩm, bi.calendar, bi.po, dim_date (đề xuất), dim_product (đề xuất) (+6 more)

### Community 35 - "Từ điển và EDA"
Cohesion: 0.15
Nodes (16): 400 phép kiểm EDA, begin_inventory · Tồn kho đầu kỳ, begin_inventory.onHand, begin_inventory.Price, begin_inventory.Size, begin_inventory.startDate, Brand, City (+8 more)

### Community 36 - "Dashboard Power BI"
Cohesion: 0.20
Nodes (7): E079 · Ước lượng số dòng nhân lên nếu ghép mua và bán theo InventoryId bằng tích bội số, E341 · Gộp mua và bán riêng theo tháng × Store × Brand rồi nối ngoài toàn phần, bi.checks, bi.exceptions, bi.flow_month, bi.stock_year, Đề xuất dashboard quản lý kho 2024

### Community 37 - "Kiểm tra chất lượng"
Cohesion: 0.12
Nodes (13): Vấn đề chất lượng dữ liệu (PDF), Vấn đề chất lượng dữ liệu (PNG), Approval trống là vấn đề có tỷ lệ cao nhất, Độ phân biệt của khóa (PDF), Độ phân biệt của khóa (PNG), InventoryId duy nhất ở mỗi bảng tồn kho, Giá trị thiếu theo cột (PDF), Giá trị thiếu theo cột (PNG) (+5 more)

### Community 38 - "KPI tổng hợp nguồn"
Cohesion: 0.13
Nodes (15): vendor_sales_summary · Bảng tổng hợp KPI theo NCC × sản phẩm, vendor_sales_summary.ActualPrice, vendor_sales_summary.FreightCost, vendor_sales_summary.GrossProfit, vendor_sales_summary.ProfitMargin, vendor_sales_summary.PurchasePrice, vendor_sales_summary.SalestoPurchaseRatio, vendor_sales_summary.StockTurnover (+7 more)

### Community 39 - "Phân tích kích thước"
Cohesion: 0.23
Nodes (6): parsed_frame(), run(), run(), normalize(), parse_size(), ParsedSize

### Community 40 - "Cước và thanh toán"
Cohesion: 0.14
Nodes (14): E181 · Kiểm tra Freight âm, bằng 0 hoặc thiếu theo hóa đơn, E183 · So tỷ lệ cước từ tổng tiền với trung bình tỷ lệ hóa đơn theo NCC, E184 · Phân nhóm PO theo giá trị và so trung vị tỷ lệ cước trong cùng NCC, E185 · Tìm hóa đơn có cước bất thường bằng khoảng tứ phân vị trong nhóm đủ mẫu, E188 · Xử lý PO có tổng trọng số bằng 0 bằng sổ cước chưa phân bổ, E190 · Kiểm tra tổng cước dòng bằng đúng cước từng hóa đơn đã phân bổ, E193 · Tính chi phí nhập gồm tiền mua và cước trên mỗi đơn vị theo SKU, E194 · So ngày xuất hóa đơn với ngày nhận cuối quan sát, ghi nguồn ngày sử dụng (+6 more)

### Community 43 - "KPI nhà cung cấp"
Cohesion: 0.23
Nodes (11): Báo cáo EDA 2024, Cước xấp xỉ 0,5% tiền mua, 18 trong 129 NCC tạo 80% doanh thu, 1.336 hóa đơn lệch số PO, Doanh thu 2024, Quy mô nhà cung cấp (PDF), Quy mô nhà cung cấp (PNG), Tiền mua và cước có hệ số hồi quy log–log 1,00 (+3 more)

### Community 44 - "Danh mục và giá"
Cohesion: 0.17
Nodes (10): Danh mục sản phẩm (PDF), Danh mục sản phẩm (PNG), Trung vị giá niêm yết rượu mạnh cao hơn rượu vang, Biên lợi nhuận theo phân khúc giá (PDF), Biên lợi nhuận theo phân khúc giá (PNG), Rượu vang có biên gộp cao hơn ở cả năm phân khúc, 01_dimensions.sql, dim_product (+2 more)

### Community 46 - "Trường giao dịch mua"
Cohesion: 0.20
Nodes (10): purchases · Giao dịch mua hàng, purchases.Classification, purchases.Dollars, purchases.InvoiceDate, purchases.PayDate, purchases.PODate, purchases.PurchasePrice, purchases.Quantity (+2 more)

### Community 47 - "Thuật toán ghép cụm"
Cohesion: 0.29
Nodes (3): run(), assign_clusters(), _solve()

### Community 48 - "Chỉ số đơn mua"
Cohesion: 0.22
Nodes (9): Thời gian và cước đơn mua (PDF), Thời gian và cước đơn mua (PNG), Đặt đến nhận đủ trung bình 9,9 ngày, cước trung vị 0,5%, Quy mô đơn mua và vận chuyển (PDF), Quy mô đơn mua và vận chuyển (PNG), Đơn nhiều dòng có trung vị thời gian nhận đủ cao hơn, lead_days, mart_po (+1 more)

### Community 49 - "Tập trung nhà cung cấp"
Cohesion: 0.22
Nodes (9): Pareto nhà cung cấp (PDF), Pareto nhà cung cấp (PNG), 18 trong 129 nhà cung cấp tạo 80% doanh thu, Tỷ trọng của mười nhà cung cấp lớn (PDF), Tỷ trọng của mười nhà cung cấp lớn (PNG), Diageo đứng đầu với 15,2% doanh thu và 15,8% tiền mua, 05_vendor_marts.sql, mart_vendor (+1 more)

### Community 50 - "Thư viện Python"
Cohesion: 0.20
Nodes (10): ipykernel>=7.3, jinja2>=3.1, matplotlib>=3.11, nbconvert>=7.17, nbformat>=5.10, numpy>=2.4, pandas>=3.0, pytest>=8 (+2 more)

### Community 51 - "Kiến trúc DuckLake"
Cohesion: 0.36
Nodes (6): E023 · Chọn một nguồn tính chính, ghi nguồn đối soát để tránh nạp hai lần, E023 · DuckDB tính chính, SQLite đối soát, Bronze, Gold, Mart, Silver

### Community 52 - "Trường hóa đơn"
Cohesion: 0.22
Nodes (9): PONumber, vendor_invoice · Hóa đơn nhà cung cấp, vendor_invoice.Approval, vendor_invoice.Dollars, vendor_invoice.Freight, vendor_invoice.InvoiceDate, vendor_invoice.PayDate, vendor_invoice.PODate (+1 more)

### Community 53 - "Trường giao dịch bán"
Cohesion: 0.22
Nodes (9): sales · Giao dịch bán hàng, sales.Classification, sales.ExciseTax, sales.SalesDate, sales.SalesDollars, sales.SalesPrice, sales.SalesQuantity, sales.Size (+1 more)

### Community 54 - "Phân phối mua hàng"
Cohesion: 0.22
Nodes (8): Phân phối dòng mua (PDF), Phân phối dòng mua (PNG), Giá mua đơn vị trung vị 9,22 USD, 03_purchase_marts.sql, mart_purchases_brand, mart_purchases_daily, mart_purchases_vendor_month, sample_purchases

### Community 55 - "Truy vết KPI"
Cohesion: 0.25
Nodes (6): E380 · Lưu sơ đồ nguồn tới đích cho từng KPI kèm quy tắc lọc và phiên bản chạy, ops.lineage, ops.release, ops.rule_result, ops.run, ops.step

### Community 56 - "Bảng giá mua"
Cohesion: 0.25
Nodes (8): purchase_prices · Danh mục sản phẩm & giá, purchase_prices.Classification, purchase_prices.Price, purchase_prices.PurchasePrice, purchase_prices.Size, purchase_prices.Volume, VendorNo, VendorNumber

### Community 57 - "Phân phối bán hàng"
Cohesion: 0.25
Nodes (7): Phân phối dòng bán (PDF), Phân phối dòng bán (PNG), Giá bán đơn vị trung vị 12,99 USD, Dung tích và thuế tiêu thụ (PDF), Dung tích và thuế tiêu thụ (PNG), Chai 750 mL xuất hiện nhiều nhất trên các dòng bán, sample_sales

### Community 58 - "Phân bổ cước"
Cohesion: 0.29
Nodes (5): E186 · Phân bổ cước đã ghép theo tỷ trọng Dollars từng dòng mua trong PO, E187 · Thử phương án theo Quantity, nêu giới hạn khi lốc khác quy cách, E189 · Phân phối cent dư theo phần lẻ lớn nhất, dùng mã dòng ổn định khi hòa, E186 · Phân bổ cước theo Dollars, freight_alloc

### Community 59 - "Cước và kỳ hạn"
Cohesion: 0.33
Nodes (6): E182 · Tính Freight chia Dollars từng hóa đơn, báo mẫu số không hợp lệ, E195 · Tính PayDate trừ InvoiceDate theo hóa đơn và đối chiếu khoảng 35,5 ngày, Cước và kỳ hạn thanh toán (PDF), Cước và kỳ hạn thanh toán (PNG), Thời gian từ hóa đơn đến thanh toán trung bình 35,5 ngày, Nguồn E182_E195_freight_pay

### Community 62 - "Độ nhạy phân bổ"
Cohesion: 0.40
Nodes (5): E191 · Đối chiếu tổng cước theo Store và Brand với tổng phần đã phân bổ, E192 · Đo thay đổi thứ hạng chi phí Brand khi đổi trọng số cước, E292 · Tách cước vốn hóa vào hàng tồn khỏi phương án ghi nhận hết trong kỳ, E335 · Đo mức phụ thuộc thứ hạng cước vào hóa đơn chưa phân giải, Độ nhạy phân bổ cước

## Knowledge Gaps
- **462 isolated node(s):** `E037 · Lô đọc 3.200.000 dòng`, `E002 · Lập danh sách câu hỏi bổ sung hàng mà hai ảnh tồn có thể hỗ trợ`, `E003 · Phân biệt câu hỏi về giá bán thực thu và giá tham chiếu bằng hai phép đo riêng`, `E005 · Xác định đối tượng đọc từng báo cáo và hành động dự kiến sau khi xem`, `E006 · Vẽ luồng đặt hàng → nhận → xuất hóa đơn → trả tiền với cột ngày tương ứng` (+457 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 711 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
1. Bộ 400 phép kiểm EDA nối việc đối soát tồn kho với mô hình Kimball và dashboard Power BI như thế nào?
2. Có thể xác minh 30 liên kết suy luận của Báo cáo EDA 2024 bằng cách nào?
3. E037, E002 và E003 liên hệ thế nào với phần còn lại của dự án?
4. Có nên tách nhóm Đối soát tồn kho với độ gắn kết 0.060455486542443065?
5. Những chương nào của giáo trình Kimball liên quan đến thiết kế kho?
6. Có nên tách nhóm Nạp dữ liệu SQLite với độ gắn kết 0.05575065847234416?
7. Dashboard quản lý kho lấy KPI từ đâu và truy vết về nguồn thế nào?
