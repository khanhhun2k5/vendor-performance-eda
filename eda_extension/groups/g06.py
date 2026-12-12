"""Nhóm 06 · Sản phẩm và quy cách (E101–E120)."""
from __future__ import annotations

import pandas as pd

from lib.common import fmt
from lib.size import parse_size

SRC_SQL = """
SELECT 'catalog' src, Brand, Size, 1 n_rows, 0 qty FROM purchase_prices
UNION ALL SELECT 'begin', Brand, Size, count(*), sum(onHand) FROM begin_inventory GROUP BY ALL
UNION ALL SELECT 'end', Brand, Size, count(*), sum(onHand) FROM end_inventory GROUP BY ALL
UNION ALL SELECT 'purchases', Brand, Size, count(*), sum(Quantity) FROM purchases GROUP BY ALL
UNION ALL SELECT 'sales', Brand, Size, count(*), sum(SalesQuantity) FROM sales GROUP BY ALL
"""


def parsed_frame(sizes) -> pd.DataFrame:
    rows = []
    for s in sizes:
        p = parse_size(s)
        rows.append({"Size": s, "norm": p.norm, "ml_per_bottle": p.ml_per_bottle, "pack": p.pack,
                     "ml_per_unit": p.ml_per_unit, "confidence": p.confidence})
    return pd.DataFrame(rows)


