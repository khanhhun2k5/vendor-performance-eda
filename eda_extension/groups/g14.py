"""Nhóm 14 · Tái dựng tồn theo ngày (E261–E280).

Chuỗi tồn lưu dạng khoảng (run-length): mỗi dòng là một số dư cuối ngày không đổi trên [d_from, d_to].
Quy ước biên C0 (đã chứng minh ở E253–E254): ảnh đầu = số dư trước mọi giao dịch 01/01, ảnh cuối = sau mọi giao dịch 31/12.
"""
from __future__ import annotations

import pandas as pd

from lib.common import WORK, fmt
from lib.figstyle import PALETTE, create_subplots

BAL = (WORK / "balance_id.parquet").as_posix()
IV = (WORK / "inv_intervals.parquet").as_posix()
MISS_SALES = ("2024-03-27", "2024-11-24")
MISS_RECV = ("2024-03-27", "2024-12-25")


def run(ctx):
    q, one, con = ctx.q, ctx.one, ctx.con
    B = f"read_parquet('{BAL}')"
    # ---------- E261 mẫu ----------
    samp_sql = f"""
    WITH sd AS (SELECT InventoryId, count(*) n_sale_days FROM sales GROUP BY 1),
         b AS (SELECT b.*, coalesce(sd.n_sale_days,0) n_sale_days FROM {B} b LEFT JOIN sd USING(InventoryId)),
         cat AS (
           SELECT 'ban_deu' cat, InventoryId, n_sale_days FROM b WHERE in_begin AND in_end AND n_sale_days >= 300
           UNION ALL SELECT 'ban_thua', InventoryId, n_sale_days FROM b WHERE in_begin AND in_end AND n_sale_days BETWEEN 1 AND 5 AND in_purch
           UNION ALL SELECT 'chi_mua', InventoryId, n_sale_days FROM b WHERE in_purch AND NOT in_sales
           UNION ALL SELECT 'thieu_anh_dau', InventoryId, n_sale_days FROM b WHERE NOT in_begin AND in_end AND in_sales
           UNION ALL SELECT 'thieu_anh_cuoi', InventoryId, n_sale_days FROM b WHERE in_begin AND NOT in_end AND in_sales),
         r AS (SELECT *, row_number() OVER (PARTITION BY cat ORDER BY md5(InventoryId)) rk, count(*) OVER (PARTITION BY cat) pool FROM cat)
    SELECT cat, InventoryId, n_sale_days, pool FROM r WHERE rk <= 3 ORDER BY cat, InventoryId"""
    samp = q(samp_sql, "E261")
    con.register("samp_df", samp)
    con.execute("CREATE OR REPLACE TEMP TABLE samp AS SELECT * FROM samp_df")
    ctx.add("E261", "DONE", input="balance_id (E241)", method="5 nhóm × 3 mã, chọn tất định theo md5(InventoryId)", expected="mẫu đa dạng",
            observed="; ".join(f"{k}: {len(g)} mã (kho {int(g.pool.iloc[0]):,})" for k, g in samp.groupby("cat")), delta="—",
            evidence=ctx.save(samp, "E261_sample_ids.csv"))
    # ---------- E262 ----------
    n_ids = int(one(f"SELECT count(*) FROM {B}"))
    dense_rows = n_ids * 366
    # ước tính: id VARCHAR ~ trung bình độ dài + DATE 4B + BIGINT 8B
    avg_len = float(one(f"SELECT avg(length(InventoryId)) FROM {B}"))
    est_bytes = dense_rows * (avg_len + 4 + 8)
    d262 = pd.DataFrame([{"n_ids": n_ids, "ndays": 366, "dense_rows": dense_rows, "avg_id_len": avg_len, "est_GB_uncompressed": est_bytes / 1e9}])
    ctx.add("E262", "DONE", input="E241", method="số mã × 366 ngày; byte/dòng = len(id)+4+8", expected="ước tính",
            observed=f"{fmt(dense_rows)} dòng ≈ {est_bytes/1e9:.2f} GB chưa nén ⇒ dùng dạng khoảng", delta="—", evidence=ctx.save(d262, "E262_dense_size.csv"))
    # ---------- E263 / E264 ----------
    con.execute("""CREATE OR REPLACE TEMP TABLE ev AS
        SELECT id, d, sum(recv)::BIGINT recv, sum(sold)::BIGINT sold, (sum(recv)-sum(sold))::BIGINT net, count(*) n_src
        FROM (SELECT InventoryId id, ReceivingDate d, Quantity recv, 0 sold FROM purchases
              UNION ALL SELECT InventoryId, SalesDate, 0, SalesQuantity FROM sales) GROUP BY id, d""")
    ctx.queries.append(("E263-E264 ev", "SELECT id, d, sum(recv), sum(sold), sum(recv)-sum(sold) net FROM (purchases: +Quantity @ReceivingDate UNION ALL sales: SalesQuantity @SalesDate) GROUP BY id,d"))
    r = q("SELECT count(*) n_ev, sum(n_src) n_src, count(*) FILTER (WHERE recv>0 AND sold>0) both_same_day, sum(recv) recv, sum(sold) sold FROM ev").iloc[0]
    tp, ts = int(one("SELECT sum(Quantity) FROM purchases")), int(one("SELECT sum(SalesQuantity) FROM sales"))
    ctx.add("E263", "DONE", input="purchases, sales", method="luồng biến động: +Quantity ngày nhận, −SalesQuantity ngày bán", expected=f"Σ+={fmt(tp)}, Σ−={fmt(ts)}",
            observed=f"Σ+={fmt(int(r.recv))}, Σ−={fmt(int(r.sold))}", delta=str(int(r.recv) - tp + int(r.sold) - ts),
            evidence=ctx.save(r.to_frame().T, "E263_E264_event_stream.csv"))
    ctx.add("E264", "DONE", input="E263", method="gộp sự kiện cùng mã × ngày trước khi tính số dư", expected="dòng gộp ≤ dòng nguồn",
            observed=f"{fmt(int(r.n_src))} dòng nguồn → {fmt(int(r.n_ev))} sự kiện; ngày vừa nhận vừa bán={fmt(int(r.both_same_day))}",
            delta=str(int(r.n_src - r.n_ev)), evidence="evidence/14/E263_E264_event_stream.csv")
    # ---------- E265 khoảng số dư ----------
    iv_sql = f"""
    WITH op AS (SELECT InventoryId id, DATE '2023-12-31' d, 0::BIGINT recv, 0::BIGINT sold, coalesce(b_on,0)::BIGINT net, true is_open FROM {B}),
         u AS (SELECT * FROM op UNION ALL SELECT id, d, recv, sold, net, false FROM ev),
         c AS (SELECT *, sum(net) OVER (PARTITION BY id ORDER BY d ROWS UNBOUNDED PRECEDING) bal,
                     lead(d) OVER (PARTITION BY id ORDER BY d) nd FROM u)
    SELECT c.id, b.Store, b.Brand, greatest(c.d, DATE '2024-01-01') d_from, coalesce(c.nd - 1, DATE '2024-12-31') d_to,
           c.d ev_d, c.recv, c.sold, c.net, c.bal::BIGINT bal, c.is_open, b.in_begin, b.in_end, b.b_on, b.e_on,
           NOT b.in_begin AS assume0_begin
    FROM c JOIN {B} b ON b.InventoryId = c.id
    WHERE coalesce(c.nd - 1, DATE '2024-12-31') >= greatest(c.d, DATE '2024-01-01')"""
    ctx.queries.append(("E265 intervals", iv_sql))
    con.execute(f"COPY (SELECT *, (d_to - d_from + 1)::BIGINT ndays, d_to >= DATE '2024-03-27' AS unc_missing FROM ({iv_sql})) TO '{IV}' (FORMAT parquet)")
    con.execute(f"CREATE OR REPLACE TEMP VIEW iv AS SELECT * FROM read_parquet('{IV}')")
    r = q("""SELECT count(*) n_iv, count(DISTINCT id) n_ids, min(sd) min_days, max(sd) max_days FROM
             (SELECT id, sum(ndays) sd FROM iv GROUP BY id) s, (SELECT count(*) FROM iv) t""").iloc[0]
    n_iv = int(one("SELECT count(*) FROM iv"))
    # Sự kiện cuối năm: mọi sự kiện có khoảng riêng (trừ sự kiện 01/01 gộp với số dư mở)
    ctx.add("E265", "DONE", input="E241 + E264", method="số dư cuối ngày = đầu (thiếu ảnh ⇒ 0, gắn cờ) + Σ biến động lũy kế; lưu dạng khoảng",
            expected="mỗi mã phủ đúng 366 ngày", observed=f"{fmt(n_iv)} khoảng cho {fmt(int(r.n_ids))} mã; Σngày/mã min={int(r.min_days)}, max={int(r.max_days)}",
            delta=str(int(r.max_days) - 366 + int(r.min_days) - 366), evidence="evidence/14/queries.sql")
    # ---------- E266 dựng ngược ----------
    r = q("""WITH t AS (SELECT id, sum(net) FILTER (WHERE NOT is_open) tot FROM iv GROUP BY id),
                  x AS (SELECT iv.*, iv.e_on - (t.tot - (iv.bal - coalesce(iv.b_on,0))) back_bal FROM iv JOIN t USING(id) WHERE in_begin AND in_end)
             SELECT count(*) n, count(*) FILTER (WHERE back_bal <> bal) mismatch, count(DISTINCT id) ids FROM x""", "E266").iloc[0]
    ctx.add("E266", "DONE", input="E265", method="số dư ngược = cuối − Σ biến động sau ngày đó; so với chiều xuôi (mã đủ hai ảnh)", expected="0 lệch",
            observed=f"{fmt(int(r.n))} khoảng / {fmt(int(r.ids))} mã; lệch={int(r.mismatch)}", delta=str(int(r.mismatch)), evidence="evidence/14/queries.sql")
    # ---------- E267 ----------
    chk = q("""SELECT s.cat, iv.id InventoryId, iv.bal recon_1231, iv.e_on end_onHand, iv.in_end,
                      CASE WHEN iv.in_end THEN iv.bal = iv.e_on ELSE iv.bal = 0 END match_rule
               FROM iv JOIN samp s ON s.InventoryId = iv.id WHERE iv.d_to = DATE '2024-12-31' ORDER BY s.cat, iv.id""", "E267")
    allm = q("""SELECT count(*) n, count(*) FILTER (WHERE in_end AND bal <> e_on) bad_end, count(*) FILTER (WHERE NOT in_end AND bal <> 0) bad_noend
                FROM iv WHERE d_to = DATE '2024-12-31'""", "E267_all").iloc[0]
    ctx.add("E267", "DONE", input="E265, E261", method="số dư tái dựng ngày 31/12 vs end_inventory.onHand (thiếu ảnh cuối ⇒ kỳ vọng 0)",
            expected="khớp", observed=f"mẫu: khớp {int(chk.match_rule.sum())}/{len(chk)}; toàn bộ {fmt(int(allm.n))} mã: lệch có ảnh cuối={int(allm.bad_end)}, lệch không ảnh cuối={int(allm.bad_noend)}",
            delta=str(int(len(chk) - chk.match_rule.sum())), evidence=ctx.save(chk, "E267_reconstruct_check.csv"))
    # ---------- E268 / E269 ----------
    r = q("""SELECT count(DISTINCT id) ids, count(*) n_iv, sum(ndays) id_days, count(*) FILTER (WHERE bal<0) neg_iv FROM iv WHERE assume0_begin""", "E268").iloc[0]
    tot_days = int(one("SELECT sum(ndays) FROM iv"))
    ctx.add("E268", "DONE", input="E265", method="cờ assume0_begin = mã không có ảnh đầu (số dư mở giả định 0)", expected="đếm",
            observed=f"{fmt(int(r.ids))} mã, {fmt(int(r.id_days))} mã-ngày ({r.id_days/tot_days*100:.2f}%); khoảng âm trong nhóm này={int(r.neg_iv)}",
            delta="—", evidence=ctx.save(r.to_frame().T, "E268_assume0_flag.csv"))
    r = q("""SELECT sum(CASE WHEN unc_missing THEN (d_to - greatest(d_from, DATE '2024-03-27') + 1) ELSE 0 END) unc_days, sum(ndays) tot FROM iv""", "E269").iloc[0]
    note269 = (f"Ngày thiếu: bán {MISS_SALES}, nhận {MISS_RECV}. Mốc kiểm chứng tiếp theo duy nhất là ảnh cuối 31/12 ⇒ cờ unc_missing = mọi mã-ngày từ 27/03 tới 31/12. "
               f"Phạm vi: {fmt(int(r.unc_days))}/{fmt(int(r.tot))} mã-ngày ({r.unc_days/r.tot*100:.1f}%). "
               "Ghi chú: E247 cho phần dư 0 trên mọi mã đủ hai ảnh ⇒ nếu có giao dịch bị mất trong ngày thiếu thì tổng ròng của nó bằng 0 trên từng mã; cờ vẫn giữ vì thứ tự thời điểm trong kỳ không kiểm chứng được.")
    ctx.add("E269", "DONE", input="E265, nhóm 05", method="cờ unc_missing từ ngày thiếu đầu tiên đến mốc kiểm chứng (ảnh cuối)", expected="cờ trên khoảng",
            observed=f"{r.unc_days/r.tot*100:.1f}% mã-ngày mang cờ", delta="—", evidence=ctx.note("E269_uncertainty_flag.md", note269))
    # ---------- E270 / E271 ----------
    d270 = q("""SELECT Store, sum(ndays) FILTER (WHERE bal<0) neg_days, count(DISTINCT id) FILTER (WHERE bal<0) neg_ids, min(bal) min_bal FROM iv GROUP BY Store ORDER BY neg_days DESC NULLS LAST, Store""", "E270")
    d270["neg_days"] = d270.neg_days.fillna(0).astype(int)
    ctx.add("E270", "DONE", input="E265", method="Σ mã-ngày có số dư cuối ngày < 0 và mức âm sâu nhất theo Store", expected="0 nếu dữ liệu nhất quán",
            observed=f"mã-ngày âm={fmt(int(d270.neg_days.sum()))}; Store có âm={int((d270.neg_days>0).sum())}; min số dư={int(d270.min_bal.min())}",
            delta=str(int(d270.neg_days.sum())), evidence=ctx.save(d270, "E270_negative_by_store.csv"))
    d271 = q("""SELECT count(*) n_ev,
                       count(*) FILTER (WHERE bal < 0) neg_recv_first,
                       count(*) FILTER (WHERE (bal - net) - sold < 0) neg_sell_first,
                       count(*) FILTER (WHERE recv>0 AND sold>0 AND (bal-net) - sold < 0 AND bal >= 0) only_if_sell_first
                FROM iv WHERE NOT is_open""", "E271").iloc[0]
    ctx.add("E271", "DONE", input="E265", method="trong ngày: nhận trước bán (số dư = cuối ngày) vs bán trước nhận (đầu ngày − bán)", expected="đo rủi ro âm",
            observed=f"{fmt(int(d271.n_ev))} sự kiện; âm nếu nhận trước={int(d271.neg_recv_first)}; âm nếu bán trước={fmt(int(d271.neg_sell_first))} (chỉ âm do thứ tự={fmt(int(d271.only_if_sell_first))})",
            delta="—", evidence=ctx.save(d271.to_frame().T, "E271_intraday_order.csv"))
    # ---------- E272 lịch dày vs khoảng ----------
    dense_chk = q("""WITH cal AS (SELECT unnest(generate_series(DATE '2024-01-01', DATE '2024-12-31', INTERVAL 1 DAY))::DATE d),
                          ids AS (SELECT DISTINCT s.InventoryId id, coalesce(b.b_on,0) b0 FROM samp s JOIN read_parquet('""" + BAL + """') b USING(InventoryId)),
                          dense AS (SELECT ids.id, cal.d, ids.b0 + coalesce((SELECT sum(net) FROM ev WHERE ev.id = ids.id AND ev.d <= cal.d),0) bal_dense FROM ids, cal)
                     SELECT dense.id, count(*) n_days, count(*) FILTER (WHERE dense.bal_dense <> iv.bal) mismatch
                     FROM dense JOIN iv ON iv.id = dense.id AND dense.d BETWEEN iv.d_from AND iv.d_to GROUP BY dense.id ORDER BY 1""", "E272")
    ctx.add("E272", "DONE", input="E265, E261", method="khoảng số dư không đổi vs lịch dày 366 ngày tính lại từ đầu (mẫu)", expected="0 lệch",
            observed=f"{len(dense_chk)} mã × 366 = {int(dense_chk.n_days.sum())} ngày; lệch={int(dense_chk.mismatch.sum())}; nén {tot_days/n_iv:.1f} ngày/khoảng",
            delta=str(int(dense_chk.mismatch.sum())), evidence=ctx.save(dense_chk, "E272_dense_vs_interval.csv"))
    # ---------- E273 / E274 ----------
    AVG = (WORK / "avg_inv_id.parquet").as_posix()
    con.execute(f"""COPY (SELECT id, any_value(Store) Store, any_value(Brand) Brand, sum(bal*ndays)/366.0 avg_daily,
                          (coalesce(any_value(b_on),0)+coalesce(any_value(e_on),0))/2.0 avg_two_snap, any_value(in_begin) in_begin, any_value(in_end) in_end,
                          sum(ndays) FILTER (WHERE bal>0) pos_days, sum(ndays) FILTER (WHERE bal=0) zero_days
                   FROM iv GROUP BY id) TO '{AVG}' (FORMAT parquet)""")
    ctx.queries.append(("E273", "SELECT id, sum(bal*ndays)/366.0 avg_daily, (b_on+e_on)/2 avg_two_snap FROM iv GROUP BY id"))
    A = f"read_parquet('{AVG}')"
    r = q(f"SELECT count(*) n, sum(avg_daily) s_daily, sum(avg_two_snap) s_two FROM {A}").iloc[0]
    ctx.add("E273", "DONE", input="E265", method="tồn bình quân = Σ(số dư × số ngày hiệu lực)/366", expected="mỗi mã 1 giá trị",
            observed=f"{fmt(int(r.n))} mã; Σ tồn bình quân={fmt(r.s_daily)} chai", delta="—", evidence="evidence/14/queries.sql")
    d274 = q(f"""SELECT Brand, sum(avg_daily) avg_daily, sum(avg_two_snap) avg_two_snap, sum(avg_two_snap)-sum(avg_daily) diff,
                        (sum(avg_two_snap)-sum(avg_daily))/NULLIF(sum(avg_daily),0) rel_err FROM {A} GROUP BY Brand""", "E274")
    qs = d274.rel_err.abs().quantile([.5, .9]).tolist()
    ctx.add("E274", "DONE", input="E273", method="so bình quân ngày với (đầu+cuối)/2 theo SKU (Brand, cộng mọi Store)", expected="báo sai số",
            observed=f"toàn chuỗi: ngày={fmt(r.s_daily)} vs hai ảnh={fmt(r.s_two)} ({(r.s_two/r.s_daily-1)*100:+.2f}%); |sai số tương đối| p50={qs[0]*100:.1f}%, p90={qs[1]*100:.1f}% trên {d274.rel_err.notna().sum()} Brand",
            delta=f"{(r.s_two/r.s_daily-1)*100:+.2f}%", evidence=ctx.save(d274.sort_values("diff", key=abs, ascending=False), "E274_avg_daily_vs_two_snapshots.csv"))
    # ---------- E275 / E276 / E277 ----------
    r = q("""WITH w AS (SELECT id, min(d_from) FILTER (WHERE NOT is_open) w0, max(d_from) FILTER (WHERE NOT is_open) w1 FROM iv GROUP BY id)
             SELECT count(DISTINCT iv.id) FILTER (WHERE bal=0) ids_with_zero,
                    sum(greatest(0, (least(d_to, w1) - greatest(d_from, w0) + 1))) FILTER (WHERE bal=0) zero_days_in_window,
                    sum(greatest(0, (least(d_to, w1) - greatest(d_from, w0) + 1))) window_days
             FROM iv JOIN w USING(id) WHERE w0 IS NOT NULL""", "E275").iloc[0]
    ctx.add("E275", "DONE", input="E265", method="ngày số dư = 0 trong cửa sổ [sự kiện đầu, sự kiện cuối] của từng mã", expected="đếm",
            observed=f"{fmt(int(r.zero_days_in_window))}/{fmt(int(r.window_days))} mã-ngày ({r.zero_days_in_window/r.window_days*100:.2f}%); {fmt(int(r.ids_with_zero))} mã có ≥1 ngày 0",
            delta="—", evidence=ctx.save(r.to_frame().T, "E275_zero_days.csv"))
    streak_sql = """
    WITH z AS (SELECT id, Store, d_from, d_to, bal=0 is0, lag(bal=0) OVER (PARTITION BY id ORDER BY d_from) p0 FROM iv),
         g AS (SELECT *, sum(CASE WHEN is0 AND coalesce(p0,false) THEN 0 ELSE 1 END) OVER (PARTITION BY id ORDER BY d_from ROWS UNBOUNDED PRECEDING) grp FROM z),
         s AS (SELECT id, any_value(Store) Store, grp, min(d_from) s0, max(d_to) s1 FROM g WHERE is0 GROUP BY id, grp),
         nx AS (SELECT s.*, (s.s1 - s.s0 + 1) len,
                       (DATE '2024-03-27' BETWEEN s0 AND s1) OR (DATE '2024-11-24' BETWEEN s0 AND s1) OR (DATE '2024-12-25' BETWEEN s0 AND s1) touches_missing,
                       iv.recv next_recv, iv.d_from next_d FROM s LEFT JOIN iv ON iv.id = s.id AND iv.d_from = s.s1 + 1)
    SELECT * FROM nx"""
    ctx.queries.append(("E276-E277", streak_sql))
    STK = (WORK / "zero_streaks.parquet").as_posix()
    con.execute(f"COPY ({streak_sql}) TO '{STK}' (FORMAT parquet)")
    st = pd.read_parquet(STK)
    cert = st[~st.touches_missing]
    top = st.sort_values("len", ascending=False).head(20)
    ctx.add("E276", "DONE", input="E265", method="gộp khoảng 0 liên tiếp; tách chuỗi chạm ngày thiếu (27/03, 24/11, 25/12)", expected="chuỗi dài nhất",
            observed=f"{fmt(len(st))} chuỗi; dài nhất (mọi)={int(st.len.max())} ngày; dài nhất không chạm ngày thiếu={int(cert.len.max())} ngày; chuỗi chạm ngày thiếu={fmt(int(st.touches_missing.sum()))}",
            delta="—", evidence=ctx.save(top, "E276_longest_zero_streaks.csv"))
    st["wait"] = (pd.to_datetime(st.next_d) - pd.to_datetime(st.s0)).dt.days
    st["kind"] = st.apply(lambda x: "chua_thay_nhan" if pd.isna(x.next_d) else ("nhan" if x.next_recv > 0 else "su_kien_khac"), axis=1)
    k = st.kind.value_counts()
    w = st[st.kind == "nhan"].wait
    d277 = pd.DataFrame([{"n_streak": len(st), **{f"n_{a}": int(b) for a, b in k.items()}, "wait_p50": w.median(), "wait_p90": w.quantile(.9), "wait_max": w.max()}])
    ctx.add("E277", "DONE", input="E276", method="ngày từ lúc về 0 tới lần nhận tiếp theo; chuỗi kéo tới 31/12 = chưa thấy nhận (kiểm duyệt phải)", expected="phân bố + số bị kiểm duyệt",
            observed=f"kết thúc bằng nhận={fmt(int(k.get('nhan',0)))} (p50={w.median():.0f}, p90={w.quantile(.9):.0f} ngày); chưa thấy nhận={fmt(int(k.get('chua_thay_nhan',0)))}; khác={int(k.get('su_kien_khac',0))}",
            delta="—", evidence=ctx.save(d277, "E277_zero_to_receipt.csv"))
    # ---------- E278 / E279 ----------
    con.execute("""CREATE OR REPLACE TEMP TABLE cum_act AS
        WITH cal AS (SELECT unnest(generate_series(DATE '2023-12-31', DATE '2024-12-31', INTERVAL 1 DAY))::DATE d),
             st AS (SELECT DISTINCT Store FROM sales), act AS (SELECT DISTINCT Store, SalesDate d, 1 a FROM sales)
        SELECT st.Store, cal.d, sum(coalesce(act.a,0)) OVER (PARTITION BY st.Store ORDER BY cal.d) c
        FROM st CROSS JOIN cal LEFT JOIN act ON act.Store = st.Store AND act.d = cal.d""")
    d278 = q("""WITH x AS (SELECT iv.Store, iv.id, iv.bal, iv.sold, iv.is_open, iv.d_from, a1.c - a0.c act_days
                           FROM iv JOIN cum_act a1 ON a1.Store=iv.Store AND a1.d=iv.d_to JOIN cum_act a0 ON a0.Store=iv.Store AND a0.d=iv.d_from-1 WHERE iv.bal > 0)
                SELECT Store, sum(act_days) pos_active_days, count(*) FILTER (WHERE NOT is_open AND sold>0) sale_days_pos,
                       sum(act_days) - count(*) FILTER (WHERE NOT is_open AND sold>0) no_sale_days FROM x GROUP BY Store ORDER BY Store""", "E278")
    tot278 = d278[["pos_active_days", "no_sale_days"]].sum()
    ctx.add("E278", "DONE", input="E265 + lịch Store có bán", method="mã-ngày: số dư cuối ngày > 0, mã không bán, Store có bán mã khác", expected="đếm",
            observed=f"{fmt(int(tot278.no_sale_days))}/{fmt(int(tot278.pos_active_days))} mã-ngày ({tot278.no_sale_days/tot278.pos_active_days*100:.1f}%) — không chứng minh thiếu cầu",
            delta="—", evidence=ctx.save(d278, "E278_positive_no_sale.csv"))
    d279 = q(f"""WITH s AS (SELECT InventoryId id, sum(SalesQuantity) q, count(*) sale_days FROM sales GROUP BY 1),
                      a AS (SELECT a.*, coalesce(s.q,0) q, coalesce(s.sale_days,0) sale_days FROM {A} a LEFT JOIN s USING(id)),
                      g AS (SELECT *, CASE WHEN q=0 THEN '0 không bán' ELSE 'Q' || ntile(4) OVER (PARTITION BY q>0 ORDER BY q) END grp FROM a)
                 SELECT grp, count(*) n_ids, median(pos_days) pos_days_p50, median(sale_days) sale_days_p50,
                        sum(sale_days)/NULLIF(sum(pos_days),0) sale_over_pos FROM g GROUP BY grp ORDER BY grp""", "E279")
    ctx.add("E279", "DONE", input="E273", method="ngày tồn dương vs ngày bán theo nhóm tốc độ (tứ phân vị tổng lượng bán)", expected="bảng",
            observed="; ".join(f"{r.grp}: dương p50={r.pos_days_p50:.0f}, bán p50={r.sale_days_p50:.0f}" for r in d279.itertuples()), delta="—",
            evidence=ctx.save(d279, "E279_pos_days_vs_sale_days.csv"))
    # ---------- E280 mở rộng theo lô Store ----------
    stores = [int(s) for s in q("SELECT DISTINCT Store FROM iv ORDER BY 1").Store]
    batches = [stores[i:i + 20] for i in range(0, len(stores), 20)]
    rows = []
    for bi, bt in enumerate(batches):
        lst = ",".join(map(str, bt))
        dense = q(f"""WITH cal AS (SELECT unnest(generate_series(DATE '2024-01-01', DATE '2024-12-31', INTERVAL 1 DAY))::DATE d)
                      SELECT iv.Store, cal.d, sum(iv.bal) tot, count(*) n FROM iv JOIN cal ON cal.d BETWEEN iv.d_from AND iv.d_to
                      WHERE iv.Store IN ({lst}) GROUP BY ALL""")
        me = dense[pd.to_datetime(dense.d).dt.is_month_end]
        indep = q(f"""WITH me AS (SELECT last_day(make_date(2024, m, 1)) d FROM range(1,13) t(m)),
                         b0 AS (SELECT Store, sum(coalesce(b_on,0)) b0 FROM {B} WHERE Store IN ({lst}) GROUP BY 1),
                         evs AS (SELECT b.Store, ev.d, ev.net FROM ev JOIN {B} b ON b.InventoryId = ev.id WHERE b.Store IN ({lst}))
                      SELECT b0.Store, me.d, b0.b0 + coalesce((SELECT sum(net) FROM evs WHERE evs.Store=b0.Store AND evs.d <= me.d),0) indep FROM b0, me""")
        m = me.merge(indep, on=["Store", "d"], how="outer")
        rows.append({"batch": bi + 1, "stores": len(bt), "dense_rows": int(dense.n.sum()), "month_end_cells": len(m),
                     "mismatch": int((m.tot != m.indep).sum()), "max_abs_diff": float((m.tot - m.indep).abs().max())})
    d280 = pd.DataFrame(rows)
    ctx.add("E280", "DONE", input="E265", method=f"mở rộng lịch dày theo {len(batches)} lô Store (≤20 Store/lô); tổng tồn cuối tháng vs đầu + Σ biến động lũy kế tính độc lập",
            expected="0 lệch", observed=f"{fmt(int(d280.dense_rows.sum()))} dòng dày (={fmt(dense_rows)}? {int(d280.dense_rows.sum())==dense_rows}); ô Store×tháng={int(d280.month_end_cells.sum())}, lệch={int(d280.mismatch.sum())}",
            delta=str(int(d280.mismatch.sum())), evidence=ctx.save(d280, "E280_store_batch_month_end.csv"))
    # ---------- hình: chuỗi tồn mẫu ----------
    pick = samp.groupby("cat").InventoryId.first()
    fig, axs = create_subplots(1, 1, figsize=(11, 5.2))
    ax = axs[0]
    cols = [PALETTE["blue_main"], PALETTE["red_strong"], PALETTE["teal"], "#E6A532", "#6E6E6E"]
    for (cat, iid), c in zip(pick.items(), cols):
        s = q(f"SELECT d_from, bal FROM iv WHERE id = '{iid}' ORDER BY d_from")
        xs = list(pd.to_datetime(s.d_from)) + [pd.Timestamp("2024-12-31")]
        ys = list(s.bal) + [s.bal.iloc[-1]]
        ax.step(xs, ys, where="post", color=c, lw=1.8, label=f"{cat} ({iid})")
    for dmiss in sorted(set(MISS_SALES + MISS_RECV)):
        ax.axvline(pd.Timestamp(dmiss), color=PALETTE["neutral"], lw=1.2, ls="--")
    ax.set_ylabel("số dư cuối ngày (chai)")
    ax.legend(frameon=False, fontsize=10, loc="upper left")
    ax.text(0.99, 0.98, "nét đứt: ngày thiếu dữ liệu", transform=ax.transAxes, ha="right", va="top", fontsize=10)
    ctx.fig(fig, "E265_sample_balance.png", unit="chai", scope="5 mã mẫu E261 (1 mã/nhóm), quy ước C0", source="begin_inventory, purchases, sales")
