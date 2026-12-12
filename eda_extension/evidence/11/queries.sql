-- Nhóm 11, run R20261213-031505. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E201]
SELECT SalesDate d, Store, Brand, sum(SalesQuantity) qty, sum(round(SalesDollars*100)::BIGINT) cents, sum(ExciseTax) tax,
                    count(*) n_src_rows, list(DISTINCT VendorNo) vendors, any_value(Classification) cls
             FROM sales GROUP BY ALL;

-- [E203]
SELECT Store, month(d) m, count(DISTINCT Brand) n_brand FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/sales_dsb.parquet') GROUP BY ALL ORDER BY ALL;

-- [E204]
SELECT Brand, quarter(d) qtr, count(DISTINCT Store) n_store FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/sales_dsb.parquet') GROUP BY ALL;

-- [E205]
SELECT d, count(DISTINCT Store) n_store, sum(cents)/100.0 usd FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/sales_dsb.parquet') GROUP BY 1 ORDER BY 1;

-- [E206]
SELECT Store, month(d) m, sum(cents)/100.0 usd FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/sales_dsb.parquet') GROUP BY ALL;

-- [E208]
SELECT quarter(d) qtr, cls, sum(qty) qty, sum(cents)/100.0 usd FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/sales_dsb.parquet') GROUP BY ALL ORDER BY ALL;

-- [E209]
SELECT CASE WHEN Size LIKE '%Pk%' OR Size LIKE '%/%' OR Size LIKE '%+%' THEN 'lốc/bộ' ELSE 'chai lẻ' END kind,
                       count(*) n, quantile_cont(SalesQuantity,[0.5,0.9,0.99]) q, max(SalesQuantity) mx, avg(SalesQuantity) mean FROM sales GROUP BY 1;

-- [E210]
WITH dt AS (SELECT SalesDate, sum(SalesQuantity) dq, sum(SalesDollars) du FROM sales GROUP BY 1)
                SELECT s.row_no, s.InventoryId, s.SalesDate, s.SalesQuantity, s.SalesDollars, s.Size, dt.dq, s.SalesQuantity/dt.dq qty_share_of_day,
                       s.SalesDollars/dt.du usd_share_of_day FROM sales s JOIN dt USING(SalesDate) WHERE s.SalesQuantity >= 1000 ORDER BY s.SalesQuantity DESC;

-- [E215]
WITH x AS (SELECT Store, Brand, d, lag(d) OVER (PARTITION BY Store, Brand ORDER BY d) pd FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/sales_dsb.parquet'))
               SELECT Store, Brand, count(*) n_days, min(d) first_d, max(d) last_d,
                      quantile_cont(date_diff('day', pd, d), 0.5) gap_p50, max(date_diff('day', pd, d)) gap_max,
                      count(*) FILTER (WHERE pd IS NOT NULL) n_gaps,
                      count(*) FILTER (WHERE pd < DATE '2024-03-27' AND d > DATE '2024-03-27' OR pd < DATE '2024-11-24' AND d > DATE '2024-11-24') gaps_spanning_missing
               FROM x GROUP BY ALL;

-- [E219]
WITH bm AS (SELECT Brand, month(d) m, sum(cents) c FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/sales_dsb.parquet') GROUP BY ALL)
                 SELECT Brand, count(*) n_months, max(c)/sum(c) top_month_share, arg_max(m, c) top_month, sum(c)/100.0 usd FROM bm GROUP BY 1;

-- [E220]
WITH sb AS (SELECT Store, Brand, any_value(cls) cls, sum(qty)/364.0 qty_per_obs_day FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/sales_dsb.parquet') GROUP BY ALL)
                 SELECT Store, cls, count(*) n_sku, quantile_cont(qty_per_obs_day, [0.25,0.5,0.75,0.9]) q FROM sb GROUP BY ALL ORDER BY ALL;