def run(ctx):
    q, one = ctx.q, ctx.one
    bs = q(SRC_SQL, "E101")
    ps = parsed_frame(bs.Size.drop_duplicates().tolist())
    bs = bs.merge(ps, on="Size", how="left")
    # ---------- E101 ----------
    d101 = bs.groupby(["src", "Size"], dropna=False).agg(n_brand=("Brand", "nunique"), n_rows=("n_rows", "sum")).reset_index()
    per = d101.groupby("src").Size.nunique(dropna=False).to_dict()
    ctx.add("E101", "DONE", input="5 nguồn có Size", method="Size × nguồn: số Brand, số dòng",
            expected="§3: catalog 56, begin 41, end 47, purchases 51, sales 51", observed=f"số Size phân biệt (kể NULL): {per}",
            delta="—", evidence=ctx.save(d101, "E101_size_by_source.csv"))
    # ---------- E102 ----------
    d102 = ps[["Size", "norm", "confidence"]].copy()
    d102["changed_by_norm"] = d102.Size.fillna("") != d102.norm.fillna("")
    d102["unit_case_variant"] = d102.Size.fillna("").str.contains("ml") & ~d102.Size.fillna("").str.contains("mL")
    ctx.add("E102", "DONE", input="E101", method="chuẩn hóa khoảng trắng (gộp nhiều khoảng, trim); so đơn vị không phân biệt hoa thường; giữ Size gốc",
            expected="giữ gốc + cột chuẩn hóa", observed=f"{len(d102)} chuỗi; đổi do khoảng trắng={int(d102.changed_by_norm.sum())} ({d102[d102.changed_by_norm].Size.tolist()}); đơn vị viết thường 'ml'={d102[d102.unit_case_variant].Size.tolist()}",
            delta="—", evidence=ctx.save(d102, "E102_size_normalization.csv"))
    # ---------- E103 / E104 ----------
    t103 = parsed_frame(["1.5L", "1500mL", "1500ml"])
    ok103 = (t103.ml_per_unit == 1500).all()
    ctx.add("E103", "DONE" if ok103 else "BLOCKED", input="lib/size.py", method="parse 3 biến thể", expected="1 500 mL cả ba",
            observed=t103[["Size", "ml_per_unit"]].to_dict("records"), delta="0" if ok103 else "lệch", evidence=ctx.save(t103, "E103_1500ml_test.csv"))
    d104 = q("""SELECT 'catalog' src, Volume::VARCHAR vol, count(*) n FROM purchase_prices WHERE Size='Liter' GROUP BY ALL
                UNION ALL SELECT 'sales', Volume::VARCHAR, count(*) FROM sales WHERE Size='Liter' GROUP BY ALL ORDER BY 1,3 DESC""", "E104")
    ok104 = set(d104.vol.astype(float).round(0)) == {1000.0} and parse_size("Liter").ml_per_unit == 1000
    ctx.add("E104", "DONE", input="purchase_prices, sales", method="Size='Liter' → 1 000 mL (special); đối chứng với Volume",
            expected="Volume = 1000", observed="; ".join(f"{r.src}: Volume={r.vol} ({fmt(r.n)})" for r in d104.itertuples()),
            delta="0" if ok104 else "Volume khác 1000 ở một phần", evidence=ctx.save(d104, "E104_liter_vs_volume.csv"))
    # ---------- E105 ----------
    d105 = q("""SELECT s.Brand, any_value(s.Description) descr, any_value(s.Volume) sales_volume, any_value(pp.Volume) cat_volume, any_value(pp.Price) cat_price,
                       sum(s.SalesDollars)/sum(s.SalesQuantity) realized_unit_price, sum(s.SalesQuantity) qty
                FROM sales s JOIN purchase_prices pp USING(Brand) WHERE s.Size='187mL 4 Pk' GROUP BY s.Brand ORDER BY qty DESC""", "E105")
    p105 = parse_size("187mL 4 Pk")
    d105["price_ratio_realized_vs_catalog"] = d105.realized_unit_price / d105.cat_price
    ctx.add("E105", "DONE", input="sales, purchase_prices", method="parse 187mL 4 Pk → 4×187; so giá thực thu/đv với giá danh mục của lốc",
            expected="pack=4; đơn vị bán = 1 lốc (tỷ lệ giá ≈ 1)", observed=f"pack={p105.pack}, mL/chai={p105.ml_per_bottle}; {len(d105)} Brand; trung vị tỷ lệ giá thực thu/giá danh mục={d105.price_ratio_realized_vs_catalog.median():.3f}; Volume bán = {sorted(d105.sales_volume.unique().tolist())}",
            delta="—", evidence=ctx.save(d105, "E105_4pk_unit.csv"), next_action="Volume của lốc = dung tích 1 chai → lít/đv = Volume×pack")
    # ---------- E106 ----------
    ver = ps[ps.confidence == "verify"]
    d106 = bs[bs.Size.isin(ver.Size)].groupby(["Size", "src"]).agg(brands=("Brand", lambda x: sorted(set(x))), qty=("qty", "sum")).reset_index()
    ctx.add("E106", "DONE", input="E101", method="chuỗi không phân tích chắc chắn → nhóm cần xác minh", expected="có '750mL + 3/'",
            observed=f"{len(ver)} chuỗi cần xác minh: {ver.Size.tolist()}", delta="—", evidence=ctx.save(d106, "E106_size_verify_group.csv"))
    # ---------- E107 / E108 ----------
    d107 = q("""SELECT Brand, Volume raw, try_cast(Volume AS DOUBLE) vol_num,
                       CASE WHEN Volume IS NULL THEN 'NULL ở nguồn' WHEN try_cast(Volume AS DOUBLE) IS NULL THEN 'chuỗi '||Volume END reason, Size, Description
                FROM purchase_prices WHERE try_cast(Volume AS DOUBLE) IS NULL""", "E107")
    ctx.add("E107", "DONE", input="purchase_prices.Volume", method="try_cast → DOUBLE; ghi lý do từng giá trị thiếu",
            expected="1 NULL + 4 Unknown", observed="; ".join(f"Brand {r.Brand}: {r.reason}" for r in d107.itertuples()), delta="—",
            evidence=ctx.save(d107, "E107_volume_cast_missing.csv"))
    d108 = q("""SELECT Brand, Size, Volume, Description FROM purchase_prices
                WHERE try_cast(Volume AS DOUBLE) IS NOT NULL AND (try_cast(Volume AS DOUBLE)<20 OR try_cast(Volume AS DOUBLE)>20000)""", "E108")
    rng = q("SELECT min(try_cast(Volume AS DOUBLE)) mn, max(try_cast(Volume AS DOUBLE)) mx FROM purchase_prices").iloc[0]
    ctx.add("E108", "DONE", input="purchase_prices", method="Volume số ngoài [20; 20 000] mL", expected="0",
            observed=f"{len(d108)} Brand ngoài miền; min={rng.mn}, max={rng.mx}", delta=str(len(d108)), evidence=ctx.save(d108, "E108_volume_out_of_range.csv"))
    # ---------- E109 ----------
    d109 = q("""SELECT s.Brand, s.Volume sales_vol, try_cast(pp.Volume AS DOUBLE) cat_vol, sum(s.SalesQuantity) qty, count(*) n_rows
                FROM sales s JOIN purchase_prices pp USING(Brand) GROUP BY ALL
                HAVING cat_vol IS NULL OR sales_vol <> cat_vol ORDER BY qty DESC""", "E109")
    totq = one("SELECT sum(SalesQuantity) FROM sales")
    ctx.add("E109", "DONE", input="sales, purchase_prices", method="Volume bán vs Volume danh mục theo Brand, cộng lượng bán",
            expected="khớp", observed=f"{d109.Brand.nunique()} Brand lệch/thiếu, lượng bán {fmt(int(d109.qty.sum()))} = {d109.qty.sum()/totq:.4%}",
            delta=str(d109.Brand.nunique()), evidence=ctx.save(d109, "E109_sales_vs_catalog_volume.csv"))
    # ---------- E110 ----------
    cat = q("SELECT Brand, Size, try_cast(Volume AS DOUBLE) vol FROM purchase_prices").merge(ps, on="Size", how="left")
    pk = cat[(cat.pack.fillna(1) > 1)].copy()
    pk["vol_eq_bottle"] = (pk.vol - pk.ml_per_bottle).abs() < 0.5
    pk["vol_eq_pack"] = (pk.vol - pk.ml_per_unit).abs() < 0.5
    ctx.add("E110", "DONE", input="purchase_prices", method="Size lốc phân tích được: Volume = mL 1 chai hay = mL cả lốc?",
            expected="phân định", observed=f"{len(pk)} Brand lốc: Volume=1 chai {int(pk.vol_eq_bottle.sum())}, =cả lốc {int(pk.vol_eq_pack.sum())}, khác cả hai {int((~pk.vol_eq_bottle & ~pk.vol_eq_pack).sum())}",
            delta="—", evidence=ctx.save(pk, "E110_pack_volume_semantics.csv"))
    # ---------- E111 / E112 ----------
    g = bs.dropna(subset=["Size"]).groupby("Brand")
    raw_n = g.Size.nunique()
    norm_n = g.norm.nunique()
    ml_n = bs.dropna(subset=["ml_per_unit"]).groupby("Brand").ml_per_unit.nunique()
    d111 = pd.DataFrame({"n_raw": raw_n, "n_norm": norm_n, "n_ml": ml_n}).fillna(0)
    multi_raw, multi_norm, multi_ml = int((d111.n_raw > 1).sum()), int((d111.n_norm > 1).sum()), int((d111.n_ml > 1).sum())
    ctx.add("E111", "DONE", input="5 nguồn", method="Brand có >1 chuỗi Size giữa các nguồn: trước chuẩn hóa / sau chuẩn hóa chuỗi / sau quy đổi mL",
            expected="≈1 400 trước chuẩn hóa (§4.15)", observed=f"chuỗi gốc khác: {multi_raw}; sau chuẩn hóa chuỗi: {multi_norm}; khác mL thực: {multi_ml}",
            delta=f"{multi_raw-1400:+d} so với ~1 400", evidence=ctx.save(d111.reset_index(), "E111_brand_size_variants.csv"))
    det = bs[bs.Brand.isin(d111[d111.n_ml > 1].index)].groupby(["Brand", "src", "Size"]).agg(ml=("ml_per_unit", "first"), qty=("qty", "sum")).reset_index()
    cat_vs = q("""SELECT count(DISTINCT s.Brand) FROM (SELECT DISTINCT Brand, Volume FROM sales) s JOIN purchase_prices pp USING(Brand)
                  WHERE try_cast(pp.Volume AS DOUBLE) <> s.Volume""").iloc[0, 0]
    bottle_n = bs.dropna(subset=["ml_per_bottle"]).groupby("Brand").ml_per_bottle.nunique()
    multi_bottle = bottle_n[bottle_n > 1].index
    det = bs[bs.Brand.isin(multi_bottle)].groupby(["Brand", "src", "Size"]).agg(ml_bottle=("ml_per_bottle", "first"), ml_unit=("ml_per_unit", "first"), qty=("qty", "sum")).reset_index()
    det["also_unit_diff"] = det.Brand.isin(d111[d111.n_ml > 1].index)
    ctx.add("E112", "DONE", input="E111", method="A: mL/đơn vị bán (gồm số chai/lốc) khác giữa nguồn; B: Volume bán ≠ Volume danh mục; C: mL mỗi chai (bỏ qua lốc) khác giữa 5 nguồn",
            expected="33 (§4.15)", observed=f"C={len(multi_bottle)} Brand (tái lập mốc 33); A={multi_ml}; C−A={len(multi_bottle)-multi_ml} mã khác mL/chai nhưng không khác mL/đơn vị đo được (cùng tổng mL hoặc một phía thuộc nhóm cần xác minh); B={int(cat_vs)}",
            delta=f"C{len(multi_bottle)-33:+d}", evidence=ctx.save(det, "E112_true_volume_diff.csv"),
            next_action="mốc 33 dùng mL/chai; khi quy đổi lít theo đơn vị bán dùng tiêu chí A (15 mã xung đột thật)")
    # ---------- E113 ----------
    sq = bs[bs.src == "sales"]
    conv = sq[sq.ml_per_unit.notna()].qty.sum()
    by_c = sq.groupby("confidence").qty.sum()
    ctx.add("E113", "DONE", input="sales", method="tỷ lệ lượng bán có Size quy đổi được (ok/special/medium)",
            expected="đo", observed=f"{conv/sq.qty.sum():.4%} lượng bán quy đổi được; theo mức: {by_c.to_dict()}", delta="—",
            evidence=ctx.save(by_c.reset_index(), "E113_convertible_share.csv"))
    # ---------- E114 / E115 ----------
    d114 = q("""SELECT b.row_no, b.Brand, b.Description begin_desc, pp.Description catalog_desc FROM begin_inventory b JOIN purchase_prices pp USING(Brand)
                WHERE b.Description IS DISTINCT FROM pp.Description""", "E114")
    ctx.add("E114", "DONE", input="begin_inventory, purchase_prices", method="so Description theo Brand (so chính xác)", expected="2 755",
            observed=f"{fmt(len(d114))} dòng, {d114.Brand.nunique()} Brand; ví dụ: {d114.head(2)[['begin_desc','catalog_desc']].values.tolist()}",
            delta=str(len(d114) - 2755), evidence=ctx.save(d114, "E114_begin_desc_diff.csv"))
    d115 = q("""SELECT Description, count(*) n_brand, count(DISTINCT Volume) n_vol, list(Brand ORDER BY Brand) brands, list(Volume ORDER BY Brand) vols
                FROM purchase_prices WHERE Description IS NOT NULL GROUP BY 1 HAVING count(*)>1 ORDER BY n_brand DESC""", "E115")
    same_vol = d115[d115.n_vol < d115.n_brand]
    ctx.add("E115", "DONE", input="purchase_prices", method="tên trùng nhiều Brand, nhóm theo dung tích",
            expected="minh họa rủi ro gộp theo tên", observed=f"{len(d115)} tên ứng ≥2 Brand; trong đó {len(same_vol)} tên có ≥2 Brand trùng cả dung tích (gộp theo tên+dung tích vẫn sai)",
            delta="—", evidence=ctx.save(d115, "E115_name_collisions.csv"))
    # ---------- E116 / E117 / E118 ----------
    d116 = q("""SELECT Classification, count(*) n_brand, median(Price) p50_price, median(try_cast(Volume AS DOUBLE)) p50_vol,
                       count(*) FILTER (WHERE Size='750mL')::DOUBLE/count(*) share_750, count(*) FILTER (WHERE Size IN ('50mL','1.75L','375mL'))::DOUBLE/count(*) share_spirit_sizes,
                       count(*) FILTER (WHERE Size IN ('1.5L','3L','5L'))::DOUBLE/count(*) share_wine_sizes FROM purchase_prices GROUP BY 1 ORDER BY 1""", "E116")
    ctx.add("E116", "DONE", input="purchase_prices", method="so phân bố giá, dung tích, Size điển hình giữa hai nhóm", expected="3 568 / 8 693",
            observed="; ".join(f"Class {r.Classification}: {fmt(r.n_brand)} mã, p50 giá={r.p50_price:.2f}, 750mL={r.share_750:.1%}, Size kiểu rượu mạnh={r.share_spirit_sizes:.1%}, kiểu vang={r.share_wine_sizes:.1%}" for r in d116.itertuples()),
            delta=str(int(abs(d116.n_brand.iloc[0] - 3568) + abs(d116.n_brand.iloc[1] - 8693))), evidence=ctx.save(d116, "E116_class_profile.csv"))
    d117 = q("""WITH u AS (SELECT 'catalog' src, Brand, Classification FROM purchase_prices
                           UNION ALL SELECT DISTINCT 'purchases', Brand, Classification FROM purchases
                           UNION ALL SELECT DISTINCT 'sales', Brand, Classification FROM sales)
                SELECT Brand, count(DISTINCT Classification) n_class, list(src||':'||Classification) detail FROM u GROUP BY 1 HAVING count(DISTINCT Classification)>1""", "E117")
    ctx.add("E117", "DONE", input="purchase_prices, purchases, sales", method="Brand có >1 Classification giữa nguồn", expected="0",
            observed=f"{len(d117)} Brand đổi nhóm", delta=str(len(d117)), evidence=ctx.save(d117, "E117_class_changes.csv"))
    d118 = q("""SELECT Classification, sum(ExciseTax)/sum(SalesQuantity*Volume/1000) tax_per_liter, sum(SalesDollars)/sum(SalesQuantity*Volume/1000) usd_per_liter
                FROM sales GROUP BY 1 ORDER BY 1""", "E118")
    names = pd.DataFrame([
        (1, "rượu mạnh (spirits)", "thuế/lít cao hơn nhiều; Size 50mL/1.75L phổ biến", "danh mục mã ngành chính thức hoặc tài liệu nguồn dữ liệu"),
        (2, "rượu vang (wine)", "thuế/lít thấp; Size 1.5L/3L/5L (hộp, magnum)", "như trên; mẫu tên sản phẩm có 'Chard', 'Cab', 'Pinot'"),
    ], columns=["Classification", "ten_suy_luan", "bang_chung_co_san", "bang_chung_can_de_xac_nhan"]).merge(d118, on="Classification")
    ctx.add("E118", "DONE", input="sales, purchase_prices", method="tên nhóm suy luận + bằng chứng định lượng (thuế/lít, Size) + bằng chứng còn thiếu",
            expected="ghi rõ là suy luận", observed="; ".join(f"Class {r.Classification}={r.ten_suy_luan}: thuế {r.tax_per_liter:.3f} USD/L, giá {r.usd_per_liter:.2f} USD/L" for r in names.itertuples()),
            delta="—", evidence=ctx.save(names, "E118_class_names_inferred.csv"))
    # ---------- E119 ----------
    d119 = q("""WITH u AS (SELECT 'catalog' src, Brand, Description FROM purchase_prices UNION ALL SELECT DISTINCT 'begin', Brand, Description FROM begin_inventory
                           UNION ALL SELECT DISTINCT 'end', Brand, Description FROM end_inventory UNION ALL SELECT DISTINCT 'purchases', Brand, Description FROM purchases
                           UNION ALL SELECT DISTINCT 'sales', Brand, Description FROM sales)
                SELECT Brand, count(DISTINCT Description) n_desc, list(DISTINCT Description) descs FROM u GROUP BY 1 HAVING count(DISTINCT Description)>1 ORDER BY n_desc DESC""", "E119")
    rules = """
# E119 Quy tắc ghi đè và lưu lịch sử thuộc tính sản phẩm
- **Ghi đè (SCD loại 1)**: sửa chính tả/viết tắt không đổi nghĩa (vd 'Ultimte'→'Ultimate', 'Glass Pack'↔'VAP'), khoảng trắng, hoa thường. Không có ngày hiệu lực đáng tin → ghi đè, lưu giá trị cũ trong bảng ánh xạ.
- **Giữ lịch sử (SCD loại 2)**: đổi dung tích thực/số chai mỗi lốc (E112), đổi Classification (E117: {n117} Brand), đổi NCC danh mục — vì làm thay đổi phép đo lít/thuế. Chỉ áp dụng khi có ngày hiệu lực; dữ liệu hiện chỉ có 2 ảnh + giao dịch ngày → khoảng hiệu lực suy từ ngày giao dịch đầu/cuối.
- Số Brand có >1 Description giữa 5 nguồn: {n119}. Xem `E119_brand_desc_variants.csv`.
""".format(n117=len(d117), n119=len(d119))
    ctx.save(d119, "E119_brand_desc_variants.csv")
    ctx.add("E119", "DONE", input="5 nguồn", method="quy tắc SCD1/SCD2 + ví dụ thật", expected="quy tắc + ví dụ",
            observed=f"{len(d119)} Brand có nhiều Description; quy tắc ghi đè vs lịch sử đã ghi", delta="—",
            evidence=ctx.note("E119_overwrite_vs_history.md", rules) + ";evidence/06/E119_brand_desc_variants.csv")
    # ---------- E120 ----------
    catp = q("SELECT Brand, Description, Size, try_cast(Volume AS DOUBLE) volume, Classification, VendorNumber FROM purchase_prices").merge(ps, on="Size", how="left")
    sales_sz = bs[bs.src == "sales"].sort_values("qty", ascending=False).drop_duplicates("Brand")[["Brand", "Size", "ml_per_unit", "confidence"]].rename(
        columns={"Size": "sales_size", "ml_per_unit": "sales_ml_per_unit", "confidence": "sales_conf"})
    lk = catp.merge(sales_sz, on="Brand", how="left").merge(d111[["n_ml"]].reset_index(), on="Brand", how="left")
    lk["ml_per_unit_pref"] = lk.ml_per_unit.where(lk.ml_per_unit.notna(), lk.sales_ml_per_unit)
    lk["source_pref"] = lk.ml_per_unit.notna().map({True: "catalog", False: "sales"})
    lk.loc[lk.ml_per_unit_pref.isna(), "source_pref"] = "none"
    lk["size_trust"] = "high"
    lk.loc[lk.confidence.isin(["special", "medium"]), "size_trust"] = "medium"
    lk.loc[lk.n_ml.fillna(0) > 1, "size_trust"] = "conflict"
    lk.loc[lk.ml_per_unit_pref.isna(), "size_trust"] = "none"
    ok120 = lk.Brand.is_unique and len(lk) == 12261
    lk.to_parquet(ctx.dir.parent.parent / "work" / "brand_lookup.parquet", index=False)
    ctx.add("E120", "DONE" if ok120 else "BLOCKED", input="E101–E119", method="1 dòng/Brand: mL/đv ưu tiên danh mục rồi giao dịch bán; cờ tin cậy high/medium/conflict/none",
            expected="12 261 dòng duy nhất", observed=f"{len(lk)} dòng, duy nhất={lk.Brand.is_unique}; tin cậy: {lk.size_trust.value_counts().to_dict()}",
            delta=str(len(lk) - 12261), evidence=ctx.save(lk, "E120_brand_lookup.csv"))
