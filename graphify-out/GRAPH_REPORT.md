# Graph Report - Kho dữ liệu  (2026-12-13)

## Corpus Check
- 112 files · ~315,688 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 312 file(s) not represented in the graph (top: .csv 299, .log 7, .ipynb 4)
- WARNING: 312 of 506 files seen (62%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 711 nodes · 1280 edges · 40 communities (31 shown, 9 thin omitted)
- Extraction: 79% EXTRACTED · 21% INFERRED · 0% AMBIGUOUS · INFERRED: 270 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `bb685ea1`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Đối soát tồn kho
- Nạp dữ liệu SQLite
- Điều phối kiểm tra EDA
- Phạm vi và quyết định kinh doanh
- Tiền xử lý dữ liệu
- Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến Power BI
- Trực quan hóa Python
- pandas
- 400 việc khám phá dữ liệu Vendor Performance Analysis
- Báo cáo EDA 2024
- 03_purchase_marts.sql
- vendor_brand.sql
- Kiểm tra toán học 40 hình EDA năm 2024
- Phân phối dòng mua (PDF)
- Hiệu quả thương hiệu
- KIEN_TRUC_KHO.md
- 02 Distributions
- Quan hệ cấp cửa hàng
- Từ điển và EDA
- 01 Profiling
- KPI tổng hợp nguồn
- KPI nhà cung cấp
- Danh mục và giá
- Trường giao dịch mua
- Chỉ số đơn mua
- Tập trung nhà cung cấp
- Thư viện Python
- Trường hóa đơn
- Trường giao dịch bán
- Bảng giá mua
- Phân phối bán hàng

## God Nodes (most connected - your core abstractions)
1. `Báo cáo EDA 2024` - 44 edges
2. `fmt()` - 34 edges
3. `400 việc khám phá dữ liệu Vendor Performance Analysis` - 27 edges
4. `Pipeline SQLite phục vụ notebook` - 24 edges
5. `create_subplots()` - 23 edges
6. `purchases` - 23 edges
7. `sales` - 23 edges
8. `vendor_sales_summary · Bảng tổng hợp KPI theo NCC × sản phẩm` - 22 edges
9. `purchases · Giao dịch mua hàng` - 16 edges
10. `build_marts()` - 15 edges

## Surprising Connections (you probably didn't know these)
- `Báo cáo EDA 2024` --references--> `build_marts()`  [EXTRACTED]
  reports/eda_findings.md → src/data_loader.py
- `Hiện diện của InventoryId (PDF)` --shares_data_with--> `begin_inventory`  [INFERRED]
  eda_extension/evidence/13/E242_presence_combos.pdf → sql/staging/00_schema.sql
- `Số dư cuối ngày của năm mã mẫu (PDF)` --shares_data_with--> `begin_inventory`  [INFERRED]
  eda_extension/evidence/14/E265_sample_balance.pdf → sql/staging/00_schema.sql
- `Cầu nối giá trị tồn kho (PDF)` --shares_data_with--> `begin_inventory`  [INFERRED]
  eda_extension/evidence/15/E284_value_bridge.pdf → sql/staging/00_schema.sql
- `Hiện diện của InventoryId (PDF)` --shares_data_with--> `end_inventory`  [INFERRED]
  eda_extension/evidence/13/E242_presence_combos.pdf → sql/staging/00_schema.sql

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Nguồn tạo KPI theo NCC và Brand** — data_data_dictionary_vendor_sales_summary, data_data_dictionary_purchases, data_data_dictionary_sales, data_data_dictionary_purchase_prices, data_data_dictionary_vendor_invoice [EXTRACTED 1.00]

## Communities (40 total, 9 thin omitted)

### Community 0 - "Đối soát tồn kho"
Cohesion: 0.06
Nodes (50): Cửa hàng hoạt động theo ngày (PDF), Cửa hàng hoạt động theo ngày (PNG), Số cửa hàng bán ổn định hơn số cửa hàng nhận hàng, Nguồn E093_stores_active_daily, Khoảng nhận hàng theo nhà cung cấp (PDF), Khoảng nhận hàng theo nhà cung cấp (PNG), 12 nhãn hàng đổi nhà cung cấp quanh đầu tháng 7, Nguồn E130_multi_vendor_timeline (+42 more)

### Community 1 - "Nạp dữ liệu SQLite"
Cohesion: 0.05
Nodes (28): E023 · DuckDB tính chính, SQLite đối soát, Vendor Performance Analysis 2024, analytics.db, Pipeline SQLite phục vụ notebook, staging.db, build_marts(), build_profile(), build_staging() (+20 more)

### Community 2 - "Điều phối kiểm tra EDA"
Cohesion: 0.07
Nodes (17): run(), sq(), connect(), Ctx, Item, _s(), sha256(), write_progress() (+9 more)

### Community 3 - "Phạm vi và quyết định kinh doanh"
Cohesion: 0.29
Nodes (7): Đặt, nhận, xuất hóa đơn và thanh toán, Độ nhạy phân bổ cước, Sự kiện tồn không quan sát được, onHand là số đo bán cộng, Ba câu hỏi ưu tiên, Phạm vi và quyết định kinh doanh, Rà soát NCC theo chi tiêu, tốc độ và độ phủ

### Community 4 - "Tiền xử lý dữ liệu"
Cohesion: 0.07
Nodes (24): add_class_name(), describe_distribution(), fmt_money(), gini(), hhi(), iqr_bounds(), month_label(), n_to_reach_share() (+16 more)

### Community 5 - "Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến Power BI"
Cohesion: 0.06
Nodes (33): 10. Kiểm toán quy trình bàn giao cho Claude, 11. Nguồn và phạm vi kiểm chứng, 1. Phạm vi và điểm xuất phát, 2.1. Hợp đồng nguồn và thay đổi schema, 2. Luồng vật lý và luồng điều khiển, 3.1. Ma trận quy trình và chiều dùng chung, 3.2. Số dư và phép nối an toàn, 3.3. Ghép đơn mua và hóa đơn bằng tối ưu tổ hợp (+25 more)

### Community 6 - "Trực quan hóa Python"
Cohesion: 0.06
Nodes (13): bar(), barh(), boxplot(), fit_line(), fmt_axis(), heatmap(), hist(), lines() (+5 more)

### Community 7 - "pandas"
Cohesion: 0.05
Nodes (34): cols_exist(), run(), run(), run(), run(), parsed_frame(), run(), run() (+26 more)

### Community 8 - "400 việc khám phá dữ liệu Vendor Performance Analysis"
Cohesion: 0.07
Nodes (27): 01 · Phạm vi và quyết định kinh doanh, 02 · Kiểm kê nguồn và khả năng tái lập, 03 · Chất lượng và miền giá trị, 04 · Khóa và quan hệ, 05 · Lịch và khoảng trống quan sát, 06 · Sản phẩm và quy cách, 07 · Nhà cung cấp và cửa hàng, 08 · Giao dịch mua và đợt nhận (+19 more)

### Community 9 - "Báo cáo EDA 2024"
Cohesion: 0.29
Nodes (6): Doanh thu theo tháng và loại rượu (PDF), Doanh thu theo tháng và loại rượu (PNG), Tháng 12 dẫn đầu doanh thu, tiếp theo là tháng 7, So sánh mua và bán theo tháng (PDF), So sánh mua và bán theo tháng (PNG), Lượng bán vượt lượng mua vào tháng 4, 7 và 12

### Community 10 - "03_purchase_marts.sql"
Cohesion: 0.13
Nodes (15): Kiểm tra nhất quán (PDF), Kiểm tra nhất quán (PNG), Nhóm hóa đơn có một kiểm tra báo lỗi, Ghép lại hóa đơn (PDF), Ghép lại hóa đơn (PNG), Quý IV sử dụng ghép nhà cung cấp, số lượng và tiền, 03_purchase_marts.sql, lead_days (+7 more)

### Community 11 - "vendor_brand.sql"
Cohesion: 0.22
Nodes (9): Phân phối chỉ số sản phẩm (PDF), Phân phối chỉ số sản phẩm (PNG), Biên lợi nhuận gộp trung vị 30,78%, Tương quan Spearman theo sản phẩm (PDF), Tương quan Spearman theo sản phẩm (PNG), Lượng mua và lượng bán tương quan thuận mạnh, Quan hệ giá và lượng bán (PDF), Quan hệ giá và lượng bán (PNG) (+1 more)

### Community 12 - "Kiểm tra toán học 40 hình EDA năm 2024"
Cohesion: 0.33
Nodes (5): Hồ sơ và phân phối, Kiểm tra mở rộng, Kiểm tra toán học 40 hình EDA năm 2024, Những gì đã sửa sau khi kiểm tra, Quan hệ và chỉ số

### Community 13 - "Phân phối dòng mua (PDF)"
Cohesion: 0.40
Nodes (4): Phân phối dòng mua (PDF), Phân phối dòng mua (PNG), Giá mua đơn vị trung vị 9,22 USD, sample_purchases

### Community 19 - "Hiệu quả thương hiệu"
Cohesion: 0.16
Nodes (12): E186 · Phân bổ cước theo Dollars, 524 ứng viên khuyến mãi, 1.280 sản phẩm chậm luân chuyển, Ma trận hành động theo sản phẩm (PDF), Ma trận hành động theo sản phẩm (PNG), Nhóm ứng viên khuyến mãi có doanh thu thấp và biên gộp cao, freight_alloc, gross_profit (+4 more)

### Community 20 - "KIEN_TRUC_KHO.md"
Cohesion: 0.31
Nodes (4): Từ điển dữ liệu Vendor Performance Analysis, E037 · Lô đọc 3.200.000 dòng, E119 · Lịch sử thuộc tính sản phẩm, E260 · Điều kiện cân đối tồn kho

### Community 26 - "02 Distributions"
Cohesion: 0.16
Nodes (11): Đỉnh doanh thu tháng 7 và 12, Doanh thu theo ngày trong tuần (PDF), Doanh thu theo ngày trong tuần (PNG), Thứ Ba có doanh thu trung bình cao nhất, 04_inventory_marts.sql, begin_value, end_value, mart_inventory (+3 more)

### Community 33 - "Quan hệ cấp cửa hàng"
Cohesion: 0.15
Nodes (14): Tồn kho và doanh thu cửa hàng (PDF), Tồn kho và doanh thu cửa hàng (PNG), Giá trị tồn trung bình tương quan thuận với doanh thu năm, Mùa vụ của 20 cửa hàng lớn (PDF), Mùa vụ của 20 cửa hàng lớn (PNG), Tỷ trọng doanh thu thường tăng trong tháng 7 và 12, Mùa vụ của tám nhà cung cấp lớn (PDF), Mùa vụ của tám nhà cung cấp lớn (PNG) (+6 more)

### Community 35 - "Từ điển và EDA"
Cohesion: 0.17
Nodes (13): begin_inventory · Tồn kho đầu kỳ, begin_inventory.onHand, begin_inventory.Price, begin_inventory.Size, begin_inventory.startDate, City, end_inventory · Tồn kho cuối kỳ, end_inventory.endDate (+5 more)

### Community 37 - "01 Profiling"
Cohesion: 0.06
Nodes (29): Cân đối 276.389 mã tồn, Phạm vi ngày dữ liệu (PDF), Phạm vi ngày dữ liệu (PNG), Ngày đặt hàng bắt đầu năm 2023 và thanh toán kéo sang năm 2025, Vấn đề chất lượng dữ liệu (PDF), Vấn đề chất lượng dữ liệu (PNG), Approval trống là vấn đề có tỷ lệ cao nhất, Độ phân biệt của khóa (PDF) (+21 more)

### Community 38 - "KPI tổng hợp nguồn"
Cohesion: 0.13
Nodes (15): vendor_sales_summary · Bảng tổng hợp KPI theo NCC × sản phẩm, vendor_sales_summary.ActualPrice, vendor_sales_summary.FreightCost, vendor_sales_summary.GrossProfit, vendor_sales_summary.ProfitMargin, vendor_sales_summary.PurchasePrice, vendor_sales_summary.SalestoPurchaseRatio, vendor_sales_summary.StockTurnover (+7 more)

### Community 43 - "KPI nhà cung cấp"
Cohesion: 0.20
Nodes (10): 18 trong 129 NCC tạo 80% doanh thu, Quy mô nhà cung cấp (PDF), Quy mô nhà cung cấp (PNG), Tiền mua và cước có hệ số hồi quy log–log 1,00, Doanh thu và chi phí năm 2024 (PDF), Doanh thu và chi phí năm 2024 (PNG), Doanh thu 452,06 triệu USD trừ tiền mua và cước còn 128,52 triệu USD, 05_vendor_marts.sql (+2 more)

### Community 44 - "Danh mục và giá"
Cohesion: 0.17
Nodes (10): Danh mục sản phẩm (PDF), Danh mục sản phẩm (PNG), Trung vị giá niêm yết rượu mạnh cao hơn rượu vang, Biên lợi nhuận theo phân khúc giá (PDF), Biên lợi nhuận theo phân khúc giá (PNG), Rượu vang có biên gộp cao hơn ở cả năm phân khúc, 01_dimensions.sql, dim_product (+2 more)

### Community 46 - "Trường giao dịch mua"
Cohesion: 0.20
Nodes (10): purchases · Giao dịch mua hàng, purchases.Classification, purchases.Dollars, purchases.InvoiceDate, purchases.PayDate, purchases.PODate, purchases.PurchasePrice, purchases.Quantity (+2 more)

### Community 48 - "Chỉ số đơn mua"
Cohesion: 0.33
Nodes (6): Thời gian và cước đơn mua (PDF), Thời gian và cước đơn mua (PNG), Đặt đến nhận đủ trung bình 9,9 ngày, cước trung vị 0,5%, Quy mô đơn mua và vận chuyển (PDF), Quy mô đơn mua và vận chuyển (PNG), Đơn nhiều dòng có trung vị thời gian nhận đủ cao hơn

### Community 49 - "Tập trung nhà cung cấp"
Cohesion: 0.19
Nodes (12): E269 · Cờ bất định unc_missing, Ngày thiếu bán 27/03 và 24/11, Báo cáo EDA 2024, Cước xấp xỉ 0,5% tiền mua, 1.336 hóa đơn lệch số PO, Doanh thu 2024, Pareto nhà cung cấp (PDF), Pareto nhà cung cấp (PNG) (+4 more)

### Community 50 - "Thư viện Python"
Cohesion: 0.20
Nodes (10): ipykernel>=7.3, jinja2>=3.1, matplotlib>=3.11, nbconvert>=7.17, nbformat>=5.10, numpy>=2.4, pandas>=3.0, pytest>=8 (+2 more)

### Community 52 - "Trường hóa đơn"
Cohesion: 0.18
Nodes (11): PONumber, vendor_invoice · Hóa đơn nhà cung cấp, vendor_invoice.Approval, vendor_invoice.Dollars, vendor_invoice.Freight, vendor_invoice.InvoiceDate, vendor_invoice.PayDate, vendor_invoice.PODate (+3 more)

### Community 53 - "Trường giao dịch bán"
Cohesion: 0.22
Nodes (9): sales · Giao dịch bán hàng, sales.Classification, sales.ExciseTax, sales.SalesDate, sales.SalesDollars, sales.SalesPrice, sales.SalesQuantity, sales.Size (+1 more)

### Community 56 - "Bảng giá mua"
Cohesion: 0.29
Nodes (7): Brand, purchase_prices · Danh mục sản phẩm & giá, purchase_prices.Classification, purchase_prices.Price, purchase_prices.PurchasePrice, purchase_prices.Size, purchase_prices.Volume

### Community 57 - "Phân phối bán hàng"
Cohesion: 0.25
Nodes (7): Phân phối dòng bán (PDF), Phân phối dòng bán (PNG), Giá bán đơn vị trung vị 12,99 USD, Dung tích và thuế tiêu thụ (PDF), Dung tích và thuế tiêu thụ (PNG), Chai 750 mL xuất hiện nhiều nhất trên các dòng bán, sample_sales

## Knowledge Gaps
- **119 isolated node(s):** `Số cửa hàng bán ổn định hơn số cửa hàng nhận hàng`, `12 nhãn hàng đổi nhà cung cấp quanh đầu tháng 7`, `Phần lớn đơn chỉ nhận một phần vào ngày đầu`, `Tỷ lệ lệch khi nối số PO tăng mạnh từ 25/09/2024`, `Thời gian từ hóa đơn đến thanh toán trung bình 35,5 ngày` (+114 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 303 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Báo cáo EDA 2024` connect `Tập trung nhà cung cấp` to `Đối soát tồn kho`, `Nạp dữ liệu SQLite`, `Quan hệ cấp cửa hàng`, `01 Profiling`, `Báo cáo EDA 2024`, `03_purchase_marts.sql`, `KPI nhà cung cấp`, `vendor_brand.sql`, `Danh mục và giá`, `Phân phối dòng mua (PDF)`, `Chỉ số đơn mua`, `Thư viện Python`, `Hiệu quả thương hiệu`, `KIEN_TRUC_KHO.md`, `Phân phối bán hàng`, `02 Distributions`?**
  _High betweenness centrality (0.284) - this node is a cross-community bridge._
- **Are the 30 inferred relationships involving `Báo cáo EDA 2024` (e.g. with `Kiểm tra nhất quán (PDF)` and `Phạm vi ngày dữ liệu (PDF)`) actually correct?**
  _`Báo cáo EDA 2024` has 30 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Số cửa hàng bán ổn định hơn số cửa hàng nhận hàng`, `12 nhãn hàng đổi nhà cung cấp quanh đầu tháng 7`, `Phần lớn đơn chỉ nhận một phần vào ngày đầu` to the rest of the system?**
  _119 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Đối soát tồn kho` be split into smaller, more focused modules?**
  _Cohesion score 0.061072261072261075 - nodes in this community are weakly interconnected._
- **Why does `Vendor Performance Analysis 2024` connect `Nạp dữ liệu SQLite` to `Tiền xử lý dữ liệu`, `Trực quan hóa Python`, `Tập trung nhà cung cấp`, `Thư viện Python`, `KIEN_TRUC_KHO.md`?**
  _High betweenness centrality (0.168) - this node is a cross-community bridge._
- **Should `Nạp dữ liệu SQLite` be split into smaller, more focused modules?**
  _Cohesion score 0.054987212276214836 - nodes in this community are weakly interconnected._
- **Why does `Pipeline SQLite phục vụ notebook` connect `Nạp dữ liệu SQLite` to `Đối soát tồn kho`, `Quan hệ cấp cửa hàng`, `01 Profiling`, `03_purchase_marts.sql`, `KPI nhà cung cấp`, `Danh mục và giá`, `Hiệu quả thương hiệu`, `KIEN_TRUC_KHO.md`, `02 Distributions`?**
  _High betweenness centrality (0.162) - this node is a cross-community bridge._