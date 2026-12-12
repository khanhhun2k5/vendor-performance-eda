"""Nhóm 05 · Lịch và khoảng trống quan sát (E081–E100)."""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from lib.common import RAW, SOURCES, fmt
from lib.figstyle import PALETTE, create_subplots

DATE_COLS = {"begin_inventory": ["startDate"], "end_inventory": ["endDate"],
             "purchases": ["PODate", "ReceivingDate", "InvoiceDate", "PayDate"], "sales": ["SalesDate"],
             "vendor_invoice": ["InvoiceDate", "PODate", "PayDate"]}
DICT_RANGE = {("purchases", "PODate"): ("2023-12-20", "2024-12-23"), ("purchases", "ReceivingDate"): ("2024-01-01", "2024-12-31"),
              ("purchases", "InvoiceDate"): ("2024-01-04", "2025-01-10"), ("purchases", "PayDate"): ("2024-02-04", "2025-02-19"),
              ("sales", "SalesDate"): ("2024-01-01", "2024-12-31"), ("vendor_invoice", "InvoiceDate"): ("2024-01-04", "2025-01-10"),
              ("vendor_invoice", "PODate"): ("2023-12-20", "2024-12-23"), ("vendor_invoice", "PayDate"): ("2024-02-04", "2025-02-19"),
              ("begin_inventory", "startDate"): ("2024-01-01", "2024-01-01"), ("end_inventory", "endDate"): ("2024-12-31", "2024-12-31")}


