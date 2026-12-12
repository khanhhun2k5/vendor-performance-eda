-- Nhóm 15, run R20261213-032619. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [px]
purchase_prices LEFT JOIN (purchases Σqty, ΣDollars theo Brand);

-- [E281]
SELECT sum(onHand*Price) v, sum(onHand) qty, count(*) FILTER (WHERE Price IS NULL OR Price=0) n_nopx,
                    sum(onHand) FILTER (WHERE Price IS NULL OR Price=0) q_nopx FROM begin_inventory;

-- [E282]
SELECT sum(onHand*Price) v, sum(onHand) qty, count(*) FILTER (WHERE Price IS NULL OR Price=0) n_nopx,
                     coalesce(sum(onHand) FILTER (WHERE Price IS NULL OR Price=0),0) q_nopx FROM end_inventory;

-- [E283]
SELECT sum(q0*cat_price) v0_cat, sum(q1*cat_price) v1_cat, sum(q0*p0) v0_snap, sum(q1*p1) v1_snap FROM snap JOIN px USING(Brand);

-- [E284]
SELECT
               sum((q1-q0)*p0) FILTER (WHERE q0 IS NOT NULL AND q1 IS NOT NULL) qty_effect,
               sum(q1*(p1-p0)) FILTER (WHERE q0 IS NOT NULL AND q1 IS NOT NULL) price_effect,
               sum(q1*p1) FILTER (WHERE q0 IS NULL) end_only, -sum(q0*p0) FILTER (WHERE q1 IS NULL) begin_only,
               count(*) FILTER (WHERE q0 IS NOT NULL AND q1 IS NOT NULL AND p0<>p1) n_price_changed,
               count(*) FILTER (WHERE q0 IS NOT NULL AND q1 IS NOT NULL) n_both,
               sum(coalesce(q1*p1,0)) - sum(coalesce(q0*p0,0)) total_delta FROM snap;

-- [E286]
SELECT sum(q0*cat_cost) cost0, count(*) FILTER (WHERE q0 IS NOT NULL AND (cat_cost IS NULL OR cat_cost=0)) n_nocost FROM snap JOIN px USING(Brand);

-- [E287]
SELECT sum(q1*wavg_cost) cost1_wavg, sum(q1) FILTER (WHERE wavg_cost IS NOT NULL) q_cov, sum(q1) q_all,
                     sum(q1*cat_cost) FILTER (WHERE wavg_cost IS NOT NULL) cost1_cat_same, sum(q1*cat_cost) cost1_cat FROM snap JOIN px USING(Brand) WHERE q1 IS NOT NULL;

-- [E289]
SELECT Store, sum(q1) q_end, coalesce(sum(q1) FILTER (WHERE wavg_cost IS NULL),0) q_no_wavg,
                       coalesce(sum(q1) FILTER (WHERE cat_cost IS NULL OR cat_cost=0),0) q_no_cat
                FROM snap JOIN px USING(Brand) WHERE q1 IS NOT NULL GROUP BY Store ORDER BY Store;

-- [E291]
SELECT sum(s.SalesQuantity * px.cat_cost) FROM sales s JOIN px USING(Brand);

-- [E292]
WITH f AS (SELECT Brand, sum(freight_alloc_cents)/100.0 fr, sum(Quantity) q FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/alloc_dollars.parquet') GROUP BY 1)
               SELECT sum(f.fr) fr_total, sum(s.q1 * f.fr / NULLIF(f.q,0)) fr_cap_end FROM f LEFT JOIN (SELECT Brand, sum(q1) q1 FROM snap GROUP BY 1) s USING(Brand);

-- [E293]
SELECT sum(avg_q*cat_cost) avg_cost, sum(avg2_q*cat_cost) avg2_cost FROM sku;

-- [E294]
SELECT Brand, Classification, sold, avg_q, sold/NULLIF(avg_q,0) turn_qty FROM sku ORDER BY turn_qty DESC NULLS LAST;

-- [E295]
WITH s AS (SELECT InventoryId id, sum(SalesQuantity) q, max(SalesDate) last_sale, min(SalesDate) first_sale FROM sales GROUP BY 1)
                 SELECT a.id, a.Brand, s.q sold, s.first_sale, s.last_sale, b.b_on
                 FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/avg_inv_id.parquet') a JOIN s USING(id) JOIN read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/balance_id.parquet') b ON b.InventoryId = a.id WHERE a.avg_daily = 0 AND s.q > 0;

-- [E298]
WITH ls AS (SELECT InventoryId id, max(SalesDate) last_sale FROM sales GROUP BY 1)
                SELECT count(*) n_ids, sum(snap.q1) qty, sum(snap.q1*px.cat_cost) cost,
                       (SELECT sum(q1*cat_cost) FROM snap JOIN px USING(Brand) WHERE q1>0) cost_all_end
                FROM snap JOIN px USING(Brand) LEFT JOIN ls USING(id)
                WHERE snap.q1 > 0 AND (ls.last_sale IS NULL OR ls.last_sale <= DATE '2024-12-31' - 90);
