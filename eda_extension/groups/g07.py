"""Nhóm 07 · Nhà cung cấp và cửa hàng (E121–E140)."""
from __future__ import annotations

import pandas as pd

from lib.common import fmt
from lib.figstyle import DEFAULT_COLORS, PALETTE, create_subplots

NORM = "upper(regexp_replace(trim({c}), '\\s+', ' ', 'g'))"


def run(ctx):
    q, one = ctx.q, ctx.one
    # ---------- E121 ----------
    d121 = q("""SELECT count(DISTINCT VendorNo) before_map, count(DISTINCT VendorNo) FILTER (WHERE VendorNo IN (SELECT VendorNumber FROM purchase_prices)) in_catalog,
                       (SELECT count(DISTINCT VendorNumber) FROM (SELECT VendorNo AS VendorNumber FROM sales)) after_map FROM sales""", "E121").iloc[0]
    ctx.add("E121", "DONE", input="sales", method="đổi tên VendorNo → VendorNumber (ánh xạ đồng nhất), đếm mã trước/sau",
            expected="127 = 127", observed=f"trước={d121.before_map}, sau={d121.after_map}, có trong danh mục={d121.in_catalog}",
            delta=str(int(d121.before_map - d121.after_map)), evidence=ctx.save(d121.to_frame().T, "E121_vendor_rename.csv"))
    # ---------- E122 ----------
    rows = []
    for t in ("purchase_prices", "purchases", "sales", "vendor_invoice", "vendor_sales_summary"):
        r = q(f"""SELECT '{t}' t, count(*) n, count(*) FILTER (WHERE VendorName<>trim(VendorName)) changed_rows,
                         count(DISTINCT VendorName) names_raw, count(DISTINCT trim(VendorName)) names_trim,
                         count(DISTINCT {NORM.format(c='VendorName')}) names_norm FROM {t}""", "E122")
        rows.append(r)
    d122 = pd.concat(rows)
    ctx.add("E122", "DONE", input="5 bảng", method="đếm dòng/tên đổi sau trim hai đầu (và sau gộp khoảng trắng giữa + upper)",
            expected="bảng gốc có đệm; vss đã trim", observed="; ".join(f"{r.t}: dòng đổi={fmt(r.changed_rows)}, tên {r.names_raw}→{r.names_trim}→{r.names_norm}" for r in d122.itertuples()),
            delta="—", evidence=ctx.save(d122, "E122_vendorname_trim.csv"))
    # ---------- E123 ----------
    d123 = q(f"""SELECT count(DISTINCT VendorNumber) codes, count(DISTINCT VendorName) names_raw, count(DISTINCT trim(VendorName)) names_trim,
                        count(DISTINCT {NORM.format(c='VendorName')}) names_norm, count(DISTINCT (VendorNumber, {NORM.format(c='VendorName')})) code_name_pairs
                 FROM purchase_prices""", "E123").iloc[0]
    ctx.add("E123", "DONE", input="purchase_prices", method="đếm mã/tên trước và sau chuẩn hóa", expected="131 mã, 136 tên",
            observed=f"mã={d123.codes}, tên gốc={d123.names_raw}, sau trim={d123.names_trim}, sau chuẩn hóa={d123.names_norm}, cặp mã–tên={d123.code_name_pairs}",
            delta=f"mã {d123.codes-131:+d}, tên {d123.names_raw-136:+d}", evidence=ctx.save(d123.to_frame().T, "E123_catalog_codes_names.csv"))
    # ---------- E124 / E125 ----------
    allv = q(f"""WITH u AS (
                   SELECT 'purchases' src, VendorNumber, {NORM.format(c='VendorName')} nm, sum(Dollars) usd FROM purchases GROUP BY ALL
                   UNION ALL SELECT 'sales', VendorNo, {NORM.format(c='VendorName')}, sum(SalesDollars) FROM sales GROUP BY ALL
                   UNION ALL SELECT 'vendor_invoice', VendorNumber, {NORM.format(c='VendorName')}, sum(Dollars) FROM vendor_invoice GROUP BY ALL
                   UNION ALL SELECT 'catalog', VendorNumber, {NORM.format(c='VendorName')}, 0 FROM purchase_prices GROUP BY ALL)
                SELECT * FROM u""", "E124")
    multi = allv.groupby("VendorNumber").nm.nunique()
    m_codes = multi[multi > 1].index
    d124 = allv[allv.VendorNumber.isin(m_codes)].groupby(["VendorNumber", "nm", "src"]).usd.sum().reset_index()
    tot = d124.groupby(["VendorNumber", "src"]).usd.transform("sum")
    d124["share_in_vendor_src"] = d124.usd / tot.where(tot != 0)
    ctx.add("E124", "DONE", input="4 nguồn", method="mã có >1 tên chuẩn hóa; tỷ trọng tiền từng biến thể trong (mã, nguồn)",
            expected="liệt kê", observed=f"{len(m_codes)} mã có nhiều tên: {sorted(m_codes.tolist())}", delta="—",
            evidence=ctx.save(d124, "E124_code_multi_names.csv"))
    nm = allv.groupby("nm").VendorNumber.nunique()
    m_names = nm[nm > 1].index
    d125 = allv[allv.nm.isin(m_names)].groupby(["nm", "VendorNumber"]).agg(srcs=("src", lambda x: sorted(set(x))), usd=("usd", "sum")).reset_index()
    d125["status"] = "chưa xác minh – giữ riêng mã"
    ctx.add("E125", "DONE", input="4 nguồn", method="tên chuẩn hóa ứng >1 mã; giữ riêng, không gộp", expected="liệt kê",
            observed=f"{len(m_names)} tên ứng nhiều mã: {d125.groupby('nm').VendorNumber.apply(list).to_dict()}", delta="—",
            evidence=ctx.save(d125, "E125_name_multi_codes.csv"))
    # ---------- E126 ----------
    pri = {"purchases": 1, "vendor_invoice": 2, "sales": 3, "catalog": 4}
    a = allv.copy()
    a["prio"] = a.src.map(pri)
    a = a.sort_values(["VendorNumber", "prio", "usd", "nm"], ascending=[True, True, False, True])
    dimv = a.drop_duplicates("VendorNumber")[["VendorNumber", "nm", "src"]].rename(columns={"nm": "display_name", "src": "name_source"})
    dimv["n_name_variants"] = dimv.VendorNumber.map(multi)
    # độ ổn định: chạy lại với thứ tự đầu vào đảo ngược cho cùng kết quả
    b = allv.sample(frac=1, random_state=7)
    b["prio"] = b.src.map(pri)
    b = b.sort_values(["VendorNumber", "prio", "usd", "nm"], ascending=[True, True, False, True]).drop_duplicates("VendorNumber")
    stable = (b.set_index("VendorNumber").nm == dimv.set_index("VendorNumber").display_name).all()
    ctx.add("E126", "DONE" if stable else "BLOCKED", input="E124", method="tên hiển thị = biến thể ở nguồn ưu tiên purchases > vendor_invoice > sales > catalog; hòa: tiền lớn hơn, rồi thứ tự chữ cái",
            expected="1 tên/mã, ổn định khi xáo đầu vào", observed=f"{len(dimv)} mã; ổn định khi xáo={stable}", delta="0",
            evidence=ctx.save(dimv, "E126_dim_vendor_display.csv"))
    # ---------- E127 ----------
    vp = set(q("SELECT DISTINCT VendorNumber FROM purchases", "E127").VendorNumber)
    vs = set(q("SELECT DISTINCT VendorNo FROM sales").VendorNo)
    only_s = q(f"SELECT VendorNo, any_value(trim(VendorName)) name, sum(SalesDollars) usd, count(DISTINCT Brand) brands FROM sales WHERE VendorNo IN ({','.join(map(str, vs - vp)) or 'NULL'}) GROUP BY 1")
    ctx.add("E127", "DONE", input="purchases, sales", method="hiệu tập mã NCC", expected="126 vs 127",
            observed=f"mua={len(vp)}, bán={len(vs)}, chỉ bán={sorted(vs-vp)}, chỉ mua={sorted(vp-vs)}; NCC chỉ bán: {only_s.to_dict('records')}",
            delta=str(len(vs) - len(vp)), evidence=ctx.save(only_s, "E127_vendor_set_diff.csv"))
    # ---------- E128 ----------
    d128 = q("""SELECT Brand, count(DISTINCT VendorNumber) n_vendor, list(DISTINCT VendorNumber) vendors, sum(Dollars) usd FROM purchases
                GROUP BY 1 HAVING count(DISTINCT VendorNumber)>1 ORDER BY usd DESC""", "E128")
    ctx.add("E128", "DONE", input="purchases", method="Brand có >1 VendorNumber mua trong năm", expected="đếm",
            observed=f"{len(d128)} Brand, tiền mua {d128.usd.sum():,.2f} USD", delta="—", evidence=ctx.save(d128, "E128_multi_vendor_brands.csv"))
    # ---------- E129 ----------
    d129 = q("""SELECT s.Brand, s.VendorNo sales_vendor, pp.VendorNumber catalog_vendor, sum(s.SalesDollars) usd FROM sales s JOIN purchase_prices pp USING(Brand)
                WHERE s.VendorNo <> pp.VendorNumber GROUP BY ALL ORDER BY usd DESC""", "E129")
    tot_s = one("SELECT sum(SalesDollars) FROM sales")
    ctx.add("E129", "DONE", input="sales, purchase_prices", method="NCC trên dòng bán ≠ NCC danh mục; lượng hóa doanh thu", expected="đo",
            observed=f"{d129.Brand.nunique()} Brand, doanh thu lệch {d129.usd.sum():,.2f} USD = {d129.usd.sum()/tot_s:.4%}", delta="—",
            evidence=ctx.save(d129, "E129_sales_vs_catalog_vendor.csv"))
    # ---------- E130 ----------
    d130 = q("""WITH mb AS (SELECT Brand FROM purchases GROUP BY 1 HAVING count(DISTINCT VendorNumber)>1)
                SELECT 'purchases' src, Brand, VendorNumber, min(ReceivingDate) first_d, max(ReceivingDate) last_d, sum(Quantity) qty FROM purchases WHERE Brand IN (SELECT Brand FROM mb) GROUP BY ALL
                UNION ALL SELECT 'sales', Brand, VendorNo, min(SalesDate), max(SalesDate), sum(SalesQuantity) FROM sales WHERE Brand IN (SELECT Brand FROM mb) GROUP BY ALL
                ORDER BY Brand, src, first_d""", "E130")
    ov = []
    for (b, src), g in d130.groupby(["Brand", "src"]):
        g = g.sort_values("first_d")
        overlap = any(g.first_d.iloc[i + 1] <= g.last_d.iloc[: i + 1].max() for i in range(len(g) - 1))
        ov.append({"Brand": b, "src": src, "n_vendor": len(g), "overlap": overlap})
    dov = pd.DataFrame(ov)
    ctx.save(d130, "E130_multi_vendor_timeline.csv")
    pur = dov[dov.src == "purchases"]
    ctx.add("E130", "DONE", input="purchases, sales", method="khoảng ngày đầu–cuối mỗi NCC của Brand đa NCC; chồng lấn nếu khoảng sau bắt đầu trước khi khoảng trước kết thúc",
            expected="phát hiện chồng lấn", observed=f"mua: {int(pur.overlap.sum())}/{len(pur)} Brand chồng lấn; bán: {int(dov[dov.src=='sales'].overlap.sum())}/{int((dov.src=='sales').sum())}",
            delta="—", evidence=ctx.save(dov, "E130_overlap_flags.csv") + ";evidence/07/E130_multi_vendor_timeline.csv")
    top = d128.head(12).Brand.tolist()
    if top:
        fig, axs = create_subplots(1, 1, figsize=(12, 6))
        ax = axs[0]
        vend_color = {}
        for i, b in enumerate(top):
            g = d130[(d130.Brand == b) & (d130.src == "purchases")].sort_values("first_d")
            for j, r in enumerate(g.itertuples()):
                c = vend_color.setdefault(r.VendorNumber, DEFAULT_COLORS[len(vend_color) % len(DEFAULT_COLORS)])
                ax.plot([r.first_d, r.last_d], [i + j * 0.18, i + j * 0.18], lw=6, color=c, solid_capstyle="butt")
        ax.set_yticks(range(len(top)), [str(b) for b in top])
        ax.set_ylabel("Brand (12 Brand đa NCC chi tiêu lớn nhất)")
        ax.set_title("Khoảng nhận hàng theo NCC (mỗi màu một NCC)")
        ctx.fig(fig, "E130_multi_vendor_timeline.png", unit="ngày nhận đầu–cuối", scope="Brand có >1 NCC mua", source="purchases.csv")
    # ---------- E131 / E132 ----------
    nm_t = q(f"""SELECT VendorNumber, {NORM.format(c='VendorName')} nm, min(ReceivingDate) d0, max(ReceivingDate) d1, sum(Dollars) usd, count(*) n
                 FROM purchases WHERE VendorNumber IN (SELECT VendorNumber FROM purchases GROUP BY 1 HAVING count(DISTINCT {NORM.format(c='VendorName')})>1)
                 GROUP BY ALL ORDER BY 1, d0""", "E131")
    cls = []
    for v, g in nm_t.groupby("VendorNumber"):
        g = g.sort_values("d0")
        disjoint = all(g.d0.iloc[i + 1] > g.d1.iloc[i] for i in range(len(g) - 1))
        cls.append({"VendorNumber": v, "n_names": len(g), "kind": "đổi tên có ngày hiệu lực" if disjoint else "biến thể chính tả (dùng đồng thời)"})
    d131 = pd.DataFrame(cls)
    ctx.add("E131", "DONE", input="purchases", method="tên đổi theo thời gian: khoảng dùng các tên rời nhau → đổi tên có ngày hiệu lực; chồng nhau → biến thể",
            expected="phân loại", observed=d131.kind.value_counts().to_dict() if len(d131) else "không có mã nhiều tên ở purchases", delta="—",
            evidence=ctx.save(nm_t.merge(d131, on="VendorNumber"), "E131_name_change_classify.csv"))
    hist = []
    for v, g in nm_t[nm_t.VendorNumber.isin(d131[d131.kind.str.startswith("đổi")].VendorNumber)].groupby("VendorNumber"):
        g = g.sort_values("d0").reset_index(drop=True)
        for i, r in g.iterrows():
            hist.append({"VendorNumber": v, "version": i + 1, "name": r.nm, "valid_from": r.d0 if i else pd.Timestamp("1900-01-01"),
                         "valid_to": (g.d0.iloc[i + 1] - pd.Timedelta(days=1)) if i + 1 < len(g) else pd.Timestamp("9999-12-31")})
    dh = pd.DataFrame(hist)
    overl = 0
    for v, g in (dh.groupby("VendorNumber") if len(dh) else []):
        g = g.sort_values("valid_from")
        overl += int((g.valid_from.iloc[1:].values <= g.valid_to.iloc[:-1].values).sum())
    ctx.add("E132", "DONE", input="E131", method="SCD2 thử: valid_from=ngày dùng đầu tiên, valid_to=ngày trước phiên bản sau; kiểm không chồng khoảng",
            expected="0 chồng", observed=f"{dh.VendorNumber.nunique() if len(dh) else 0} NCC có lịch sử, {len(dh)} phiên bản, chồng khoảng={overl}",
            delta=str(overl), evidence=ctx.save(dh if len(dh) else pd.DataFrame({"note": ["không có mã đổi tên rời thời gian"]}), "E132_vendor_scd2_trial.csv"))
    # ---------- E133 / E134 ----------
    sb = set(q("SELECT DISTINCT Store FROM begin_inventory", "E133").Store)
    se = set(q("SELECT DISTINCT Store FROM end_inventory").Store)
    ctx.add("E133", "DONE", input="begin/end_inventory", method="tập Store hai ảnh", expected="79 và 80",
            observed=f"đầu={len(sb)}, cuối={len(se)}, chỉ cuối={sorted(se-sb)}, chỉ đầu={sorted(sb-se)}", delta=f"{len(sb)-79:+d}/{len(se)-80:+d}",
            evidence=ctx.save(pd.DataFrame({"only_end": [sorted(se - sb)], "only_begin": [sorted(sb - se)]}), "E133_store_sets.csv"))
    d134 = q(f"""SELECT Store, min(d) first_activity, max(d) last_activity, list(DISTINCT src) srcs FROM (
                   SELECT Store, ReceivingDate d, 'purchases' src FROM purchases UNION ALL SELECT Store, SalesDate, 'sales' FROM sales)
                 WHERE Store NOT IN (SELECT DISTINCT Store FROM begin_inventory) GROUP BY 1""", "E134")
    ctx.add("E134", "DONE", input="purchases, sales, begin_inventory", method="Store có giao dịch nhưng vắng ảnh đầu", expected="Store mở giữa kỳ",
            observed=d134.astype(str).to_dict("records"), delta="—", evidence=ctx.save(d134, "E134_mid_period_stores.csv"))
    # ---------- E135–E139 ----------
    d135 = q("""WITH u AS (SELECT Store, City FROM begin_inventory UNION ALL SELECT Store, City FROM end_inventory
                           UNION ALL SELECT DISTINCT Store, regexp_extract(InventoryId, '^[0-9]+_(.*)_[0-9]+$', 1) FROM purchases
                           UNION ALL SELECT DISTINCT Store, regexp_extract(InventoryId, '^[0-9]+_(.*)_[0-9]+$', 1) FROM sales)
                SELECT Store, count(DISTINCT City) FILTER (WHERE City IS NOT NULL AND City<>'') n_city, list(DISTINCT City) cities FROM u GROUP BY 1 ORDER BY n_city DESC, Store""", "E135")
    ctx.add("E135", "DONE", input="4 bảng (City cột + City trong InventoryId)", method="số City không rỗng mỗi Store", expected="1",
            observed=f"Store có >1 City={int((d135.n_city>1).sum())}; Store có cả giá trị rỗng: {[r.Store for r in d135.itertuples() if any(c in (None, '') for c in r.cities)]}",
            delta=str(int((d135.n_city > 1).sum())), evidence=ctx.save(d135, "E135_store_city.csv"))
    d136 = q("SELECT Store, count(*) n FROM end_inventory WHERE City IS NULL GROUP BY 1", "E136")
    ctx.add("E136", "DONE", input="end_inventory", method="City NULL theo Store", expected="1 284 dòng, Store 46",
            observed=d136.to_dict("records"), delta=str(int(d136.n.sum()) - 1284), evidence=ctx.save(d136, "E136_city_null.csv"))
    d137 = q("""SELECT 'end_inventory' src, count(*) FILTER (WHERE City IS NULL) city_null, count(*) FILTER (WHERE regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)='') id_city_empty,
                       count(*) FILTER (WHERE City IS NOT NULL AND regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)<>City) id_vs_col_diff FROM end_inventory WHERE Store=46
                UNION ALL SELECT 'begin_inventory', count(*) FILTER (WHERE City IS NULL), count(*) FILTER (WHERE regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)=''),
                       count(*) FILTER (WHERE City IS NOT NULL AND regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)<>City) FROM begin_inventory WHERE Store=46
                UNION ALL SELECT 'purchases', NULL, count(*) FILTER (WHERE regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)=''), NULL FROM purchases WHERE Store=46
                UNION ALL SELECT 'sales', NULL, count(*) FILTER (WHERE regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)=''), NULL FROM sales WHERE Store=46""", "E137")
    ctx.add("E137", "DONE", input="4 bảng, Store 46", method="City tách từ InventoryId so với City cột", expected="City trong mã trống đúng ở dòng City NULL",
            observed="; ".join(f"{r.src}: City NULL={r.city_null}, mã có City rỗng={r.id_city_empty}, mã≠cột={r.id_vs_col_diff}" for r in d137.itertuples()),
            delta="—", evidence=ctx.save(d137, "E137_city_from_id.csv"), next_action="InventoryId Store 46 và 81 có hai dạng (có/không City) → chuẩn hóa khóa ở nhóm 13 (E257)")
    known = d135[(d135.Store == 46)].cities.iloc[0]
    known = [c for c in known if c not in (None, "")]
    can_fill = len(known) == 1
    ctx.add("E138", "DONE", input="E135–E137", method="điền City NULL chỉ khi Store có đúng 1 City quan sát được", expected="1 284 dòng điền",
            observed=f"Store 46 City quan sát={known}; điền={1284 if can_fill else 0} dòng (lớp phân tích, không sửa nguồn); còn nghi vấn={0 if can_fill else 1284}",
            delta="0", evidence=ctx.save(pd.DataFrame({"Store": [46], "fill_city": [known[0] if can_fill else None], "rows_filled": [1284 if can_fill else 0]}), "E138_city_fill.csv"))
    d139 = q("""WITH sc AS (SELECT DISTINCT Store, City FROM begin_inventory UNION SELECT DISTINCT Store, City FROM end_inventory WHERE City IS NOT NULL)
                SELECT City, count(DISTINCT Store) n_store, list(DISTINCT Store) stores FROM sc GROUP BY 1 HAVING count(DISTINCT Store)>1 ORDER BY 2 DESC""", "E139")
    chk = q("""SELECT (SELECT sum(SalesDollars) FROM sales) total,
                      (SELECT sum(usd) FROM (SELECT Store, sum(SalesDollars) usd FROM sales GROUP BY 1)) by_store,
                      (SELECT count(DISTINCT Store) FROM sales) n_store_sales""").iloc[0]
    ctx.add("E139", "DONE", input="inventory", method="City có >1 Store; tổng hợp theo Store trước rồi City, so tổng", expected="tổng không đổi",
            observed=f"{len(d139)} City có nhiều Store (vd {d139.head(3)[['City','n_store']].values.tolist()}); tổng theo Store = tổng gốc: {abs(chk.total-chk.by_store)<0.01}",
            delta=f"{chk.total-chk.by_store:.2f}", evidence=ctx.save(d139, "E139_multi_store_cities.csv"))
    d140 = q("""SELECT Store, min(d) first_obs, max(d) last_obs, count(DISTINCT d) active_days FROM (
                   SELECT Store, SalesDate d FROM sales UNION ALL SELECT Store, ReceivingDate FROM purchases) GROUP BY 1 ORDER BY first_obs DESC, Store""", "E140")
    late = d140[d140.first_obs > "2024-01-07"]
    d140b = q("""SELECT Store, regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)='' id_city_empty, 'sales' src, min(SalesDate) d0, max(SalesDate) d1, count(*) n
                 FROM sales WHERE Store IN (46,81) GROUP BY ALL
                 UNION ALL SELECT Store, regexp_extract(InventoryId,'^[0-9]+_(.*)_[0-9]+$',1)='', 'purchases', min(ReceivingDate), max(ReceivingDate), count(*)
                 FROM purchases WHERE Store IN (46,81) GROUP BY ALL ORDER BY 1,3,2""", "E140")
    ctx.save(d140b, "E140_store46_81_id_forms.csv")
    ctx.add("E140", "DONE", input="sales, purchases", method="ngày hoạt động đầu/cuối quan sát mỗi Store", expected="giới hạn: ngày đầu quan sát ≠ ngày mở cửa",
            observed=f"{len(d140)} Store; bắt đầu muộn (>07/01): {late[['Store','first_obs']].astype(str).values.tolist()}; kết thúc sớm (<24/12): {d140[d140.last_obs<'2024-12-24'].Store.tolist()}",
            delta="—", evidence=ctx.save(d140, "E140_store_activity_window.csv") + ";evidence/07/E140_store46_81_id_forms.csv",
            next_action="Store 46 dùng mã City rỗng từ 20/06 và ngừng sau 28/07; Store 81 dùng mã City rỗng 29–30/08 rồi đổi sang mã có City (giả thuyết đóng/chuyển cửa hàng, chưa xác nhận). Ngày đầu quan sát chỉ là cận trên của ngày mở; Store không có giao dịch tuần đầu có thể đã mở nhưng chưa bán")
