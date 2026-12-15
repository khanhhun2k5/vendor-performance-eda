# Graph Report - Kho dữ liệu  (2026-12-15)

## Corpus Check
- 199 files · ~639,407 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 352 file(s) not represented in the graph (top: .csv 300, .tmdl 22, .parquet 12)
- WARNING: 352 of 653 files seen (54%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 2388 nodes · 3123 edges · 126 communities (107 shown, 19 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 280 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `39564bd8`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Đối soát tồn kho
- test_pipeline.py
- common.py
- app.js
- Tiền xử lý dữ liệu
- Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến Power BI
- Trực quan hóa Python
- pandas
- 400 việc khám phá dữ liệu Vendor Performance Analysis
- 02 Distributions
- 01 Profiling
- 03_purchase_marts.sql
- Kiểm tra toán học 40 hình EDA năm 2024
- Ctx
- figstyle.py
- 3. Mỗi dashboard tối thiểu hiển thị gì? Dùng biểu đồ nào?
- mart_vendor_brand
- Báo cáo EDA 2024
- g12.py
- g09.py
- Dashboard OLAP tương tác: Vendor Performance Analysis 2024
- Vấn đề chất lượng dữ liệu (PDF)
- Tối ưu hóa điều chuyển hàng tồn kho giữa các cửa hàng
- build_powerbi.py
- position
- Quan hệ cấp cửa hàng
- charts.js
- Từ điển và EDA
- engine.js
- KPI tổng hợp nguồn
- position
- Checklist_giao_dien_dashboard_300_9105243f.md
- position
- position
- position
- Danh mục sản phẩm (PDF)
- position
- Trường giao dịch mua
- position
- position
- Tập trung nhà cung cấp
- Thư viện Python
- position
- Trường hóa đơn
- Trường giao dịch bán
- position
- position
- Bảng giá mua
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- settings
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- position
- query
- data_loader.py
- sqlite3
- Báo cáo EDA 2024
- build_cube.py
- 45ace81e00a052d6a/page.json
- 675c305754b35d8a8/page.json
- 978a1a7a21135577a/page.json
- a561de60059a5b958/page.json
- e811921950a050c0b/page.json
- common.py
- sample_sales.sql
- g02.py
- pages.json
- version.json
- Visual
- hist
- g10.py
- VPA Dashboard OLAP trong Power BI

## God Nodes (most connected - your core abstractions)
1. `Báo cáo EDA 2024` - 46 edges
2. `fmt()` - 34 edges
3. `400 việc khám phá dữ liệu Vendor Performance Analysis` - 27 edges
4. `render()` - 26 edges
5. `Pipeline SQLite phục vụ notebook` - 24 edges
6. `create_subplots()` - 23 edges
7. `purchases` - 23 edges
8. `sales` - 23 edges
9. `vendor_sales_summary · Bảng tổng hợp KPI theo NCC × sản phẩm` - 22 edges
10. `purchases · Giao dịch mua hàng` - 16 edges

## Surprising Connections (you probably didn't know these)
- `Pipeline SQLite phục vụ notebook` --references--> `query()`  [EXTRACTED]
  sql/README.md → src/data_loader.py
- `Pipeline SQLite phục vụ notebook` --references--> `list_queries()`  [EXTRACTED]
  sql/README.md → src/data_loader.py
- `Báo cáo EDA 2024` --references--> `build_marts()`  [EXTRACTED]
  reports/eda_findings.md → src/data_loader.py
- `Hiện diện của InventoryId (PDF)` --shares_data_with--> `begin_inventory`  [INFERRED]
  eda_extension/evidence/13/E242_presence_combos.pdf → sql/staging/00_schema.sql
- `Số dư cuối ngày của năm mã mẫu (PDF)` --shares_data_with--> `begin_inventory`  [INFERRED]
  eda_extension/evidence/14/E265_sample_balance.pdf → sql/staging/00_schema.sql

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Nguồn tạo KPI theo NCC và Brand** — data_data_dictionary_vendor_sales_summary, data_data_dictionary_purchases, data_data_dictionary_sales, data_data_dictionary_purchase_prices, data_data_dictionary_vendor_invoice [EXTRACTED 1.00]

## Communities (126 total, 19 thin omitted)

### Community 0 - "Đối soát tồn kho"
Cohesion: 0.06
Nodes (50): Cửa hàng hoạt động theo ngày (PDF), Cửa hàng hoạt động theo ngày (PNG), Số cửa hàng bán ổn định hơn số cửa hàng nhận hàng, Nguồn E093_stores_active_daily, Khoảng nhận hàng theo nhà cung cấp (PDF), Khoảng nhận hàng theo nhà cung cấp (PNG), 12 nhãn hàng đổi nhà cung cấp quanh đầu tháng 7, Nguồn E130_multi_vendor_timeline (+42 more)

### Community 1 - "test_pipeline.py"
Cohesion: 0.15
Nodes (5): built(), _one(), test_dimensions_cleaned(), test_vendor_brand_full_join_and_kpis(), test_vendor_freight_matches_reference()

### Community 2 - "common.py"
Cohesion: 0.17
Nodes (8): Item, write_progress(), build(), first_evidence(), main(), read_progress(), run_groups(), update_checklist()

### Community 3 - "app.js"
Cohesion: 0.12
Nodes (47): applyPreset(), applyShell(), attrOptions(), bindDD(), buildFilterBar(), buildPresets(), compareTable(), downloadCsv() (+39 more)

### Community 4 - "Tiền xử lý dữ liệu"
Cohesion: 0.07
Nodes (24): add_class_name(), describe_distribution(), fmt_money(), gini(), hhi(), iqr_bounds(), month_label(), n_to_reach_share() (+16 more)

### Community 5 - "Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến Power BI"
Cohesion: 0.06
Nodes (33): 10. Kiểm toán quy trình bàn giao cho Claude, 11. Nguồn và phạm vi kiểm chứng, 1. Phạm vi và điểm xuất phát, 2.1. Hợp đồng nguồn và thay đổi schema, 2. Luồng vật lý và luồng điều khiển, 3.1. Ma trận quy trình và chiều dùng chung, 3.2. Số dư và phép nối an toàn, 3.3. Ghép đơn mua và hóa đơn bằng tối ưu tổ hợp (+25 more)

### Community 6 - "Trực quan hóa Python"
Cohesion: 0.07
Nodes (11): bar(), barh(), boxplot(), fit_line(), fmt_axis(), heatmap(), lines(), new_figure() (+3 more)

### Community 7 - "pandas"
Cohesion: 0.13
Nodes (13): run(), run(), run(), parsed_frame(), run(), run(), run(), run() (+5 more)

### Community 8 - "400 việc khám phá dữ liệu Vendor Performance Analysis"
Cohesion: 0.07
Nodes (27): 01 · Phạm vi và quyết định kinh doanh, 02 · Kiểm kê nguồn và khả năng tái lập, 03 · Chất lượng và miền giá trị, 04 · Khóa và quan hệ, 05 · Lịch và khoảng trống quan sát, 06 · Sản phẩm và quy cách, 07 · Nhà cung cấp và cửa hàng, 08 · Giao dịch mua và đợt nhận (+19 more)

### Community 9 - "02 Distributions"
Cohesion: 0.12
Nodes (15): Đỉnh doanh thu tháng 7 và 12, Doanh thu theo tháng và loại rượu (PDF), Doanh thu theo tháng và loại rượu (PNG), Tháng 12 dẫn đầu doanh thu, tiếp theo là tháng 7, Doanh thu theo ngày trong tuần (PDF), Doanh thu theo ngày trong tuần (PNG), Thứ Ba có doanh thu trung bình cao nhất, So sánh mua và bán theo tháng (PDF) (+7 more)

### Community 10 - "01 Profiling"
Cohesion: 0.09
Nodes (20): Cân đối 276.389 mã tồn, Kiểm tra nhất quán (PDF), Kiểm tra nhất quán (PNG), Nhóm hóa đơn có một kiểm tra báo lỗi, Phạm vi ngày dữ liệu (PDF), Phạm vi ngày dữ liệu (PNG), Ngày đặt hàng bắt đầu năm 2023 và thanh toán kéo sang năm 2025, Ghép lại hóa đơn (PDF) (+12 more)

### Community 11 - "03_purchase_marts.sql"
Cohesion: 0.11
Nodes (17): Thời gian và cước đơn mua (PDF), Thời gian và cước đơn mua (PNG), Đặt đến nhận đủ trung bình 9,9 ngày, cước trung vị 0,5%, Phân phối dòng mua (PDF), Phân phối dòng mua (PNG), Giá mua đơn vị trung vị 9,22 USD, Quy mô đơn mua và vận chuyển (PDF), Quy mô đơn mua và vận chuyển (PNG) (+9 more)

### Community 12 - "Kiểm tra toán học 40 hình EDA năm 2024"
Cohesion: 0.33
Nodes (5): Hồ sơ và phân phối, Kiểm tra mở rộng, Kiểm tra toán học 40 hình EDA năm 2024, Những gì đã sửa sau khi kiểm tra, Quan hệ và chỉ số

### Community 17 - "figstyle.py"
Cohesion: 0.14
Nodes (10): run(), hhi(), run(), annotate_bars(), apply_publication_style(), FigureStyle, make_grouped_bar(), make_heatmap() (+2 more)

### Community 18 - "3. Mỗi dashboard tối thiểu hiển thị gì? Dùng biểu đồ nào?"
Cohesion: 0.18
Nodes (11): 1. Có những loại dashboard nào? Chọn loại nào, vì sao?, 2. Có mấy dashboard? Là những dashboard nào? Dựa vào đâu?, 3. Mỗi dashboard tối thiểu hiển thị gì? Dùng biểu đồ nào?, 4. Bảng màu, Thiết kế giao diện dashboard Power BI · Vendor Performance 2024, Trang 1 · Tổng quan điều hành, Trang 2 · Hiệu quả nhà cung cấp, Trang 3 · Sản phẩm & phân khúc giá (+3 more)

### Community 19 - "mart_vendor_brand"
Cohesion: 0.10
Nodes (21): E186 · Phân bổ cước theo Dollars, 524 ứng viên khuyến mãi, 1.280 sản phẩm chậm luân chuyển, Phân phối chỉ số sản phẩm (PDF), Phân phối chỉ số sản phẩm (PNG), Biên lợi nhuận gộp trung vị 30,78%, Tương quan Spearman theo sản phẩm (PDF), Tương quan Spearman theo sản phẩm (PNG) (+13 more)

### Community 20 - "Báo cáo EDA 2024"
Cohesion: 0.13
Nodes (13): Từ điển dữ liệu Vendor Performance Analysis, Đặt, nhận, xuất hóa đơn và thanh toán, Độ nhạy phân bổ cước, Sự kiện tồn không quan sát được, onHand là số đo bán cộng, Ba câu hỏi ưu tiên, Phạm vi và quyết định kinh doanh, Rà soát NCC theo chi tiêu, tốc độ và độ phủ (+5 more)

### Community 21 - "g12.py"
Cohesion: 0.33
Nodes (4): run(), normalize(), parse_size(), ParsedSize

### Community 22 - "g09.py"
Cohesion: 0.29
Nodes (3): run(), assign_clusters(), _solve()

### Community 26 - "Dashboard OLAP tương tác: Vendor Performance Analysis 2024"
Cohesion: 0.10
Nodes (19): 1. Mục tiêu và nguyên tắc, 2.1 Quy trình 4 bước (ch.2, tr.38; chi tiết ch.3), 2.2 Bốn bảng fact và ba loại fact table (ch.2, tr.43–44), 2.3 Ma trận bus (ch.2, tr.52–53; ch.4), 2.4 Các kỹ thuật Kimball được áp dụng, 2. Mô hình chiều (dimensional model), 3.1 Các phép toán OLAP và cách thao tác, 3.2 Xử lý tính cộng dồn (+11 more)

### Community 29 - "Vấn đề chất lượng dữ liệu (PDF)"
Cohesion: 0.12
Nodes (13): Vấn đề chất lượng dữ liệu (PDF), Vấn đề chất lượng dữ liệu (PNG), Approval trống là vấn đề có tỷ lệ cao nhất, Độ phân biệt của khóa (PDF), Độ phân biệt của khóa (PNG), InventoryId duy nhất ở mỗi bảng tồn kho, Giá trị thiếu theo cột (PDF), Giá trị thiếu theo cột (PNG) (+5 more)

### Community 30 - "Tối ưu hóa điều chuyển hàng tồn kho giữa các cửa hàng"
Cohesion: 0.20
Nodes (10): 1. Quyết định cần hỗ trợ, 2. Từ dữ liệu hiện có đến cơ hội điều chuyển, 3. Lập kế hoạch điều chuyển, 4. Tổ chức kho dữ liệu và Power BI, 5. Chứng minh kết quả, 6. Thứ tự triển khai, Một dòng đề xuất có thể giải thích, Thử nghiệm tại mốc 31/12/2024 (+2 more)

### Community 31 - "build_powerbi.py"
Cohesion: 0.10
Nodes (35): build_report(), build_visual(), dashboard_module(), main(), npm_tools(), replace_once(), build_model(), build_pages() (+27 more)

### Community 32 - "position"
Cohesion: 0.07
Nodes (28): fieldParameters, projections, name, position, height, tabOrder, width, x (+20 more)

### Community 33 - "Quan hệ cấp cửa hàng"
Cohesion: 0.10
Nodes (20): Tồn kho và doanh thu cửa hàng (PDF), Tồn kho và doanh thu cửa hàng (PNG), Giá trị tồn trung bình tương quan thuận với doanh thu năm, Mùa vụ của 20 cửa hàng lớn (PDF), Mùa vụ của 20 cửa hàng lớn (PNG), Tỷ trọng doanh thu thường tăng trong tháng 7 và 12, Mùa vụ của tám nhà cung cấp lớn (PDF), Mùa vụ của tám nhà cung cấp lớn (PNG) (+12 more)

### Community 35 - "Từ điển và EDA"
Cohesion: 0.16
Nodes (14): begin_inventory · Tồn kho đầu kỳ, begin_inventory.onHand, begin_inventory.Price, begin_inventory.Size, begin_inventory.startDate, Brand, City, end_inventory · Tồn kho cuối kỳ (+6 more)

### Community 38 - "KPI tổng hợp nguồn"
Cohesion: 0.13
Nodes (15): vendor_sales_summary · Bảng tổng hợp KPI theo NCC × sản phẩm, vendor_sales_summary.ActualPrice, vendor_sales_summary.FreightCost, vendor_sales_summary.GrossProfit, vendor_sales_summary.ProfitMargin, vendor_sales_summary.PurchasePrice, vendor_sales_summary.SalestoPurchaseRatio, vendor_sales_summary.StockTurnover (+7 more)

### Community 39 - "position"
Cohesion: 0.07
Nodes (27): name, data, general, header, items, selection, position, height (+19 more)

### Community 41 - "position"
Cohesion: 0.07
Nodes (27): name, data, general, header, items, selection, position, height (+19 more)

### Community 42 - "position"
Cohesion: 0.07
Nodes (27): name, data, general, header, items, selection, position, height (+19 more)

### Community 43 - "position"
Cohesion: 0.07
Nodes (27): name, data, general, header, items, selection, position, height (+19 more)

### Community 44 - "Danh mục sản phẩm (PDF)"
Cohesion: 0.22
Nodes (7): Danh mục sản phẩm (PDF), Danh mục sản phẩm (PNG), Trung vị giá niêm yết rượu mạnh cao hơn rượu vang, Biên lợi nhuận theo phân khúc giá (PDF), Biên lợi nhuận theo phân khúc giá (PNG), Rượu vang có biên gộp cao hơn ở cả năm phân khúc, dim_product

### Community 45 - "position"
Cohesion: 0.07
Nodes (27): name, data, general, header, items, selection, position, height (+19 more)

### Community 46 - "Trường giao dịch mua"
Cohesion: 0.20
Nodes (10): purchases · Giao dịch mua hàng, purchases.Classification, purchases.Dollars, purchases.InvoiceDate, purchases.PayDate, purchases.PODate, purchases.PurchasePrice, purchases.Quantity (+2 more)

### Community 47 - "position"
Cohesion: 0.07
Nodes (27): name, data, general, header, items, selection, position, height (+19 more)

### Community 48 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 49 - "Tập trung nhà cung cấp"
Cohesion: 0.22
Nodes (9): Pareto nhà cung cấp (PDF), Pareto nhà cung cấp (PNG), 18 trong 129 nhà cung cấp tạo 80% doanh thu, Tỷ trọng của mười nhà cung cấp lớn (PDF), Tỷ trọng của mười nhà cung cấp lớn (PNG), Diageo đứng đầu với 15,2% doanh thu và 15,8% tiền mua, 05_vendor_marts.sql, mart_vendor (+1 more)

### Community 50 - "Thư viện Python"
Cohesion: 0.20
Nodes (10): ipykernel>=7.3, jinja2>=3.1, matplotlib>=3.11, nbconvert>=7.17, nbformat>=5.10, numpy>=2.4, pandas>=3.0, pytest>=8 (+2 more)

### Community 51 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 52 - "Trường hóa đơn"
Cohesion: 0.22
Nodes (9): PONumber, vendor_invoice · Hóa đơn nhà cung cấp, vendor_invoice.Approval, vendor_invoice.Dollars, vendor_invoice.Freight, vendor_invoice.InvoiceDate, vendor_invoice.PayDate, vendor_invoice.PODate (+1 more)

### Community 53 - "Trường giao dịch bán"
Cohesion: 0.22
Nodes (9): sales · Giao dịch bán hàng, sales.Classification, sales.ExciseTax, sales.SalesDate, sales.SalesDollars, sales.SalesPrice, sales.SalesQuantity, sales.Size (+1 more)

### Community 54 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 55 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 56 - "Bảng giá mua"
Cohesion: 0.25
Nodes (8): purchase_prices · Danh mục sản phẩm & giá, purchase_prices.Classification, purchase_prices.Price, purchase_prices.PurchasePrice, purchase_prices.Size, purchase_prices.Volume, VendorNo, VendorNumber

### Community 57 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 58 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 59 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 60 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 61 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 62 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 63 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 64 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 66 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 67 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 68 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 69 - "position"
Cohesion: 0.07
Nodes (26): name, data, header, items, selection, position, height, tabOrder (+18 more)

### Community 70 - "position"
Cohesion: 0.08
Nodes (25): projections, name, position, height, tabOrder, width, x, y (+17 more)

### Community 71 - "position"
Cohesion: 0.08
Nodes (25): projections, name, label, layout, value, position, height, tabOrder (+17 more)

### Community 72 - "position"
Cohesion: 0.08
Nodes (25): projections, name, label, layout, value, position, height, tabOrder (+17 more)

### Community 73 - "position"
Cohesion: 0.08
Nodes (25): projections, name, label, layout, value, position, height, tabOrder (+17 more)

### Community 74 - "position"
Cohesion: 0.08
Nodes (25): fieldParameters, projections, name, position, height, tabOrder, width, x (+17 more)

### Community 75 - "position"
Cohesion: 0.08
Nodes (24): projections, name, position, height, tabOrder, width, x, y (+16 more)

### Community 76 - "position"
Cohesion: 0.08
Nodes (23): projections, name, position, height, tabOrder, width, x, y (+15 more)

### Community 77 - "position"
Cohesion: 0.08
Nodes (23): name, position, height, tabOrder, width, x, y, z (+15 more)

### Community 78 - "position"
Cohesion: 0.08
Nodes (23): projections, name, position, height, tabOrder, width, x, y (+15 more)

### Community 79 - "position"
Cohesion: 0.08
Nodes (23): projections, name, position, height, tabOrder, width, x, y (+15 more)

### Community 80 - "position"
Cohesion: 0.08
Nodes (23): projections, name, position, height, tabOrder, width, x, y (+15 more)

### Community 81 - "position"
Cohesion: 0.08
Nodes (23): name, position, height, tabOrder, width, x, y, z (+15 more)

### Community 82 - "position"
Cohesion: 0.08
Nodes (23): projections, projections, name, position, height, tabOrder, width, x (+15 more)

### Community 83 - "position"
Cohesion: 0.09
Nodes (22): name, fill, layout, pages, text, position, height, tabOrder (+14 more)

### Community 84 - "position"
Cohesion: 0.09
Nodes (22): name, fill, layout, pages, text, position, height, tabOrder (+14 more)

### Community 85 - "position"
Cohesion: 0.09
Nodes (22): name, fill, layout, pages, text, position, height, tabOrder (+14 more)

### Community 86 - "position"
Cohesion: 0.09
Nodes (22): name, fill, layout, pages, text, position, height, tabOrder (+14 more)

### Community 87 - "position"
Cohesion: 0.09
Nodes (22): name, fill, layout, pages, text, position, height, tabOrder (+14 more)

### Community 88 - "position"
Cohesion: 0.09
Nodes (21): name, position, height, tabOrder, width, x, y, z (+13 more)

### Community 89 - "position"
Cohesion: 0.09
Nodes (21): name, position, height, tabOrder, width, x, y, z (+13 more)

### Community 90 - "position"
Cohesion: 0.09
Nodes (21): name, position, height, tabOrder, width, x, y, z (+13 more)

### Community 91 - "settings"
Cohesion: 0.10
Nodes (21): name, reportVersionAtImport, type, name, reportVersionAtImport, type, page, report (+13 more)

### Community 92 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 93 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 94 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 95 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 96 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 97 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 98 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 99 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 100 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 101 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 102 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 103 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 104 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 105 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 106 - "position"
Cohesion: 0.11
Nodes (18): name, general, position, height, tabOrder, width, x, y (+10 more)

### Community 107 - "query"
Cohesion: 0.17
Nodes (7): _check_name(), list_queries(), load_sql(), mart_catalog(), query(), read_table(), sql()

### Community 108 - "data_loader.py"
Cohesion: 0.11
Nodes (15): E023 · DuckDB tính chính, SQLite đối soát, Vendor Performance Analysis 2024, analytics.db, Pipeline SQLite phục vụ notebook, staging.db, build_marts(), build_profile(), build_staging() (+7 more)

### Community 109 - "sqlite3"
Cohesion: 0.27
Nodes (6): collect(), main(), one(), rows(), theme_json(), connect_staging()

### Community 110 - "Báo cáo EDA 2024"
Cohesion: 0.16
Nodes (14): Báo cáo EDA 2024, Cước xấp xỉ 0,5% tiền mua, 18 trong 129 NCC tạo 80% doanh thu, 1.336 hóa đơn lệch số PO, Doanh thu 2024, Quy mô bảng nguồn (PDF), Quy mô bảng nguồn (PNG), Bảng sales có 12.825.363 dòng, lớn nhất trong sáu bảng (+6 more)

### Community 111 - "build_cube.py"
Cohesion: 0.21
Nodes (5): connect(), b64(), encode(), main(), pack()

### Community 112 - "45ace81e00a052d6a/page.json"
Cohesion: 0.22
Nodes (8): displayName, displayOption, height, name, objects, background, $schema, width

### Community 113 - "675c305754b35d8a8/page.json"
Cohesion: 0.22
Nodes (8): displayName, displayOption, height, name, objects, background, $schema, width

### Community 114 - "978a1a7a21135577a/page.json"
Cohesion: 0.22
Nodes (8): displayName, displayOption, height, name, objects, background, $schema, width

### Community 115 - "a561de60059a5b958/page.json"
Cohesion: 0.22
Nodes (8): displayName, displayOption, height, name, objects, background, $schema, width

### Community 116 - "e811921950a050c0b/page.json"
Cohesion: 0.22
Nodes (8): displayName, displayOption, height, name, objects, background, $schema, width

### Community 117 - "common.py"
Cohesion: 0.15
Nodes (5): cols_exist(), run(), _s(), add_source_note(), finalize_figure()

### Community 118 - "sample_sales.sql"
Cohesion: 0.25
Nodes (7): Phân phối dòng bán (PDF), Phân phối dòng bán (PNG), Giá bán đơn vị trung vị 12,99 USD, Dung tích và thuế tiêu thụ (PDF), Dung tích và thuế tiêu thụ (PNG), Chai 750 mL xuất hiện nhiều nhất trên các dòng bán, sample_sales

### Community 119 - "g02.py"
Cohesion: 0.31
Nodes (3): run(), sq(), sha256()

### Community 120 - "pages.json"
Cohesion: 0.50
Nodes (3): activePageName, pageOrder, $schema

## Knowledge Gaps
- **119 isolated node(s):** `Số cửa hàng bán ổn định hơn số cửa hàng nhận hàng`, `12 nhãn hàng đổi nhà cung cấp quanh đầu tháng 7`, `Phần lớn đơn chỉ nhận một phần vào ngày đầu`, `Tỷ lệ lệch khi nối số PO tăng mạnh từ 25/09/2024`, `Thời gian từ hóa đơn đến thanh toán trung bình 35,5 ngày` (+114 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1426 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **19 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Báo cáo EDA 2024` connect `Báo cáo EDA 2024` to `Đối soát tồn kho`, `Quan hệ cấp cửa hàng`, `02 Distributions`, `01 Profiling`, `03_purchase_marts.sql`, `data_loader.py`, `Danh mục sản phẩm (PDF)`, `Tập trung nhà cung cấp`, `Thư viện Python`, `mart_vendor_brand`, `Báo cáo EDA 2024`, `sample_sales.sql`, `Vấn đề chất lượng dữ liệu (PDF)`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Are the 30 inferred relationships involving `Báo cáo EDA 2024` (e.g. with `Kiểm tra nhất quán (PDF)` and `Phạm vi ngày dữ liệu (PDF)`) actually correct?**
  _`Báo cáo EDA 2024` has 30 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Số cửa hàng bán ổn định hơn số cửa hàng nhận hàng`, `12 nhãn hàng đổi nhà cung cấp quanh đầu tháng 7`, `Phần lớn đơn chỉ nhận một phần vào ngày đầu` to the rest of the system?**
  _119 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Đối soát tồn kho` be split into smaller, more focused modules?**
  _Cohesion score 0.061072261072261075 - nodes in this community are weakly interconnected._
- **Why does `Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến Power BI` connect `Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến Power BI` to `Báo cáo EDA 2024`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Should `app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.12244897959183673 - nodes in this community are weakly interconnected._
- **Why does `Từ điển dữ liệu Vendor Performance Analysis` connect `Báo cáo EDA 2024` to `Từ điển và EDA`, `KPI tổng hợp nguồn`, `data_loader.py`, `Trường giao dịch mua`, `Trường hóa đơn`, `Trường giao dịch bán`, `Bảng giá mua`, `Vấn đề chất lượng dữ liệu (PDF)`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._