# Graph Report - Dashboard Kho dữ liệu  (2026-12-19)

## Corpus Check
- 65 files · ~73,858 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 40 file(s) not represented in the graph (top: .csv 28, (none) 1, .aux 1)
- WARNING: 40 of 164 files seen (24%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 1528 nodes · 3426 edges · 107 communities (46 shown, 61 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 250 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `942ee87a`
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
- test_publish.py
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
- Story
- Kể chuyện bằng dữ liệu
- Phân hệ ETL Kimball
- staging.py
- warehouse/conftest.py
- warehouse/__main__.py
- histograms.R
- pandas
- eda/config.py
- run
- staging.sql
- Kế hoạch kiểm thử và nghiệm thu · v0.2
- warehouse/config.py
- Run
- match.sql
- trend.py
- theme.R
- correlation.py
- q
- test_quality.py
- report.py
- Multivariate Data Analysis (8th ed.)
- pytest
- diagrams.py
- linkage.py
- pipeline.py
- rules.py
- test_build.py
- concentration
- figures.py
- Data Warehousing, Business Intelligence, and Dimensional Modeling Primer
- Column distribution
- Data cleaning and preparation with pandas
- iqr_fences_sql
- test/conftest.py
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
- group_compare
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
- Data Cube: A Relational Aggregation Operator
- Adventure Works Multidimensional Modeling
- Querying OLAP 11g Cubes
- Loading a Slowly Changing Dimension Type 2
- Conformed dimension
- assess_normality
- eda/config.py
- cycles
- Aggregate data with rollup in Apache Druid
- Power BI drill mode
- Online analytical processing

## God Nodes (most connected - your core abstractions)
1. `Run` - 56 edges
2. `build_staging()` - 48 edges
3. `q()` - 40 edges
4. `Source` - 31 edges
5. `q()` - 30 edges
6. `Story` - 29 edges
7. `build_warehouse()` - 28 edges
8. `test_notebook_sections_run_end_to_end()` - 28 edges
9. `_axes()` - 27 edges
10. `Từ điển dữ liệu` - 26 edges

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

## Communities (107 total, 61 thin omitted)

### Community 3 - "Đối soát tồn kho"
Cohesion: 0.06
Nodes (36): begin_inventory.csv, Brand, Chuẩn hóa quy cách, end_inventory.csv, Freight, Đối chiếu biến động tồn kho, Đối soát hóa đơn với đơn mua, InventoryId (+28 more)

### Community 4 - "test_staging.py"
Cohesion: 0.14
Nodes (27): SourceError, build_staging(), _dump(), _read_csv(), rows(), _sales_lines(), test_bom_dau_phay_va_xuong_dong_trong_nhay_nap_duoc(), test_chunk_nho_cach_ly_dung_so_dong_goc() (+19 more)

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
Cohesion: 0.18
Nodes (11): build_warehouse(), attach_readonly(), build_guard(), check_target_writable(), connect(), publish(), PublishError, remove_stale() (+3 more)

### Community 9 - "test_publish.py"
Cohesion: 0.09
Nodes (20): Check, build_all(), dump(), sha(), test_canh_bao_khong_chan_phat_hanh(), test_chay_hai_lan_noi_dung_giong_het_va_khong_nhan_doi(), test_cli_ma_0_khi_dat_va_khong_dong_den_nguon(), test_cli_parent_is_file_reports_message() (+12 more)

### Community 15 - "quality.py"
Cohesion: 0.13
Nodes (10): QualityError, WarehouseError, _checks(), _count(), _diff(), load_reference(), _metrics(), run_checks() (+2 more)

### Community 17 - "Retail Sales dimensional model"
Cohesion: 0.19
Nodes (14): Business process selection, Date dimension, Degenerate dimension, Dimension selection, Fact table grain, Four-step dimensional design process, Market basket analysis, POS sales facts (+6 more)

### Community 20 - "Story"
Cohesion: 0.07
Nodes (13): _crop(), run_toolpak(), _scatter(), abc_class(), correlation_ratio(), cramers_v(), _figure(), _run_r() (+5 more)

### Community 23 - "staging.py"
Cohesion: 0.16
Nodes (9): Source, check_header(), _convert_chunk(), load_source(), match_purchase_orders(), _open(), _records(), table_ddl() (+1 more)

### Community 24 - "warehouse/conftest.py"
Cohesion: 0.18
Nodes (11): built(), cfg(), _inv(), _invoice(), make_frames(), _purchase(), raw_frames(), _sale() (+3 more)

### Community 25 - "warehouse/__main__.py"
Cohesion: 0.12
Nodes (11): RunConfig, main(), _print_dq(), con(), test_decide_missing_follows_figure_1_1(), failed_codes(), test_kiem_tra_staging_bat_duoc_du_lieu_hong(), test_kiem_tra_warehouse_bat_duoc_du_lieu_hong() (+3 more)

### Community 26 - "histograms.R"
Cohesion: 0.07
Nodes (25): d, kw, lab, m, n, p, t, cv (+17 more)

### Community 27 - "pandas"
Cohesion: 0.16
Nodes (17): series(), test_concentration_indices_extremes(), test_daily_series_keeps_gaps_as_nan(), test_dcor_catches_nonlinear_dependence(), test_describe_mean_sd_ratio_and_empty(), test_group_compare_detects_variance_difference(), test_lead_lag_recovers_planted_delay(), test_lead_lag_same_transform_for_both_series() (+9 more)

### Community 28 - "eda/config.py"
Cohesion: 0.13
Nodes (6): Column, Thresholds, decide_missing(), little_mcar(), mcar_t_tests(), MissingDecision

### Community 29 - "run"
Cohesion: 0.12
Nodes (9): RunConfig, main(), _fmt(), _quiet(), start(), _start_timer(), post(), run() (+1 more)

### Community 30 - "staging.sql"
Cohesion: 0.33
Nodes (5): audit_po_match, dq_result, etl_run, load_audit, rejected_row

### Community 31 - "Kế hoạch kiểm thử và nghiệm thu · v0.2"
Cohesion: 0.40
Nodes (4): Kế hoạch kiểm thử và nghiệm thu · v0.2, Ma trận yêu cầu và ca thử, UAT và báo cáo · KTNT-094–106, Điều kiện và trách nhiệm · KTNT-001–009

### Community 32 - "warehouse/config.py"
Cohesion: 0.15
Nodes (8): _date_range(), date_rows(), _cols(), Column, Kind, convert(), test_date_rows_nam_nhuan_va_nam_thuong(), test_rong_nullable_thanh_null_bat_buoc_thi_loi()

### Community 34 - "match.sql"
Cohesion: 0.50
Nodes (4): inv_left, po_left, po_sum, temp

### Community 36 - "trend.py"
Cohesion: 0.09
Nodes (16): decomposition(), autocorrelation(), change_points(), daily_series(), daily_store_frame(), decompose(), monthly_profile(), periodogram() (+8 more)

### Community 37 - "theme.R"
Cohesion: 0.15
Nodes (8): ACCENT, BLUE, INK, LIGHT, NAVY, num(), OUT, vn()

### Community 38 - "correlation.py"
Cohesion: 0.11
Nodes (15): correlation_matrices(), correlation_table(), distance_correlation_matrix(), granger(), item_month_frame(), lead_lag(), nonlinearity_table(), _num() (+7 more)

### Community 41 - "q"
Cohesion: 0.12
Nodes (18): Source, lit(), q(), raw_view(), register_frame(), date_conventions(), format_schema(), format_sql() (+10 more)

### Community 42 - "test_quality.py"
Cohesion: 0.10
Nodes (14): reg(), _screen(), test_consistency_flags_planted_errors_across_batches(), test_date_order_ignores_missing(), test_format_screen_flags_whitespace_and_slash_dates(), test_key_profile_and_duplicates(), test_mahalanobis_flags_multivariate_but_not_univariate_outlier(), test_mahalanobis_handles_tiny_input() (+6 more)

### Community 43 - "report.py"
Cohesion: 0.11
Nodes (10): build_pdf(), footer(), FigureItem, _fmt(), _image(), _register_fonts(), ReportContent, _styles() (+2 more)

### Community 45 - "pytest"
Cohesion: 0.24
Nodes (6): test_periodogram_peak_near_week(), test_iqr_fences_sql_matches_pandas(), test_abc_class_cuts_at_80_and_95_percent(), test_correlation_ratio_bounds(), test_correlation_ratio_within_removes_group_level(), test_cramers_v_separates_dependent_and_independent()

### Community 46 - "diagrams.py"
Cohesion: 0.15
Nodes (12): _box(), _canvas(), _caption(), chain(), _line(), Node, render(), render_all() (+4 more)

### Community 47 - "linkage.py"
Cohesion: 0.15
Nodes (12): linkage_checks(), calendar_gaps(), _cols(), duplicate_rows(), inventory_balance(), join_fanout(), key_profile(), locate_differences() (+4 more)

### Community 48 - "pipeline.py"
Cohesion: 0.09
Nodes (5): connect(), iter_batches(), register_source(), sample(), run_schema()

### Community 49 - "rules.py"
Cohesion: 0.20
Nodes (8): amount_matches(), consistency_schema(), date_order(), _ok(), _default_checks(), inventory_id_parts(), _snapshot_checks(), validity_schema()

### Community 50 - "test_build.py"
Cohesion: 0.14
Nodes (30): build_with(), q(), test_agg_stock_balance_va_tong_agg(), test_brand_ngoai_danh_muc_duoc_them_voi_gia_null(), test_brand_ngoai_danh_muc_lay_volume_tu_sales(), test_city_chi_co_o_mot_moc_thi_lay_moc_do(), test_city_khong_co_o_ca_hai_moc_la_null(), test_dim_date_phu_tron_nam_nho_nhat_den_nam_lon_nhat() (+22 more)

### Community 51 - "concentration"
Cohesion: 0.29
Nodes (3): concentration(), concentration_indices(), frequency()

### Community 52 - "figures.py"
Cohesion: 0.08
Nodes (37): transforms(), acf_plot(), _axes(), box_by_group(), calendar_heatmap(), chi2_plot(), corr_clustermap(), corr_heatmap() (+29 more)

### Community 58 - "test/conftest.py"
Cohesion: 0.29
Nodes (4): frame_con(), make_raw(), raw_dir(), raw_frames()

### Community 62 - "test_match.py"
Cohesion: 0.32
Nodes (18): inv(), pairs(), po(), run(), test_bo_nho_hai_exact_mot_unique_hai_date_order(), test_date_order_ghep_theo_thu_tu_ngay_khong_theo_so(), test_hai_hoa_don_tranh_mot_po_khong_gan_kep(), test_hoa_don_ghi_so_cua_po_khac_theo_audit_khong_theo_so_ghi() (+10 more)

### Community 71 - "notebook.py"
Cohesion: 0.20
Nodes (26): build_series(), choose_series(), coefficients(), concentration(), confounding(), consistency(), data_types(), _each() (+18 more)

### Community 73 - "group_compare"
Cohesion: 0.22
Nodes (3): group_compare(), NormalityAssessment, summarize_sql()

### Community 78 - "The Kimball Approach"
Cohesion: 0.19
Nodes (13): BI applications, Business requirements, Deployment and operations, DW/BI lifecycle, ETL, ETL subsystem categories, Slowly changing dimension, Slowly changing dimension type 2 (+5 more)

### Community 81 - "Data Warehouse Back to Basics"
Cohesion: 0.24
Nodes (10): Data warehouse, Data Warehouse Back to Basics, Date dimension, Dimension table, Dimensional modeling, Fact table, Fact table types, Mini-dimensions (+2 more)

### Community 82 - "Kind"
Cohesion: 0.12
Nodes (10): Kind, cast_expr(), clean_expr(), _lit(), preprocess_log(), _q(), _note(), sniffed_types() (+2 more)

### Community 97 - "Conformed dimension"
Cohesion: 0.67
Nodes (4): Conformed dimension, Kimball bus matrix, Conformed dimension, Kimball bus matrix

### Community 99 - "assess_normality"
Cohesion: 0.38
Nodes (3): assess_normality(), describe(), normality()

### Community 100 - "eda/config.py"
Cohesion: 0.22
Nodes (4): mahalanobis_flags(), outlier_summary(), univariate_flags(), z_threshold()

### Community 101 - "cycles"
Cohesion: 0.25
Nodes (6): save_figure(), cycles(), lead_lag(), normality(), quality_figure(), _save()

## Knowledge Gaps
- **21 isolated node(s):** `kho-du-lieu-eda`, `Date dimension`, `Degenerate dimension`, `Market basket analysis`, `Product dimension` (+16 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 538 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **61 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `The Kimball Approach` connect `The Kimball Approach` to `Conformed dimension`, `Data Warehouses – North Dakota State University`, `Column distribution`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Are the 32 inferred relationships involving `Run` (e.g. with `build_series()` and `choose_series()`) actually correct?**
  _`Run` has 32 INFERRED edges - model-reasoned connections that need verification._
- **What connects `kho-du-lieu-eda`, `Date dimension`, `Degenerate dimension` to the rest of the system?**
  _21 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Applied Statistics and Probability for Engineers (7th ed.)` be split into smaller, more focused modules?**
  _Cohesion score 0.14619883040935672 - nodes in this community are weakly interconnected._
- **Why does `Star schema` connect `Data Warehouses – North Dakota State University` to `Mô hình khối OLAP`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `build_staging()` (e.g. with `RunConfig` and `con()`) actually correct?**
  _`build_staging()` has 10 INFERRED edges - model-reasoned connections that need verification._
- **Should `Đối soát tồn kho` be split into smaller, more focused modules?**
  _Cohesion score 0.0593990216631726 - nodes in this community are weakly interconnected._