def run(ctx):
    q, one = ctx.q, ctx.one
    # ---------- E081 ----------
    rows = []
    for t, cols in DATE_COLS.items():
        path = (RAW / SOURCES[t]).as_posix()
        ex = ", ".join(f"count(*) FILTER (WHERE NOT regexp_full_match(\"{c}\", '[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}') OR try_strptime(\"{c}\", '%Y-%m-%d') IS NULL)" for c in cols)
        v = ctx.con.execute(f"SELECT {ex} FROM read_csv('{path}', all_varchar=true, header=true)").fetchone()
        rows += [{"table": t, "column": c, "unparseable": n} for c, n in zip(cols, v)]
    d81 = pd.DataFrame(rows)
    ctx.queries.append(("E081", "regexp_full_match(col,'[0-9]{4}-[0-9]{2}-[0-9]{2}') AND try_strptime(col,'%Y-%m-%d') trên CSV all_varchar"))
    ctx.add("E081", "DONE", input="10 cột ngày (chuỗi gốc)", method="regex YYYY-MM-DD + try_strptime, lưu chuỗi lỗi",
            expected="0", observed=f"{len(d81)} cột, chuỗi không chuyển được={int(d81.unparseable.sum())}", delta=str(int(d81.unparseable.sum())),
            evidence=ctx.save(d81, "E081_date_parse.csv"))
    # ---------- E082 / E083 ----------
    rows = []
    for (t, c), (lo, hi) in DICT_RANGE.items():
        r = ctx.con.execute(f'SELECT min("{c}")::VARCHAR, max("{c}")::VARCHAR, count(DISTINCT "{c}") FROM {t}').fetchone()
        rows.append({"table": t, "column": c, "min": r[0], "max": r[1], "distinct": r[2], "dict_min": lo, "dict_max": hi,
                     "match": r[0] == lo and r[1] == hi})
    d82 = pd.DataFrame(rows)
    ctx.add("E082", "DONE", input="10 vai trò ngày", method="min/max so với mốc từ điển", expected="10/10 khớp",
            observed=f"khớp {int(d82['match'].sum())}/{len(d82)}", delta=str(int((~d82['match']).sum())), evidence=ctx.save(d82, "E082_E083_date_ranges.csv"))
    snap = d82[d82.column.isin(["startDate", "endDate"])]
    ctx.add("E083", "DONE", input="begin/end_inventory", method="count(DISTINCT) ngày chụp", expected="1 giá trị: 2024-01-01 / 2024-12-31",
            observed="; ".join(f"{r.column}: {r.distinct} giá trị {r.min}" for r in snap.itertuples()), delta=str(int((snap.distinct != 1).sum())),
            evidence="evidence/05/E082_E083_date_ranges.csv")
    # ---------- E084–E087 lịch ----------
    lo, hi = d82["min"].min(), d82["max"].max()
    cal = q(f"""SELECT d::DATE AS date FROM range(DATE '{lo}', DATE '{hi}' + INTERVAL 1 DAY, INTERVAL 1 DAY) t(d)""", "E084")
    cal["date"] = pd.to_datetime(cal["date"])
    iso = cal["date"].dt.isocalendar()
    cal["iso_year"], cal["iso_week"] = iso.year.astype(int), iso.week.astype(int)
    cal["iso_yw"] = cal.iso_year.astype(str) + "-W" + cal.iso_week.astype(str).str.zfill(2)
    cal["year"], cal["month"], cal["quarter"] = cal.date.dt.year, cal.date.dt.month, cal.date.dt.quarter
    cal["weekday"] = cal.date.dt.dayofweek + 1  # 1=Thứ Hai
    cal["is_month_end"] = cal.date.dt.is_month_end
    cal["date"] = cal.date.dt.date
    cont = len(cal) == (date.fromisoformat(hi) - date.fromisoformat(lo)).days + 1 and (pd.Series(cal.date).diff().dropna() == timedelta(1)).all()
    ctx.add("E084", "DONE" if cont else "BLOCKED", input="mọi vai trò ngày", method="dãy ngày liên tục từ min tới max của mọi vai trò",
            expected="liên tục, không trùng", observed=f"{lo}..{hi}: {len(cal)} ngày, liên tục={cont}", delta="0", evidence=ctx.save(cal, "E084_dim_date.csv"))
    y24 = cal[cal.year == 2024]
    n229 = int(((pd.to_datetime(y24.date).dt.month == 2) & (pd.to_datetime(y24.date).dt.day == 29)).sum())
    ctx.add("E085", "DONE", input="E084", method="đếm ngày năm 2024 và ngày 29/02", expected="366 và 1",
            observed=f"{len(y24)} ngày, 29/02 xuất hiện {n229} lần", delta=str(len(y24) - 366 + n229 - 1), evidence="evidence/05/E084_dim_date.csv")
    tests86 = [(date(2024, 12, 30), 2025, 1), (date(2024, 12, 31), 2025, 1), (date(2024, 1, 1), 2024, 1), (date(2023, 12, 31), 2023, 52), (date(2025, 1, 5), 2025, 1)]
    res86 = []
    for d, yy, ww in tests86:
        r = cal[cal.date == d].iloc[0]
        res86.append({"date": d, "iso_year": r.iso_year, "iso_week": r.iso_week, "expected": f"{yy}-W{ww:02d}", "ok": (r.iso_year, r.iso_week) == (yy, ww)})
    d86 = pd.DataFrame(res86)
    ctx.add("E086", "DONE" if d86.ok.all() else "BLOCKED", input="E084", method="cột iso_year+iso_week; thử tuần giao năm",
            expected="31/12/2024 thuộc 2025-W01", observed="; ".join(f"{r.date}→{r.iso_year}-W{r.iso_week:02d}" for r in d86.itertuples()),
            delta=str(int((~d86.ok).sum())), evidence=ctx.save(d86, "E086_iso_week_tests.csv"))
    t87 = cal[cal.date.isin([date(2024, 2, 29), date(2024, 12, 31), date(2024, 2, 28)])][["date", "month", "quarter", "weekday", "is_month_end"]]
    exp87 = {date(2024, 2, 29): (2, 1, 4, True), date(2024, 12, 31): (12, 4, 2, True), date(2024, 2, 28): (2, 1, 3, False)}
    ok87 = all(tuple(r[1:]) == exp87[r[0]] for r in t87.itertuples(index=False))
    ctx.add("E087", "DONE" if ok87 else "BLOCKED", input="E084", method="tháng, quý, thứ (1=T2), cuối tháng; thử 28/02, 29/02, 31/12",
            expected="29/02: T5, cuối tháng; 31/12: T3, Q4, cuối tháng", observed=t87.to_dict("records"), delta="0" if ok87 else "lệch",
            evidence=ctx.save(t87, "E087_calendar_attr_tests.csv"))
    # ---------- E088 vai trò ngày ----------
    d88 = q("""WITH po AS (SELECT PONumber, min(PODate) po_d, min(ReceivingDate) recv_first, max(ReceivingDate) recv_last,
                                  min(InvoiceDate) inv_d, min(PayDate) pay_d FROM purchases GROUP BY 1)
               SELECT 'PODate' role, count(*) FILTER (WHERE po_d BETWEEN '2024-12-01' AND '2024-12-31') n_po_dec FROM po
               UNION ALL SELECT 'ReceivingDate(cuối)', count(*) FILTER (WHERE recv_last BETWEEN '2024-12-01' AND '2024-12-31') FROM po
               UNION ALL SELECT 'InvoiceDate', count(*) FILTER (WHERE inv_d BETWEEN '2024-12-01' AND '2024-12-31') FROM po
               UNION ALL SELECT 'PayDate', count(*) FILTER (WHERE pay_d BETWEEN '2024-12-01' AND '2024-12-31') FROM po""", "E088")
    ctx.add("E088", "DONE", input="purchases", method="4 vai trò ngày (đặt/nhận cuối/hóa đơn/trả) cho cùng PO; lọc tháng 12/2024 độc lập theo từng vai trò",
            expected="số PO khác nhau theo vai trò", observed="; ".join(f"{r.role}={r.n_po_dec}" for r in d88.itertuples()),
            delta="—", evidence=ctx.save(d88, "E088_role_filters.csv"))
    # ---------- E089–E092 ----------
    sd = set(q("SELECT DISTINCT SalesDate FROM sales", "E089").SalesDate.dt.date)
    rd = set(q("SELECT DISTINCT ReceivingDate FROM purchases", "E091").ReceivingDate.dt.date)
    cal24 = set(y24.date)
    ctx.add("E089", "DONE", input="sales", method="count(DISTINCT SalesDate)", expected="364", observed=str(len(sd)), delta=str(len(sd) - 364),
            evidence=ctx.save(pd.DataFrame({"n_sales_days": [len(sd)]}), "E089_sales_days.csv"))
    miss_s, miss_r = sorted(cal24 - sd), sorted(cal24 - rd)
    ctx.add("E090", "DONE", input="E084, sales", method="lịch 2024 − tập SalesDate", expected="{2024-03-27, 2024-11-24}",
            observed=str([str(x) for x in miss_s]), delta=str(len(set(miss_s) ^ {date(2024, 3, 27), date(2024, 11, 24)})),
            evidence=ctx.save(pd.DataFrame({"missing_sales_day": miss_s}), "E090_missing_sales_days.csv"))
    ctx.add("E091", "DONE", input="E084, purchases", method="lịch 2024 − tập ReceivingDate", expected="{2024-03-27, 2024-12-25}",
            observed=str([str(x) for x in miss_r]), delta=str(len(set(miss_r) ^ {date(2024, 3, 27), date(2024, 12, 25)})),
            evidence=ctx.save(pd.DataFrame({"missing_receiving_day": miss_r}), "E091_missing_receiving_days.csv"))
    both = sorted(set(miss_s) & set(miss_r))
    # Kiểm tra bù dồn: doanh thu ngày kế tiếp so với cùng thứ các tuần lân cận
    hyp = pd.DataFrame([
        ("H1 mất dữ liệu (lỗi trích xuất)", "ngày sau KHÔNG tăng bất thường; mọi Store cùng vắng", "E094: tỷ lệ ngày sau / cùng thứ lân cận ≈ 1"),
        ("H2 Store đóng cửa (ngày lễ/sự kiện)", "vắng đồng loạt, ngày trước/sau bình thường", "đối chiếu lịch lễ: 27/03/2024 không phải ngày lễ phổ biến; 25/12 là Giáng sinh (chỉ vắng nhận)"),
        ("H3 dồn ghi vào ngày kế tiếp", "ngày sau tăng ≈ gấp đôi", "E094: tỷ lệ ngày sau ≥ 1,8"),
    ], columns=["gia_thuyet", "du_doan", "cach_kiem"])
    ctx.add("E092", "DONE", input="E090, E091", method="giao hai tập ngày vắng + bảng giả thuyết kiểm được",
            expected="{2024-03-27}", observed=f"vắng đồng thời={[str(x) for x in both]}; {len(hyp)} giả thuyết", delta="0" if both == [date(2024, 3, 27)] else "lệch",
            evidence=ctx.save(hyp.assign(ngay_vang_ca_hai=str([str(x) for x in both])), "E092_joint_missing_hypotheses.csv"))
    # ---------- E093 / E094 ----------
    act = q("""WITH s AS (SELECT SalesDate d, count(DISTINCT Store) stores_sales, sum(SalesDollars) usd FROM sales GROUP BY 1),
                    r AS (SELECT ReceivingDate d, count(DISTINCT Store) stores_recv, sum(Quantity) qty_recv FROM purchases GROUP BY 1)
               SELECT * FROM s FULL JOIN r USING(d) ORDER BY d""", "E093")
    act["d"] = pd.to_datetime(act.d).dt.date
    act = pd.DataFrame({"d": sorted(cal24)}).merge(act, on="d", how="left").fillna({"stores_sales": 0, "stores_recv": 0, "usd": 0, "qty_recv": 0})
    ev93 = ctx.save(act, "E093_stores_active_daily.csv")
    low = act[(act.stores_sales > 0) & (act.stores_sales < act.stores_sales.median() * 0.8)]
    ctx.add("E093", "DONE", input="sales, purchases", method="số Store có bán / có nhận mỗi ngày 2024; ngày <80% trung vị = nghi thiếu cục bộ",
            expected="phát hiện thiếu cục bộ", observed=f"trung vị Store bán/ngày={act.stores_sales.median():.0f}; ngày bất thường (<80%, >0)={len(low)}: {[str(x) for x in low.d][:10]}",
            delta=str(len(low)), evidence=ev93)
    fig, ax = create_subplots(2, 1, figsize=(13, 7), sharex=True)
    xs = pd.to_datetime(act.d)
    # ngày vắng dữ liệu = khoảng trống (NaN), KHÔNG vẽ thành 0 (nguyên tắc E384/E391)
    ys = act.stores_sales.where(act.d.isin(sd))
    yr = act.stores_recv.where(act.d.isin(rd))
    ax[0].plot(xs, ys, color=PALETTE["blue_main"], lw=1.4)
    ax[1].plot(xs, yr, color=PALETTE["teal"], lw=1.4)
    for d in miss_s:
        ax[0].axvline(pd.Timestamp(d), color=PALETTE["red_strong"], lw=1.6, ls="--")
    for d in miss_r:
        ax[1].axvline(pd.Timestamp(d), color=PALETTE["red_strong"], lw=1.6, ls="--")
    ax[0].set_ylabel("Store có bán")
    ax[1].set_ylabel("Store có nhận")
    ax[0].set_title("Số Store hoạt động mỗi ngày (đường đứt đỏ = ngày vắng toàn hệ thống)")
    ctx.fig(fig, "E093_stores_active_daily.png", unit="số Store", scope="toàn chuỗi, ngày lịch 2024", source="sales.csv, purchases.csv")
    rows = []
    for d in sorted(set(miss_s) | set(miss_r)):
        for k in (-14, -7, -1, 1, 7, 14):
            dd = d + timedelta(days=k)
            r = act[act.d == dd]
            if len(r):
                rows.append({"suspect_day": d, "offset_days": k, "day": dd, "stores_sales": int(r.stores_sales.iloc[0]), "usd": float(r.usd.iloc[0]),
                             "stores_recv": int(r.stores_recv.iloc[0])})
    d94 = pd.DataFrame(rows)
    summ = []
    for d, g in d94.groupby("suspect_day"):
        same = g[g.offset_days.isin([-14, -7, 7, 14])]
        nxt = g[g.offset_days == 1]
        nxt_same = d94[(d94.suspect_day == d)]
        base_next = act[act.d.isin([d + timedelta(1) + timedelta(7 * k) for k in (-2, -1, 1, 2)])].usd.mean()
        summ.append({"suspect_day": d, "same_weekday_stores_mean": same.stores_sales.mean(), "day_stores": int(act[act.d == d].stores_sales.iloc[0]),
                     "next_day_usd": float(nxt.usd.iloc[0]) if len(nxt) else np.nan, "next_day_same_weekday_usd_mean": base_next,
                     "next_day_ratio": (float(nxt.usd.iloc[0]) / base_next) if len(nxt) and base_next else np.nan})
    d94s = pd.DataFrame(summ)
    ctx.save(d94, "E094_neighbors_detail.csv")
    ctx.add("E094", "DONE", input="E093", method="so Store hoạt động ngày nghi vấn với cùng thứ ±1, ±2 tuần; tỷ lệ doanh thu ngày kế tiếp so với cùng thứ (kiểm H3)",
            expected="ngày nghi vấn = 0 Store, lân cận ≈ trung vị", observed="; ".join(f"{r.suspect_day}: Store ngày={r.day_stores}, cùng thứ TB={r.same_weekday_stores_mean:.1f}, doanh thu ngày sau / cùng thứ={r.next_day_ratio:.2f}" for r in d94s.itertuples()),
            delta="—", evidence=ctx.save(d94s, "E094_suspect_vs_neighbors.csv") + ";evidence/05/E094_neighbors_detail.csv")
    # ---------- E095 ----------
    flags = pd.DataFrame({"date": cal.date})
    role_sets = {
        "sales": sd, "receiving": rd,
        "po": set(q("SELECT DISTINCT PODate FROM purchases").PODate.dt.date),
        "invoice": set(q("SELECT DISTINCT InvoiceDate FROM vendor_invoice").InvoiceDate.dt.date),
        "pay": set(q("SELECT DISTINCT PayDate FROM vendor_invoice").PayDate.dt.date),
    }
    win = {"sales": (date(2024, 1, 1), date(2024, 12, 31)), "receiving": (date(2024, 1, 1), date(2024, 12, 31))}
    for k, s in role_sets.items():
        a, b = win.get(k, (min(s), max(s)))
        flags[k] = ["co_du_lieu" if d in s else ("ngoai_cua_so" if d < a or d > b else "vang") for d in flags.date]
    cnt = {k: flags[k].value_counts().to_dict() for k in role_sets}
    ctx.add("E095", "DONE", input="E084 + 5 vai trò", method="cờ có dữ liệu / vắng / ngoài cửa sổ quan sát theo nguồn",
            expected="mỗi ngày 1 cờ mỗi nguồn", observed="; ".join(f"{k}: {v}" for k, v in cnt.items())[:500], delta="—",
            evidence=ctx.save(flags, "E095_date_flags_by_source.csv"))
    # ---------- E096 / E097 ----------
    tot = float(act.usd.sum())
    d96 = pd.DataFrame([{"total_usd": tot, "observed_days": len(sd), "calendar_days": 366, "avg_per_observed_day": tot / len(sd), "avg_per_calendar_day": tot / 366}])
    ctx.add("E096", "DONE", input="sales", method="Σdoanh thu / 364 ngày có ghi nhận (giả định ngày vắng = mất dữ liệu) và / 366 ngày lịch (giả định ngày vắng = 0)",
            expected="hai mẫu số, ghi giả định", observed=f"{tot/len(sd):,.2f} USD/ngày (364) vs {tot/366:,.2f} USD/ngày (366)",
            delta=f"{tot/len(sd)-tot/366:,.2f} USD/ngày ({(366/len(sd)-1):.2%})", evidence=ctx.save(d96, "E096_avg_daily_revenue.csv"))
    a2 = act.copy()
    a2["date"] = pd.to_datetime(a2.d)
    a2["iso_yw"] = a2.date.dt.isocalendar().year.astype(str) + "-" + a2.date.dt.isocalendar().week.astype(str)
    bad_weeks = set(a2[a2.d.isin(miss_s)].iso_yw)
    a2["month"] = a2.date.dt.month
    m_all = a2.groupby("month").usd.sum()
    m_avg_all = a2[a2.d.isin(sd)].groupby("month").usd.mean()
    m_avg_ex = a2[~a2.iso_yw.isin(bad_weeks) & a2.d.isin(sd)].groupby("month").usd.mean()
    d97 = pd.DataFrame({"usd_total": m_all, "usd_per_day_all": m_avg_all, "usd_per_day_excl_incomplete_weeks": m_avg_ex})
    d97["mom_total_pct"] = d97.usd_total.pct_change() * 100
    d97["mom_perday_excl_pct"] = d97.usd_per_day_excl_incomplete_weeks.pct_change() * 100
    d97["diff_pp"] = d97.mom_total_pct - d97.mom_perday_excl_pct
    ctx.add("E097", "DONE", input="sales", method="tăng trưởng tháng (tổng) so với tăng trưởng doanh thu/ngày khi loại tuần ISO có ngày vắng",
            expected="đo chênh", observed=f"tuần loại={sorted(bad_weeks)}; chênh lớn nhất={d97.diff_pp.abs().max():.2f} điểm % (tháng {int(d97.diff_pp.abs().idxmax())}); T3: {d97.loc[3,'diff_pp']:.2f}, T11: {d97.loc[11,'diff_pp']:.2f}",
            delta=f"{d97.diff_pp.abs().max():.2f} pp", evidence=ctx.save(d97.reset_index(), "E097_growth_sensitivity.csv"))
    # ---------- E098–E100 ----------
    d98 = q("""SELECT count(DISTINCT PONumber) n_po, count(*) n_lines, sum(Dollars) usd FROM purchases
               WHERE PODate < '2024-01-01' AND ReceivingDate >= '2024-01-01'""", "E098").iloc[0]
    ctx.add("E098", "DONE", input="purchases", method="PODate 2023 & ReceivingDate 2024", expected="đếm",
            observed=f"{fmt(d98.n_po)} PO, {fmt(d98.n_lines)} dòng, {d98.usd:,.2f} USD", delta="—", evidence=ctx.save(d98.to_frame().T, "E098_po_2023_recv_2024.csv"))
    d99 = q("""SELECT 'purchases dòng' lvl, count(*) FILTER (WHERE InvoiceDate>'2024-12-31') inv_2025, count(*) FILTER (WHERE PayDate>'2024-12-31') pay_2025,
                      sum(Dollars) FILTER (WHERE InvoiceDate>'2024-12-31') usd_inv_2025, sum(Dollars) FILTER (WHERE PayDate>'2024-12-31') usd_pay_2025 FROM purchases
               UNION ALL SELECT 'vendor_invoice', count(*) FILTER (WHERE InvoiceDate>'2024-12-31'), count(*) FILTER (WHERE PayDate>'2024-12-31'),
                      sum(Dollars) FILTER (WHERE InvoiceDate>'2024-12-31'), sum(Dollars) FILTER (WHERE PayDate>'2024-12-31') FROM vendor_invoice""", "E099")
    ctx.add("E099", "DONE", input="purchases, vendor_invoice", method="lô nhận 2024 có InvoiceDate/PayDate sang 2025", expected="đếm",
            observed="; ".join(f"{r.lvl}: HĐ 2025={fmt(r.inv_2025)} ({r.usd_inv_2025:,.0f} USD), trả 2025={fmt(r.pay_2025)} ({r.usd_pay_2025:,.0f} USD)" for r in d99.itertuples()),
            delta="—", evidence=ctx.save(d99, "E099_invoice_pay_2025.csv"))
    d100 = q("""SELECT strftime(PODate,'%Y-%m') po_month, strftime(ReceivingDate,'%Y-%m') recv_month, strftime(PayDate,'%Y-%m') pay_month,
                       count(*) n_lines, sum(Dollars) usd FROM purchases GROUP BY ALL ORDER BY ALL""", "E100")
    by = {k: d100.groupby(k).usd.sum() for k in ("po_month", "recv_month", "pay_month")}
    tot_ok = all(abs(v.sum() - d100.usd.sum()) < 0.01 for v in by.values())
    ctx.add("E100", "DONE", input="purchases", method="bảng nối tháng đặt × tháng nhận × tháng trả với ΣDollars; tổng theo từng vai trò",
            expected="cùng tổng, khác phân bổ kỳ", observed=f"{len(d100)} ô; tổng mỗi vai trò bằng nhau={tot_ok}; 2024 theo đặt={by['po_month'][by['po_month'].index.str.startswith('2024')].sum():,.0f}, theo nhận={by['recv_month'].sum():,.0f}, trả trong 2024={by['pay_month'][by['pay_month'].index.str.startswith('2024')].sum():,.0f} USD",
            delta="—", evidence=ctx.save(d100, "E100_period_bridge.csv"))
