# Graph Report - Dashboard Kho dữ liệu  (2026-12-17)

## Corpus Check
- Large corpus: 67 files · ~1,673,006 words. Semantic extraction will be expensive (many Claude tokens). Consider running on a subfolder.

## Summary
- 532 nodes · 737 edges · 23 communities (13 shown, 10 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 102 edges (avg confidence: 0.86)
- Token cost: unavailable for semantic agent calls

## Community Hubs (Navigation)
- Làm sạch dữ liệu
- Mô hình sao Power BI
- Phân tích đa biến
- Đối soát tồn kho
- Kiến trúc kho dữ liệu
- Phân tích khám phá
- Tiền xử lý mô hình
- Tích hợp dữ liệu ETL
- Thống kê ứng dụng
- Thiết kế chiều Kimball
- Phân tích đa chiều
- Tổng hợp SQL OLAP
- Mô hình khối OLAP
- Tài liệu Kimball
- Đồ thị chuỗi thời gian
- Khám phá biến số
- Xử lý ngoại lệ
- Mô hình bán lẻ
- Điều phối tác vụ ETL
- Tải dữ liệu tăng dần
- Xuất bản Power BI
- Kể chuyện bằng dữ liệu
- Phân hệ ETL Kimball

## God Nodes (most connected - your core abstractions)
1. `Từ điển dữ liệu` - 23 edges
2. `Applied Statistics and Probability for Engineers (7th ed.)` - 23 edges
3. `Power BI semantic model` - 17 edges
4. `Multivariate Data Analysis (8th ed.)` - 17 edges
5. `Applied Multivariate Statistical Analysis (6th ed.)` - 17 edges
6. `The Kimball Approach` - 14 edges
7. `Data Warehouse Back to Basics` - 14 edges
8. `Time series graphics` - 13 edges
9. `Data Warehousing, Business Intelligence, and Dimensional Modeling Primer` - 12 edges
10. `Data cleaning and preparation with pandas` - 12 edges

## Surprising Connections (you probably didn't know these)
- `Đối chiếu biến động tồn kho` --semantically_similar_to--> `Semi-additive facts`  [INFERRED] [semantically similar]
  data/data_dictionary.md → docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/01 - Slides và Kimball/03 - Kimball Inventory Models and Architecture.html
- `Thời gian đến lần nhận cuối của đơn` --semantically_similar_to--> `Role-playing dimensions`  [INFERRED] [semantically similar]
  data/data_dictionary.md → docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/01 - Slides và Kimball/10 - Understand Star Schema and the Importance for Power BI.html
- `Periodic snapshot` --semantically_similar_to--> `Inventory periodic snapshot`  [INFERRED] [semantically similar]
  docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/01 - Slides và Kimball/07 - The Data Warehouse Toolkit – Wiley, trích chương 1.pdf → docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/01 - Slides và Kimball/03 - Kimball Inventory Models and Architecture.html
- `EDA Case Studies` --semantically_similar_to--> `Goals, Process, and Challenges of Exploratory Data Analysis`  [INFERRED] [semantically similar]
  docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/02 - EDA/15 - EDA Case Studies – NIST-SEMATECH.html → docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/02 - EDA/20 - Goals, Process, and Challenges of Exploratory Data Analysis.pdf
- `Box plots, quartiles, and the median` --semantically_similar_to--> `Visual outlier detection`  [INFERRED] [semantically similar]
  docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/02 - EDA/16 - Exploring Numerical Data – OpenIntro.html → docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/03 - Tiền xử lý dữ liệu/22 - The Essentials of Data Preparation – Patrick Boily và Jennifer Schellinck.pdf

## Hyperedges (group relationships)
- **Đối chiếu số dư và phát sinh tồn kho** — data_data_dictionary_begin_inventory_csv, data_data_dictionary_end_inventory_csv, data_data_dictionary_purchases_csv, data_data_dictionary_sales_csv, data_data_dictionary_i_chi_u_bi_n_ng_t_n_kho [EXTRACTED 1.00]
- **Quy trình EDA bằng Python** — docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_11_a_practical_guide_to_introduce_exploratory_data_analysis_with_python_datos_gob_es_descriptive_analysis, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_11_a_practical_guide_to_introduce_exploratory_data_analysis_with_python_datos_gob_es_adjustment_of_variable_types, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_11_a_practical_guide_to_introduce_exploratory_data_analysis_with_python_datos_gob_es_missing_data_detection_and_treatment, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_11_a_practical_guide_to_introduce_exploratory_data_analysis_with_python_datos_gob_es_outlier_detection_and_treatment, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_11_a_practical_guide_to_introduce_exploratory_data_analysis_with_python_datos_gob_es_correlation_analysis [EXTRACTED 1.00]
- **Ba công cụ profiling trong Power Query** — docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_19_using_the_data_profiling_tools_microsoft_learn_column_quality, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_19_using_the_data_profiling_tools_microsoft_learn_column_distribution, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_19_using_the_data_profiling_tools_microsoft_learn_column_profile [EXTRACTED 1.00]
- **Tiền xử lý cột số và cột phân loại** — docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_03_tiền_xử_lý_dữ_liệu_28_column_transformer_with_mixed_types_scikit_learn_columntransformer, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_03_tiền_xử_lý_dữ_liệu_28_column_transformer_with_mixed_types_scikit_learn_mean_imputation, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_03_tiền_xử_lý_dữ_liệu_28_column_transformer_with_mixed_types_scikit_learn_standard_scaling, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_03_tiền_xử_lý_dữ_liệu_28_column_transformer_with_mixed_types_scikit_learn_onehotencoder, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_03_tiền_xử_lý_dữ_liệu_28_column_transformer_with_mixed_types_scikit_learn_prediction_pipeline [EXTRACTED 1.00]
- **Graphical descriptive statistics** — docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_descriptive_statistics, docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_frequency_distributions_and_histograms, docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_box_plots, docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_time_sequence_plots, docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_scatter_diagrams, docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_probability_plots [EXTRACTED 1.00]
- **Preparing data for multivariate analysis** — docs_tài_liệu_tham_khảo_hair_2019_multivariatedataanalysis_examining_data, docs_tài_liệu_tham_khảo_hair_2019_multivariatedataanalysis_missing_data, docs_tài_liệu_tham_khảo_hair_2019_multivariatedataanalysis_outliers, docs_tài_liệu_tham_khảo_hair_2019_multivariatedataanalysis_testing_assumptions_of_multivariate_analysis [EXTRACTED 1.00]
- **Distance and clustering methods** — docs_tài_liệu_tham_khảo_applied_multivariate_statistical_analysis_6th_edition_pdfdrive_clustering_distance_methods_and_ordination, docs_tài_liệu_tham_khảo_applied_multivariate_statistical_analysis_6th_edition_pdfdrive_similarity_and_distance_measures, docs_tài_liệu_tham_khảo_applied_multivariate_statistical_analysis_6th_edition_pdfdrive_hierarchical_clustering_methods, docs_tài_liệu_tham_khảo_applied_multivariate_statistical_analysis_6th_edition_pdfdrive_nonhierarchical_clustering_methods [EXTRACTED 1.00]

## Communities (23 total, 10 thin omitted)

### Community 0 - "Làm sạch dữ liệu"
Cohesion: 0.06
Nodes (6): Data profiling, Power Query data profiling tools, The Essentials of Data Preparation, Data cleaning and preparation with pandas, Tidying messy spreadsheets with OpenRefine, Missing Data Handling

### Community 1 - "Mô hình sao Power BI"
Cohesion: 0.08
Nodes (3): Slowly changing dimensions and fast changing facts, Data Warehousing, Business Intelligence, and Dimensional Modeling Primer, Power BI semantic model

### Community 3 - "Đối soát tồn kho"
Cohesion: 0.12
Nodes (18): begin_inventory.csv, Brand, Chuẩn hóa quy cách, end_inventory.csv, Freight, Đối chiếu biến động tồn kho, Đối soát hóa đơn với đơn mua, InventoryId (+10 more)

### Community 4 - "Kiến trúc kho dữ liệu"
Cohesion: 0.08
Nodes (28): BI applications, Business requirements, Conformed dimension, Deployment and operations, DW/BI lifecycle, ETL, ETL subsystem categories, Kimball bus matrix (+20 more)

### Community 5 - "Phân tích khám phá"
Cohesion: 0.08
Nodes (5): A Practical Guide to Exploratory Data Analysis with Python, Exploratory and Explanatory Data Analysis, Exploratory data analysis in R, EDA Case Studies, Goals, Process, and Challenges of Exploratory Data Analysis

### Community 6 - "Tiền xử lý mô hình"
Cohesion: 0.10
Nodes (4): Categorical data vocabulary and one-hot encoding, ColumnTransformer with mixed types, Common scikit-learn pitfalls and practices, Preprocessing with tidymodels recipes

### Community 7 - "Tích hợp dữ liệu ETL"
Cohesion: 0.08
Nodes (4): Extract, Transform, Load – Aalborg University, Extract, transform, and load (ETL), Debezium Architecture, Validate data schema with GX

### Community 9 - "Thiết kế chiều Kimball"
Cohesion: 0.10
Nodes (3): Kimball Group – The Data Warehouse Toolkit, 3rd Edition, Kimball Dimensional Modeling Techniques, Drill Down into a More Detailed Bus Matrix

### Community 10 - "Phân tích đa chiều"
Cohesion: 0.09
Nodes (4): Data warehouse OLAP – Politecnico di Torino, Online analytical processing, Adventure Works Multidimensional Modeling, Power BI drill mode

### Community 11 - "Tổng hợp SQL OLAP"
Cohesion: 0.10
Nodes (4): GROUPING SETS in DuckDB, SQL for Aggregation in Data Warehouses, Data Cube: A Relational Aggregation Operator, Aggregate data with rollup in Apache Druid

### Community 12 - "Mô hình khối OLAP"
Cohesion: 0.11
Nodes (4): Star schema, Data Warehouses – North Dakota State University, Querying OLAP 11g Cubes, The Data Warehouse Toolkit, 3rd Edition

### Community 13 - "Tài liệu Kimball"
Cohesion: 0.10
Nodes (3): Introducing the Kimball Lifecycle, Mục lục The Microsoft Data Warehouse Toolkit, Mục lục tài liệu tham khảo kho dữ liệu

### Community 17 - "Mô hình bán lẻ"
Cohesion: 0.19
Nodes (14): Business process selection, Date dimension, Degenerate dimension, Dimension selection, Fact table grain, Four-step dimensional design process, Market basket analysis, POS sales facts (+6 more)

## Knowledge Gaps
- **20 isolated node(s):** `Chuẩn hóa quy cách`, `So khớp ngày dữ liệu với lịch`, `Date dimension`, `Product dimension`, `Store dimension` (+15 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 187 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `The Kimball Approach` connect `Kiến trúc kho dữ liệu` to `Làm sạch dữ liệu`, `Mô hình khối OLAP`?**
  _High betweenness centrality (0.491) - this node is a cross-community bridge._
- **What connects `Chuẩn hóa quy cách`, `So khớp ngày dữ liệu với lịch`, `Date dimension` to the rest of the system?**
  _20 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Làm sạch dữ liệu` be split into smaller, more focused modules?**
  _Cohesion score 0.06280193236714976 - nodes in this community are weakly interconnected._
- **Why does `Data profiling` connect `Làm sạch dữ liệu` to `Phân tích khám phá`?**
  _High betweenness centrality (0.424) - this node is a cross-community bridge._
- **Should `Mô hình sao Power BI` be split into smaller, more focused modules?**
  _Cohesion score 0.08067226890756303 - nodes in this community are weakly interconnected._
- **Why does `Data profiling` connect `Làm sạch dữ liệu` to `Kiến trúc kho dữ liệu`?**
  _High betweenness centrality (0.419) - this node is a cross-community bridge._
- **Should `Phân tích đa biến` be split into smaller, more focused modules?**
  _Cohesion score 0.09090909090909091 - nodes in this community are weakly interconnected._

## Extraction coverage

- Semantic nodes have provenance in 60 files.
- The default scan did not include PBIX, IPYNB, PPTX, CSV, or DB files in this directory.
- Three image-only slide decks were processed by OCR on 145 pages. Other PDFs were analyzed from their text layers. The graph indexes selected concepts and source locations.

| File | Coverage note |
|---|---|
| dashboard/README.md | empty file |
| data/readme.md | empty file |
| data/requirements.txt | empty file |
| readme.md | empty file |
| requirements.txt | empty file |
| dashboard/assets/logo.png | empty file |
