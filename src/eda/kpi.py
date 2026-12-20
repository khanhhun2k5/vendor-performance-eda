"""Chỉ số đo lường của doanh nghiệp và độ nhạy của chỉ số theo phía ghi số PO.

Chạy ``python -m eda.kpi`` (PYTHONPATH=src) để ghi bảng vào report/table và số liệu cho sơ đồ TikZ vào
``docs/Tái cấu trúc hệ thống/hinh/so_lieu.tex``. Giá vốn là giá mua trong danh mục nên các chỉ số theo giá vốn là ước tính.
"""
from __future__ import annotations

import math

import duckdb
import pandas as pd
from scipy.stats import hypergeom

from .style import ROOT, TAB, vn

OUT = ROOT / "docs" / "Tái cấu trúc hệ thống" / "hinh" / "so_lieu.tex"
PARTIAL_STORES = (46, 81)          # 46 bán đến 28/07, 81 bán từ 30/08: không đủ 12 tháng
DAYS = 366


def zero_error_sample(population: int, rate: float, alpha: float = 0.05) -> int:
    """Cỡ mẫu nhỏ nhất để, khi không gặp ngoại lệ nào, bác bỏ được tỷ lệ ngoại lệ từ ``rate`` trở lên."""
    bad = math.ceil(population * rate)
    return next(n for n in range(1, population + 1) if hypergeom.pmf(0, population, bad, n) <= alpha)


def connect() -> duckdb.DuckDBPyConnection:
    c = duckdb.connect()
    c.sql("LOAD sqlite")
    for name, path in (("w", "processed/warehouse.db"), ("g", "interim/staging.db")):
        c.sql(f"ATTACH '{(ROOT / 'data' / path).as_posix()}' AS {name} (TYPE sqlite, READ_ONLY)")
    if c.sql("SELECT staging_run_id FROM w.etl_run").fetchall() != c.sql("SELECT run_id FROM g.etl_run").fetchall():
        raise RuntimeError("warehouse.db không được dựng từ staging.db hiện có: chạy lại bước dựng kho")
    return c


def business(c) -> dict[str, float]:
    """Các con số gốc và chỉ số cấp chuỗi năm 2024; tiền tính bằng USD."""
    s = c.sql(f"""SELECT classification_code AS cls, store_number IN {PARTIAL_STORES} AS partial, sum(f.quantity)::DOUBLE AS qty,
            sum(sales_cents)::DOUBLE / 100 AS sales, sum(f.quantity * nullif(purchase_price_cents, 0))::DOUBLE / 100 AS cost,
            sum(sales_cents) FILTER (coalesce(purchase_price_cents, 0) > 0)::DOUBLE / 100 AS costed_sales
        FROM w.fact_sales_daily f JOIN w.dim_store USING (store_key) JOIN w.dim_product USING (product_key) GROUP BY ALL""").df()
    full = s[~s["partial"]].set_index("cls")
    inv = c.sql("""SELECT snapshot_type AS t, sum(on_hand)::DOUBLE AS qty, sum(on_hand * nullif(purchase_price_cents, 0))::DOUBLE / 100 AS cost,
            avg((on_hand = 0)::INT) AS empty FROM w.fact_inventory_snapshot JOIN w.dim_product USING (product_key) GROUP BY 1""").df().set_index("t")
    buy, received = c.sql("SELECT sum(amount_cents)::DOUBLE / 100, sum(quantity)::DOUBLE FROM w.fact_purchase_receipt").fetchall()[0]
    freight, billed, approved = c.sql("""SELECT sum(freight_cents)::DOUBLE / 100, sum(amount_cents)::DOUBLE / 100, avg(has_approval)
        FROM w.fact_ap_invoice""").fetchall()[0]
    k = {"sales": s["sales"].sum(), "units": s["qty"].sum(), "cost": s["cost"].sum(), "buy": buy, "received": received, "freight": freight,
         "partial_sales": s.loc[s["partial"], "sales"].sum(), "partial_units": s.loc[s["partial"], "qty"].sum(),
         "begin_qty": inv.loc["BEGIN", "qty"], "end_qty": inv.loc["END", "qty"], "begin_cost": inv.loc["BEGIN", "cost"],
         "end_cost": inv.loc["END", "cost"], "empty": inv.loc["END", "empty"], "approved": approved, "freight_rate": freight / billed}
    for cls in ("1", "2"):
        k |= {f"sales{cls}": full.loc[cls, "sales"], f"units{cls}": full.loc[cls, "qty"],
              f"asp{cls}": full.loc[cls, "sales"] / full.loc[cls, "qty"]}
    k["partial_asp"] = k["partial_sales"] / k["partial_units"]
    k["asp"] = k["sales"] / k["units"]
    k["costed_sales"] = s["costed_sales"].sum()
    k["margin"] = k["costed_sales"] - k["cost"]
    k["margin_rate"] = k["margin"] / k["costed_sales"]
    k["avg_cost"] = (k["begin_cost"] + k["end_cost"]) / 2
    k["turnover"] = k["cost"] / k["avg_cost"]
    k["dio"] = DAYS / k["turnover"]
    k["gmroi"] = k["margin"] / k["avg_cost"]
    k["sell_through"] = k["units"] / (k["begin_qty"] + received)
    return k


