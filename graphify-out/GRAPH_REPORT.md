# Graph Report - Dashboard Kho dữ liệu  (2026-12-19)

## Corpus Check
- 72 files · ~83,987 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 76 file(s) not represented in the graph (top: .csv 64, (none) 1, .aux 1)
- WARNING: 76 of 233 files seen (33%) have no supported extractor and are missing from this graph entirely. It may look complete while representing only part of the codebase.

## Summary
- 1686 nodes · 3897 edges · 113 communities (47 shown, 66 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 252 edges (avg confidence: 0.89)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5641b655`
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
- Extract, Transform, Load – Aalborg University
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
- table
- Kể chuyện bằng dữ liệu
- Phân hệ ETL Kimball
- staging.py
- warehouse/conftest.py
- warehouse/__main__.py
- histograms.R
- pandas
- run
- models.py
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
- numpy
- test_story_models.py
- series.py
- linkage.py
- pipeline.py
- rules.py
- test_build.py
- style.py
- figures.py
- Data Warehousing, Business Intelligence, and Dimensional Modeling Primer
- Column distribution
- Data cleaning and preparation with pandas
- po.py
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
- factor.R
- distribution.py
- Tidying messy spreadsheets with OpenRefine
- 01 - Slides và Kimball
- Multivariate Data Analysis (8th ed.)
- Exploratory data analysis in R
- The Kimball Approach
- Debezium Architecture
- Data Warehouse Back to Basics
- Kind
- Extract, transform, and load (ETL)
- kho-du-lieu-eda
- Visualizing statistical relationships
- Data Cube: A Relational Aggregation Operator
- Adventure Works Multidimensional Modeling
- Querying OLAP 11g Cubes
- Loading a Slowly Changing Dimension Type 2
- Applied Multivariate Statistical Analysis (6th ed.)
- run_toolpak
- sqlite3
- concentration
- A Practical Guide to Exploratory Data Analysis with Python
- test_diagrams.py
- Aggregate data with rollup in Apache Druid
- Power BI drill mode
- Online analytical processing
- item_month_frame
- iqr_fences_sql

## God Nodes (most connected - your core abstractions)
1. `Run` - 56 edges
2. `build_staging()` - 48 edges
3. `table()` - 42 edges
4. `q()` - 40 edges
5. `figure()` - 38 edges
6. `save()` - 37 edges
7. `vn()` - 34 edges
8. `Source` - 31 edges
9. `q()` - 30 edges
10. `Story` - 29 edges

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

## Communities (113 total, 66 thin omitted)

### Community 3 - "Đối soát tồn kho"
Cohesion: 0.06
Nodes (36): begin_inventory.csv, Brand, Chuẩn hóa quy cách, end_inventory.csv, Freight, Đối chiếu biến động tồn kho, Đối soát hóa đơn với đơn mua, InventoryId (+28 more)

### Community 4 - "test_staging.py"
Cohesion: 0.11
Nodes (31): build_staging(), write_raw(), test_cli_ma_1_khi_loi_khong_in_traceback(), test_publish_fsync_tep_tmp_truoc_khi_thay(), test_tham_chieu_khong_co_tep(), test_tham_chieu_sai_mot_so_thi_chan(), test_tham_chieu_stage_warehouse_sai_chan_o_buoc_warehouse(), test_tham_chieu_ten_la_la_loi_cau_hinh() (+23 more)

### Community 5 - "marts.sql"
Cohesion: 0.14
Nodes (29): prod_src, ux_receipt, ux_sales, ux_snapshot, vname, agg_po_receipt, agg_sales_month, agg_stock_balance (+21 more)

### Community 6 - "Tiền xử lý mô hình"
Cohesion: 0.07
Nodes (5): Comparing scalers with outliers, Categorical data vocabulary and one-hot encoding, ColumnTransformer with mixed types, Common scikit-learn pitfalls and practices, Preprocessing with tidymodels recipes

### Community 8 - "db.py"
Cohesion: 0.13
Nodes (15): build_warehouse(), _date_range(), date_rows(), attach_readonly(), build_guard(), check_target_writable(), connect(), publish() (+7 more)

### Community 9 - "test_publish.py"
Cohesion: 0.11
Nodes (15): Check, build_all(), dump(), sha(), test_canh_bao_khong_chan_phat_hanh(), test_chay_hai_lan_noi_dung_giong_het_va_khong_nhan_doi(), test_cli_ma_0_khi_dat_va_khong_dong_den_nguon(), test_cli_parent_is_file_reports_message() (+7 more)

### Community 13 - "Mục lục The Microsoft Data Warehouse Toolkit"
Cohesion: 0.10
Nodes (3): Introducing the Kimball Lifecycle, Mục lục The Microsoft Data Warehouse Toolkit, Mục lục tài liệu tham khảo kho dữ liệu

### Community 15 - "quality.py"
Cohesion: 0.15
Nodes (9): QualityError, _checks(), _count(), _diff(), load_reference(), _metrics(), run_checks(), _scalar() (+1 more)

### Community 17 - "Retail Sales dimensional model"
Cohesion: 0.21
Nodes (12): Business process selection, Date dimension, Degenerate dimension, Dimension selection, Four-step dimensional design process, Market basket analysis, POS sales facts, Product dimension (+4 more)

### Community 20 - "table"
Cohesion: 0.13
Nodes (7): factor_analysis(), Story, figure(), save(), table(), ticks(), vn()

### Community 23 - "staging.py"
Cohesion: 0.17
Nodes (10): Source, SourceError, check_header(), _convert_chunk(), load_source(), match_purchase_orders(), _open(), _records() (+2 more)

### Community 24 - "warehouse/conftest.py"
Cohesion: 0.23
Nodes (8): built(), cfg(), _inv(), _invoice(), make_frames(), _purchase(), raw_frames(), _sale()

### Community 25 - "warehouse/__main__.py"
Cohesion: 0.15
Nodes (4): RunConfig, main(), _print_dq(), test_chay_toan_bo_tren_du_lieu_that()

### Community 26 - "histograms.R"
Cohesion: 0.07
Nodes (23): d, kw, lab, m, n, p, cv, d (+15 more)

### Community 27 - "pandas"
Cohesion: 0.17
Nodes (16): series(), test_concentration_indices_extremes(), test_daily_series_keeps_gaps_as_nan(), test_dcor_catches_nonlinear_dependence(), test_describe_mean_sd_ratio_and_empty(), test_group_compare_detects_variance_difference(), test_lead_lag_recovers_planted_delay(), test_lead_lag_same_transform_for_both_series() (+8 more)

### Community 28 - "run"
Cohesion: 0.15
Nodes (9): RunConfig, main(), _quiet(), start(), _start_timer(), post(), run(), test_pipeline_end_to_end() (+1 more)

### Community 29 - "models.py"
Cohesion: 0.06
Nodes (16): _best_cut(), _candidates(), choose_k(), classify_slow(), test(), cluster_sku(), cluster_store(), _factor_data() (+8 more)

### Community 30 - "staging.sql"
Cohesion: 0.33
Nodes (5): audit_po_match, dq_result, etl_run, load_audit, rejected_row

### Community 31 - "Kế hoạch kiểm thử và nghiệm thu · v0.2"
Cohesion: 0.40
Nodes (4): Kế hoạch kiểm thử và nghiệm thu · v0.2, Ma trận yêu cầu và ca thử, UAT và báo cáo · KTNT-094–106, Điều kiện và trách nhiệm · KTNT-001–009

### Community 32 - "warehouse/config.py"
Cohesion: 0.22
Nodes (8): _cols(), Column, Kind, convert(), test_chunk_rows_ngoai_khoang_bi_tu_choi(), test_convert_hop_le(), test_convert_loi(), test_rong_nullable_thanh_null_bat_buoc_thi_loi()

### Community 34 - "match.sql"
Cohesion: 0.50
Nodes (4): inv_left, po_left, po_sum, temp

### Community 36 - "trend.py"
Cohesion: 0.10
Nodes (15): autocorrelation(), change_points(), daily_series(), daily_store_frame(), decompose(), monthly_profile(), periodogram(), seasonal_columns() (+7 more)

### Community 37 - "theme.R"
Cohesion: 0.14
Nodes (10): ACCENT, BLUE, draw(), INK, LIGHT, NAVY, num(), OUT (+2 more)

### Community 38 - "correlation.py"
Cohesion: 0.12
Nodes (15): correlation_matrices(), correlation_table(), distance_correlation_matrix(), granger(), lead_lag(), nonlinearity_table(), _num(), partial_correlations() (+7 more)

### Community 41 - "q"
Cohesion: 0.10
Nodes (18): Source, lit(), raw_view(), date_conventions(), format_schema(), format_sql(), normalize_sql(), text_variants() (+10 more)

### Community 42 - "test_quality.py"
Cohesion: 0.10
Nodes (14): reg(), _screen(), test_consistency_flags_planted_errors_across_batches(), test_date_order_ignores_missing(), test_format_screen_flags_whitespace_and_slash_dates(), test_key_profile_and_duplicates(), test_mahalanobis_flags_multivariate_but_not_univariate_outlier(), test_mahalanobis_handles_tiny_input() (+6 more)

### Community 43 - "report.py"
Cohesion: 0.09
Nodes (10): build_pdf(), footer(), FigureItem, _fmt(), _image(), _register_fonts(), ReportContent, _styles() (+2 more)

### Community 44 - "numpy"
Cohesion: 0.15
Nodes (13): coefficients(), correlation_tests(), diagnostics(), group_tests(), influence(), normality(), _positive(), residual_tests() (+5 more)

### Community 45 - "test_story_models.py"
Cohesion: 0.10
Nodes (16): test_periodogram_peak_near_week(), test_iqr_fences_sql_matches_pandas(), _bills(), test_best_cut_maximises_f1(), test_captions_name_the_chart_only(), test_choose_k_finds_three_separated_blobs(), test_compare_exposes_swapped_po_numbers_hidden_by_totals(), test_compare_keeps_unmatched_records_of_both_sides() (+8 more)

### Community 46 - "series.py"
Cohesion: 0.13
Nodes (12): acf(), arima_diagnostics(), _exog(), fit_arima(), garch(), _holidays(), season_tests(), _series() (+4 more)

### Community 47 - "linkage.py"
Cohesion: 0.17
Nodes (13): q(), linkage_checks(), calendar_gaps(), _cols(), duplicate_rows(), inventory_balance(), join_fanout(), key_profile() (+5 more)

### Community 48 - "pipeline.py"
Cohesion: 0.12
Nodes (6): connect(), iter_batches(), register_frame(), register_source(), sample(), run_schema()

### Community 49 - "rules.py"
Cohesion: 0.17
Nodes (9): amount_matches(), consistency_schema(), date_order(), _ok(), _default_checks(), inventory_id_parts(), _snapshot_checks(), typed_sql() (+1 more)

### Community 50 - "test_build.py"
Cohesion: 0.14
Nodes (30): build_with(), q(), test_agg_stock_balance_va_tong_agg(), test_brand_ngoai_danh_muc_duoc_them_voi_gia_null(), test_brand_ngoai_danh_muc_lay_volume_tu_sales(), test_city_chi_co_o_mot_moc_thi_lay_moc_do(), test_city_khong_co_o_ca_hai_moc_la_null(), test_dim_date_phu_tron_nam_nho_nhat_den_nam_lon_nhat() (+22 more)

### Community 51 - "style.py"
Cohesion: 0.11
Nodes (7): abc_class(), correlation_ratio(), cramers_v(), font_files(), math(), run_r(), use_style()

### Community 52 - "figures.py"
Cohesion: 0.06
Nodes (49): _box(), _canvas(), _caption(), chain(), _line(), Node, render(), render_all() (+41 more)

### Community 57 - "po.py"
Cohesion: 0.26
Nodes (6): compare(), _load(), _plot_amount(), _plot_checks(), reconcile(), log_ticks()

### Community 58 - "test/conftest.py"
Cohesion: 0.29
Nodes (4): frame_con(), make_raw(), raw_dir(), raw_frames()

### Community 62 - "test_match.py"
Cohesion: 0.32
Nodes (18): inv(), pairs(), po(), run(), test_bo_nho_hai_exact_mot_unique_hai_date_order(), test_date_order_ghep_theo_thu_tu_ngay_khong_theo_so(), test_hai_hoa_don_tranh_mot_po_khong_gan_kep(), test_hoa_don_ghi_so_cua_po_khac_theo_audit_khong_theo_so_ghi() (+10 more)

### Community 71 - "notebook.py"
Cohesion: 0.15
Nodes (30): build_series(), choose_series(), concentration(), confounding(), consistency(), data_types(), decomposition(), _each() (+22 more)

### Community 72 - "factor.R"
Cohesion: 0.18
Nodes (8): b, drop, f, k, nf, pa, w, x

### Community 73 - "distribution.py"
Cohesion: 0.09
Nodes (11): Thresholds, assess_normality(), describe(), group_compare(), normality(), NormalityAssessment, summarize_sql(), mahalanobis_flags() (+3 more)

### Community 78 - "The Kimball Approach"
Cohesion: 0.21
Nodes (13): BI applications, Business requirements, Conformed dimension, Deployment and operations, DW/BI lifecycle, ETL, ETL subsystem categories, Kimball bus matrix (+5 more)

### Community 81 - "Data Warehouse Back to Basics"
Cohesion: 0.16
Nodes (15): Slowly changing dimension, Slowly changing dimension type 2, Data warehouse, Data Warehouse Back to Basics, Date dimension, Dimension table, Dimensional modeling, Fact table (+7 more)

### Community 82 - "Kind"
Cohesion: 0.09
Nodes (12): Column, Kind, cast_expr(), clean_expr(), _lit(), preprocess_log(), _q(), _note() (+4 more)

### Community 97 - "sqlite3"
Cohesion: 0.22
Nodes (8): con(), test_decide_missing_follows_figure_1_1(), test_auto_ticks_never_repeats_labels(), failed_codes(), test_kiem_tra_staging_bat_duoc_du_lieu_hong(), test_kiem_tra_warehouse_bat_duoc_du_lieu_hong(), test_moi_khoa_va_ngay_cua_fact_khop_staging(), test_tham_chieu_khong_hop_le_bi_chan_truoc_khi_nap()

### Community 98 - "concentration"
Cohesion: 0.29
Nodes (3): concentration(), concentration_indices(), frequency()

## Knowledge Gaps
- **21 isolated node(s):** `kho-du-lieu-eda`, `Date dimension`, `Degenerate dimension`, `Market basket analysis`, `Product dimension` (+16 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 615 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **66 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `The Kimball Approach` connect `The Kimball Approach` to `Data Warehouse Back to Basics`, `Data Warehouses – North Dakota State University`, `Column distribution`?**
  _High betweenness centrality (0.060) - this node is a cross-community bridge._
- **Are the 32 inferred relationships involving `Run` (e.g. with `build_series()` and `choose_series()`) actually correct?**
  _`Run` has 32 INFERRED edges - model-reasoned connections that need verification._
- **What connects `kho-du-lieu-eda`, `Date dimension`, `Degenerate dimension` to the rest of the system?**
  _21 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Applied Statistics and Probability for Engineers (7th ed.)` be split into smaller, more focused modules?**
  _Cohesion score 0.14619883040935672 - nodes in this community are weakly interconnected._
- **Why does `Star schema` connect `Data Warehouses – North Dakota State University` to `Mô hình khối OLAP`?**
  _High betweenness centrality (0.054) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `build_staging()` (e.g. with `RunConfig` and `con()`) actually correct?**
  _`build_staging()` has 10 INFERRED edges - model-reasoned connections that need verification._
- **Should `Đối soát tồn kho` be split into smaller, more focused modules?**
  _Cohesion score 0.0593990216631726 - nodes in this community are weakly interconnected._