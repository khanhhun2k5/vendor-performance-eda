# Graph Report - Kho dữ liệu  (2026-12-16)

## Corpus Check
- 130 files · ~1,138,273 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 347 file(s) not represented in the graph (top: .csv 300, .woff2 32, .log 7)
- WARNING: 347 of 606 files seen (57%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 852 nodes · 1464 edges · 95 communities (29 shown, 66 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 58 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `50161423`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- common.py
- co
- data_loader.py
- Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến dashboard
- app.js
- numpy
- preprocessing.py
- pandas
- 400 việc khám phá dữ liệu Vendor Performance Analysis
- _
- Dashboard Vendor Performance 2024: thiết kế
- visualization.py
- qt
- Wt
- ts.test.js
- pandas
- Rt
- tn
- 3. Chi tiết từng bảng
- Vendor Performance Analysis 2024 · Checklist nghiệm thu dashboard
- Báo cáo EDA: Vendor Performance Analysis (2024)
- Vendor Performance Analysis 2024 · 100 mục kiểm tra giao diện dashboard
- tsml.js
- 3. Mỗi dashboard tối thiểu hiển thị gì? Dùng biểu đồ nào?
- Tối ưu hóa điều chuyển hàng tồn kho giữa các cửa hàng
- g09.py
- g12.py
- f
- I
- README.md
- 00_schema.sql
- g10.py
- j
- U
- 3. Hướng dẫn chạy
- Kiểm tra toán học 40 hình EDA năm 2024
- g16.py
- d
- W
- Y
- htmlBuilder
- Z
- Checklist_giao_dien_dashboard_300_9105243f.md
- engine.js
- viz.js

## God Nodes (most connected - your core abstractions)
1. `_` - 55 edges
2. `fmt()` - 34 edges
3. `co` - 27 edges
4. `400 việc khám phá dữ liệu Vendor Performance Analysis` - 27 edges
5. `oo` - 26 edges
6. `create_subplots()` - 23 edges
7. `Wt` - 18 edges
8. `render()` - 15 edges
9. `Ctx` - 13 edges
10. `build_marts()` - 13 edges

## Surprising Connections (you probably didn't know these)
- ``queries/`: truy vấn cho notebook` --references--> `mart_catalog()`  [INFERRED]
  sql/README.md → src/data_loader.py
- `Thời gian build đo được` --references--> `build_staging()`  [INFERRED]
  sql/README.md → src/data_loader.py
- ``build/`: dựng `analytics.db`` --references--> `build_profile()`  [EXTRACTED]
  sql/README.md → src/data_loader.py
- `Luồng phân tích chính` --references--> `query()`  [INFERRED]
  README.md → src/data_loader.py
- `Luồng phân tích chính` --references--> `build_marts()`  [INFERRED]
  README.md → src/data_loader.py

## Import Cycles
- None detected.

## Communities (95 total, 66 thin omitted)

### Community 0 - "common.py"
Cohesion: 0.05
Nodes (24): run(), sq(), connect(), Ctx, Item, _s(), sha256(), write_progress() (+16 more)

### Community 1 - "co"
Cohesion: 0.08
Nodes (6): w(), co, _n, oo, rn, Wn

### Community 2 - "data_loader.py"
Cohesion: 0.06
Nodes (30): Luồng phân tích chính, `build/`: dựng `analytics.db`, Cách dùng, `queries/`: truy vấn cho notebook, `staging/`: nạp CSV, Thư mục `sql/`, Thời gian build đo được, build_marts() (+22 more)

### Community 3 - "Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến dashboard"
Cohesion: 0.06
Nodes (33): 10. Kiểm toán quy trình bàn giao cho Claude, 11. Nguồn và phạm vi kiểm chứng, 1. Phạm vi và điểm xuất phát, 2.1. Hợp đồng nguồn và thay đổi schema, 2. Luồng vật lý và luồng điều khiển, 3.1. Ma trận quy trình và chiều dùng chung, 3.2. Số dư và phép nối an toàn, 3.3. Ghép đơn mua và hóa đơn bằng tối ưu tổ hợp (+25 more)

### Community 4 - "app.js"
Cohesion: 0.09
Nodes (53): bindCubeDrag(), capSolve(), cubeMeasure(), discSolve(), drawCube(), drawPivot(), F(), fmtMeas() (+45 more)

### Community 5 - "numpy"
Cohesion: 0.16
Nodes (10): run(), hhi(), run(), annotate_bars(), apply_publication_style(), FigureStyle, make_grouped_bar(), make_heatmap() (+2 more)

### Community 6 - "preprocessing.py"
Cohesion: 0.07
Nodes (24): add_class_name(), describe_distribution(), fmt_money(), gini(), hhi(), iqr_bounds(), month_label(), n_to_reach_share() (+16 more)

### Community 7 - "pandas"
Cohesion: 0.14
Nodes (10): run(), run(), run(), run(), run(), run(), run(), run() (+2 more)

### Community 8 - "400 việc khám phá dữ liệu Vendor Performance Analysis"
Cohesion: 0.04
Nodes (38): 01 · Phạm vi và quyết định kinh doanh, 02 · Kiểm kê nguồn và khả năng tái lập, 03 · Chất lượng và miền giá trị, 04 · Khóa và quan hệ, 05 · Lịch và khoảng trống quan sát, 06 · Sản phẩm và quy cách, 07 · Nhà cung cấp và cửa hàng, 08 · Giao dịch mua và đợt nhận (+30 more)

### Community 9 - "_"
Cohesion: 0.12
Nodes (17): _, an(), ar(), cn(), Ct(), ee(), Fe(), handler() (+9 more)

### Community 10 - "Dashboard Vendor Performance 2024: thiết kế"
Cohesion: 0.08
Nodes (24): 1. Mục tiêu phân tích, 2.1 Quy trình 4 bước (ch.2, tr.38; chi tiết ch.3), 2.2 Bốn bảng fact và ba loại fact table (ch.2, tr.43–44), 2.3 Ma trận bus (ch.2, tr.52–53; ch.4), 2.4 Các kỹ thuật Kimball được áp dụng, 2. Mô hình chiều (dimensional model), 3.1 Dashboard Tối ưu đặt hàng: mô hình quản lý dự trữ, 3.2 Phân tích chuỗi thời gian (+16 more)

### Community 11 - "visualization.py"
Cohesion: 0.06
Nodes (12): bar(), barh(), boxplot(), fit_line(), fmt_axis(), heatmap(), lines(), new_figure() (+4 more)

### Community 12 - "qt"
Cohesion: 0.19
Nodes (5): Ft(), It, jt(), mathmlBuilder(), qt

### Community 14 - "ts.test.js"
Cohesion: 0.13
Nodes (9): assert, dir, fs, path, rnd, SI, syn, vm (+1 more)

### Community 15 - "pandas"
Cohesion: 0.18
Nodes (5): cols_exist(), run(), run(), hist(), test_log_hist_preserves_both_endpoints()

### Community 18 - "3. Chi tiết từng bảng"
Cohesion: 0.15
Nodes (13): 1. Tổng quan các bảng, 2. Sơ đồ quan hệ (khóa nối), 3.1. `begin_inventory` — Tồn kho đầu kỳ, 3.2. `end_inventory` — Tồn kho cuối kỳ, 3.3. `purchase_prices` — Danh mục sản phẩm & giá, 3.4. `purchases` — Giao dịch mua hàng, 3.5. `sales` — Giao dịch bán hàng, 3.6. `vendor_invoice` — Hóa đơn nhà cung cấp (+5 more)

### Community 19 - "Vendor Performance Analysis 2024 · Checklist nghiệm thu dashboard"
Cohesion: 0.15
Nodes (12): 01 · Tổng quan và quyết định mua hàng, 02 · Chứng từ và mức chi tiết, 03 · Danh tính và lịch sử nhà cung cấp, 04 · Thời gian và so sánh kỳ, 05 · Giá trị mua và đơn giá, 06 · Giao hàng và thực hiện cam kết, 07 · Xếp hạng và mức độ phụ thuộc, 08 · Lọc và truy tìm nguyên nhân (+4 more)

### Community 20 - "Báo cáo EDA: Vendor Performance Analysis (2024)"
Cohesion: 0.15
Nodes (13): 1. Tóm tắt, 2. Dữ liệu và phương pháp, 3.1. Ngày tháng (phần 01 §5), 3.2. Nhất quán giữa các file (phần 01 §6), 3.3. Vấn đề trong từng file (phần 01 §3–4), 3. Chất lượng dữ liệu, 4. Phân phối (phần 02), 5. Quan hệ giữa các biến (phần 03) (+5 more)

### Community 21 - "Vendor Performance Analysis 2024 · 100 mục kiểm tra giao diện dashboard"
Cohesion: 0.17
Nodes (11): 01 · Bố cục và thứ tự đọc, 02 · Chữ, nhãn và định dạng số, 03 · Màu sắc và độ tương phản, 04 · Thẻ chỉ số chính (KPI), 05 · Biểu đồ so sánh và xu hướng, 06 · Bảng xếp hạng và bảng chi tiết, 07 · Bộ lọc và tìm kiếm, 08 · Điều hướng và tương tác (+3 more)

### Community 23 - "3. Mỗi dashboard tối thiểu hiển thị gì? Dùng biểu đồ nào?"
Cohesion: 0.18
Nodes (11): 1. Có những loại dashboard nào? Chọn loại nào, vì sao?, 2. Có mấy dashboard? Là những dashboard nào? Dựa vào đâu?, 3. Mỗi dashboard tối thiểu hiển thị gì? Dùng biểu đồ nào?, 4. Bảng màu, Thiết kế giao diện dashboard HTML · Vendor Performance 2024, Trang 1 · Tổng quan điều hành, Trang 2 · Hiệu quả nhà cung cấp, Trang 3 · Sản phẩm & phân khúc giá (+3 more)

### Community 24 - "Tối ưu hóa điều chuyển hàng tồn kho giữa các cửa hàng"
Cohesion: 0.20
Nodes (10): 1. Quyết định cần hỗ trợ, 2. Từ dữ liệu hiện có đến cơ hội điều chuyển, 3. Lập kế hoạch điều chuyển, 4. Tổ chức kho dữ liệu và báo cáo, 5. Chứng minh kết quả, 6. Thứ tự triển khai, Một dòng đề xuất có thể giải thích, Thử nghiệm tại mốc 31/12/2024 (+2 more)

### Community 25 - "g09.py"
Cohesion: 0.29
Nodes (3): run(), assign_clusters(), _solve()

### Community 26 - "g12.py"
Cohesion: 0.26
Nodes (5): parsed_frame(), run(), normalize(), parse_size(), ParsedSize

### Community 31 - "README.md"
Cohesion: 0.29
Nodes (4): 1. Đường dẫn dự án, 2. Từng tệp làm gì, EDA mở rộng, Kiểm thử

### Community 32 - "00_schema.sql"
Cohesion: 0.25
Nodes (7): begin_inventory, end_inventory, purchase_prices, purchases, ref_vendor_sales_summary, sales, vendor_invoice

### Community 37 - "3. Hướng dẫn chạy"
Cohesion: 0.33
Nodes (6): 3. Hướng dẫn chạy, Bước 1 — Chuẩn bị môi trường, Bước 2 — Đặt các tệp dữ liệu, Bước 3 — Dựng dữ liệu và chạy notebook, Chạy kiểm thử, Chạy lại EDA mở rộng khi cần

### Community 38 - "Kiểm tra toán học 40 hình EDA năm 2024"
Cohesion: 0.33
Nodes (5): Hồ sơ và phân phối, Kiểm tra mở rộng, Kiểm tra toán học 40 hình EDA năm 2024, Những gì đã sửa sau khi kiểm tra, Quan hệ và chỉ số

### Community 40 - "d"
Cohesion: 0.40
Nodes (3): d(), g, p()

### Community 43 - "htmlBuilder"
Cohesion: 0.50
Nodes (3): Bn(), htmlBuilder(), r

## Knowledge Gaps
- **66 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến dashboard` connect `Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến dashboard` to `KIEN_TRUC_KHO.md`?**
  _High betweenness centrality (0.043) - this node is a cross-community bridge._
- **Should `common.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05328005328005328 - nodes in this community are weakly interconnected._
- **Why does `_` connect `_` to `co`, `j`, `U`, `d`, `W`, `Y`, `htmlBuilder`, `qt`, `Wt`, `Z`, `Rt`, `tn`, `f`, `I`?**
  _High betweenness centrality (0.041) - this node is a cross-community bridge._
- **Should `co` be split into smaller, more focused modules?**
  _Cohesion score 0.08121158911325724 - nodes in this community are weakly interconnected._
- **Should `data_loader.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05547785547785548 - nodes in this community are weakly interconnected._
- **Should `Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến dashboard` be split into smaller, more focused modules?**
  _Cohesion score 0.06060606060606061 - nodes in this community are weakly interconnected._
- **Should `app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.09427609427609428 - nodes in this community are weakly interconnected._