def po_pairs(c) -> pd.DataFrame:
    """Mỗi cặp PO và hóa đơn một dòng, đủ ba ngày của hai phía; ``conflict`` là lệch số PO hoặc ít nhất một ngày."""
    d = c.sql("""SELECT p.vendor_number AS vendor, p.po_number <> i.invoice_po_number AS conflict, p.last_receipt_date::DATE AS last, p.order_date::DATE AS order_po, o.full_date::DATE AS order_inv,
            h.invoice_po, h.pay_po, n.full_date::DATE AS invoice_inv, y.full_date::DATE AS pay_inv
        FROM w.fact_ap_invoice i JOIN w.dim_po p USING (po_key) JOIN w.dim_date o ON o.date_key = i.order_date_key
        JOIN w.dim_date n ON n.date_key = i.invoice_date_key JOIN w.dim_date y ON y.date_key = i.pay_date_key
        JOIN (SELECT po_number, min(invoice_date)::DATE AS invoice_po, min(pay_date)::DATE AS pay_po FROM g.purchases GROUP BY 1) h
          ON h.po_number = p.po_number""").df()
    for part in ("order", "invoice", "pay"):
        d["conflict"] |= d[f"{part}_po"] != d[f"{part}_inv"]
    return d


def po_sensitivity(d: pd.DataFrame) -> pd.DataFrame:
    """Tính chỉ số bằng ngày của từng phía rồi so ở cấp chuỗi, nhóm tranh chấp, PO, NCC và tháng, NCC."""
    rows = []
    for name, end, start in (("Thời gian nhận đủ hàng", "last", "order"), ("Số ngày trả tiền", "pay", "invoice"),
                             ("Từ nhận cuối đến hóa đơn", "invoice", "last")):
        v = pd.DataFrame({k: (d[end if end == "last" else f"{end}_{k}"] - d[start if start == "last" else f"{start}_{k}"]).dt.days
                          for k in ("po", "inv")})
        gap = {"PO": (v["po"] - v["inv"]).abs()}
        for level, keys in (("NCC và tháng", [d["vendor"], d["last"].dt.to_period("M")]), ("NCC", [d["vendor"]])):
            g = v.groupby(keys).mean()
            gap[level] = (g["po"] - g["inv"]).abs()
        rows.append((name, v["po"].mean(), v["inv"].mean(), *v[d["conflict"]].mean(), *(x for g in gap.values() for x in (int(g.gt(1).sum()), len(g), g.max()))))
    return pd.DataFrame(rows, columns=["Chỉ số (ngày)", "Bình quân theo phía nhận hàng", "Bình quân theo phía hóa đơn",
                                       "Nhóm tranh chấp, phía nhận hàng", "Nhóm tranh chấp, phía hóa đơn"]
                        + [f"{lv}: {t}" for lv in ("PO", "NCC và tháng", "NCC") for t in ("số lệch trên 1 ngày", "tổng số", "lệch lớn nhất")])


def daily_balance(c) -> tuple[int, int]:
    """Số cặp cửa hàng và SKU, và số cặp có tồn âm vào cuối một ngày khi dựng lại tồn từ tồn đầu, nhận và bán."""
    return c.sql("""WITH m AS (
            SELECT store_key, product_key, 0 AS day, on_hand AS q FROM w.fact_inventory_snapshot WHERE snapshot_type = 'BEGIN'
            UNION ALL SELECT store_key, product_key, receipt_date_key, quantity FROM w.fact_purchase_receipt
            UNION ALL SELECT store_key, product_key, date_key, -quantity FROM w.fact_sales_daily),
        n AS (SELECT store_key, product_key, day, sum(q) AS q FROM m GROUP BY ALL),
        b AS (SELECT store_key, product_key, sum(q) OVER (PARTITION BY store_key, product_key ORDER BY day) AS bal FROM n)
        SELECT count(*), count(*) FILTER (low < 0) FROM (SELECT min(bal) AS low FROM b GROUP BY store_key, product_key)""").fetchall()[0]


def month_end_cost(c) -> float:
    """Tồn bình quân theo giá vốn (USD) trên 13 mốc: tồn đầu năm và 12 cuối tháng dựng từ nhận và bán."""
    return c.sql("""WITH m AS (
            SELECT product_key, 0 AS mon, on_hand AS q FROM w.fact_inventory_snapshot WHERE snapshot_type = 'BEGIN'
            UNION ALL SELECT product_key, receipt_date_key // 100 % 100, quantity FROM w.fact_purchase_receipt
            UNION ALL SELECT product_key, date_key // 100 % 100, -quantity FROM w.fact_sales_daily),
        s AS (SELECT mon, sum(q * purchase_price_cents)::DOUBLE / 100 AS v FROM m JOIN w.dim_product USING (product_key) GROUP BY 1)
        SELECT avg(v) FROM (SELECT sum(v) OVER (ORDER BY mon) AS v FROM s)""").fetchall()[0][0]


