-- Nhóm 12, run R20261213-031649. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E221]
SELECT Brand, sum(SalesDollars)/sum(SalesQuantity) realized, avg(SalesPrice) simple_mean, sum(SalesQuantity) qty, sum(SalesDollars) usd,
                       count(DISTINCT SalesPrice) n_price FROM sales GROUP BY 1;

-- [E223]
SELECT (pp.Price=0) cat_zero,
                       count(*) n, count(*) FILTER (WHERE round(s.SalesPrice*100)<>round(pp.Price*100)) n_diff,
                       sum(s.SalesQuantity) FILTER (WHERE round(s.SalesPrice*100)<round(pp.Price*100)) q_below,
                       sum(s.SalesQuantity) FILTER (WHERE round(s.SalesPrice*100)=round(pp.Price*100)) q_eq,
                       sum(s.SalesQuantity) FILTER (WHERE round(s.SalesPrice*100)>round(pp.Price*100)) q_above,
                       sum(s.SalesDollars) usd, sum(s.SalesQuantity*pp.Price) usd_at_catalog,
                       sum(abs(s.SalesPrice/NULLIF(pp.Price,0)-1)*s.SalesQuantity)/sum(s.SalesQuantity) FILTER (WHERE pp.Price>0) wavg_abs_pct
                FROM sales s JOIN purchase_prices pp USING(Brand) GROUP BY 1;

-- [E227]
SELECT n_levels, count(*) n_brand_days FROM (SELECT Brand, SalesDate, count(DISTINCT SalesPrice) n_levels FROM sales GROUP BY ALL HAVING count(DISTINCT Store)>1)
                GROUP BY 1 ORDER BY 1;

-- [E228]
WITH x AS (SELECT Store, Brand, SalesDate, SalesPrice, lag(SalesPrice) OVER w pp, lag(SalesDate) OVER w pd FROM sales
                         WINDOW w AS (PARTITION BY Store, Brand ORDER BY SalesDate)),
                   ch AS (SELECT * FROM x WHERE pp IS NOT NULL AND round(pp*100)<>round(SalesPrice*100))
              SELECT count(*) n_changes, count(DISTINCT (Store, Brand)) n_pairs_changed,
                     (SELECT count(DISTINCT (Store, Brand)) FROM sales) n_pairs,
                     quantile_cont(date_diff('day', pd, SalesDate), 0.5) p50_days_since_prev_sale,
                     count(*) FILTER (WHERE SalesPrice<pp) n_down, count(*) FILTER (WHERE SalesPrice>pp) n_up FROM ch;

-- [E229]
WITH l AS (SELECT Store, Brand, SalesDate, SalesPrice, lag(SalesPrice) OVER (PARTITION BY Store, Brand ORDER BY SalesDate) pp FROM sales),
                     x AS (SELECT Store, Brand, SalesDate, SalesPrice,
                           sum(CASE WHEN pp IS NULL OR round(SalesPrice*100) <> round(pp*100) THEN 1 ELSE 0 END)
                               OVER (PARTITION BY Store, Brand ORDER BY SalesDate ROWS UNBOUNDED PRECEDING) run_id FROM l),
                     r AS (SELECT Store, Brand, run_id, count(*) sale_days, date_diff('day', min(SalesDate), max(SalesDate))+1 cal_days FROM x GROUP BY ALL)
                SELECT quantile_cont(sale_days,[0.5,0.9]) sale_days_q, quantile_cont(cal_days,[0.5,0.9]) cal_days_q, count(*) n_runs,
                       avg(cal_days - sale_days) avg_calendar_gap_days FROM r;

-- [E230]
SELECT 'begin' snap, count(*) n, count(*) FILTER (WHERE round(b.Price*100)<>round(pp.Price*100)) n_diff FROM begin_inventory b JOIN purchase_prices pp USING(Brand)
                UNION ALL SELECT 'end', count(*), count(*) FILTER (WHERE round(e.Price*100)<>round(pp.Price*100)) FROM end_inventory e JOIN purchase_prices pp USING(Brand);

-- [E231]
WITH fb AS (SELECT Store, Brand, arg_min(SalesPrice, SalesDate) p, min(SalesDate) d FROM sales GROUP BY ALL),
                     le AS (SELECT Store, Brand, arg_max(SalesPrice, SalesDate) p, max(SalesDate) d FROM sales GROUP BY ALL)
                SELECT 'begin' snap, count(*) n, count(*) FILTER (WHERE round(fb.p*100)=round(b.Price*100)) n_eq, quantile_cont(date_diff('day', DATE '2024-01-01', fb.d), [0.5,0.9]) dist_q
                FROM begin_inventory b JOIN fb USING(Store, Brand)
                UNION ALL SELECT 'end', count(*), count(*) FILTER (WHERE round(le.p*100)=round(e.Price*100)), quantile_cont(date_diff('day', le.d, DATE '2024-12-31'), [0.5,0.9])
                FROM end_inventory e JOIN le USING(Store, Brand);

-- [E232]
SELECT month(SalesDate) m, Store, Brand, sum(SalesQuantity) qty, sum(SalesDollars) usd FROM sales WHERE month(SalesDate) IN (9,10) GROUP BY ALL;

-- [E236]
SELECT Size, Classification cls, month(SalesDate) m, Volume, sum(SalesQuantity) qty, sum(ExciseTax) tax, sum(SalesDollars) usd, count(*) n FROM sales GROUP BY ALL;

-- [E239]
SELECT row_no, SalesDate, Brand, SalesQuantity, SalesDollars, ExciseTax FROM sales WHERE SalesDollars=0 AND ExciseTax>0;
