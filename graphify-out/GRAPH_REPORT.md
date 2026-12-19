# Graph Report - Dashboard Kho dữ liệu  (2026-12-19)

## Corpus Check
- 60 files · ~105,024 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 12 file(s) not represented in the graph (top: (none) 1, .aux 1, .log 1)

## Summary
- 1430 nodes · 3189 edges · 103 communities (39 shown, 64 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 249 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a8825330`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- The Essentials of Data Preparation
- Mô hình sao Power BI
- Applied Statistics and Probability for Engineers (7th ed.)
- Đối soát tồn kho
- test_staging.py
- marts.sql
- Tiền xử lý mô hình
- Tích hợp dữ liệu ETL
- db.py
- Checklists - Dashboard Kho dữ liệu_19b27a13.md
- Data warehouse OLAP – Politecnico di Torino
- SQL for Aggregation in Data Warehouses
- Mô hình khối OLAP
- Mục lục The Microsoft Data Warehouse Toolkit
- Time series graphics
- quality.py
- Data cleaning and preprocessing
- Retail Sales dimensional model
- Điều phối tác vụ ETL
- Tải dữ liệu tăng dần
- Xuất bản Power BI
- Kể chuyện bằng dữ liệu
- Phân hệ ETL Kimball
- staging.py
- warehouse/conftest.py
- warehouse/__main__.py
- Data Cube: A Relational Aggregation Operator
- Adventure Works Multidimensional Modeling
- Querying OLAP 11g Cubes
- Power BI drill mode
- staging.sql
- Kế hoạch kiểm thử và nghiệm thu · v0.2
- Online analytical processing
- Aggregate data with rollup in Apache Druid
- match.sql
- trend.py
- Figure
- correlation.py
- q
- pandas
- report.py
- Multivariate Data Analysis (8th ed.)
- warehouse/config.py
- diagrams.py
- linkage.py
- eda/config.py
- Check
- test_publish.py
- concentration
- figures.py
- Data Warehousing, Business Intelligence, and Dimensional Modeling Primer
- Column distribution
- Data cleaning and preparation with pandas
- iqr_fences_sql
- screens.py
- Kimball Dimensional Modeling Techniques
- test_match.py
- Drill Down into a More Detailed Bus Matrix
- Goals, Process, and Challenges of Exploratory Data Analysis
- Data Warehouses – North Dakota State University
- Exploratory and Explanatory Data Analysis
- Example: Sale Prices for Houses
- Exploring numerical data
- notebook.py
- Applied Multivariate Statistical Analysis (6th ed.)
- connect
- Tidying messy spreadsheets with OpenRefine
- 01 - Slides và Kimball
- A Practical Guide to Exploratory Data Analysis with Python
- Exploratory data analysis in R
- The Kimball Approach
- Slowly changing dimensions and fast changing facts
- Data Warehouse Back to Basics
- Kind
- Introducing the Kimball Lifecycle
- kho-du-lieu-eda
- Visualizing statistical relationships
- .trend
- group_compare
- preprocess_log
- Loading a Slowly Changing Dimension Type 2
- Conformed dimension
- calendar_heatmap
- Column
- save_figure

## God Nodes (most connected - your core abstractions)
1. `Run` - 56 edges
2. `build_staging()` - 48 edges
3. `q()` - 40 edges
4. `Source` - 31 edges
5. `q()` - 30 edges
6. `build_warehouse()` - 28 edges
7. `test_notebook_sections_run_end_to_end()` - 28 edges
8. `_axes()` - 27 edges
9. `Từ điển dữ liệu` - 26 edges
10. `_show()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `Column distribution` --semantically_similar_to--> `Detecting invalid entries`  [INFERRED] [semantically similar]
  docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/02 - EDA/19 - Using the Data Profiling Tools – Microsoft Learn.html → docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/03 - Tiền xử lý dữ liệu/22 - The Essentials of Data Preparation – Patrick Boily và Jennifer Schellinck.pdf
- `Hierarchical data cubes` --semantically_similar_to--> `Lattice of cubes`  [INFERRED] [semantically similar]
  docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/05 - OLAP/45 - SQL for Aggregation in Data Warehouses – Oracle.html → docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/05 - OLAP/42 - Data Warehouses – North Dakota State University.pdf
- `Slowly Changing Dimension Type 2` --semantically_similar_to--> `Slowly changing dimension type 2`  [INFERRED] [semantically similar]
  docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/04 - ETL/38 - Loading a Data Warehouse Slowly Changing Dimension Type 2 – Databricks.html → docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/01 - Slides và Kimball/02 - The Kimball Approach.pdf
- `Missing data` --semantically_similar_to--> `Missing data`  [INFERRED] [semantically similar]
  docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/03 - Tiền xử lý dữ liệu/21 - Data Cleaning and Preprocessing – OpenStax.html → docs/Tài liệu tham khảo/Hair_2019_MultivariateDataAnalysis.pdf
- `Exploratory Data Analysis` --semantically_similar_to--> `Goals, Process, and Challenges of Exploratory Data Analysis`  [INFERRED] [semantically similar]
  docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/02 - EDA/12 - Exploratory and Explanatory Data Analysis – UC Berkeley.html → docs/Tài liệu tham khảo/Kho tài liệu tham khảo - 50 nguồn/02 - EDA/20 - Goals, Process, and Challenges of Exploratory Data Analysis.pdf

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Tiền xử lý cột số và cột phân loại** — docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_03_tiền_xử_lý_dữ_liệu_28_column_transformer_with_mixed_types_scikit_learn_columntransformer, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_03_tiền_xử_lý_dữ_liệu_28_column_transformer_with_mixed_types_scikit_learn_mean_imputation, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_03_tiền_xử_lý_dữ_liệu_28_column_transformer_with_mixed_types_scikit_learn_standard_scaling, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_03_tiền_xử_lý_dữ_liệu_28_column_transformer_with_mixed_types_scikit_learn_onehotencoder, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_03_tiền_xử_lý_dữ_liệu_28_column_transformer_with_mixed_types_scikit_learn_prediction_pipeline [EXTRACTED 1.00]
- **Đối chiếu số dư và phát sinh tồn kho** — data_data_dictionary_begin_inventory_csv, data_data_dictionary_end_inventory_csv, data_data_dictionary_purchases_csv, data_data_dictionary_sales_csv, data_data_dictionary_i_chi_u_bi_n_ng_t_n_kho [EXTRACTED 1.00]
- **Quy trình EDA bằng Python** — docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_11_a_practical_guide_to_introduce_exploratory_data_analysis_with_python_datos_gob_es_descriptive_analysis, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_11_a_practical_guide_to_introduce_exploratory_data_analysis_with_python_datos_gob_es_adjustment_of_variable_types, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_11_a_practical_guide_to_introduce_exploratory_data_analysis_with_python_datos_gob_es_missing_data_detection_and_treatment, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_11_a_practical_guide_to_introduce_exploratory_data_analysis_with_python_datos_gob_es_outlier_detection_and_treatment, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_11_a_practical_guide_to_introduce_exploratory_data_analysis_with_python_datos_gob_es_correlation_analysis [EXTRACTED 1.00]
- **Distance and clustering methods** — docs_tài_liệu_tham_khảo_applied_multivariate_statistical_analysis_6th_edition_pdfdrive_clustering_distance_methods_and_ordination, docs_tài_liệu_tham_khảo_applied_multivariate_statistical_analysis_6th_edition_pdfdrive_similarity_and_distance_measures, docs_tài_liệu_tham_khảo_applied_multivariate_statistical_analysis_6th_edition_pdfdrive_hierarchical_clustering_methods, docs_tài_liệu_tham_khảo_applied_multivariate_statistical_analysis_6th_edition_pdfdrive_nonhierarchical_clustering_methods [EXTRACTED 1.00]
- **Graphical descriptive statistics** — docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_descriptive_statistics, docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_frequency_distributions_and_histograms, docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_box_plots, docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_time_sequence_plots, docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_scatter_diagrams, docs_tài_liệu_tham_khảo_applied_statistics_and_probability_for_engineers_pdf_probability_plots [EXTRACTED 1.00]
- **Ba công cụ profiling trong Power Query** — docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_19_using_the_data_profiling_tools_microsoft_learn_column_quality, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_19_using_the_data_profiling_tools_microsoft_learn_column_distribution, docs_tài_liệu_tham_khảo_kho_tài_liệu_tham_khảo_50_nguồn_02_eda_19_using_the_data_profiling_tools_microsoft_learn_column_profile [EXTRACTED 1.00]
- **Preparing data for multivariate analysis** — docs_tài_liệu_tham_khảo_hair_2019_multivariatedataanalysis_examining_data, docs_tài_liệu_tham_khảo_hair_2019_multivariatedataanalysis_missing_data, docs_tài_liệu_tham_khảo_hair_2019_multivariatedataanalysis_outliers, docs_tài_liệu_tham_khảo_hair_2019_multivariatedataanalysis_testing_assumptions_of_multivariate_analysis [EXTRACTED 1.00]

## Communities (103 total, 64 thin omitted)

### Community 3 - "Đối soát tồn kho"
Cohesion: 0.06
Nodes (35): begin_inventory.csv, Brand, Chuẩn hóa quy cách, end_inventory.csv, Freight, Đối chiếu biến động tồn kho, Đối soát hóa đơn với đơn mua, InventoryId (+27 more)

### Community 4 - "test_staging.py"
Cohesion: 0.15
Nodes (26): SourceError, build_staging(), write_raw(), test_cli_ma_1_khi_loi_khong_in_traceback(), _dump(), _read_csv(), rows(), _sales_lines() (+18 more)

### Community 5 - "marts.sql"
Cohesion: 0.14
Nodes (29): prod_src, ux_receipt, ux_sales, ux_snapshot, vname, agg_po_receipt, agg_sales_month, agg_stock_balance (+21 more)

### Community 6 - "Tiền xử lý mô hình"
Cohesion: 0.07
Nodes (5): Comparing scalers with outliers, Categorical data vocabulary and one-hot encoding, ColumnTransformer with mixed types, Common scikit-learn pitfalls and practices, Preprocessing with tidymodels recipes

### Community 7 - "Tích hợp dữ liệu ETL"
Cohesion: 0.08
Nodes (4): Extract, Transform, Load – Aalborg University, Extract, transform, and load (ETL), Debezium Architecture, Validate data schema with GX

### Community 8 - "db.py"
Cohesion: 0.13
Nodes (15): build_warehouse(), _date_range(), date_rows(), attach_readonly(), build_guard(), check_target_writable(), connect(), publish() (+7 more)

### Community 9 - "Checklists - Dashboard Kho dữ liệu_19b27a13.md"
Cohesion: 0.15
Nodes (12): Sheet: 1. Nghiệp vụ & KPI, Sheet: 2. Kiến trúc, Sheet: 3. EDA, Sheet: 4. ETL, Sheet: 5. Mô hình chiều & TK vật lý, Sheet: 6. OLAP, Sheet: 7. Giao diện, Sheet: 8. Kiểm thử & nghiệm thu (+4 more)

### Community 15 - "quality.py"
Cohesion: 0.14
Nodes (9): QualityError, WarehouseError, _checks(), _count(), _diff(), load_reference(), _metrics(), run_checks() (+1 more)

### Community 17 - "Retail Sales dimensional model"
Cohesion: 0.19
Nodes (14): Business process selection, Date dimension, Degenerate dimension, Dimension selection, Fact table grain, Four-step dimensional design process, Market basket analysis, POS sales facts (+6 more)

### Community 23 - "staging.py"
Cohesion: 0.16
Nodes (9): Source, check_header(), _convert_chunk(), load_source(), match_purchase_orders(), _open(), _records(), table_ddl() (+1 more)

### Community 24 - "warehouse/conftest.py"
Cohesion: 0.23
Nodes (8): built(), cfg(), _inv(), _invoice(), make_frames(), _purchase(), raw_frames(), _sale()

### Community 25 - "warehouse/__main__.py"
Cohesion: 0.16
Nodes (5): RunConfig, main(), _print_dq(), test_chay_toan_bo_tren_du_lieu_that(), test_runconfig_chan_duong_dan_nguy_hiem()

### Community 30 - "staging.sql"
Cohesion: 0.33
Nodes (5): audit_po_match, dq_result, etl_run, load_audit, rejected_row

### Community 31 - "Kế hoạch kiểm thử và nghiệm thu · v0.2"
Cohesion: 0.40
Nodes (4): Kế hoạch kiểm thử và nghiệm thu · v0.2, Ma trận yêu cầu và ca thử, UAT và báo cáo · KTNT-094–106, Điều kiện và trách nhiệm · KTNT-001–009

### Community 34 - "match.sql"
Cohesion: 0.50
Nodes (4): inv_left, po_left, po_sum, temp

### Community 36 - "trend.py"
Cohesion: 0.10
Nodes (14): autocorrelation(), change_points(), daily_store_frame(), decompose(), monthly_profile(), periodogram(), seasonal_columns(), stationarity() (+6 more)

### Community 37 - "Figure"
Cohesion: 0.13
Nodes (22): acf_plot(), _axes(), box_by_group(), daily_trend(), _finish(), finish_grid(), lead_lag_plot(), missing_bar() (+14 more)

### Community 38 - "correlation.py"
Cohesion: 0.10
Nodes (15): correlation_matrices(), correlation_table(), distance_correlation_matrix(), granger(), item_month_frame(), lead_lag(), nonlinearity_table(), _num() (+7 more)

### Community 41 - "q"
Cohesion: 0.10
Nodes (19): Source, raw_view(), date_conventions(), format_schema(), format_sql(), normalize_sql(), text_variants(), variant_examples() (+11 more)

### Community 42 - "pandas"
Cohesion: 0.05
Nodes (39): assess_normality(), describe(), normality(), frame_con(), make_raw(), raw_dir(), raw_frames(), reg() (+31 more)

### Community 43 - "report.py"
Cohesion: 0.07
Nodes (15): RunConfig, main(), run(), build_pdf(), footer(), FigureItem, _fmt(), _image() (+7 more)

### Community 45 - "warehouse/config.py"
Cohesion: 0.22
Nodes (8): _cols(), Column, Kind, convert(), test_chunk_rows_ngoai_khoang_bi_tu_choi(), test_convert_hop_le(), test_convert_loi(), test_rong_nullable_thanh_null_bat_buoc_thi_loi()

### Community 46 - "diagrams.py"
Cohesion: 0.15
Nodes (12): _box(), _canvas(), _caption(), chain(), _line(), Node, render(), render_all() (+4 more)

### Community 47 - "linkage.py"
Cohesion: 0.17
Nodes (13): q(), linkage_checks(), calendar_gaps(), _cols(), duplicate_rows(), inventory_balance(), join_fanout(), key_profile() (+5 more)

### Community 48 - "eda/config.py"
Cohesion: 0.10
Nodes (9): Thresholds, connect(), decide_missing(), mcar_t_tests(), MissingDecision, mahalanobis_flags(), outlier_summary(), univariate_flags() (+1 more)

### Community 49 - "Check"
Cohesion: 0.38
Nodes (4): amount_matches(), date_order(), _ok(), inventory_id_parts()

### Community 50 - "test_publish.py"
Cohesion: 0.06
Nodes (50): Check, build_all(), build_with(), q(), test_agg_stock_balance_va_tong_agg(), test_brand_ngoai_danh_muc_duoc_them_voi_gia_null(), test_brand_ngoai_danh_muc_lay_volume_tu_sales(), test_city_chi_co_o_mot_moc_thi_lay_moc_do() (+42 more)

### Community 51 - "concentration"
Cohesion: 0.29
Nodes (3): concentration(), concentration_indices(), frequency()

### Community 52 - "figures.py"
Cohesion: 0.11
Nodes (14): transforms(), corr_clustermap(), corr_heatmap(), decomposition_panels(), headline(), _heat_ticks(), _hist(), hist_qq() (+6 more)

### Community 58 - "screens.py"
Cohesion: 0.15
Nodes (4): iter_batches(), register_frame(), sample(), run_schema()

### Community 62 - "test_match.py"
Cohesion: 0.32
Nodes (18): inv(), pairs(), po(), run(), test_bo_nho_hai_exact_mot_unique_hai_date_order(), test_date_order_ghep_theo_thu_tu_ngay_khong_theo_so(), test_hai_hoa_don_tranh_mot_po_khong_gan_kep(), test_hoa_don_ghi_so_cua_po_khac_theo_audit_khong_theo_so_ghi() (+10 more)

### Community 71 - "notebook.py"
Cohesion: 0.11
Nodes (37): build_series(), choose_series(), coefficients(), concentration(), confounding(), consistency(), data_types(), decomposition() (+29 more)

### Community 73 - "connect"
Cohesion: 0.26
Nodes (7): con(), test_decide_missing_follows_figure_1_1(), failed_codes(), test_kiem_tra_staging_bat_duoc_du_lieu_hong(), test_kiem_tra_warehouse_bat_duoc_du_lieu_hong(), test_moi_khoa_va_ngay_cua_fact_khop_staging(), test_tham_chieu_khong_hop_le_bi_chan_truoc_khi_nap()

### Community 78 - "The Kimball Approach"
Cohesion: 0.19
Nodes (13): BI applications, Business requirements, Deployment and operations, DW/BI lifecycle, ETL, ETL subsystem categories, Slowly changing dimension, Slowly changing dimension type 2 (+5 more)

### Community 81 - "Data Warehouse Back to Basics"
Cohesion: 0.24
Nodes (10): Data warehouse, Data Warehouse Back to Basics, Date dimension, Dimension table, Dimensional modeling, Fact table, Fact table types, Mini-dimensions (+2 more)

### Community 82 - "Kind"
Cohesion: 0.12
Nodes (10): Kind, cast_expr(), lit(), register_source(), clean_expr(), _lit(), _note(), sniffed_types() (+2 more)

### Community 92 - "group_compare"
Cohesion: 0.22
Nodes (3): group_compare(), NormalityAssessment, summarize_sql()

### Community 93 - "preprocess_log"
Cohesion: 0.33
Nodes (3): preprocess_log(), _q(), test_preprocess_keeps_raw_and_cleans_view()

### Community 97 - "Conformed dimension"
Cohesion: 0.67
Nodes (4): Conformed dimension, Kimball bus matrix, Conformed dimension, Kimball bus matrix

## Knowledge Gaps
- **21 isolated node(s):** `kho-du-lieu-eda`, `Date dimension`, `Degenerate dimension`, `Market basket analysis`, `Product dimension` (+16 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 501 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **64 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `The Kimball Approach` connect `The Kimball Approach` to `Conformed dimension`, `Data Warehouses – North Dakota State University`, `Column distribution`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Are the 32 inferred relationships involving `Run` (e.g. with `build_series()` and `choose_series()`) actually correct?**
  _`Run` has 32 INFERRED edges - model-reasoned connections that need verification._
- **What connects `kho-du-lieu-eda`, `Date dimension`, `Degenerate dimension` to the rest of the system?**
  _21 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Applied Statistics and Probability for Engineers (7th ed.)` be split into smaller, more focused modules?**
  _Cohesion score 0.14619883040935672 - nodes in this community are weakly interconnected._
- **Why does `Data profiling` connect `Column distribution` to `Goals, Process, and Challenges of Exploratory Data Analysis`?**
  _High betweenness centrality (0.054) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `build_staging()` (e.g. with `RunConfig` and `con()`) actually correct?**
  _`build_staging()` has 10 INFERRED edges - model-reasoned connections that need verification._
- **Should `Đối soát tồn kho` be split into smaller, more focused modules?**
  _Cohesion score 0.06095791001451379 - nodes in this community are weakly interconnected._