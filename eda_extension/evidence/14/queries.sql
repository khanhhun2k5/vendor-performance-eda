-- Nhóm 14, run R20261213-032310. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E261]
WITH sd AS (SELECT InventoryId, count(*) n_sale_days FROM sales GROUP BY 1),
         b AS (SELECT b.*, coalesce(sd.n_sale_days,0) n_sale_days FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/balance_id.parquet') b LEFT JOIN sd USING(InventoryId)),
         cat AS (
           SELECT 'ban_deu' cat, InventoryId, n_sale_days FROM b WHERE in_begin AND in_end AND n_sale_days >= 300
           UNION ALL SELECT 'ban_thua', InventoryId, n_sale_days FROM b WHERE in_begin AND in_end AND n_sale_days BETWEEN 1 AND 5 AND in_purch
           UNION ALL SELECT 'chi_mua', InventoryId, n_sale_days FROM b WHERE in_purch AND NOT in_sales
           UNION ALL SELECT 'thieu_anh_dau', InventoryId, n_sale_days FROM b WHERE NOT in_begin AND in_end AND in_sales
           UNION ALL SELECT 'thieu_anh_cuoi', InventoryId, n_sale_days FROM b WHERE in_begin AND NOT in_end AND in_sales),
         r AS (SELECT *, row_number() OVER (PARTITION BY cat ORDER BY md5(InventoryId)) rk, count(*) OVER (PARTITION BY cat) pool FROM cat)
    SELECT cat, InventoryId, n_sale_days, pool FROM r WHERE rk <= 3 ORDER BY cat, InventoryId;

-- [E263-E264 ev]
SELECT id, d, sum(recv), sum(sold), sum(recv)-sum(sold) net FROM (purchases: +Quantity @ReceivingDate UNION ALL sales: SalesQuantity @SalesDate) GROUP BY id,d;

-- [E265 intervals]

    WITH op AS (SELECT InventoryId id, DATE '2023-12-31' d, 0::BIGINT recv, 0::BIGINT sold, coalesce(b_on,0)::BIGINT net, true is_open FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/balance_id.parquet')),
         u AS (SELECT * FROM op UNION ALL SELECT id, d, recv, sold, net, false FROM ev),
         c AS (SELECT *, sum(net) OVER (PARTITION BY id ORDER BY d ROWS UNBOUNDED PRECEDING) bal,
                     lead(d) OVER (PARTITION BY id ORDER BY d) nd FROM u)
    SELECT c.id, b.Store, b.Brand, greatest(c.d, DATE '2024-01-01') d_from, coalesce(c.nd - 1, DATE '2024-12-31') d_to,
           c.d ev_d, c.recv, c.sold, c.net, c.bal::BIGINT bal, c.is_open, b.in_begin, b.in_end, b.b_on, b.e_on,
           NOT b.in_begin AS assume0_begin
    FROM c JOIN read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/balance_id.parquet') b ON b.InventoryId = c.id
    WHERE coalesce(c.nd - 1, DATE '2024-12-31') >= greatest(c.d, DATE '2024-01-01');

-- [E266]
WITH t AS (SELECT id, sum(net) FILTER (WHERE NOT is_open) tot FROM iv GROUP BY id),
                  x AS (SELECT iv.*, iv.e_on - (t.tot - (iv.bal - coalesce(iv.b_on,0))) back_bal FROM iv JOIN t USING(id) WHERE in_begin AND in_end)
             SELECT count(*) n, count(*) FILTER (WHERE back_bal <> bal) mismatch, count(DISTINCT id) ids FROM x;

-- [E267]
SELECT s.cat, iv.id InventoryId, iv.bal recon_1231, iv.e_on end_onHand, iv.in_end,
                      CASE WHEN iv.in_end THEN iv.bal = iv.e_on ELSE iv.bal = 0 END match_rule
               FROM iv JOIN samp s ON s.InventoryId = iv.id WHERE iv.d_to = DATE '2024-12-31' ORDER BY s.cat, iv.id;

-- [E267_all]
SELECT count(*) n, count(*) FILTER (WHERE in_end AND bal <> e_on) bad_end, count(*) FILTER (WHERE NOT in_end AND bal <> 0) bad_noend
                FROM iv WHERE d_to = DATE '2024-12-31';

-- [E268]
SELECT count(DISTINCT id) ids, count(*) n_iv, sum(ndays) id_days, count(*) FILTER (WHERE bal<0) neg_iv FROM iv WHERE assume0_begin;

-- [E269]
SELECT sum(CASE WHEN unc_missing THEN (d_to - greatest(d_from, DATE '2024-03-27') + 1) ELSE 0 END) unc_days, sum(ndays) tot FROM iv;

-- [E270]
SELECT Store, sum(ndays) FILTER (WHERE bal<0) neg_days, count(DISTINCT id) FILTER (WHERE bal<0) neg_ids, min(bal) min_bal FROM iv GROUP BY Store ORDER BY neg_days DESC NULLS LAST, Store;

-- [E271]
SELECT count(*) n_ev,
                       count(*) FILTER (WHERE bal < 0) neg_recv_first,
                       count(*) FILTER (WHERE (bal - net) - sold < 0) neg_sell_first,
                       count(*) FILTER (WHERE recv>0 AND sold>0 AND (bal-net) - sold < 0 AND bal >= 0) only_if_sell_first
                FROM iv WHERE NOT is_open;

-- [E272]
WITH cal AS (SELECT unnest(generate_series(DATE '2024-01-01', DATE '2024-12-31', INTERVAL 1 DAY))::DATE d),
                          ids AS (SELECT DISTINCT s.InventoryId id, coalesce(b.b_on,0) b0 FROM samp s JOIN read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/balance_id.parquet') b USING(InventoryId)),
                          dense AS (SELECT ids.id, cal.d, ids.b0 + coalesce((SELECT sum(net) FROM ev WHERE ev.id = ids.id AND ev.d <= cal.d),0) bal_dense FROM ids, cal)
                     SELECT dense.id, count(*) n_days, count(*) FILTER (WHERE dense.bal_dense <> iv.bal) mismatch
                     FROM dense JOIN iv ON iv.id = dense.id AND dense.d BETWEEN iv.d_from AND iv.d_to GROUP BY dense.id ORDER BY 1;

-- [E273]
SELECT id, sum(bal*ndays)/366.0 avg_daily, (b_on+e_on)/2 avg_two_snap FROM iv GROUP BY id;

-- [E274]
SELECT Brand, sum(avg_daily) avg_daily, sum(avg_two_snap) avg_two_snap, sum(avg_two_snap)-sum(avg_daily) diff,
                        (sum(avg_two_snap)-sum(avg_daily))/NULLIF(sum(avg_daily),0) rel_err FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/avg_inv_id.parquet') GROUP BY Brand;

-- [E275]
WITH w AS (SELECT id, min(d_from) FILTER (WHERE NOT is_open) w0, max(d_from) FILTER (WHERE NOT is_open) w1 FROM iv GROUP BY id)
             SELECT count(DISTINCT iv.id) FILTER (WHERE bal=0) ids_with_zero,
                    sum(greatest(0, (least(d_to, w1) - greatest(d_from, w0) + 1))) FILTER (WHERE bal=0) zero_days_in_window,
                    sum(greatest(0, (least(d_to, w1) - greatest(d_from, w0) + 1))) window_days
             FROM iv JOIN w USING(id) WHERE w0 IS NOT NULL;

-- [E276-E277]

    WITH z AS (SELECT id, Store, d_from, d_to, bal=0 is0, lag(bal=0) OVER (PARTITION BY id ORDER BY d_from) p0 FROM iv),
         g AS (SELECT *, sum(CASE WHEN is0 AND coalesce(p0,false) THEN 0 ELSE 1 END) OVER (PARTITION BY id ORDER BY d_from ROWS UNBOUNDED PRECEDING) grp FROM z),
         s AS (SELECT id, any_value(Store) Store, grp, min(d_from) s0, max(d_to) s1 FROM g WHERE is0 GROUP BY id, grp),
         nx AS (SELECT s.*, (s.s1 - s.s0 + 1) len,
                       (DATE '2024-03-27' BETWEEN s0 AND s1) OR (DATE '2024-11-24' BETWEEN s0 AND s1) OR (DATE '2024-12-25' BETWEEN s0 AND s1) touches_missing,
                       iv.recv next_recv, iv.d_from next_d FROM s LEFT JOIN iv ON iv.id = s.id AND iv.d_from = s.s1 + 1)
    SELECT * FROM nx;

-- [E278]
WITH x AS (SELECT iv.Store, iv.id, iv.bal, iv.sold, iv.is_open, iv.d_from, a1.c - a0.c act_days
                           FROM iv JOIN cum_act a1 ON a1.Store=iv.Store AND a1.d=iv.d_to JOIN cum_act a0 ON a0.Store=iv.Store AND a0.d=iv.d_from-1 WHERE iv.bal > 0)
                SELECT Store, sum(act_days) pos_active_days, count(*) FILTER (WHERE NOT is_open AND sold>0) sale_days_pos,
                       sum(act_days) - count(*) FILTER (WHERE NOT is_open AND sold>0) no_sale_days FROM x GROUP BY Store ORDER BY Store;

-- [E279]
WITH s AS (SELECT InventoryId id, sum(SalesQuantity) q, count(*) sale_days FROM sales GROUP BY 1),
                      a AS (SELECT a.*, coalesce(s.q,0) q, coalesce(s.sale_days,0) sale_days FROM read_parquet('D:/2026.1/Kho dữ liệu/eda_extension/work/avg_inv_id.parquet') a LEFT JOIN s USING(id)),
                      g AS (SELECT *, CASE WHEN q=0 THEN '0 không bán' ELSE 'Q' || ntile(4) OVER (PARTITION BY q>0 ORDER BY q) END grp FROM a)
                 SELECT grp, count(*) n_ids, median(pos_days) pos_days_p50, median(sale_days) sale_days_p50,
                        sum(sale_days)/NULLIF(sum(pos_days),0) sale_over_pos FROM g GROUP BY grp ORDER BY grp;
