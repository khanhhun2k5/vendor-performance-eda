"""Dựng dữ liệu cho dashboard OLAP tương tác (outputs/dashboard/olap/index.html).

Mô hình theo Kimball, The Data Warehouse Toolkit (3rd ed., 2013):
  * 4 quy trình nghiệp vụ trong ma trận bus (ch.4 tr.125–131), mỗi quy trình một fact table:
      - F_SALES   transaction fact  (đã cuộn lên tháng)   grain: Tháng × Cửa hàng × NCC × Nhóm hàng × Phân khúc giá
      - F_RECEIPT transaction fact  (ngày nhận → tháng)   grain: như trên
      - F_INV     periodic snapshot (2 ảnh: 01/01, 31/12) grain: Ảnh × Cửa hàng × NCC × Nhóm hàng × Phân khúc giá
      - F_PO      accumulating snapshot                   grain: 1 dòng / đơn mua (PO), 5 mốc ngày (role-playing date)
  * Các chiều dùng chung (conformed): Thời gian, Cửa hàng, Nhà cung cấp, Sản phẩm (thu gọn — shrunken
    về Nhóm hàng × Phân khúc giá vì grain Brand × Cửa hàng × Tháng quá lớn cho trình duyệt).
  * Cube tổng hợp (aggregate fact tables, ch.2 tr.45) cho aggregate navigation.

Chạy:  python outputs/dashboard/olap/build_cube.py      (≈ 15 giây, đọc data/raw/*.csv bằng DuckDB)
Ghi:   outputs/dashboard/olap/data.js
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "processed" / "analytics.db"
OUT = Path(__file__).with_name("data.js")

BANDS = ["1. < $10", "2. $10–20", "3. $20–50", "4. $50–100", "5. ≥ $100"]


def b64(arr: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(arr).tobytes()).decode("ascii")


def encode(df, cols: dict[str, str]) -> dict:
    """Bảng cột → {n, cols:{tên:[kiểu, base64]}}. Kiểu: u8 | u16 | i32 (tiền lưu bằng cent)."""
    out = {"n": int(len(df)), "cols": {}}
    for name, typ in cols.items():
        dt = {"u8": np.uint8, "u16": np.uint16, "i32": np.int32}[typ]
        v = df[name].to_numpy()
        # chặn lỗi âm thầm: NaN ép kiểu thành 0, giá trị ngoài khoảng bị cắt bit
        assert not df[name].isna().any(), f"{name}: có giá trị NULL/NaN"
        if typ == "u8":
            assert v.min() >= 0 and v.max() <= 255, f"{name}: ngoài khoảng u8 (0–255)"
        if typ == "u16":
            assert v.min() >= 0 and v.max() < 2**16, f"{name}: ngoài khoảng u16"
        if typ == "i32":
            assert np.abs(v).max() < 2**31, name
        out["cols"][name] = [typ, b64(v.astype(dt))]
    return out


def main() -> None:
    import pandas as pd
    import sqlite3

    lite = sqlite3.connect(DB)
    con = duckdb.connect()
    for t in ("dim_vendor", "mart_vendor", "dim_store", "dim_product", "mart_po", "dq_calendar", "dq_checks", "dq_consistency", "build_info"):
        con.register(f"_{t}", pd.read_sql(f"SELECT * FROM {t}", lite))
        con.execute(f"CREATE SCHEMA IF NOT EXISTS a; CREATE TABLE a.{t} AS SELECT * FROM _{t}")

    # ------------------------------------------------------------------ chiều
    vendors = con.execute("""SELECT v.VendorNumber, trim(v.VendorName), coalesce(m.sales_dollars, 0), coalesce(m.cum_sales_share_pct, 100)
        FROM a.dim_vendor v LEFT JOIN a.mart_vendor m USING (VendorNumber) ORDER BY 3 DESC, 1""").fetchall()
    vidx = {r[0]: i for i, r in enumerate(vendors)}
    assert len(vendors) < 255, "Số NCC phải < 255 (mã 255 dành cho NCC không rõ, khóa ghép cơ số 256)"
    # Phân hạng ABC theo doanh thu lũy kế (thuộc tính dẫn xuất của chiều NCC → cấp trên của hierarchy NCC)
    prev = 0.0
    abc = []
    for r in vendors:
        abc.append(0 if prev < 80 else 1 if prev < 95 else 2)
        prev = r[3]
    stores = con.execute("SELECT Store, City FROM a.dim_store ORDER BY Store").fetchall()
    sidx = {r[0]: i for i, r in enumerate(stores)}
    assert len(stores) <= 256 and len({r[1] for r in stores}) <= 256, "Số cửa hàng/thành phố vượt 256"
    con.execute("CREATE TEMP TABLE prod AS SELECT Brand, VendorNumber, Classification, PriceBand FROM a.dim_product")

    vmap = "CASE " + " ".join(f"WHEN {k} THEN {v}" for k, v in vidx.items()) + " END"
    smap = "CASE " + " ".join(f"WHEN {k} THEN {v}" for k, v in sidx.items()) + " END"
    bmap = "CASE p.PriceBand " + " ".join(f"WHEN '{b}' THEN {i}" for i, b in enumerate(BANDS)) + " ELSE 2 END"

    # ------------------------------------------------------------------ F_SALES (atomic cuộn tháng)
    sales = con.execute(f"""SELECT month(SalesDate)::INT m, {smap.replace('WHEN', 'WHEN').replace('CASE', 'CASE s.Store')} s,
            {vmap.replace('CASE', 'CASE s.VendorNo')} v, s.Classification::INT c, {bmap} b,
            sum(SalesQuantity)::BIGINT q, round(sum(SalesDollars) * 100)::BIGINT d, round(sum(ExciseTax) * 100)::BIGINT x,
            count(*) FILTER (WHERE p.Brand IS NULL) nob
        FROM read_csv_auto('{(RAW / 'sales.csv').as_posix()}') s LEFT JOIN prod p USING (Brand)
        GROUP BY ALL ORDER BY 1,2,3,4,5""").df()
    # ------------------------------------------------------------------ F_RECEIPT
    recv = con.execute(f"""SELECT month(ReceivingDate)::INT m, {smap.replace('CASE', 'CASE r.Store')} s,
            {vmap.replace('CASE', 'CASE r.VendorNumber')} v, r.Classification::INT c, {bmap} b,
            sum(Quantity)::BIGINT q, round(sum(Dollars) * 100)::BIGINT d,
            count(*) FILTER (WHERE p.Brand IS NULL) nob
        FROM read_csv_auto('{(RAW / 'purchases.csv').as_posix()}') r LEFT JOIN prod p USING (Brand)
        GROUP BY ALL ORDER BY 1,2,3,4,5""").df()
    # ------------------------------------------------------------------ F_SALES_DAY (grain ngày, cho phân tích chuỗi thời gian)
    # Atomic Ngày × CH × NCC × Nhóm hàng quá lớn (1,6 tr dòng) → chỉ lưu 2 cube tổng hợp (aggregate fact, ch.2 tr.45).
    # d = số thứ tự ngày trong năm 2024 (0 = 01/01). Ngày cả chuỗi không bán không có dòng nào (khác ngày bán = 0).
    day_v = con.execute(f"""SELECT (dayofyear(SalesDate) - 1)::INT d, {vmap.replace('CASE', 'CASE s.VendorNo')} v, s.Classification::INT c,
            sum(SalesQuantity)::BIGINT q, round(sum(SalesDollars) * 100)::BIGINT y
        FROM read_csv_auto('{(RAW / 'sales.csv').as_posix()}') s GROUP BY ALL ORDER BY 1,2,3""").df()
    day_s = con.execute(f"""SELECT (dayofyear(SalesDate) - 1)::INT d, {smap.replace('CASE', 'CASE s.Store')} s, s.Classification::INT c,
            sum(SalesQuantity)::BIGINT q, round(sum(SalesDollars) * 100)::BIGINT y
        FROM read_csv_auto('{(RAW / 'sales.csv').as_posix()}') s GROUP BY ALL ORDER BY 1,2,3""").df()
    for name, df in (("day_v", day_v), ("day_s", day_s)):
        assert df.notna().all().all(), f"{name}: có Store/Vendor không có trong chiều"
    # sản phẩm không có trong dim_product sẽ bị dồn vào phân khúc mặc định (ELSE 2) → không cho phép ở bán/nhận
    for name, df in (("sales", sales), ("recv", recv)):
        assert df.pop("nob").sum() == 0, f"{name}: có dòng Brand không có trong dim_product"
        assert df[["s", "v"]].notna().all().all(), f"{name}: có Store/Vendor không có trong chiều"
    # ------------------------------------------------------------------ F_INV (periodic snapshot, semi-additive)
    inv_parts = []
    for t, f in ((0, "begin_inventory.csv"), (1, "end_inventory.csv")):
        inv_parts.append(con.execute(f"""SELECT {t} t, {smap.replace('CASE', 'CASE i.Store')} s,
                coalesce({vmap.replace('CASE', 'CASE p.VendorNumber')}, 255) v, coalesce(p.Classification, 1)::INT c, {bmap} b,
                sum(onHand)::BIGINT q, round(sum(onHand * Price) * 100)::BIGINT d
            FROM read_csv_auto('{(RAW / f).as_posix()}') i LEFT JOIN prod p USING (Brand)
            GROUP BY ALL""").df())
    inv = pd.concat(inv_parts).sort_values(["t", "s", "v", "c", "b"])

    def agg(df, keys, meas):
        return df.groupby(keys, as_index=False)[meas].sum()

    cube_cols = {"m": "u8", "s": "u8", "v": "u8", "c": "u8", "b": "u8", "q": "i32", "d": "i32", "x": "i32"}

    def pack(df, keys, meas):
        return encode(df, {k: cube_cols[k] for k in keys + meas})

    facts = {}
    for name, df, meas in (("sales", sales, ["q", "d", "x"]), ("recv", recv, ["q", "d"])):
        facts[name] = {
            "atomic": dict(dims=["m", "s", "v", "c", "b"], **pack(df, ["m", "s", "v", "c", "b"], meas)),
            "aggs": [
                dict(name=f"AGG_{name.upper()}_THÁNG×NCC×SP", dims=["m", "v", "c", "b"], **pack(agg(df, ["m", "v", "c", "b"], meas), ["m", "v", "c", "b"], meas)),
                dict(name=f"AGG_{name.upper()}_THÁNG×CH×SP", dims=["m", "s", "c", "b"], **pack(agg(df, ["m", "s", "c", "b"], meas), ["m", "s", "c", "b"], meas)),
                dict(name=f"AGG_{name.upper()}_NCC×CH×SP", dims=["v", "s", "c", "b"], **pack(agg(df, ["v", "s", "c", "b"], meas), ["v", "s", "c", "b"], meas)),
            ],
        }
    day_cols = {"d": "u16", "v": "u8", "s": "u8", "c": "u8", "q": "i32", "y": "i32"}
    facts["sday"] = {"aggs": [
        dict(name="AGG_SALES_NGÀY×NCC×NHÓM", dims=["d", "v", "c"], **encode(day_v, {k: day_cols[k] for k in ["d", "v", "c", "q", "y"]})),
        dict(name="AGG_SALES_NGÀY×CH×NHÓM", dims=["d", "s", "c"], **encode(day_s, {k: day_cols[k] for k in ["d", "s", "c", "q", "y"]})),
    ]}
    facts["inv"] = {"atomic": dict(dims=["t", "s", "v", "c", "b"], **encode(inv, {"t": "u8", "s": "u8", "v": "u8", "c": "u8", "b": "u8", "q": "i32", "d": "i32"})), "aggs": []}

    # ------------------------------------------------------------------ F_PO (accumulating snapshot)
    po = con.execute("""SELECT PONumber, VendorNumber, PODate, FirstReceivingDate, LastReceivingDate, InvoiceDate, PayDate,
            lead_days, lead_days_first, pay_days, invoice_lag_days, line_qty, line_dollars, Freight, n_stores, n_brands,
            match_type, is_approved FROM a.mart_po ORDER BY PONumber""").fetchall()
    po_rows = []
    for r in po:
        po_rows.append([r[0], vidx[r[1]], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11],
                        round(r[12], 2), round(r[13], 2), r[14], r[15], 0 if r[16].startswith("khớp") else 1, int(r[17] or 0)])

    # ------------------------------------------------------------------ phụ trợ: lịch ngày & kiểm tra chất lượng
    cal = con.execute("""SELECT day, has_sales::INT, has_receiving::INT, round(coalesce(sales_dollars,0)) FROM a.dq_calendar
        WHERE day LIKE '2024%' ORDER BY day""").fetchall()
    dq = con.execute("SELECT check_name, table_name, n_affected, n_total, action FROM a.dq_checks").fetchall()
    dqc = con.execute("SELECT check_group, check_name, severity, n_affected, n_total, note FROM a.dq_consistency").fetchall()
    built = con.execute("SELECT built_at FROM a.build_info").fetchone()[0]

    data = {
        "built_at": built,
        "dim": {
            "vendor": [[r[0], r[1]] for r in vendors], "vendor_abc": abc,
            "store": [[r[0], r[1]] for r in stores], "band": BANDS,
        },
        "facts": facts, "po": po_rows, "calendar": cal,
        "dq": [list(r) for r in dq], "dqc": [list(r) for r in dqc],
        "check": {  # tổng kiểm soát để app tự kiểm tra khi nạp
            "sales_d": int(sales["d"].sum()), "recv_d": int(recv["d"].sum()),
            "sday_v": int(day_v["y"].sum()), "sday_s": int(day_s["y"].sum()),
            "inv0_q": int(inv[inv.t == 0]["q"].sum()), "inv1_q": int(inv[inv.t == 1]["q"].sum()), "po_n": len(po_rows),
        },
    }
    OUT.write_text("window.VPA_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    assert data["check"]["sday_v"] == data["check"]["sday_s"] == data["check"]["sales_d"], "cube ngày lệch tổng doanh thu"
    print(f"sales {len(sales):,} dòng · ngày×NCC {len(day_v):,} · ngày×CH {len(day_s):,} · recv {len(recv):,} · inv {len(inv):,} · PO {len(po_rows):,}")
    print(f"Tổng kiểm soát: DT {data['check']['sales_d']/1e8:,.2f} tr USD · tiền mua {data['check']['recv_d']/1e8:,.2f} tr USD · "
          f"tồn đầu {data['check']['inv0_q']:,} · tồn cuối {data['check']['inv1_q']:,}")
    print(f"Đã ghi {OUT.relative_to(ROOT)} ({OUT.stat().st_size/1e6:.1f} MB)")


if __name__ == "__main__":
    main()
