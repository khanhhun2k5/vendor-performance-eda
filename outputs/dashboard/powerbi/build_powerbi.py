"""Sinh dự án Power BI (PBIP) chỉnh sửa được cho Vendor Performance Analysis 2024.

    python outputs/dashboard/powerbi/build_powerbi.py            # dữ liệu + mô hình + report
    python outputs/dashboard/powerbi/build_powerbi.py --no-data  # chỉ sinh lại mô hình + report

Kết quả (mở VPA_Dashboard.pbip bằng Power BI Desktop, bấm Refresh lần đầu):
    data/*.parquet                    bảng chiều và bảng fact (mô hình sao Kimball)
    VPA_Dashboard.SemanticModel/      mô hình ngữ nghĩa dạng TMDL: quan hệ, hierarchy, measure DAX, field parameter
    VPA_Dashboard.Report/             report dạng PBIR: 5 trang, slicer, matrix, biểu đồ
    themes/VPA_sang.json, VPA_toi.json  theme sáng/tối (View ▸ Themes ▸ Browse for themes)

Mọi tên bảng, cột, measure đều bằng tiếng Việt; dữ liệu lấy từ data/raw/*.csv và data/processed/analytics.db.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sqlite3
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RESOURCES = OUT
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "processed" / "analytics.db"
DATA = OUT / "data"
NAME = "VPA_Dashboard"
SM = OUT / f"{NAME}.SemanticModel"
RP = OUT / f"{NAME}.Report"
NS = uuid.UUID("6f3c7f0e-4f5b-4b8e-9a52-0d1b2c3d4e5f")
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
VIS_SCHEMA = f"{SCHEMA}/item/report/definition/visualContainer/2.9.0/schema.json"

BANDS = ["1. < $10", "2. $10–20", "3. $20–50", "4. $50–100", "5. ≥ $100"]
C = dict(purchase="#0F4D92", sales="#E07B39", profit="#42949E", wine="#9A4D8E", spirits="#3775BA",
         good="#2E8B57", warn="#C99A06", bad="#B64342", ink="#1F2933", muted="#66707D", line="#E4E8EE",
         nav="#0F2B4C", page="#F4F6F9")


def tag(*parts: str) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def wjson(path: Path, obj) -> None:
    write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


# =====================================================================================
# 1. DỮ LIỆU: mô hình sao, xuất Parquet
# =====================================================================================
def export_data() -> dict:
    import duckdb
    import pandas as pd

    DATA.mkdir(parents=True, exist_ok=True)
    lite = sqlite3.connect(DB)
    con = duckdb.connect()
    for t in ("dim_vendor", "mart_vendor", "dim_store", "dim_product", "mart_po", "dq_consistency"):
        con.register(f"_{t}", pd.read_sql(f"SELECT * FROM {t}", lite))
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM _{t}")

    def copy(sql: str, name: str) -> int:
        path = (DATA / f"{name}.parquet").as_posix()
        con.execute(f"COPY ({sql}) TO '{path}' (FORMAT PARQUET, COMPRESSION ZSTD)").fetchall()
        return con.execute(f"SELECT count(*) FROM '{path}'").fetchall()[0][0]

    n = {}
    # ---------------- chiều Lịch (role-playing: ngày bán/nhận theo tháng, 4 mốc ngày của PO)
    cal = pd.DataFrame({"Ngày": pd.date_range("2023-12-01", "2025-02-28", freq="D")})
    cal["Năm"] = cal["Ngày"].dt.year
    cal["Số tháng"] = cal["Ngày"].dt.month
    cal["Khóa tháng"] = cal["Năm"] * 100 + cal["Số tháng"]
    cal["Tháng"] = cal["Ngày"].dt.strftime("%m/%Y")
    cal["Khóa quý"] = cal["Năm"] * 10 + (cal["Số tháng"] + 2) // 3
    cal["Quý"] = "Q" + ((cal["Số tháng"] + 2) // 3).astype(str) + "/" + cal["Năm"].astype(str)
    cal["Ngày"] = cal["Ngày"].dt.date
    con.register("_cal", cal)
    n["Lịch"] = copy("SELECT * FROM _cal", "dim_lich")

    # ---------------- chiều Nhà cung cấp (+ nhóm ABC theo doanh thu lũy kế: shrunken rollup)
    vend = con.execute("""SELECT v.VendorNumber, trim(v.VendorName) n, coalesce(m.sales_dollars, 0) s, coalesce(m.cum_sales_share_pct, 100) c
        FROM dim_vendor v LEFT JOIN mart_vendor m USING (VendorNumber) ORDER BY 3 DESC, 1""").fetchall()
    rows, prev = [], 0.0
    for rank, (vn, name, _, cum) in enumerate(vend, 1):
        grp = "A · 80% doanh thu" if prev < 80 else "B · 15% tiếp theo" if prev < 95 else "C · 5% còn lại"
        rows.append((vn, name, grp, rank))
        prev = cum
    rows.append((-1, "(Không rõ NCC)", "C · 5% còn lại", 999))
    con.register("_vend", pd.DataFrame(rows, columns=["Mã NCC", "Nhà cung cấp", "Nhóm NCC", "Hạng doanh thu"]))
    n["Nhà cung cấp"] = copy("SELECT * FROM _vend", "dim_ncc")

    # ---------------- chiều Cửa hàng
    n["Cửa hàng"] = copy("""SELECT Store::BIGINT "Mã cửa hàng", 'CH ' || lpad(Store::VARCHAR, 2, '0') "Cửa hàng", trim(City) "Thành phố"
        FROM dim_store ORDER BY Store""", "dim_cua_hang")

    # ---------------- chiều Sản phẩm (Brand) + thương hiệu chỉ xuất hiện trong fact
    con.execute(f"""CREATE TABLE prod AS SELECT Brand::BIGINT "Mã SP", trim(Description) || ' · ' || coalesce(Size, '') || ' #' || Brand "Sản phẩm",
            ClassName "Nhóm hàng", substr(PriceBand, 4) "Phân khúc giá", substr(PriceBand, 1, 1)::INT "Thứ tự phân khúc",
            RetailPrice "Giá bán lẻ", PurchasePrice "Giá mua", VendorNumber::BIGINT vn FROM dim_product""")
    known = {r[0] for r in con.execute('SELECT "Mã SP" FROM prod').fetchall()}

    # ---------------- fact Bán hàng (aggregate fact: tháng × cửa hàng × sản phẩm × NCC)
    con.execute(f"""CREATE TABLE f_sales AS SELECT date_trunc('month', SalesDate)::DATE "Tháng", Store::BIGINT "Mã cửa hàng", Brand::BIGINT "Mã SP",
            VendorNo::BIGINT "Mã NCC", sum(SalesQuantity)::BIGINT "SL bán (chai)", sum(SalesDollars) "Doanh thu (USD)", sum(ExciseTax) "Thuế TTĐB (USD)"
        FROM read_csv_auto('{(RAW / 'sales.csv').as_posix()}') GROUP BY ALL""")
    con.execute(f"""CREATE TABLE f_recv AS SELECT date_trunc('month', ReceivingDate)::DATE "Tháng nhận", Store::BIGINT "Mã cửa hàng", Brand::BIGINT "Mã SP",
            VendorNumber::BIGINT "Mã NCC", sum(Quantity)::BIGINT "SL nhận (chai)", sum(Dollars) "Tiền mua (USD)"
        FROM read_csv_auto('{(RAW / 'purchases.csv').as_posix()}') GROUP BY ALL""")
    # ---------------- fact Tồn kho (periodic snapshot, semi-additive): 2 ảnh 01/01 và 31/12
    parts = []
    for t, f in ((0, "begin_inventory.csv"), (1, "end_inventory.csv")):
        parts.append(f"""SELECT {t} "Mã ảnh", i.Store::BIGINT "Mã cửa hàng", i.Brand::BIGINT "Mã SP", coalesce(p.vn, -1) "Mã NCC",
                sum(onHand)::BIGINT "Tồn (chai)", sum(onHand * Price) "Giá trị tồn (USD)"
            FROM read_csv_auto('{(RAW / f).as_posix()}') i LEFT JOIN prod p ON p."Mã SP" = i.Brand GROUP BY ALL""")
    con.execute("CREATE TABLE f_inv AS " + " UNION ALL ".join(parts))

    # sản phẩm có trong fact nhưng thiếu trong dim_product → thêm dòng "(không rõ)" để không mất dữ liệu
    miss = con.execute("""SELECT DISTINCT "Mã SP" FROM (SELECT "Mã SP" FROM f_sales UNION SELECT "Mã SP" FROM f_recv UNION SELECT "Mã SP" FROM f_inv)
        WHERE "Mã SP" NOT IN (SELECT "Mã SP" FROM prod)""").fetchall()
    for (b,) in miss:
        con.execute(f"""INSERT INTO prod VALUES ({b}, '(Sản phẩm {b} không có trong danh mục)', 'Không rõ', 'Không rõ', 9, NULL, NULL, -1)""")
    n["Sản phẩm"] = copy('SELECT * EXCLUDE (vn) FROM prod', "dim_san_pham")

    vend_keys = {r[0] for r in rows}
    for t in ("f_sales", "f_recv", "f_inv"):
        bad = con.execute(f'SELECT count(*) FROM {t} WHERE "Mã NCC" IS NULL OR "Mã NCC" NOT IN (SELECT "Mã NCC" FROM _vend)').fetchall()[0][0]
        assert bad == 0, f"{t}: {bad} dòng có Mã NCC không có trong chiều Nhà cung cấp"
        bad = con.execute(f'SELECT count(*) FROM {t} WHERE "Mã cửa hàng" NOT IN (SELECT Store FROM dim_store)').fetchall()[0][0]
        assert bad == 0, f"{t}: {bad} dòng có Mã cửa hàng không có trong chiều Cửa hàng"
    n["Bán hàng"] = copy("SELECT * FROM f_sales", "fact_ban_hang")
    n["Nhận hàng"] = copy("SELECT * FROM f_recv", "fact_nhan_hang")
    n["Tồn kho"] = copy("SELECT * FROM f_inv", "fact_ton_kho")
    con.register("_snap", pd.DataFrame({"Mã ảnh": [0, 1], "Ảnh tồn": ["Đầu kỳ 01/01/2024", "Cuối kỳ 31/12/2024"]}))
    n["Ảnh tồn"] = copy("SELECT * FROM _snap", "dim_anh_ton")

    # ---------------- fact Đơn mua (accumulating snapshot: 1 dòng/PO, 5 mốc ngày)
    n["Đơn mua"] = copy("""SELECT PONumber::BIGINT "Số PO", VendorNumber::BIGINT "Mã NCC",
            PODate::DATE "Ngày đặt", FirstReceivingDate::DATE "Ngày nhận lô đầu", LastReceivingDate::DATE "Ngày nhận đủ",
            InvoiceDate::DATE "Ngày hóa đơn", PayDate::DATE "Ngày thanh toán",
            lead_days::BIGINT "Lead (ngày)", lead_days_first::BIGINT "Đặt → lô đầu (ngày)",
            (lead_days - lead_days_first)::BIGINT "Lô đầu → nhận đủ (ngày)", invoice_lag_days::BIGINT "Nhận đủ → hóa đơn (ngày)",
            pay_days::BIGINT "Hóa đơn → thanh toán (ngày)", line_qty::BIGINT "SL đặt (chai)", line_dollars "Giá trị (USD)",
            Freight "Phí vận chuyển (USD)", n_stores::BIGINT "Số cửa hàng nhận", n_brands::BIGINT "Số sản phẩm",
            CASE WHEN match_type LIKE 'khớp%' THEN 'Khớp số PO' ELSE 'Ghép lại' END "Hóa đơn",
            CASE WHEN FirstReceivingDate = LastReceivingDate THEN 'Một đợt' ELSE 'Nhiều đợt' END "Giao hàng",
            CASE WHEN coalesce(is_approved, 0) = 1 THEN 'Đã duyệt' ELSE 'Chưa ghi nhận' END "Duyệt"
        FROM mart_po ORDER BY PONumber""", "fact_don_mua")
    bad = con.execute("""SELECT count(*) FROM mart_po WHERE VendorNumber NOT IN (SELECT "Mã NCC" FROM _vend)""").fetchall()[0][0]
    assert bad == 0, "Đơn mua có NCC không có trong chiều"

    # ---------------- bảng phụ: chất lượng dữ liệu, ma trận bus, các bước cân đối tồn
    n["Kiểm tra nhất quán"] = copy("""SELECT check_group "Nhóm kiểm tra", check_name "Kiểm tra", tables "Bảng", severity "Mức độ",
            n_affected::BIGINT "Bị ảnh hưởng", n_total::BIGINT "Tổng số dòng",
            CASE WHEN n_total > 0 THEN n_affected / n_total END "Tỷ lệ", note "Ghi chú",
            CASE severity WHEN 'Lỗi' THEN 1 WHEN 'Cảnh báo' THEN 2 ELSE 3 END "Thứ tự mức độ"
        FROM dq_consistency""", "dq_kiem_tra")
    ok = "✓"
    bus = [
        ("Bán hàng", "Transaction (gộp theo tháng)", "Tháng × cửa hàng × sản phẩm × NCC", n["Bán hàng"], ok, ok, ok, ok, "", "", ""),
        ("Nhận hàng", "Transaction (gộp theo tháng nhận)", "Tháng nhận × cửa hàng × sản phẩm × NCC", n["Nhận hàng"], ok, ok, ok, ok, "", "", ""),
        ("Tồn kho", "Periodic snapshot (semi-additive)", "Ảnh × cửa hàng × sản phẩm × NCC", n["Tồn kho"], "", ok, ok, ok, ok, "", ""),
        ("Đơn mua", "Accumulating snapshot", "1 dòng / PO, 5 mốc ngày", n["Đơn mua"], ok + " (role-playing)", "", ok, "", "", ok, ok),
    ]
    con.register("_bus", pd.DataFrame(bus, columns=["Fact", "Loại fact (Kimball)", "Grain", "Số dòng", "Lịch", "Cửa hàng", "Nhà cung cấp",
                                                    "Sản phẩm", "Ảnh tồn", "4 mốc ngày PO", "Đặc điểm PO (junk)"]))
    n["Ma trận bus"] = copy("SELECT * FROM _bus", "bus_matrix")
    con.register("_steps", pd.DataFrame({"Thứ tự": [1, 2, 3, 4], "Bước": ["Tồn đầu kỳ", "+ Nhận hàng", "− Bán hàng", "Chênh lệch / ngoài kỳ lọc"]}))
    n["Bước cân đối tồn"] = copy("SELECT * FROM _steps", "buoc_can_doi")

    chk = con.execute("SELECT round(sum(\"Doanh thu (USD)\"), 2) FROM f_sales").fetchall()[0][0]
    print("Số dòng:", ", ".join(f"{k} {v:,}" for k, v in n.items()), f"· doanh thu {chk:,.2f} USD")
    return n


# =====================================================================================
# 2. MÔ HÌNH NGỮ NGHĨA (TMDL)
# =====================================================================================
def q(name: str) -> str:
    """Tên TMDL: đặt trong '' khi có ký tự đặc biệt."""
    return name if name.replace("_", "").isalnum() and name.isascii() else "'" + name.replace("'", "''") + "'"


def col(table: str, name: str, dtype: str, fmt: str | None = None, hidden=False, sort_by: str | None = None,
        summarize="none", key=False, source: str | None = None, extra: list[str] | None = None) -> str:
    lines = [f"\tcolumn {q(name)}", f"\t\tdataType: {dtype}"]
    if key:
        lines.append("\t\tisKey")
    if hidden:
        lines.append("\t\tisHidden")
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    lines += [f"\t\tlineageTag: {tag(table, 'col', name)}", f"\t\tsummarizeBy: {summarize}",
              f"\t\tsourceColumn: {source or name}"]
    if sort_by:
        lines.append(f"\t\tsortByColumn: {q(sort_by)}")
    lines += extra or []
    lines += ["", "\t\tannotation SummarizationSetBy = Automatic", ""]
    return "\n".join(lines)


def measure(table: str, name: str, expr: str, fmt: str, folder: str) -> str:
    lines = [f"\tmeasure {q(name)} = {expr}"]
    lines += [f"\t\tformatString: {fmt}", f"\t\tdisplayFolder: {folder}", f"\t\tlineageTag: {tag(table, 'measure', name)}"]
    return "\n".join(lines) + "\n"


def m_partition(table: str, file: str) -> str:
    return "\n".join([
        f"\tpartition {q(table)} = m", "\t\tmode: import", "\t\tsource =",
        "\t\t\t\tlet",
        f'\t\t\t\t    Source = Parquet.Document(File.Contents(DataFolder & "\\{file}.parquet"))',
        "\t\t\t\tin", "\t\t\t\t    Source", ""])


def hierarchy(table: str, name: str, levels: list[str]) -> str:
    out = [f"\thierarchy {q(name)}", f"\t\tlineageTag: {tag(table, 'h', name)}", ""]
    for lv in levels:
        out += [f"\t\tlevel {q(lv)}", f"\t\t\tlineageTag: {tag(table, 'h', name, lv)}", f"\t\t\tcolumn: {q(lv)}", ""]
    return "\n".join(out)


def table(name: str, body: list[str], extra_head: list[str] | None = None) -> str:
    head = [f"table {q(name)}"] + (extra_head or []) + [f"\tlineageTag: {tag(name)}", ""]
    return "\n".join(head) + "\n" + "\n".join(body) + "\n"


# (bảng, file parquet, cột: (tên, kiểu, format, ẩn, sắp theo, summarize))
TABLES = {
    "Lịch": ("dim_lich", [("Ngày", "dateTime", "dd/MM/yyyy", False, None, "none"), ("Năm", "int64", "0", False, None, "none"),
                         ("Số tháng", "int64", "0", True, None, "none"), ("Khóa tháng", "int64", "0", True, None, "none"),
                         ("Tháng", "string", None, False, "Khóa tháng", "none"), ("Khóa quý", "int64", "0", True, None, "none"),
                         ("Quý", "string", None, False, "Khóa quý", "none")]),
    "Nhà cung cấp": ("dim_ncc", [("Mã NCC", "int64", "0", True, None, "none"), ("Nhà cung cấp", "string", None, False, "Hạng doanh thu", "none"),
                                 ("Nhóm NCC", "string", None, False, None, "none"), ("Hạng doanh thu", "int64", "0", False, None, "none")]),
    "Cửa hàng": ("dim_cua_hang", [("Mã cửa hàng", "int64", "0", True, None, "none"), ("Cửa hàng", "string", None, False, None, "none"),
                                  ("Thành phố", "string", None, False, None, "none")]),
    "Sản phẩm": ("dim_san_pham", [("Mã SP", "int64", "0", True, None, "none"), ("Sản phẩm", "string", None, False, None, "none"),
                                  ("Nhóm hàng", "string", None, False, None, "none"), ("Phân khúc giá", "string", None, False, "Thứ tự phân khúc", "none"),
                                  ("Thứ tự phân khúc", "int64", "0", True, None, "none"), ("Giá bán lẻ", "double", "#,0.00", False, None, "none"),
                                  ("Giá mua", "double", "#,0.00", False, None, "none")]),
    "Ảnh tồn": ("dim_anh_ton", [("Mã ảnh", "int64", "0", True, None, "none"), ("Ảnh tồn", "string", None, False, "Mã ảnh", "none")]),
    "Bán hàng": ("fact_ban_hang", [("Tháng", "dateTime", "MM/yyyy", True, None, "none"), ("Mã cửa hàng", "int64", "0", True, None, "none"),
                                   ("Mã SP", "int64", "0", True, None, "none"), ("Mã NCC", "int64", "0", True, None, "none"),
                                   ("SL bán (chai)", "int64", "#,0", True, None, "sum"), ("Doanh thu (USD)", "double", "#,0", True, None, "sum"),
                                   ("Thuế TTĐB (USD)", "double", "#,0", True, None, "sum")]),
    "Nhận hàng": ("fact_nhan_hang", [("Tháng nhận", "dateTime", "MM/yyyy", True, None, "none"), ("Mã cửa hàng", "int64", "0", True, None, "none"),
                                     ("Mã SP", "int64", "0", True, None, "none"), ("Mã NCC", "int64", "0", True, None, "none"),
                                     ("SL nhận (chai)", "int64", "#,0", True, None, "sum"), ("Tiền mua (USD)", "double", "#,0", True, None, "sum")]),
    "Tồn kho": ("fact_ton_kho", [("Mã ảnh", "int64", "0", True, None, "none"), ("Mã cửa hàng", "int64", "0", True, None, "none"),
                                 ("Mã SP", "int64", "0", True, None, "none"), ("Mã NCC", "int64", "0", True, None, "none"),
                                 ("Tồn (chai)", "int64", "#,0", True, None, "none"), ("Giá trị tồn (USD)", "double", "#,0", True, None, "none")]),
    "Đơn mua": ("fact_don_mua", [("Số PO", "int64", "0", False, None, "none"), ("Mã NCC", "int64", "0", True, None, "none"),
                                 ("Ngày đặt", "dateTime", "dd/MM/yyyy", False, None, "none"), ("Ngày nhận lô đầu", "dateTime", "dd/MM/yyyy", False, None, "none"),
                                 ("Ngày nhận đủ", "dateTime", "dd/MM/yyyy", False, None, "none"), ("Ngày hóa đơn", "dateTime", "dd/MM/yyyy", False, None, "none"),
                                 ("Ngày thanh toán", "dateTime", "dd/MM/yyyy", False, None, "none"), ("Lead (ngày)", "int64", "0", False, None, "none"),
                                 ("Đặt → lô đầu (ngày)", "int64", "0", False, None, "none"), ("Lô đầu → nhận đủ (ngày)", "int64", "0", False, None, "none"),
                                 ("Nhận đủ → hóa đơn (ngày)", "int64", "0", False, None, "none"), ("Hóa đơn → thanh toán (ngày)", "int64", "0", False, None, "none"),
                                 ("SL đặt (chai)", "int64", "#,0", False, None, "sum"), ("Giá trị (USD)", "double", "#,0", False, None, "sum"),
                                 ("Phí vận chuyển (USD)", "double", "#,0.00", False, None, "sum"), ("Số cửa hàng nhận", "int64", "0", False, None, "none"),
                                 ("Số sản phẩm", "int64", "0", False, None, "none"), ("Hóa đơn", "string", None, False, None, "none"),
                                 ("Giao hàng", "string", None, False, None, "none"), ("Duyệt", "string", None, False, None, "none")]),
    "Kiểm tra nhất quán": ("dq_kiem_tra", [("Nhóm kiểm tra", "string", None, False, None, "none"), ("Kiểm tra", "string", None, False, None, "none"),
                                           ("Bảng", "string", None, False, None, "none"), ("Mức độ", "string", None, False, "Thứ tự mức độ", "none"),
                                           ("Bị ảnh hưởng", "int64", "#,0", False, None, "sum"), ("Tổng số dòng", "int64", "#,0", False, None, "sum"),
                                           ("Tỷ lệ", "double", "0.00%", False, None, "none"), ("Ghi chú", "string", None, False, None, "none"),
                                           ("Thứ tự mức độ", "int64", "0", True, None, "none")]),
    "Ma trận bus": ("bus_matrix", [(c, "int64" if c == "Số dòng" else "string", "#,0" if c == "Số dòng" else None, False, None, "none")
                                   for c in ["Fact", "Loại fact (Kimball)", "Grain", "Số dòng", "Lịch", "Cửa hàng", "Nhà cung cấp", "Sản phẩm",
                                             "Ảnh tồn", "4 mốc ngày PO", "Đặc điểm PO (junk)"]]),
    "Bước cân đối tồn": ("buoc_can_doi", [("Thứ tự", "int64", "0", True, None, "none"), ("Bước", "string", None, False, "Thứ tự", "none")]),
}
HIER = {
    "Lịch": [("Quý › Tháng", ["Quý", "Tháng"])],
    "Nhà cung cấp": [("Nhóm NCC › NCC", ["Nhóm NCC", "Nhà cung cấp"])],
    "Cửa hàng": [("Thành phố › Cửa hàng", ["Thành phố", "Cửa hàng"])],
    "Sản phẩm": [("Nhóm hàng › Phân khúc › Sản phẩm", ["Nhóm hàng", "Phân khúc giá", "Sản phẩm"])],
}
# quan hệ: (bảng nhiều, cột, bảng một, cột, active)
RELS = [
    ("Bán hàng", "Tháng", "Lịch", "Ngày", True), ("Bán hàng", "Mã cửa hàng", "Cửa hàng", "Mã cửa hàng", True),
    ("Bán hàng", "Mã SP", "Sản phẩm", "Mã SP", True), ("Bán hàng", "Mã NCC", "Nhà cung cấp", "Mã NCC", True),
    ("Nhận hàng", "Tháng nhận", "Lịch", "Ngày", True), ("Nhận hàng", "Mã cửa hàng", "Cửa hàng", "Mã cửa hàng", True),
    ("Nhận hàng", "Mã SP", "Sản phẩm", "Mã SP", True), ("Nhận hàng", "Mã NCC", "Nhà cung cấp", "Mã NCC", True),
    ("Tồn kho", "Mã ảnh", "Ảnh tồn", "Mã ảnh", True), ("Tồn kho", "Mã cửa hàng", "Cửa hàng", "Mã cửa hàng", True),
    ("Tồn kho", "Mã SP", "Sản phẩm", "Mã SP", True), ("Tồn kho", "Mã NCC", "Nhà cung cấp", "Mã NCC", True),
    ("Đơn mua", "Mã NCC", "Nhà cung cấp", "Mã NCC", True),
    # role-playing date (Kimball ch.2 tr.48–49): 1 quan hệ active + 3 inactive, bật bằng USERELATIONSHIP
    ("Đơn mua", "Ngày đặt", "Lịch", "Ngày", True), ("Đơn mua", "Ngày nhận đủ", "Lịch", "Ngày", False),
    ("Đơn mua", "Ngày hóa đơn", "Lịch", "Ngày", False), ("Đơn mua", "Ngày thanh toán", "Lịch", "Ngày", False),
]

MT = "Chỉ số"  # bảng chứa measure
S = lambda t, c: f"'{t}'[{c}]"  # noqa: E731
MEASURES = [
    # (thư mục, tên, DAX, format)
    ("1 Bán hàng", "Doanh thu", f"SUM({S('Bán hàng', 'Doanh thu (USD)')})", "#,0"),
    ("1 Bán hàng", "SL bán", f"SUM({S('Bán hàng', 'SL bán (chai)')})", "#,0"),
    ("1 Bán hàng", "Thuế TTĐB", f"SUM({S('Bán hàng', 'Thuế TTĐB (USD)')})", "#,0"),
    ("1 Bán hàng", "Giá bán TB / chai", "DIVIDE([Doanh thu], [SL bán])", "#,0.00"),
    ("1 Bán hàng", "Tỷ trọng doanh thu", "DIVIDE([Doanh thu], CALCULATE([Doanh thu], ALLSELECTED()))", "0.0%"),
    ("2 Nhận hàng", "Tiền mua", f"SUM({S('Nhận hàng', 'Tiền mua (USD)')})", "#,0"),
    ("2 Nhận hàng", "SL nhận", f"SUM({S('Nhận hàng', 'SL nhận (chai)')})", "#,0"),
    ("2 Nhận hàng", "Giá mua TB / chai", "DIVIDE([Tiền mua], [SL nhận])", "#,0.00"),
    # Tồn kho: semi-additive — không cộng qua ảnh thời gian
    ("3 Tồn kho (semi-additive)", "Tồn đầu kỳ", f"CALCULATE(SUM({S('Tồn kho', 'Tồn (chai)')}), {S('Ảnh tồn', 'Mã ảnh')} = 0)", "#,0"),
    ("3 Tồn kho (semi-additive)", "Tồn cuối kỳ", f"CALCULATE(SUM({S('Tồn kho', 'Tồn (chai)')}), {S('Ảnh tồn', 'Mã ảnh')} = 1)", "#,0"),
    ("3 Tồn kho (semi-additive)", "Tồn kho (theo ảnh)",
     f"VAR anh = MAX({S('Ảnh tồn', 'Mã ảnh')}) RETURN CALCULATE(SUM({S('Tồn kho', 'Tồn (chai)')}), {S('Ảnh tồn', 'Mã ảnh')} = anh)", "#,0"),
    ("3 Tồn kho (semi-additive)", "Tồn bình quân", "DIVIDE([Tồn đầu kỳ] + [Tồn cuối kỳ], 2)", "#,0"),
    ("3 Tồn kho (semi-additive)", "Thay đổi tồn", "DIVIDE([Tồn cuối kỳ] - [Tồn đầu kỳ], [Tồn đầu kỳ])", "0.0%"),
    ("3 Tồn kho (semi-additive)", "Giá trị tồn cuối", f"CALCULATE(SUM({S('Tồn kho', 'Giá trị tồn (USD)')}), {S('Ảnh tồn', 'Mã ảnh')} = 1)", "#,0"),
    ("3 Tồn kho (semi-additive)", "Giá trị bước cân đối",
     f"SWITCH(SELECTEDVALUE({S('Bước cân đối tồn', 'Thứ tự')}), 1, [Tồn đầu kỳ], 2, [SL nhận], 3, -[SL bán], 4, [Tồn cuối kỳ] - [Tồn đầu kỳ] - [SL nhận] + [SL bán])", "#,0"),
    # Drill-across: ghép nhiều fact qua chiều conformed
    ("4 Drill-across", "Chênh lệch bán – mua", "[Doanh thu] - [Tiền mua]", "#,0"),
    ("4 Drill-across", "Biên bán – mua", "DIVIDE([Doanh thu] - [Tiền mua], [Doanh thu])", "0.0%"),
    ("4 Drill-across", "Tỷ lệ bán / nhận", "DIVIDE([SL bán], [SL nhận])", "0.0%"),
    # fact Bán/Nhận ở grain tháng → đếm đủ ngày của các tháng 2024 đang chọn (lọc giữa tháng vẫn tính trọn tháng)
    ("4 Drill-across", "Số ngày kỳ phân tích",
     f"VAR ms = CALCULATETABLE(VALUES({S('Lịch', 'Khóa tháng')}), {S('Lịch', 'Năm')} = 2024) "
     f"RETURN CALCULATE(COUNTROWS('Lịch'), REMOVEFILTERS('Lịch'), TREATAS(ms, {S('Lịch', 'Khóa tháng')}))", "0"),
    ("4 Drill-across", "Vòng quay tồn (quy năm)", "DIVIDE([SL bán] * DIVIDE(366, [Số ngày kỳ phân tích]), [Tồn bình quân])", "0.00"),
    ("4 Drill-across", "Số ngày cung ứng", "DIVIDE([Tồn cuối kỳ], DIVIDE([SL bán], [Số ngày kỳ phân tích]))", "#,0"),
    # Đơn mua: accumulating snapshot
    ("5 Đơn mua", "Số PO", "COUNTROWS('Đơn mua')", "#,0"),
    ("5 Đơn mua", "Giá trị PO", f"SUM({S('Đơn mua', 'Giá trị (USD)')})", "#,0"),
    ("5 Đơn mua", "Phí vận chuyển", f"SUM({S('Đơn mua', 'Phí vận chuyển (USD)')})", "#,0"),
    ("5 Đơn mua", "Phí VC / giá trị PO", "DIVIDE([Phí vận chuyển], [Giá trị PO])", "0.00%"),
    ("5 Đơn mua", "Lead time TB", f"AVERAGE({S('Đơn mua', 'Lead (ngày)')})", "0.0"),
    ("5 Đơn mua", "Lead time P50", f"IF([Số PO] > 0, PERCENTILEX.INC('Đơn mua', {S('Đơn mua', 'Lead (ngày)')}, 0.5))", "0.0"),
    ("5 Đơn mua", "Lead time P90", f"IF([Số PO] > 0, PERCENTILEX.INC('Đơn mua', {S('Đơn mua', 'Lead (ngày)')}, 0.9))", "0.0"),
    ("5 Đơn mua", "Đặt → lô đầu TB", f"AVERAGE({S('Đơn mua', 'Đặt → lô đầu (ngày)')})", "0.0"),
    ("5 Đơn mua", "Lô đầu → nhận đủ TB", f"AVERAGE({S('Đơn mua', 'Lô đầu → nhận đủ (ngày)')})", "0.0"),
    ("5 Đơn mua", "Nhận đủ → hóa đơn TB", f"AVERAGE({S('Đơn mua', 'Nhận đủ → hóa đơn (ngày)')})", "0.0"),
    ("5 Đơn mua", "Hóa đơn → thanh toán TB", f"AVERAGE({S('Đơn mua', 'Hóa đơn → thanh toán (ngày)')})", "0.0"),
    ("5 Đơn mua", "% PO giao nhiều đợt", f"DIVIDE(CALCULATE([Số PO], {S('Đơn mua', 'Giao hàng')} = \"Nhiều đợt\"), [Số PO])", "0.0%"),
    ("5 Đơn mua", "% hóa đơn ghép lại", f"DIVIDE(CALCULATE([Số PO], {S('Đơn mua', 'Hóa đơn')} = \"Ghép lại\"), [Số PO])", "0.0%"),
    ("6 Role-playing date", "Số PO theo ngày đặt", "[Số PO]", "#,0"),
    ("6 Role-playing date", "Số PO theo ngày nhận đủ", f"CALCULATE([Số PO], USERELATIONSHIP({S('Đơn mua', 'Ngày nhận đủ')}, {S('Lịch', 'Ngày')}))", "#,0"),
    ("6 Role-playing date", "Số PO theo ngày hóa đơn", f"CALCULATE([Số PO], USERELATIONSHIP({S('Đơn mua', 'Ngày hóa đơn')}, {S('Lịch', 'Ngày')}))", "#,0"),
    ("6 Role-playing date", "Số PO theo ngày thanh toán", f"CALCULATE([Số PO], USERELATIONSHIP({S('Đơn mua', 'Ngày thanh toán')}, {S('Lịch', 'Ngày')}))", "#,0"),
    ("7 Chất lượng dữ liệu", "Số kiểm tra", "COUNTROWS('Kiểm tra nhất quán')", "0"),
    # Tăng trưởng (time intelligence trên bảng Lịch đã đánh dấu Date table)
    # Neo vào quý cuối có doanh thu trong ngữ cảnh: chọn Q3 → Q3 so Q2; cả năm → Q4 so Q3 (giống bản web)
    ("8 Tăng trưởng", "Khóa quý neo", f"MAXX(FILTER(VALUES({S('Lịch', 'Khóa quý')}), NOT ISBLANK([Doanh thu])), {S('Lịch', 'Khóa quý')})", "0"),
    ("8 Tăng trưởng", "Doanh thu quý neo",
     f"VAR k = [Khóa quý neo] RETURN IF(NOT ISBLANK(k), CALCULATE([Doanh thu], REMOVEFILTERS('Lịch'), {S('Lịch', 'Khóa quý')} = k))", "#,0"),
    ("8 Tăng trưởng", "Doanh thu quý trước",
     f"VAR k = [Khóa quý neo] VAR kp = IF(MOD(k, 10) = 1, k - 7, k - 1) "
     f"RETURN IF(NOT ISBLANK(k), CALCULATE([Doanh thu], REMOVEFILTERS('Lịch'), {S('Lịch', 'Khóa quý')} = kp))", "#,0"),
    ("8 Tăng trưởng", "Tăng trưởng QoQ", "DIVIDE([Doanh thu quý neo] - [Doanh thu quý trước], [Doanh thu quý trước])", "+0.0%;-0.0%;0.0%"),
    ("8 Tăng trưởng", "Doanh thu tháng trước", f"CALCULATE([Doanh thu], DATEADD({S('Lịch', 'Ngày')}, -1, MONTH))", "#,0"),
    ("8 Tăng trưởng", "Tăng trưởng MoM", "DIVIDE([Doanh thu] - [Doanh thu tháng trước], [Doanh thu tháng trước])", "+0.0%;-0.0%;0.0%"),
    ("8 Tăng trưởng", "Δ Biên so quý trước",
     f"VAR k = [Khóa quý neo] VAR kp = IF(MOD(k, 10) = 1, k - 7, k - 1) "
     f"VAR a = CALCULATE([Biên bán – mua], REMOVEFILTERS('Lịch'), {S('Lịch', 'Khóa quý')} = k) "
     f"VAR b = CALCULATE([Biên bán – mua], REMOVEFILTERS('Lịch'), {S('Lịch', 'Khóa quý')} = kp) "
     "RETURN IF(NOT ISBLANK(k) && NOT ISBLANK(b), a - b)", "+0.0%;-0.0%;0.0%"),
    # Cảnh báo — ngưỡng giống bản web (app.js: TH)
    ("9 Cảnh báo", "Mức biên", "SWITCH(TRUE(), ISBLANK([Biên bán – mua]), BLANK(), [Biên bán – mua] < 0.20, 2, [Biên bán – mua] < 0.25, 1, 0)", "0"),
    ("9 Cảnh báo", "Mức tồn", "SWITCH(TRUE(), ISBLANK([Số ngày cung ứng]), BLANK(), [Số ngày cung ứng] > 100, 2, [Số ngày cung ứng] > 75, 1, 0)", "0"),
    ("9 Cảnh báo", "Mức giao hàng", "SWITCH(TRUE(), ISBLANK([Lead time P90]), BLANK(), [Lead time P90] >= 16, 2, [Lead time P90] > 14, 1, 0)", "0"),
    ("9 Cảnh báo", "Mức cảnh báo NCC", "MAX(MAX([Mức biên], [Mức tồn]), [Mức giao hàng])", "0"),
    ("9 Cảnh báo", "Số NCC cảnh báo",
     f"COUNTROWS(FILTER(CALCULATETABLE(VALUES({S('Nhà cung cấp', 'Nhà cung cấp')}), KEEPFILTERS(LEFT({S('Nhà cung cấp', 'Nhóm NCC')}, 1) IN {{\"A\", \"B\"}})), [Mức cảnh báo NCC] = 2)) + 0", "0"),
    # Định dạng có điều kiện theo giá trị trường (Format ▸ Conditional formatting ▸ Field value)
    ("10 Định dạng có điều kiện", "Màu biên", 'SWITCH([Mức biên], 2, "#DC3C3D", 1, "#B77D00", 0, "#0A8A1E")', "General"),
    ("10 Định dạng có điều kiện", "Màu cảnh báo", 'SWITCH([Mức cảnh báo NCC], 2, "#DC3C3D", 1, "#FBB315", 0, "#0AAC23")', "General"),
    ("10 Định dạng có điều kiện", "Nhãn tăng trưởng",
     'VAR g = [Tăng trưởng QoQ] RETURN IF(ISBLANK(g), BLANK(), IF(g >= 0, "▲ ", "▼ ") & FORMAT(ABS(g), "0.0%"))', "General"),
]
# Chống "tổng toàn bộ lặp lại" khi lọc/đặt trục theo chiều mà fact không có (Kimball: drill-across chỉ qua chiều conformed chung)
# - Đơn mua chỉ nối NCC + Lịch → BLANK khi Sản phẩm/Cửa hàng đang lọc hoặc ở trục
# - Tồn kho không nối Lịch (2 ảnh) → BLANK khi Quý/Tháng/Ngày ở trục; bộ lọc Lịch vẫn được bỏ qua (giống bản HTML)
_NO_PO = "ISCROSSFILTERED('Sản phẩm') || ISCROSSFILTERED('Cửa hàng')"
_NO_INV = " || ".join(f"ISINSCOPE({S('Lịch', c)})" for c in ("Quý", "Tháng", "Ngày"))
_GUARD = {**{m: _NO_PO for m in ("Số PO", "Giá trị PO", "Phí vận chuyển", "Lead time TB", "Đặt → lô đầu TB", "Lô đầu → nhận đủ TB",
                                 "Nhận đủ → hóa đơn TB", "Hóa đơn → thanh toán TB")},
          **{m: _NO_INV for m in ("Tồn đầu kỳ", "Tồn cuối kỳ", "Tồn kho (theo ảnh)", "Giá trị tồn cuối")}}
MEASURES = [(f, n, f"IF(NOT({_GUARD[n]}), {d})" if n in _GUARD else d, fmt) for f, n, d, fmt in MEASURES]
assert sum(n in _GUARD for _, n, _, _ in MEASURES) == len(_GUARD)
# Field parameter (Modeling ▸ New parameter ▸ Fields): người dùng tự chọn chỉ số / chiều → xoay, drill, slice không cần visual mới
P_MEAS = ["Doanh thu", "SL bán", "Giá bán TB / chai", "Tỷ trọng doanh thu", "Tiền mua", "SL nhận", "Chênh lệch bán – mua", "Biên bán – mua",
          "Tỷ lệ bán / nhận", "Tồn cuối kỳ", "Tồn bình quân", "Vòng quay tồn (quy năm)", "Số ngày cung ứng", "Thuế TTĐB", "Số PO",
          "Lead time TB", "Lead time P90", "Phí VC / giá trị PO"]
P_DIMS = [("Quý", "Lịch", "Quý"), ("Tháng", "Lịch", "Tháng"), ("Nhóm hàng", "Sản phẩm", "Nhóm hàng"), ("Phân khúc giá", "Sản phẩm", "Phân khúc giá"),
          ("Sản phẩm", "Sản phẩm", "Sản phẩm"), ("Thành phố", "Cửa hàng", "Thành phố"), ("Cửa hàng", "Cửa hàng", "Cửa hàng"),
          ("Nhóm NCC", "Nhà cung cấp", "Nhóm NCC"), ("Nhà cung cấp", "Nhà cung cấp", "Nhà cung cấp")]
P_ROLE = ["Số PO theo ngày đặt", "Số PO theo ngày nhận đủ", "Số PO theo ngày hóa đơn", "Số PO theo ngày thanh toán"]
PARAMS = {
    "Chọn chỉ số": [(m, f"NAMEOF('{MT}'[{m}])") for m in P_MEAS],
    "Chọn chiều": [(lab, f"NAMEOF('{t}'[{c}])") for lab, t, c in P_DIMS],
    "Chiều hàng": [(lab, f"NAMEOF('{t}'[{c}])") for lab, t, c in P_DIMS],
    "Chiều cột": [(lab, f"NAMEOF('{t}'[{c}])") for lab, t, c in P_DIMS],
    "Vai trò ngày PO": [(m.replace("Số PO theo ", "").capitalize(), f"NAMEOF('{MT}'[{m}])") for m in P_ROLE],
}


def param_table(name: str, items: list[tuple[str, str]]) -> str:
    fields, order = f"{name} Fields", f"{name} Thứ tự"
    rows = ",\n".join(f'\t\t\t\t    ("{lab}", {ref}, {i})' for i, (lab, ref) in enumerate(items))
    body = [
        "\n".join([f"\tcolumn {q(name)}", "\t\tdataType: string", f"\t\tlineageTag: {tag(name, 'c1')}", "\t\tsummarizeBy: none",
                   "\t\tsourceColumn: [Value1]", f"\t\tsortByColumn: {q(order)}", "", "\t\trelatedColumnDetails",
                   f"\t\t\tgroupByColumn: {q(fields)}", "", "\t\tannotation SummarizationSetBy = Automatic", ""]),
        "\n".join([f"\tcolumn {q(fields)}", "\t\tdataType: string", "\t\tisHidden", f"\t\tlineageTag: {tag(name, 'c2')}",
                   "\t\tsummarizeBy: none", "\t\tsourceColumn: [Value2]", f"\t\tsortByColumn: {q(order)}", "",
                   "\t\textendedProperty ParameterMetadata =", "\t\t\t\t{", '\t\t\t\t  "version": 3,', '\t\t\t\t  "kind": 2', "\t\t\t\t}", "",
                   "\t\tannotation SummarizationSetBy = Automatic", ""]),
        "\n".join([f"\tcolumn {q(order)}", "\t\tdataType: int64", "\t\tisHidden", "\t\tformatString: 0", f"\t\tlineageTag: {tag(name, 'c3')}",
                   "\t\tsummarizeBy: sum", "\t\tsourceColumn: [Value3]", "", "\t\tannotation SummarizationSetBy = Automatic", ""]),
        "\n".join([f"\tpartition {q(name)} = calculated", "\t\tmode: import", "\t\tsource =", "\t\t\t\t{", rows, "\t\t\t\t}", ""]),
    ]
    return table(name, body)


FORCE = False


def _warn_overwrite(d: Path) -> None:
    """Script sinh lại toàn bộ definition/: chỉnh sửa lưu từ Power BI Desktop sẽ mất → cảnh báo nếu file mới hơn lần sinh trước."""
    stamp = d.parent / ".generated"
    if d.exists() and stamp.exists():
        newer = [f for f in d.rglob("*") if f.is_file() and f.stat().st_mtime > stamp.stat().st_mtime + 2]
        if newer and not FORCE:
            raise SystemExit(f"{d} có {len(newer)} file sửa sau lần sinh trước (vd {newer[0].name}). Chạy lại với --force để ghi đè.")


def build_model() -> None:
    if SM.exists():
        _warn_overwrite(SM / "definition")
        shutil.rmtree(SM / "definition", ignore_errors=True)
    d = SM / "definition"
    wjson(SM / "definition.pbism", {"$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}})
    wjson(SM / ".platform", {"$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
                             "metadata": {"type": "SemanticModel", "displayName": NAME},
                             "config": {"version": "2.0", "logicalId": tag("sm-logical")}})
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n\n")
    names = list(TABLES) + [MT] + list(PARAMS)
    write(d / "model.tmdl", "\n".join([
        "model Model", "\tculture: vi-VN", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tsourceQueryCulture: vi-VN",
        "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
        "annotation PBI_QueryOrder = " + json.dumps(["DataFolder"] + list(TABLES), ensure_ascii=False), "",
        "annotation __PBI_TimeIntelligenceEnabled = 0", "",
        *[f"ref table {q(n)}" for n in names], ""]))
    folder = str(DATA).replace("/", "\\")
    write(d / "expressions.tmdl", "\n".join([
        f'expression DataFolder = "{folder}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
        f"\tlineageTag: {tag('expr', 'DataFolder')}", "", "\tannotation PBI_ResultType = Text", "",
        "\tannotation PBI_NavigationStepName = Navigation", ""]))

    for name, (file, cols) in TABLES.items():
        body = [col(name, c, t, fmt=f, hidden=h, sort_by=sb, summarize=sm, key=(name == "Lịch" and c == "Ngày"))
                for c, t, f, h, sb, sm in cols]
        body += [hierarchy(name, hn, lv) for hn, lv in HIER.get(name, [])]
        body.append(m_partition(name, file))
        head = ["\tdataCategory: Time"] if name == "Lịch" else None
        write(d / "tables" / f"{name}.tmdl", table(name, body, head))
    # bảng measure: chỉ một cột ẩn → Power BI hiển thị như "measure table"
    mbody = [measure(MT, n, e, f, folder=fd) for fd, n, e, f in MEASURES]
    mbody.append(col(MT, "Cột ẩn", "string", hidden=True, source="[Value]"))
    mbody.append("\n".join([f"\tpartition {q(MT)} = calculated", "\t\tmode: import", '\t\tsource = {""}', ""]))
    write(d / "tables" / f"{MT}.tmdl", table(MT, mbody))
    for pn, items in PARAMS.items():
        write(d / "tables" / f"{pn}.tmdl", param_table(pn, items))
    rels = []
    for i, (ft, fc, tt, tc, active) in enumerate(RELS):
        rels += [f"relationship {tag('rel', ft, fc, tt, tc)}"] + (["\tisActive: false"] if not active else []) + \
                [f"\tfromColumn: {q(ft)}.{q(fc)}", f"\ttoColumn: {q(tt)}.{q(tc)}", ""]
    write(d / "relationships.tmdl", "\n".join(rels))


# =====================================================================================
# 3. REPORT (PBIR)
# =====================================================================================
def lit(v) -> dict:
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(c: str) -> dict:
    return {"solid": {"color": lit(c)}}


def props(**kw) -> list[dict]:
    return [{"properties": {k: (v if isinstance(v, dict) and ("expr" in v or "solid" in v) else lit(v)) for k, v in kw.items()}}]


def F(kind: str, table_: str, name: str, level: str | None = None) -> dict:
    """Trường dữ liệu: kind = c (cột) | m (measure) | h (cấp của hierarchy)."""
    src = {"Expression": {"SourceRef": {"Entity": table_}}}
    if kind == "m":
        return {"field": {"Measure": {**src, "Property": name}}, "queryRef": f"{table_}.{name}", "nativeQueryRef": name}
    if kind == "h":
        return {"field": {"HierarchyLevel": {"Expression": {"Hierarchy": {**src, "Hierarchy": name}}, "Level": level}},
                "queryRef": f"{table_}.{name}.{level}", "nativeQueryRef": level}
    return {"field": {"Column": {**src, "Property": name}}, "queryRef": f"{table_}.{name}", "nativeQueryRef": name}


M = lambda n: F("m", MT, n)  # noqa: E731
DIM_OF = {lab: (t, c) for lab, t, c in P_DIMS}


def FP(param: str, defaults: list[str]) -> dict:
    """Role dùng field parameter: projections = các trường đang được chiếu ra, fieldParameters trỏ về cột tham số."""
    proj = [F("c", *DIM_OF[d]) if d in DIM_OF else M(d) for d in defaults]
    return {"projections": proj, "fieldParameters": [{"parameterExpr": {"Column": {"Expression": {"SourceRef": {"Entity": param}}, "Property": param}},
                                                      "index": 0, "length": len(proj)}]}


class Page:
    def __init__(self, pid: str, title: str, subtitle: str):
        self.pid, self.title, self.subtitle, self.visuals, self.z = pid, title, subtitle, [], 1000

    def add(self, vtype: str, x, y, w, h, query: dict | None = None, title: str | None = None, objects: dict | None = None,
            vco: dict | None = None, extra: dict | None = None) -> dict:
        self.z += 100
        name = tag(self.pid, str(len(self.visuals)))[:20].replace("-", "")
        container = {
            "background": props(show=True, color=color("#FFFFFF"), transparency=0),
            "border": props(show=True, color=color(C["line"]), radius=8),
            "padding": props(left=6, right=6, top=4, bottom=4),
        }
        if title:
            container["title"] = props(show=True, text=title, fontColor=color(C["ink"]), fontSize=11, bold=True)
        container.update(vco or {})
        visual = {"visualType": vtype}
        if query:
            visual["query"] = {"queryState": {role: (fields if isinstance(fields, dict) else {"projections": fields}) for role, fields in query.items()}}
        if objects:
            visual["objects"] = objects
        visual["visualContainerObjects"] = container
        visual["drillFilterOtherVisuals"] = True
        v = {"$schema": VIS_SCHEMA, "name": name, "position": {"x": x, "y": y, "z": self.z, "width": w, "height": h, "tabOrder": self.z},
             "visual": visual}
        v.update(extra or {})
        self.visuals.append(v)
        return v


def textbox(p: Page, x, y, w, h, runs: list[tuple[str, int, str, bool]], fill: str | None = None):
    paragraphs = [{"textRuns": [{"value": t, "textStyle": {"fontFamily": "Arial", "fontSize": f"{s}pt", "color": c, **({"fontWeight": "bold"} if b else {})}}]}
                  for t, s, c, b in runs]
    vco = {"background": props(show=bool(fill), color=color(fill or "#FFFFFF"), transparency=0), "border": props(show=False)}
    return p.add("textbox", x, y, w, h, objects={"general": [{"properties": {"paragraphs": paragraphs}}]}, vco=vco)


def slicer(p: Page, x, y, w, h, field: dict, title: str, mode="Dropdown", single=False, default: list | None = None):
    objects = {"data": props(mode=mode), "header": props(show=True, text=title, fontColor=color(C["muted"]), textSize=9),
               "items": props(textSize=9), "selection": props(singleSelect=single, selectAllCheckboxEnabled=not single)}
    if default:  # lựa chọn mặc định của slicer field parameter (lọc trên cột Fields ẩn)
        t = field["field"]["Column"]["Expression"]["SourceRef"]["Entity"]
        objects["general"] = [{"properties": {"filter": {"filter": {
            "Version": 2, "From": [{"Name": "p", "Entity": t, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": f"{t} Fields"}}],
                                             "Values": [[{"Literal": {"Value": "'" + ref.replace("'", "''") + "'"}}] for ref in default]}}}]}}}}]
    return p.add("slicer", x, y, w, h, query={"Values": [field]}, objects=objects,
                 vco={"title": props(show=False), "padding": props(left=4, right=4, top=2, bottom=2)})


def cards(p: Page, x, y, w, h, measures: list[str]):
    objects = {"layout": [{"properties": {"columnCount": lit(len(measures)), "rowCount": lit(1)}, "selector": {"id": "default"}}],
               "value": [{"properties": {"fontSize": lit(20), "fontColor": color(C["ink"])}, "selector": {"id": "default"}}],
               "label": [{"properties": {"fontSize": lit(9)}, "selector": {"id": "default"}}]}
    return p.add("cardVisual", x, y, w, h, query={"Data": [M(m) for m in measures]}, objects=objects, vco={"title": props(show=False)})


def ref(table_: str, name: str) -> str:
    return f"'{table_}'[{name}]"


def page_common(p: Page, pages: list[Page]):
    """Khung chung: thanh menu trái (page navigator) + tiêu đề trang."""
    textbox(p, 0, 0, 176, 720, [("Vendor Performance", 11, "#FFFFFF", True), ("Chuỗi bán lẻ rượu · 2024", 8, "#C9D6E6", False)], fill=C["nav"])
    p.add("pageNavigator", 8, 70, 160, 250, objects={
        "layout": props(orientation=1),
        "text": [{"properties": {"fontSize": lit(10), "fontColor": color("#DDE6F0")}, "selector": {"id": "default"}},
                 {"properties": {"fontColor": color("#FFFFFF"), "bold": lit(True)}, "selector": {"id": "selected"}}],
        "fill": [{"properties": {"show": lit(True), "fillColor": color(C["nav"])}, "selector": {"id": "default"}},
                 {"properties": {"fillColor": color("#1F4F82")}, "selector": {"id": "selected"}}],
        "pages": props(showHiddenPages=False, showTooltipPages=False)},
        vco={"background": props(show=False), "border": props(show=False), "title": props(show=False)})
    textbox(p, 8, 600, 160, 110, [("Mô hình sao Kimball: 4 fact, chiều conformed.", 8, "#C9D6E6", False),
                                  ("Thiếu dữ liệu bán 27/03 và 24/11.", 8, "#F2C94C", False),
                                  ("Đổi theme: View ▸ Themes ▸ Browse (themes/VPA_toi.json).", 8, "#C9D6E6", False)])
    textbox(p, 188, 0, 1084, 48, [(p.title, 14, C["ink"], True), (p.subtitle, 8, C["muted"], False)])


def build_pages() -> list[Page]:
    ov = Page("tong-quan", "Tổng quan", "Chiến lược · chọn chỉ số và chiều để trả lời câu hỏi (field parameter) · bấm cột để lọc chéo, chuột phải ▸ Drill through")
    olap = Page("olap", "Khám phá OLAP", "Pivot tự phục vụ · chọn Chiều hàng / Chiều cột / Chỉ số (chọn nhiều = lồng cấp, bấm ⊕ để drill-down) · đổi chỗ hai chiều = xoay (pivot)")
    po = Page("don-mua", "Đơn mua & giao nhận", "Tác nghiệp · accumulating snapshot: mỗi PO một dòng qua 4 mốc · role-playing date: chọn vai trò ngày cho trục thời gian")
    inv = Page("ton-kho", "Tồn kho", "Tác nghiệp · periodic snapshot, semi-additive: cộng qua cửa hàng/NCC/sản phẩm, KHÔNG cộng qua ảnh thời gian (Kimball ch.4)")
    bus = Page("bus", "Ma trận bus & chất lượng dữ liệu", "Quản trị dữ liệu · fact nào dùng chiều nào (Kimball ch.2 tr.52) · kết quả 39 kiểm tra nhất quán")
    pages = [ov, olap, po, inv, bus]
    for p in pages:
        page_common(p, pages)

    def std_slicers(p: Page, y=50, which=("q", "c", "b", "city", "abc", "v")):
        spec = {"q": (F("c", "Lịch", "Quý"), "Quý"), "m": (F("c", "Lịch", "Tháng"), "Tháng"), "c": (F("c", "Sản phẩm", "Nhóm hàng"), "Nhóm hàng"),
                "b": (F("c", "Sản phẩm", "Phân khúc giá"), "Phân khúc giá"), "city": (F("c", "Cửa hàng", "Thành phố"), "Thành phố"),
                "abc": (F("c", "Nhà cung cấp", "Nhóm NCC"), "Nhóm NCC"), "v": (F("c", "Nhà cung cấp", "Nhà cung cấp"), "Nhà cung cấp"),
                "inv": (F("c", "Đơn mua", "Hóa đơn"), "Hóa đơn")}
        w = (1084 - 8 * (len(which) - 1)) // len(which)
        for i, k in enumerate(which):
            slicer(p, 188 + i * (w + 8), y, w, 76, spec[k][0], spec[k][1])

    # ---------------- Trang 1: Tổng quan
    std_slicers(ov)
    cards(ov, 188, 134, 1084, 86, ["Doanh thu", "Tăng trưởng QoQ", "Biên bán – mua", "Vòng quay tồn (quy năm)", "Lead time P90", "Số NCC cảnh báo"])
    slicer(ov, 188, 228, 300, 76, F("c", "Chọn chỉ số", "Chọn chỉ số"), "Chỉ số (field parameter)", single=True, default=[ref(MT, "Doanh thu")])
    slicer(ov, 496, 228, 300, 76, F("c", "Chọn chiều", "Chọn chiều"), "Phân tích theo chiều", single=True, default=[ref("Nhà cung cấp", "Nhóm NCC")])
    ov.add("clusteredBarChart", 188, 312, 608, 400, query={"Category": FP("Chọn chiều", ["Nhóm NCC"]), "Y": FP("Chọn chỉ số", ["Doanh thu"])},
           title="Chỉ số đã chọn theo chiều đã chọn")
    ov.add("pivotTable", 804, 228, 468, 484, title="So sánh drill-across theo nhà cung cấp (⊕ để drill Nhóm NCC → NCC)",
           query={"Rows": [F("h", "Nhà cung cấp", "Nhóm NCC › NCC", "Nhóm NCC"), F("h", "Nhà cung cấp", "Nhóm NCC › NCC", "Nhà cung cấp")],
                  "Values": [M(m) for m in ["Doanh thu", "Tiền mua", "Biên bán – mua", "Tỷ lệ bán / nhận", "Vòng quay tồn (quy năm)", "Tồn cuối kỳ", "Lead time TB"]]},
           objects={"values": [{"properties": {"fontColor": {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": MT}}, "Property": "Màu biên"}}}}}},
                                "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": f"{MT}.Biên bán – mua"}}]})

    # ---------------- Trang 2: Khám phá OLAP
    slicer(olap, 188, 50, 200, 250, F("c", "Chiều hàng", "Chiều hàng"), "Chiều hàng (chọn nhiều = lồng cấp)", mode="VerticalList",
           default=[ref("Nhà cung cấp", "Nhóm NCC"), ref("Nhà cung cấp", "Nhà cung cấp")])
    slicer(olap, 188, 306, 200, 190, F("c", "Chiều cột", "Chiều cột"), "Chiều cột", mode="VerticalList", default=[ref("Lịch", "Quý")])
    slicer(olap, 188, 502, 200, 210, F("c", "Chọn chỉ số", "Chọn chỉ số"), "Chỉ số (giá trị)", mode="VerticalList",
           default=[ref(MT, "Doanh thu"), ref(MT, "Biên bán – mua")])
    olap.add("pivotTable", 396, 50, 876, 400, title="Khối OLAP: hàng × cột × chỉ số (chuột phải ô ▸ Drill through / Show as table)",
             query={"Rows": FP("Chiều hàng", ["Nhóm NCC", "Nhà cung cấp"]), "Columns": FP("Chiều cột", ["Quý"]),
                    "Values": FP("Chọn chỉ số", ["Doanh thu", "Biên bán – mua"])})
    olap.add("decompositionTreeVisual", 396, 458, 876, 254, title="Cây phân rã doanh thu (bấm + để chọn chiều phân rã tiếp)",
             query={"Analyze": [M("Doanh thu")], "ExplainBy": [F("c", "Sản phẩm", "Nhóm hàng"), F("c", "Sản phẩm", "Phân khúc giá"),
                                                               F("c", "Nhà cung cấp", "Nhóm NCC"), F("c", "Nhà cung cấp", "Nhà cung cấp"),
                                                               F("c", "Cửa hàng", "Thành phố"), F("c", "Lịch", "Quý")]})

    # ---------------- Trang 3: Đơn mua
    std_slicers(po, which=("q", "abc", "v", "inv"))
    cards(po, 188, 134, 1084, 86, ["Số PO", "Giá trị PO", "Lead time TB", "Lead time P90", "Hóa đơn → thanh toán TB", "% hóa đơn ghép lại"])
    slicer(po, 188, 228, 300, 76, F("c", "Vai trò ngày PO", "Vai trò ngày PO"), "Vai trò của ngày (role-playing)", single=True,
           default=[ref(MT, "Số PO theo ngày đặt")])
    po.add("clusteredColumnChart", 188, 312, 540, 176, query={"Category": [F("c", "Lịch", "Tháng")], "Y": FP("Vai trò ngày PO", ["Số PO theo ngày đặt"])},
           title="Số PO theo tháng của vai trò ngày đã chọn")
    po.add("clusteredColumnChart", 736, 228, 536, 260, query={"Category": [F("c", "Đơn mua", "Lead (ngày)")], "Y": [M("Số PO")]},
           title="Phân phối lead time (đặt → nhận đủ) · bấm cột để lọc danh sách PO")
    po.add("barChart", 188, 496, 540, 216, title="Chu trình PO qua 4 mốc theo NCC (ngày trung bình mỗi chặng)",
           query={"Category": [F("c", "Nhà cung cấp", "Nhà cung cấp")],
                  "Y": [M(m) for m in ["Đặt → lô đầu TB", "Lô đầu → nhận đủ TB", "Nhận đủ → hóa đơn TB", "Hóa đơn → thanh toán TB"]]})
    po.add("tableEx", 736, 496, 536, 216, title="Danh sách đơn mua (drill-through tới từng PO)",
           query={"Values": [F("c", "Đơn mua", "Số PO"), F("c", "Nhà cung cấp", "Nhà cung cấp"), F("c", "Đơn mua", "Ngày đặt"),
                             F("c", "Đơn mua", "Ngày nhận đủ"), F("c", "Đơn mua", "Ngày thanh toán"), F("c", "Đơn mua", "Lead (ngày)"),
                             F("c", "Đơn mua", "Giá trị (USD)"), F("c", "Đơn mua", "Hóa đơn")]})

    # ---------------- Trang 4: Tồn kho
    std_slicers(inv, which=("c", "b", "city", "abc", "v"))
    cards(inv, 188, 134, 1084, 86, ["Tồn đầu kỳ", "Tồn cuối kỳ", "Thay đổi tồn", "Giá trị tồn cuối", "Vòng quay tồn (quy năm)", "Số ngày cung ứng"])
    inv.add("waterfallChart", 188, 228, 540, 276, query={"Category": [F("c", "Bước cân đối tồn", "Bước")], "Y": [M("Giá trị bước cân đối")]},
            title="Cân đối tồn kho: đầu kỳ + nhận − bán = cuối kỳ (chai)")
    inv.add("clusteredColumnChart", 736, 228, 536, 276, title="Tồn theo ảnh (semi-additive) và phân khúc giá",
            query={"Category": [F("c", "Sản phẩm", "Phân khúc giá")], "Series": [F("c", "Ảnh tồn", "Ảnh tồn")], "Y": [M("Tồn kho (theo ảnh)")]})
    inv.add("pivotTable", 188, 512, 1084, 200, title="Vòng quay và số ngày cung ứng (⊕ drill Nhóm hàng → Phân khúc → Sản phẩm)",
            query={"Rows": [F("h", "Sản phẩm", "Nhóm hàng › Phân khúc › Sản phẩm", lv) for lv in ["Nhóm hàng", "Phân khúc giá", "Sản phẩm"]],
                   "Values": [M(m) for m in ["Tồn đầu kỳ", "Tồn cuối kỳ", "Thay đổi tồn", "SL nhận", "SL bán", "Tỷ lệ bán / nhận",
                                             "Vòng quay tồn (quy năm)", "Số ngày cung ứng", "Giá trị tồn cuối"]]})

    # ---------------- Trang 5: Ma trận bus & chất lượng
    bus.add("tableEx", 188, 50, 1084, 190, title="Ma trận bus: quy trình nghiệp vụ × chiều conformed",
            query={"Values": [F("c", "Ma trận bus", c) for c in ["Fact", "Loại fact (Kimball)", "Grain", "Số dòng", "Lịch", "Cửa hàng", "Nhà cung cấp",
                                                                  "Sản phẩm", "Ảnh tồn", "4 mốc ngày PO", "Đặc điểm PO (junk)"]]})
    slicer(bus, 188, 248, 200, 140, F("c", "Kiểm tra nhất quán", "Mức độ"), "Mức độ", mode="VerticalList")
    bus.add("clusteredColumnChart", 188, 396, 200, 316, query={"Category": [F("c", "Kiểm tra nhất quán", "Mức độ")], "Y": [M("Số kiểm tra")]},
            title="Số kiểm tra theo mức độ")
    bus.add("tableEx", 396, 248, 876, 464, title="39 kiểm tra nhất quán dữ liệu",
            query={"Values": [F("c", "Kiểm tra nhất quán", c) for c in ["Mức độ", "Nhóm kiểm tra", "Kiểm tra", "Bảng", "Bị ảnh hưởng", "Tổng số dòng", "Tỷ lệ", "Ghi chú"]]})
    return pages


def themes() -> tuple[dict, dict]:
    light = json.loads((RESOURCES.parent / "vpa_powerbi_theme.json").read_text(encoding="utf-8"))
    light["name"] = "VPA_sang.json"
    dark = json.loads(json.dumps(light).replace("#FFFFFF", "#16202C").replace("#1F2933", "#E6ECF2").replace("#E4E8EE", "#2C3A4A")
                      .replace("#66707D", "#9AA8B6").replace("#F7F7F7", "#1E2A38"))
    dark["name"] = "VPA_toi.json"
    dark["dataColors"] = ["#5B9BE0", "#F09A5F", "#5FB8C2", "#C27DB7", "#7BA7DD", "#A3B1BE", "#E7BFDB", "#A9D7DC"]
    dark["background"], dark["foreground"], dark["tableAccent"] = "#16202C", "#E6ECF2", "#5B9BE0"
    return light, dark


def build_report(pages: list[Page], *, width=1280, height=720, palette=None) -> None:
    if RP.exists():
        _warn_overwrite(RP / "definition")
        shutil.rmtree(RP / "definition", ignore_errors=True)
    light, dark = themes()
    if palette:
        light["dataColors"] = palette
        light["tableAccent"] = palette[0]
        for style in light["textClasses"].values():
            style["fontFace"] = "Segoe UI"
        light["visualStyles"]["*"]["*"]["title"][0]["fontFamily"] = "Segoe UI Semibold"
    wjson(OUT / "themes" / "VPA_sang.json", light)
    wjson(OUT / "themes" / "VPA_toi.json", dark)
    wjson(OUT / f"{NAME}.pbip", {"$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
                                 "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
    wjson(RP / ".platform", {"$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.1.0/schema.json",
                             "metadata": {"type": "Report", "displayName": NAME}, "config": {"version": "2.0", "logicalId": tag("rp-logical")}})
    wjson(RP / "definition.pbir", {"$schema": f"{SCHEMA}/item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
                                   "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    d = RP / "definition"
    wjson(d / "version.json", {"$schema": f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    base = RP / "StaticResources" / "SharedResources" / "BaseThemes" / "Fluent2-CY26SU10.json"
    base.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(RESOURCES / "template" / "Fluent2-CY26SU10.json", base)
    wjson(RP / "StaticResources" / "RegisteredResources" / "VPA_sang.json", light)
    ver = {"visual": "2.11.0", "report": "3.4.0", "page": "2.3.1"}
    wjson(d / "report.json", {
        "$schema": f"{SCHEMA}/item/report/definition/report/3.3.0/schema.json",
        "themeCollection": {"baseTheme": {"name": "Fluent2-CY26SU10", "reportVersionAtImport": ver, "type": "SharedResources"},
                            "customTheme": {"name": "VPA_sang.json", "reportVersionAtImport": ver, "type": "RegisteredResources"}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources", "items": [{"name": "Fluent2-CY26SU10", "path": "BaseThemes/Fluent2-CY26SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "VPA_sang.json", "path": "VPA_sang.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized", "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": True, "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}})
    ids = []
    for p in pages:
        pid = tag("page", p.pid)[:20].replace("-", "")
        ids.append(pid)
        wjson(d / "pages" / pid / "page.json", {
            "$schema": f"{SCHEMA}/item/report/definition/page/2.1.0/schema.json", "name": pid, "displayName": p.title,
            "displayOption": "FitToPage", "height": height, "width": width,
            "objects": {"background": props(color=color(C["page"]), transparency=0)}})
        for v in p.visuals:
            wjson(d / "pages" / pid / "visuals" / v["name"] / "visual.json", v)
    wjson(d / "pages" / "pages.json", {"$schema": f"{SCHEMA}/item/report/definition/pagesMetadata/1.1.0/schema.json",
                                       "pageOrder": ids, "activePageName": ids[0]})


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # tên tiếng Việt khi chạy qua pipe trên Windows
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-data", action="store_true", help="không xuất lại Parquet")
    ap.add_argument("--force", action="store_true", help="ghi đè cả khi definition/ đã được sửa trong Power BI Desktop")
    a = ap.parse_args()
    global FORCE
    FORCE = a.force
    if not a.no_data:
        export_data()
    build_model()
    build_report(build_pages())
    for item in (SM, RP):
        (item / ".generated").write_text("mốc thời gian lần sinh gần nhất của build_powerbi.py\n", encoding="utf-8")
    print(f"Đã sinh {OUT / (NAME + '.pbip')}")


if __name__ == "__main__":
    main()