def main() -> None:
    c = connect()
    k, d, (pairs, negative), avg13 = business(c), po_pairs(c), daily_balance(c), month_end_cost(c)
    po, conflicts = po_sensitivity(d), int(d["conflict"].sum())
    po.to_csv(TAB / "5_2_do_nhay_chi_so_theo_phia_po.csv", index=False, encoding="utf-8-sig")
    m = 1e6
    shown = {"DoanhThu": vn(k["sales"] / m, 1), "LuongBan": vn(k["units"] / m, 2), "GiaBQ": vn(k["asp"], 2),
             "DoanhThuMot": vn(k["sales1"] / m, 1), "LuongMot": vn(k["units1"] / m, 2), "GiaMot": vn(k["asp1"], 2),
             "DoanhThuHai": vn(k["sales2"] / m, 1), "LuongHai": vn(k["units2"] / m, 2), "GiaHai": vn(k["asp2"], 2),
             "DoanhThuLe": vn(k["partial_sales"] / m, 1), "LuongLe": vn(k["partial_units"] / m, 2), "GiaLe": vn(k["partial_asp"], 2),
             "DoanhThuCoVon": vn(k["costed_sales"] / m, 1), "GiaVon": vn(k["cost"] / m, 1), "LaiGop": vn(k["margin"] / m, 1), "BienGop": vn(k["margin_rate"] * 100, 1),
             "TonDau": vn(k["begin_cost"] / m, 1), "TonCuoi": vn(k["end_cost"] / m, 1), "TonBQ": vn(k["avg_cost"] / m, 1),
             "VongQuay": vn(k["turnover"], 2), "NgayTon": vn(k["dio"], 0),
             "TonBQThang": vn(avg13 / m, 1), "VongQuayThang": vn(k["cost"] / avg13, 2), "GMROIThang": vn(k["margin"] / avg13, 2),
             "GMROI": vn(k["gmroi"], 2),
             "TieuThu": vn(k["sell_through"] * 100, 1), "HetTon": vn(k["empty"] * 100, 1), "TienNhap": vn(k["buy"] / m, 1),
             "Cuoc": vn(k["freight"] / m, 2), "TyLeCuoc": vn(k["freight_rate"] * 100, 2), "CoDuyet": vn(k["approved"] * 100, 1),
             "NgayNhan": vn(po.iloc[0, 1], 1), "NgayTra": vn(po.iloc[1, 2], 1),
             "MauXacNhan": str(zero_error_sample(conflicts, 0.05))}
    names = {"DoanhThu": "Doanh thu (triệu USD)", "LuongBan": "Lượng bán (triệu đơn vị)", "GiaBQ": "Giá bán bình quân (USD)",
             "GiaVon": "Giá vốn ước tính (triệu USD)", "LaiGop": "Lãi gộp ước tính (triệu USD)", "BienGop": "Biên gộp ước tính (%)",
             "TonBQ": "Tồn bình quân hai mốc theo giá vốn (triệu USD)", "VongQuay": "Vòng quay tồn kho ước tính (lần/năm)",
             "NgayTon": "Số ngày tồn kho ước tính", "GMROI": "GMROI ước tính (USD lãi gộp trên 1 USD tồn)",
             "TonBQThang": "Tồn bình quân 13 mốc tháng theo giá vốn (triệu USD)", "VongQuayThang": "Vòng quay tồn kho ước tính, 13 mốc tháng (lần/năm)",
             "GMROIThang": "GMROI ước tính, 13 mốc tháng (USD lãi gộp trên 1 USD tồn)",
             "TieuThu": "Tỷ lệ tiêu thụ (%)",
             "HetTon": "Cặp cửa hàng và SKU hết tồn cuối kỳ (%)", "TienNhap": "Giá trị nhận hàng (triệu USD)",
             "Cuoc": "Cước nhập (triệu USD)", "TyLeCuoc": "Tỷ lệ cước trên tiền hàng (%)", "CoDuyet": "Hóa đơn có thông tin phê duyệt (%)",
             "NgayNhan": "Thời gian nhận đủ hàng (ngày)", "NgayTra": "Số ngày trả tiền (ngày)"}
    pd.DataFrame([(n, shown[v]) for v, n in names.items()], columns=["Chỉ số", "Giá trị 2024"]).to_csv(
        TAB / "5_1_chi_so_doanh_nghiep.csv", index=False, encoding="utf-8-sig")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("% Sinh bởi python -m eda.kpi, không sửa tay.\n" + "".join(f"\\newcommand{{\\s{v}}}{{{x}}}\n" for v, x in shown.items()),
                   encoding="utf-8")
    print(pd.Series(shown).to_string(), po.T.to_string(), f"tranh chấp {conflicts}, cặp {pairs}, từng âm {negative}", sep="\n\n")


if __name__ == "__main__":
    main()
