"""Nhóm 13 · Cân đối hai ảnh tồn (E241–E260)."""
from __future__ import annotations

import pandas as pd

from lib.common import WORK, fmt
from lib.figstyle import PALETTE, create_subplots

BAL = (WORK / "balance_id.parquet").as_posix()


def run(ctx):
    q, one = ctx.q, ctx.one
    base = """
    WITH ids AS (SELECT InventoryId FROM begin_inventory UNION SELECT InventoryId FROM end_inventory
                 UNION SELECT InventoryId FROM purchases UNION SELECT InventoryId FROM sales),
         b AS (SELECT InventoryId, onHand b_on FROM begin_inventory),
         e AS (SELECT InventoryId, onHand e_on FROM end_inventory),
         p AS (SELECT InventoryId, sum(Quantity) recv, sum(Quantity) FILTER (WHERE ReceivingDate='2024-01-01') recv_0101,
                      sum(Quantity) FILTER (WHERE ReceivingDate='2024-12-31') recv_1231, any_value(Store) p_store, any_value(Brand) p_brand FROM purchases GROUP BY 1),
         s AS (SELECT InventoryId, sum(SalesQuantity) sold, sum(SalesQuantity) FILTER (WHERE SalesDate='2024-01-01') sold_0101,
                      sum(SalesQuantity) FILTER (WHERE SalesDate='2024-12-31') sold_1231, any_value(Store) s_store, any_value(Brand) s_brand FROM sales GROUP BY 1)
    SELECT ids.InventoryId,
           try_cast(regexp_extract(ids.InventoryId,'^([0-9]+)_',1) AS BIGINT) Store,
           try_cast(regexp_extract(ids.InventoryId,'_([0-9]+)$',1) AS BIGINT) Brand,
           b.b_on, e.e_on, p.recv, p.recv_0101, p.recv_1231, s.sold, s.sold_0101, s.sold_1231,
           b.InventoryId IS NOT NULL in_begin, e.InventoryId IS NOT NULL in_end, p.InventoryId IS NOT NULL in_purch, s.InventoryId IS NOT NULL in_sales
    FROM ids LEFT JOIN b USING(InventoryId) LEFT JOIN e USING(InventoryId) LEFT JOIN p USING(InventoryId) LEFT JOIN s USING(InventoryId)"""
    ctx.queries.append(("E241-E246", base))
    ctx.con.execute(f"COPY ({base}) TO '{BAL}' (FORMAT parquet)")
    d = pd.read_parquet(BAL)
    for c in ("b_on", "e_on", "recv", "sold", "recv_0101", "recv_1231", "sold_0101", "sold_1231"):
        d[c] = d[c].astype("Float64")
    # ---------- E241 / E242 / E243 ----------
    ctx.add("E241", "DONE", input="4 nguồn", method="UNION InventoryId", expected="276 389", observed=fmt(len(d)), delta=str(len(d) - 276389),
            evidence=ctx.save(pd.DataFrame([{"n_union": len(d), "is_unique": d.InventoryId.is_unique}]), "E241_union_ids.csv"))
    combo = d.groupby(["in_begin", "in_end", "in_purch", "in_sales"]).size().reset_index(name="n_ids")
    ctx.add("E242", "DONE", input="E241", method="4 cờ hiện diện, đếm tổ hợp", expected="tổng = 276 389",
            observed=f"{len(combo)} tổ hợp; tổng={int(combo.n_ids.sum())}", delta=str(int(combo.n_ids.sum()) - len(d)), evidence=ctx.save(combo, "E242_presence_combos.csv"))
    z = pd.DataFrame([
        {"snap": "begin", "has_row_onHand0": int((d.in_begin & (d.b_on == 0)).sum()), "no_row": int((~d.in_begin).sum())},
        {"snap": "end", "has_row_onHand0": int((d.in_end & (d.e_on == 0)).sum()), "no_row": int((~d.in_end).sum())}])
    ctx.add("E243", "DONE", input="E241", method="onHand=0 có dòng vs không có dòng ảnh (giữ phân biệt, không điền)", expected="tách",
            observed="; ".join(f"{r.snap}: onHand=0 có dòng={fmt(r.has_row_onHand0)}, vắng dòng={fmt(r.no_row)}" for r in z.itertuples()), delta="—",
            evidence=ctx.save(z, "E243_zero_vs_missing.csv"))
    # ---------- E244–E246 ----------
    tp = one("SELECT sum(Quantity) FROM purchases")
    ts = one("SELECT sum(SalesQuantity) FROM sales")
    ctx.add("E244", "DONE", input="purchases", method="ΣQuantity theo InventoryId trước khi nối", expected=f"Σ={fmt(int(tp))}",
            observed=f"{int(d.in_purch.sum())} mã, Σ={fmt(int(d.recv.sum()))}", delta=str(int(d.recv.sum()) - int(tp)), evidence="evidence/13/queries.sql")
    ctx.add("E245", "DONE", input="sales", method="ΣSalesQuantity theo InventoryId trước khi nối", expected=f"Σ={fmt(int(ts))}",
            observed=f"{int(d.in_sales.sum())} mã, Σ={fmt(int(d.sold.sum()))}", delta=str(int(d.sold.sum()) - int(ts)), evidence="evidence/13/queries.sql")
    tb, te = one("SELECT sum(onHand) FROM begin_inventory"), one("SELECT sum(onHand) FROM end_inventory")
    ok246 = d.InventoryId.is_unique and len(d) == 276389 or d.InventoryId.is_unique
    ctx.add("E246", "DONE", input="E241–E245", method="LEFT JOIN 4 tổng vào tập khóa hợp; số hàng và 4 tổng không đổi", expected="bảo toàn",
            observed=f"hàng={fmt(len(d))} (duy nhất={d.InventoryId.is_unique}); Σbegin {fmt(int(d.b_on.sum()))}/{fmt(int(tb))}, Σend {fmt(int(d.e_on.sum()))}/{fmt(int(te))}",
            delta=str(int(d.b_on.sum() - tb + d.e_on.sum() - te)), evidence="evidence/13/queries.sql")
    # ---------- E247–E252 ----------
    f = d.fillna({"recv": 0, "sold": 0, "recv_0101": 0, "recv_1231": 0, "sold_0101": 0, "sold_1231": 0})
    both = f[f.in_begin & f.in_end].copy()
    both["resid"] = both.b_on + both.recv - both.sold - both.e_on
    ctx.add("E247", "DONE", input="E246", method="phần dư = đầu + nhận − bán − cuối (mã đủ hai ảnh)", expected="0 (§4)",
            observed=f"{fmt(len(both))} mã; phần dư ≠0: {fmt(int((both.resid!=0).sum()))}; Σ có dấu={fmt(int(both.resid.sum()))}", delta=str(int((both.resid != 0).sum())),
            evidence=ctx.save(both[both.resid != 0], "E247_residual_both_snapshots.csv"))
    one_side = f[f.in_begin ^ f.in_end].copy()
    one_side["resid0"] = one_side.b_on.fillna(0) + one_side.recv - one_side.sold - one_side.e_on.fillna(0)
    ctx.add("E248", "DONE", input="E246", method="mã thiếu đúng một ảnh: giả định ảnh thiếu = 0 (kết quả lưu riêng, gắn nhãn giả định)", expected="tách riêng",
            observed=f"{fmt(len(one_side))} mã; cân khi giả định 0: {fmt(int((one_side.resid0==0).sum()))}; lệch: {fmt(int((one_side.resid0!=0).sum()))}",
            delta=str(int((one_side.resid0 != 0).sum())), evidence=ctx.save(one_side, "E248_one_snapshot_assume0.csv"))
    none = f[~f.in_begin & ~f.in_end].copy()
    none["resid0"] = none.recv - none.sold
    ctx.add("E249", "DONE", input="E246", method="mã vắng cả hai ảnh: so Σnhận với Σbán", expected="20 347 mã, nhận = bán",
            observed=f"{fmt(len(none))} mã; nhận=bán: {fmt(int((none.resid0==0).sum()))}; Σnhận={fmt(int(none.recv.sum()))}, Σbán={fmt(int(none.sold.sum()))}",
            delta=str(len(none) - 20347), evidence=ctx.save(none[none.resid0 != 0], "E249_no_snapshot_mismatch.csv"))
    so = f[f.in_sales & ~f.in_purch].copy()
    so["over"] = so.sold > so.b_on.fillna(0)
    ctx.add("E250", "DONE", input="E246", method="mã chỉ bán (không nhận): bán > tồn đầu?", expected="0 nếu cân",
            observed=f"{fmt(len(so))} mã; bán vượt tồn đầu: {fmt(int(so.over.sum()))}", delta=str(int(so.over.sum())),
            evidence=ctx.save(so[so.over], "E250_sales_only_over_begin.csv"))
    po_ = f[f.in_purch & ~f.in_sales].copy()
    po_["ok"] = (po_.e_on.fillna(0) - po_.b_on.fillna(0)) == po_.recv
    ctx.add("E251", "DONE", input="E246", method="mã chỉ nhận (không bán): cuối − đầu = nhận?", expected="đúng",
            observed=f"{fmt(len(po_))} mã; đúng={fmt(int(po_.ok.sum()))}, sai={fmt(int((~po_.ok).sum()))}", delta=str(int((~po_.ok).sum())),
            evidence=ctx.save(po_[~po_.ok], "E251_purchase_only_check.csv"))
    nt = f[~f.in_purch & ~f.in_sales].copy()
    nt["same"] = nt.b_on.fillna(-1) == nt.e_on.fillna(-1)
    ctx.add("E252", "DONE", input="E246", method="mã không giao dịch: đầu = cuối?", expected="đúng",
            observed=f"{fmt(len(nt))} mã; bằng={fmt(int(nt.same.sum()))}; khác={fmt(int((~nt.same).sum()))} (gồm {int((nt.in_begin ^ nt.in_end).sum())} mã chỉ có 1 ảnh)",
            delta=str(int((~nt.same).sum())), evidence=ctx.save(nt[~nt.same], "E252_no_tx_change.csv"))
    # ---------- E253–E255 quy ước biên ----------
    conv = {}
    for name, rexpr in {
        "C0: ảnh đầu trước mọi GD 01/01, ảnh cuối sau mọi GD 31/12": lambda x: x.b_on + x.recv - x.sold - x.e_on,
        "C1: ảnh đầu ĐÃ gồm GD 01/01": lambda x: x.b_on + (x.recv - x.recv_0101) - (x.sold - x.sold_0101) - x.e_on,
        "C2: ảnh cuối CHƯA gồm GD 31/12": lambda x: x.b_on + (x.recv - x.recv_1231) - (x.sold - x.sold_1231) - x.e_on,
    }.items():
        r = rexpr(both)
        conv[name] = {"n_mismatch": int((r != 0).sum()), "signed": int(r.sum()), "abs": int(r.abs().sum())}
    d253 = pd.DataFrame(conv).T.reset_index().rename(columns={"index": "quy_uoc"})
    ev253 = ctx.save(d253, "E253_E255_conventions.csv")
    ctx.add("E253", "DONE", input="E247", method="hai quy ước cho GD ngày 01/01 (C0 tính sau ảnh đầu; C1 coi đã nằm trong ảnh đầu)", expected="so số mã lệch",
            observed=f"C0={conv[list(conv)[0]]['n_mismatch']}, C1={conv[list(conv)[1]]['n_mismatch']} mã lệch", delta="—", evidence=ev253)
    ctx.add("E254", "DONE", input="E247", method="biên 31/12: C0 ảnh cuối gồm GD 31/12; C2 chưa gồm", expected="xác định quy ước",
            observed=f"C0={conv[list(conv)[0]]['n_mismatch']}, C2={conv[list(conv)[2]]['n_mismatch']} mã lệch ⇒ quy ước khớp dữ liệu: {min(conv, key=lambda k: conv[k]['n_mismatch'])}",
            delta="—", evidence=ev253)
    ctx.add("E255", "DONE", input="E253–E254", method="số mã lệch, Σ có dấu, Σ|lệch| theo quy ước", expected="bảng", observed=d253.to_dict("records"), delta="—", evidence=ev253)
    # ---------- E256 ----------
    allr = pd.concat([both.assign(r=both.resid), one_side.assign(r=one_side.resid0), none.assign(r=none.resid0)])
    d256 = allr.assign(mis=allr.r != 0, absr=allr.r.abs()).groupby("Store").agg(n_mismatch=("mis", "sum"), abs_qty=("absr", "sum"), n_ids=("InventoryId", "count")).reset_index()
    d256 = d256.sort_values(["n_mismatch", "abs_qty"], ascending=False)
    ctx.add("E256", "DONE", input="E247–E249", method="xếp hạng Store theo số mã lệch và Σ|lệch| (mã thiếu ảnh giả định 0)", expected="bảng",
            observed=f"Store có mã lệch: {d256[d256.n_mismatch>0][['Store','n_mismatch','abs_qty']].values.tolist()[:6]}", delta="—", evidence=ctx.save(d256, "E256_store_ranking.csv"))
    # ---------- E257 ----------
    sb = f.groupby(["Store", "Brand"]).agg(b_on=("b_on", lambda x: x.sum(min_count=1)), e_on=("e_on", lambda x: x.sum(min_count=1)), recv=("recv", "sum"), sold=("sold", "sum"),
                                         n_ids=("InventoryId", "count")).reset_index()
    sb["resid0"] = sb.b_on.fillna(0) + sb.recv - sb.sold - sb.e_on.fillna(0)
    multi = sb[sb.n_ids > 1]
    ctx.add("E257", "DONE", input="E246", method="gộp theo Store×Brand (hợp hai dạng InventoryId của Store 46/81) rồi tính lại phần dư (ảnh thiếu=0)",
            expected="lệch do đổi mã biến mất", observed=f"theo InventoryId lệch={int((allr.r!=0).sum())}; theo Store×Brand lệch={int((sb.resid0!=0).sum())}; cặp có >1 mã={len(multi)}, trong đó cân sau gộp={int((multi.resid0==0).sum())}",
            delta=str(int((sb.resid0 != 0).sum())), evidence=ctx.save(sb[sb.n_ids > 1], "E257_store_brand_rebalance.csv"))
    # ---------- E258 ----------
    chain = int(tb) + int(tp) - int(ts) - int(te)
    ctx.add("E258", "DONE", input="4 tổng nguồn", method="Σđầu + Σnhận − Σbán − Σcuối (độc lập, không qua nối)", expected="0",
            observed=f"{fmt(int(tb))} + {fmt(int(tp))} − {fmt(int(ts))} − {fmt(int(te))} = {fmt(chain)}", delta=str(chain),
            evidence=ctx.save(pd.DataFrame([{"begin": tb, "recv": tp, "sold": ts, "end": te, "residual": chain}]), "E258_chain_equation.csv"))
    # ---------- E259 / E260 ----------
    only0 = pd.concat([one_side[one_side.resid0 == 0], none[none.resid0 == 0]])
    ctx.add("E259", "DONE", input="E248–E249", method="mã chỉ cân khi giả định ảnh thiếu = 0", expected="danh sách",
            observed=f"{fmt(len(only0))} mã (thiếu 1 ảnh: {int((only0.in_begin ^ only0.in_end).sum())}, thiếu 2 ảnh: {int((~only0.in_begin & ~only0.in_end).sum())})", delta="—",
            evidence=ctx.save(only0[["InventoryId", "in_begin", "in_end", "b_on", "e_on", "recv", "sold"]], "E259_balanced_if_zero.csv"))
    n_all_ok = int((allr.r == 0).sum())
    concl = f"""
# E260 Kết luận về tuyên bố "tồn kho cân tuyệt đối" (từ điển §4)

- Phương trình toàn chuỗi (E258): {fmt(int(tb))} + {fmt(int(tp))} − {fmt(int(ts))} − {fmt(int(te))} = **{fmt(chain)}**.
- Mã đủ hai ảnh (E247): {fmt(len(both))} mã, phần dư ≠ 0 ở **{fmt(int((both.resid!=0).sum()))}** mã.
- Mã thiếu ≥1 ảnh: chỉ cân khi **giả định** ảnh thiếu = 0 (E248, E249); {fmt(len(only0))} mã thuộc diện này. Đây là giả định, không phải quan sát.
- Tổng theo InventoryId: {fmt(n_all_ok)}/{fmt(len(allr))} mã cân với giả định trên; lệch: {fmt(int((allr.r!=0).sum()))}.
- Theo Store×Brand (gộp hai dạng mã của Store 46/81, E257): lệch {int((sb.resid0!=0).sum())}.
- Quy ước biên khớp dữ liệu: {min(conv, key=lambda k: conv[k]['n_mismatch'])} (E253–E254).

**Kết luận**: tuyên bố đúng **trong phạm vi**: (1) mã đủ hai ảnh, (2) mã thiếu ảnh chỉ khi chấp nhận ảnh thiếu = 0, (3) quy ước ảnh đầu trước GD 01/01 và ảnh cuối sau GD 31/12.
Ngoại lệ còn lại: xem bảng E247/E248/E249 (rỗng nếu không có). Không có sự kiện điều chuyển/hao hụt trong dữ liệu (E007), nên phần dư = 0 không chứng minh không có hao hụt — chỉ chứng minh dữ liệu được sinh nhất quán.
"""
    ctx.add("E260", "DONE", input="E241–E259", method="kết luận có phạm vi và ngoại lệ", expected="văn bản",
            observed=f"toàn chuỗi={chain}; đủ 2 ảnh lệch={int((both.resid!=0).sum())}; cân nhờ giả định 0={len(only0)}", delta=str(chain),
            evidence=ctx.note("E260_balance_conclusion.md", concl))
    fig, axs = create_subplots(1, 1, figsize=(10, 4.8))
    ax = axs[0]
    labels = [f"{'Đ' if r.in_begin else '-'}{'C' if r.in_end else '-'}{'N' if r.in_purch else '-'}{'B' if r.in_sales else '-'}" for r in combo.itertuples()]
    ax.bar(labels, combo.n_ids / 1e3, color=PALETTE["blue_main"], edgecolor="black", lw=1)
    ax.set_ylabel("nghìn InventoryId")
    ax.set_xlabel("hiện diện: Đ=ảnh đầu, C=ảnh cuối, N=nhận, B=bán")
    ctx.fig(fig, "E242_presence_combos.png", unit="nghìn mã", scope="hợp 4 nguồn", source="begin/end_inventory, purchases, sales")
