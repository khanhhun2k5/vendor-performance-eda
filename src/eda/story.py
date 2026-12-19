"""Câu chuyện EDA trên kho dữ liệu: "Hàng nhập dư năm 2024 nằm ở đâu và phát sinh khi nào?"

Đọc ``warehouse.db`` và ``staging.db`` (chỉ đọc) qua DuckDB, gom một lần khi mở phiên.
Hình lưu vào ``report/figure`` (PNG) và ``report/pdf`` (PDF), bảng vào ``report/table`` (CSV).
Biểu đồ phân phối, hộp và STL vẽ bằng R; hồi quy cửa hàng chạy bằng Excel Data Analysis ToolPak.
"""
from __future__ import annotations

import glob
import shutil
import subprocess
import textwrap
from pathlib import Path

import duckdb
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pymannkendall as mk
import seaborn as sns
from IPython.display import Image, display
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
FIG, PDF, TAB = (ROOT / "report" / d for d in ("figure", "pdf", "table"))
TMP = ROOT / "data" / "interim" / "eda"

# Màu lấy mẫu từ Guide to becoming a Data Storyteller tr. 12, chọn phía đậm để chiếu slide.
NAVY, BLUE, LIGHT = "#0D2F52", "#27517D", "#6DA4D0"
ACCENT, GRAY, INK = "#CC4802", "#B3AFAB", "#1A1A1A"
SEQ = LinearSegmentedColormap.from_list("seq", ["#EAF3FB", "#91C9EE", "#5082A8", "#27517D", "#0D2F52"])
DIV = LinearSegmentedColormap.from_list("div", ["#6D0000", "#C32110", "#F4EFEC", "#28517D", "#0D2F52"])
STYLE = {
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 15, "axes.titlesize": 16, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.labelsize": 15, "axes.linewidth": 1.6, "axes.edgecolor": INK,
    "axes.spines.top": False, "axes.spines.right": False, "xtick.labelsize": 14, "ytick.labelsize": 14,
    "legend.frameon": False, "legend.fontsize": 14, "lines.linewidth": 3, "pdf.fonttype": 42,
    "figure.dpi": 80, "savefig.dpi": 300,
}
SLOW_DAYS, MIN_ACTIVE, YEAR_DAYS = 180, 90, 366
WEEKDAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
FOCUS_STORES = (50, 74, 81)

CHART_PLAN = pd.DataFrame([
    ("1. Chất lượng", "So mức ảnh hưởng của từng vấn đề", "Thanh ngang", "23", "Python"),
    ("1. Chất lượng", "Cân đối tồn đầu, nhập, bán, tồn cuối", "Thác nước", "50", "Python"),
    ("1. Chất lượng", "Hóa đơn sai số PO theo tháng", "Cột chồng", "26", "Python"),
    ("1. Chất lượng", "Kiểm tra nhãn thứ của dim_date", "Cột", "23", "Python"),
    ("2. Phân phối", "Hình dạng giá, lượng, doanh thu, số ngày tồn", "Histogram", "44", "R"),
    ("2. Phân phối", "Mức tập trung theo nhà cung cấp", "Pareto", "46", "Python"),
    ("2. Phân phối", "Doanh thu và vốn tồn lũy kế theo mặt hàng", "Đường", "29", "Python"),
    ("3. Đặc trưng", "Cơ cấu nhóm hàng, quy cách, dải giá", "Cột nhóm", "23", "Python"),
    ("3. Đặc trưng", "Cơ cấu hạng ABC trong từng chỉ tiêu", "Thanh chồng 100%", "26", "Python"),
    ("3. Đặc trưng", "Số ngày tồn theo hạng ABC", "Hộp", "39", "R"),
    ("3. Đặc trưng", "Tương quan giữa các fact", "Bản đồ nhiệt", "54", "Python"),
    ("3. Đặc trưng", "Liên hệ dim với fact, dim với dim", "Bản đồ nhiệt", "54", "Python"),
    ("3. Đặc trưng", "Tốc độ bán và tồn cuối của mặt hàng", "Phân tán", "35", "Python"),
    ("3. Đặc trưng", "Tồn cuối so với lượng bán của cửa hàng", "Phân tán, hồi quy", "35", "Excel"),
    ("3. Đặc trưng", "Tồn tăng giảm theo cửa hàng", "Cột lệch", "24", "Python"),
    ("4. Khuynh hướng, mùa vụ", "Lượng nhập và bán theo tháng", "Đường, cột lệch", "29, 24", "Python"),
    ("4. Khuynh hướng, mùa vụ", "Tách xu hướng và chu kỳ tuần", "Đường (STL)", "29", "R"),
    ("4. Khuynh hướng, mùa vụ", "Doanh thu theo thứ và tháng", "Bản đồ nhiệt", "54", "Python"),
    ("4. Khuynh hướng, mùa vụ", "Nhập và bán của cửa hàng 50", "Đường", "29", "Python"),
], columns=["Phần", "Mục đích phân tích", "Loại biểu đồ", "Trang guide", "Công cụ"])


# ---------------------------------------------------------------- tiện ích
def vn(x: float, d: int = 0) -> str:
    """Số kiểu Việt Nam: 1.234,5."""
    return f"{x:,.{d}f}".translate(str.maketrans(",.-", ".,−"))


def _ticks(scale: float = 1, d: int = 0) -> FuncFormatter:
    return FuncFormatter(lambda v, _: vn(v / scale, d))


def _figure(title: str, nrows: int = 1, ncols: int = 1, size=(12.5, 6.2), **kw):
    fig, ax = plt.subplots(nrows, ncols, figsize=size, layout="constrained", **kw)
    fig.suptitle(title, x=0.01, ha="left", fontsize=20, fontweight="bold", color=NAVY)
    return fig, ax


def _save(fig: plt.Figure, name: str) -> None:
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight")
    fig.savefig(PDF / f"{name}.pdf", bbox_inches="tight")
    plt.show()
    plt.close(fig)


def _table(df: pd.DataFrame, name: str, show: bool = True) -> None:
    df.to_csv(TAB / f"{name}.csv", index=False, encoding="utf-8-sig")
    if show:
        display(df.style.hide(axis="index").format(precision=3, thousands=".", decimal=",", na_rep=""))


def _run_r(script: str, name: str) -> None:
    exe = shutil.which("Rscript") or max(glob.glob("C:/Program Files/R/*/bin/Rscript.exe"), default=None)
    if exe is None:
        raise RuntimeError("Cần R (gói ggplot2, gridExtra) để vẽ hình này")
    run = subprocess.run([exe, f"src/eda/r/{script}.R", name], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if run.returncode:
        raise RuntimeError(f"{script}.R lỗi:\n{run.stderr}")
    display(Image(FIG / f"{name}.png", width=1000))


def correlation_ratio(values: pd.Series, groups: pd.Series, within: pd.Series | None = None) -> float:
    """Eta bình phương trên hạng: phần biến thiên thứ hạng của fact giải thích được bởi một dim.

    ``within``: trừ trung bình hạng của từng nhóm này trước, để quy mô nhóm không lấn át dim đang xét.
    """
    r = values.rank()
    if within is not None:
        r = r - r.groupby(within).transform("mean")
    means = r.groupby(groups).transform("mean")
    total = ((r - r.mean()) ** 2).sum()
    return float(((means - r.mean()) ** 2).sum() / total) if total else np.nan


def cramers_v(a: pd.Series, b: pd.Series) -> float:
    """Cramér V có hiệu chỉnh chệch (Bergsma, 2013)."""
    t = pd.crosstab(a, b).to_numpy()
    n, (r, k) = t.sum(), t.shape
    phi2 = max(0.0, stats.chi2_contingency(t, correction=False)[0] / n - (r - 1) * (k - 1) / (n - 1))
    rc, kc = r - (r - 1) ** 2 / (n - 1), k - (k - 1) ** 2 / (n - 1)
    return float(np.sqrt(phi2 / min(rc - 1, kc - 1)))


def abc_class(revenue: pd.Series) -> pd.Series:
    """A: nhóm đầu tạo 80% doanh thu; B: đến 95%; C: phần còn lại. Mặt hàng chạm ngưỡng thuộc hạng trên."""
    s = revenue.sort_values(ascending=False, kind="stable")
    before = (s.cumsum() - s) / s.sum()
    out = np.select([s.le(0), before < 0.80, before < 0.95], ["C", "A", "B"], "C")
    return pd.Series(out, index=s.index).reindex(revenue.index)


# ---------------------------------------------------------------- phiên làm việc
class Story:
    """Một phiên EDA: mở kho, gom dữ liệu một lần, mỗi phương thức cho một hình hoặc bảng."""

    def __init__(self, warehouse: Path = ROOT / "data/processed/warehouse.db",
                 staging: Path = ROOT / "data/interim/staging.db") -> None:
        for p in (warehouse, staging):
            if not p.exists():
                raise FileNotFoundError(f"Thiếu {p.name}. Chạy: python -m warehouse")
        for d in (FIG, PDF, TAB, TMP):
            d.mkdir(parents=True, exist_ok=True)
        plt.rcParams.update(STYLE)
        self.con = duckdb.connect()
        self.con.execute(f"ATTACH '{warehouse.as_posix()}' AS w (TYPE sqlite, READ_ONLY)")
        self.con.execute(f"ATTACH '{staging.as_posix()}' AS g (TYPE sqlite, READ_ONLY)")
        for name, sql in {
            "sales_day": """SELECT date_key, store_key, sum(quantity)::BIGINT AS qty,
                sum(sales_cents)::DOUBLE / 100 AS revenue FROM w.fact_sales_daily GROUP BY ALL""",
            "receipt_day": """SELECT receipt_date_key AS date_key, store_key, sum(quantity)::BIGINT AS qty
                FROM w.fact_purchase_receipt GROUP BY ALL""",
            "sales_line": """SELECT unit_price_cents::DOUBLE / 100 AS price, quantity::INT AS qty, count(*)::BIGINT AS n
                FROM w.fact_sales_daily GROUP BY ALL""",
            "first_seen": """SELECT product_key, min(k) AS k FROM (
                SELECT product_key, min(date_key) AS k FROM w.fact_sales_daily GROUP BY 1 UNION ALL
                SELECT product_key, min(receipt_date_key) FROM w.fact_purchase_receipt GROUP BY 1) GROUP BY 1""",
        }.items():
            self.con.execute(f"CREATE TEMP TABLE {name} AS {sql}")
        self.sku = self._load_sku()
        self.store = self.q("""
            SELECT s.store_number AS store, s.city, count(*) FILTER (end_qty > 0) AS sku_count,
                sum(begin_qty)::DOUBLE AS begin_qty, sum(received_qty)::DOUBLE AS received,
                sum(sold_qty)::DOUBLE AS sold, sum(end_qty)::DOUBLE AS end_qty
            FROM w.agg_stock_balance JOIN w.dim_store s USING (store_key) GROUP BY ALL ORDER BY store""")
        days = self.q("""SELECT s.store_number AS store, date_diff('day', min(d.full_date::DATE), max(d.full_date::DATE)) + 1 AS days
            FROM sales_day JOIN w.dim_store s USING (store_key) JOIN w.dim_date d USING (date_key) GROUP BY 1""")
        self.store["daily_sold"] = self.store["sold"] / self.store["store"].map(days.set_index("store")["days"])
        self.store["change"] = self.store["end_qty"] - self.store["begin_qty"]
        self.day = self.q("""
            SELECT d.full_date::DATE AS date, d.month, d.weekday, coalesce(s.qty, 0)::DOUBLE AS sold,
                coalesce(s.revenue, 0)::DOUBLE AS revenue, coalesce(r.qty, 0)::DOUBLE AS received
            FROM w.dim_date d
            LEFT JOIN (SELECT date_key, sum(qty) AS qty, sum(revenue) AS revenue FROM sales_day GROUP BY 1) s USING (date_key)
            LEFT JOIN (SELECT date_key, sum(qty) AS qty FROM receipt_day GROUP BY 1) r USING (date_key)
            WHERE d.year = 2024 ORDER BY 1""")
        self.day["date"] = pd.to_datetime(self.day["date"])

    def q(self, sql: str) -> pd.DataFrame:
        return self.con.sql(sql).df()

    def _load_sku(self) -> pd.DataFrame:
        d = self.q(f"""
            WITH b AS (SELECT product_key, sum(begin_qty)::DOUBLE AS begin_qty, sum(received_qty)::DOUBLE AS received,
                    sum(sold_qty)::DOUBLE AS sold, sum(end_qty)::DOUBLE AS end_qty FROM w.agg_stock_balance GROUP BY 1),
                m AS (SELECT product_key, sum(sales_cents)::DOUBLE / 100 AS revenue FROM w.agg_sales_month GROUP BY 1)
            SELECT p.brand, p.description, p.classification_name AS category, coalesce(p.size, 'Không rõ') AS size,
                v.vendor_name AS vendor, p.list_price_cents::DOUBLE / 100 AS price,
                p.purchase_price_cents::DOUBLE / 100 AS cost, b.* EXCLUDE (product_key), coalesce(m.revenue, 0) AS revenue,
                CASE WHEN b.begin_qty > 0 THEN {YEAR_DAYS}
                    ELSE date_diff('day', strptime(f.k::VARCHAR, '%Y%m%d')::DATE, DATE '2024-12-31') + 1 END AS active_days
            FROM b JOIN w.dim_product p USING (product_key) LEFT JOIN m USING (product_key)
            LEFT JOIN first_seen f USING (product_key)
            LEFT JOIN g.purchase_prices pp ON pp.brand = p.brand
            LEFT JOIN w.dim_vendor v ON v.vendor_number = pp.vendor_number
            ORDER BY p.brand""")
        d["stock_value"] = d["end_qty"] * d["cost"]
        d["margin"] = np.where((d["price"] > 0) & (d["cost"] > 0), 1 - d["cost"] / d["price"], np.nan)
        d["daily_sold"] = d["sold"] / d["active_days"]
        d["cover"] = np.where(d["end_qty"] > 0, np.inf, np.nan)
        sold = d["sold"] > 0
        d.loc[sold, "cover"] = d.loc[sold, "end_qty"] / d.loc[sold, "daily_sold"]
        d["slow"] = (d["end_qty"] > 0) & (d["active_days"] >= MIN_ACTIVE) & (d["cover"] >= SLOW_DAYS)
        d["abc"] = abc_class(d["revenue"])
        d["price_band"] = pd.cut(d["price"], [0, 10, 20, 50, np.inf], right=False,
                                 labels=["Dưới 10", "10 đến 20", "20 đến 50", "Từ 50"]).astype(object)
        return d

    def plan(self) -> None:
        _table(CHART_PLAN, "0_ke_hoach_bieu_do")

    # ------------------------------------------------------------ 1. hồ sơ và chất lượng
    def profile(self) -> None:
        """Hồ sơ mọi cột của 6 bảng nguồn; hiện bản gom theo bảng, bản chi tiết lưu CSV."""
        names = {"begin_inventory": "Tồn đầu kỳ", "end_inventory": "Tồn cuối kỳ", "purchase_prices": "Danh mục giá",
                 "purchases": "Nhập hàng", "sales": "Bán hàng", "vendor_invoice": "Hóa đơn nhà cung cấp"}
        parts = [self.q(f"SUMMARIZE g.{t}").query("column_name != 'row_no'").assign(table=t) for t in names]
        cols = pd.concat(parts)[["table", "column_name", "column_type", "count", "null_percentage", "approx_unique",
                                 "min", "max"]]
        cols["null_percentage"] = cols["null_percentage"].astype(float)
        _table(cols, "1_1_ho_so_cot", show=False)
        out = cols.groupby("table", sort=False).agg(
            rows=("count", "first"), cols=("column_name", "size"),
            null_cols=("null_percentage", lambda s: int((s > 0).sum())), worst=("null_percentage", "max")).reset_index()
        out["table"] = out["table"].map(names)
        _table(out.set_axis(["Bảng", "Số dòng", "Số cột", "Số cột có ô trống", "% trống cao nhất"], axis=1), "1_2_ho_so_bang")

    def issues(self) -> None:
        """Danh mục lỗi nguồn, mức ảnh hưởng và cách tiền xử lý."""
        def one(sql: str) -> list[float]:
            return [float(x) for x in self.con.execute(sql).fetchall()[0]]

        appr, inv = one("SELECT count(*) FILTER (trim(coalesce(approval, '')) = ''), count(*) FROM g.vendor_invoice")
        pad, zero, dot, ns = one("""SELECT count(*) FILTER (vendor_name <> trim(vendor_name)),
            count(*) FILTER (sales_price_cents = 0), count(*) FILTER (volume LIKE '%.0'), count(*) FROM g.sales""")
        wrong, review = one("SELECT count(*) FILTER (po_number <> invoice_po_number), sum(needs_review) FROM w.audit_po_match")
        city, ne = one("SELECT count(*) FILTER (trim(coalesce(city, '')) = ''), count(*) FROM g.end_inventory")
        z2, npu = one("SELECT count(*) FILTER (purchase_price_cents = 0), count(*) FROM g.purchases")
        unk, npp = one("""SELECT count(*) FILTER (trim(coalesce(volume, '')) IN ('', 'Unknown')
                          OR trim(coalesce(size, '')) IN ('', 'Unknown')), count(*) FROM g.purchase_prices""")
        names, nv = one("SELECT count(*) FILTER (name_count > 1), count(*) FROM w.dim_vendor WHERE vendor_key > 0")
        closed = float((self.day["revenue"] == 0).sum())
        d = pd.DataFrame([
            ("Volume ghi dạng 750.0", "sales", dot, ns, "Ép về số"),
            ("Approval để trống", "vendor_invoice", appr, inv, "Giữ NULL, không dùng để lọc"),
            ("VendorName thừa khoảng trắng", "sales", pad, ns, "TRIM, nối bằng mã"),
            ("Số PO trên hóa đơn sai", "vendor_invoice", wrong, inv, f"Dùng audit_po_match, rà {vn(review)} cặp"),
            ("Nhà cung cấp có hai tên", "dim_vendor", names, nv, "Gộp theo mã"),
            ("Thiếu City", "end_inventory", city, ne, "Lấy theo Store từ tồn đầu kỳ"),
            ("Ngày không có doanh thu", "sales", closed, YEAR_DAYS, "Loại khi tính bình quân ngày"),
            ("Size hoặc Volume không rõ", "purchase_prices", unk, npp, "Gán nhóm Không rõ"),
            ("Giá mua bằng 0", "purchases", z2, npu, "Loại khi tính biên"),
            ("Giá bán bằng 0", "sales", zero, ns, "Loại khi tính giá"),
        ], columns=["Vấn đề", "Bảng", "Số dòng", "Tổng", "Tiền xử lý"])
        d.insert(4, "% ảnh hưởng", d["Số dòng"] / d["Tổng"] * 100)
        d[["Số dòng", "Tổng"]] = d[["Số dòng", "Tổng"]].astype(int)
        d = d.sort_values("% ảnh hưởng", ascending=False)
        _table(d, "1_3_van_de_chat_luong")
        ok = self.q("""SELECT check_code AS "Mã", description AS "Vi phạm được kiểm", violations AS "Số vi phạm"
                       FROM w.dq_result WHERE passed = 1 AND check_code NOT LIKE 'REF%' ORDER BY stage, 1""")
        _table(ok, "1_4_kiem_tra_dat", show=False)
        big = int((d["% ảnh hưởng"] > 10).sum())
        fig, ax = _figure(f"{big} trong {len(d)} vấn đề ở nguồn chạm hơn 10% số dòng, phải xử lý trước", size=(12.5, 6.4))
        s = d.iloc[::-1]
        ax.barh(s["Vấn đề"], s["% ảnh hưởng"], height=0.66, color=np.where(s["% ảnh hưởng"] > 10, ACCENT, BLUE))
        for y, (p, n) in enumerate(zip(s["% ảnh hưởng"], s["Số dòng"])):
            ax.text(p + 1, y, f"{vn(p, 1) if p >= 0.1 else '<0,1'}% ({vn(n)})", va="center", fontsize=14)
        ax.set(xlim=(0, 124), xlabel="% số dòng của bảng bị ảnh hưởng (số dòng)", xticks=range(0, 101, 20))
        _save(fig, "1_1_van_de_chat_luong")

    def balance(self) -> None:
        pairs, bad = self.con.execute("SELECT count(*), count(*) FILTER (begin_qty + received_qty - sold_qty <> end_qty) "
                                      "FROM w.agg_stock_balance").fetchall()[0]
        b, r, s, e = (self.store[c].sum() for c in ("begin_qty", "received", "sold", "end_qty"))
        _table(pd.DataFrame({"Chỉ tiêu": ["Tồn đầu", "Nhập", "Bán", "Tồn cuối", "Nhập dư", "Cặp đã kiểm", "Cặp lệch"],
                             "Giá trị": [int(x) for x in (b, r, s, e, e - b, pairs, bad)]}), "1_5_can_doi_ton", show=False)
        fig, ax = _figure(f"Số liệu cân khớp ở {vn(pairs - bad)}/{vn(pairs)} cặp cửa hàng và mặt hàng: nhập dư {vn(e - b)} đơn vị",
                          size=(14, 6.4))
        ax.bar(["Tồn đầu", "Nhập", "Bán", "Tồn cuối"], [b, r, s, e], bottom=[0, b, b + r - s, 0], width=0.62,
               color=[LIGHT, ACCENT, NAVY, LIGHT])
        for x, (y, t) in enumerate([(b, vn(b)), (b + r, "+" + vn(r)), (b + r, "−" + vn(s)),
                                    (e, f"{vn(e)}\n(+{vn((e / b - 1) * 100, 1)}%)")]):
            ax.text(x, y + 5e5, t, ha="center", fontsize=16, fontweight="bold")
        for x, y in enumerate([b, b + r, e]):
            ax.plot([x + 0.31, x + 0.69], [y, y], color=GRAY, lw=1.5)
        ax.set(ylabel="Triệu đơn vị hàng", ylim=(0, 43e6))
        ax.yaxis.set_major_formatter(_ticks(1e6))
        _save(fig, "1_2_can_doi_ton_kho")

    def po_mismatch(self) -> None:
        d = self.q("""SELECT strftime(po_order_date::DATE, '%Y-%m') AS m, count(*) FILTER (po_number = invoice_po_number) AS ok,
                count(*) FILTER (po_number <> invoice_po_number) AS bad
            FROM w.audit_po_match WHERE po_number IS NOT NULL GROUP BY 1 ORDER BY 1""")
        _table(d.set_axis(["Tháng đặt", "Đúng số PO", "Sai số PO"], axis=1), "1_6_po_sai_theo_thang", show=False)
        late = d[d["m"] >= "2024-10"][["ok", "bad"]].sum()
        fig, ax = _figure(f"Từ tháng 10, {vn(late['bad'] / late.sum() * 100)}% hóa đơn mang sai số PO: phải nối qua bảng ghép")
        ax.bar(d["m"], d["ok"], width=0.66, color=BLUE, label="Đúng số PO")
        ax.bar(d["m"], d["bad"], bottom=d["ok"], width=0.66, color=ACCENT, label="Sai số PO")
        for x, (o, w) in enumerate(zip(d["ok"], d["bad"])):
            if w:
                ax.text(x, o + w + 8, vn(w), ha="center", fontsize=14, color=ACCENT, fontweight="bold")
        ax.set(ylabel="Số hóa đơn", xlabel="Tháng đặt hàng", ylim=(0, 610))
        ax.set_xticks(range(len(d)), [f"{int(m[5:])}" + (f"\n{m[:4]}" if i < 2 else "") for i, m in enumerate(d["m"])])
        ax.legend(ncols=2, loc="upper left")
        _save(fig, "1_3_hoa_don_sai_po")

    def weekday_label(self) -> None:
        """Hai ngày nghỉ của 2024 trùng lễ 2016: nhãn thứ theo lịch 2024 nhiều khả năng lệch ba ngày."""
        closed = self.day.loc[self.day["revenue"] == 0, "date"].dt.strftime("%d/%m").tolist()
        g = self.day[self.day["revenue"] > 0].groupby("weekday").agg(revenue=("revenue", "mean"))
        g["received"] = self.day.groupby("weekday")["received"].mean()
        g["label"] = WEEKDAYS
        g["shifted"] = [WEEKDAYS[(i - 3) % 7] for i in range(7)]
        _table(g[["label", "shifted", "revenue", "received"]].set_axis(
            ["Thứ theo dim_date", "Thứ theo lịch 2016", "Doanh thu bình quân ngày", "Lượng nhập bình quân ngày"], axis=1),
            "1_7_kiem_tra_nhan_thu", show=False)

        def short(s: str) -> str:
            return s.replace("Thứ ", "").replace("Chủ Nhật", "CN")

        fig, axes = _figure("Nhãn thứ đáng ngờ: bán mạnh nhất vào Thứ Hai, Thứ Ba", 1, 2, size=(14.5, 6))
        for ax, c, t, sc, d in ((axes[0], "revenue", "Doanh thu bình quân ngày (triệu USD)", 1e6, 2),
                                (axes[1], "received", "Lượng nhập bình quân ngày (nghìn đơn vị)", 1e3, 0)):
            ax.bar(range(7), g[c] / sc, width=0.66,
                   color=[ACCENT if c == "revenue" and i < 2 else BLUE for i in range(7)])
            for x, v in enumerate(g[c] / sc):
                ax.text(x, v, vn(v, d), ha="center", va="bottom", fontsize=14)
            ax.set_title(t)
            ax.set_xticks(range(7), [f"{short(a)}\n({short(b)})" for a, b in zip(g["label"], g["shifted"])])
            ax.yaxis.set_major_formatter(_ticks(d=1 if d else 0))
            ax.locator_params(axis="y", nbins=5, steps=[1, 2, 5, 10])
        fig.supxlabel(f"Thứ trong dim_date (trong ngoặc: thứ theo lịch 2016). Hai ngày không bán {' và '.join(closed)} "
                      "là Phục Sinh và Lễ Tạ ơn 2016", fontsize=15)
        _save(fig, "1_4_nhan_thu")

    # ------------------------------------------------------------ 2. phân phối
    def describe(self) -> None:
        """Thống kê mô tả trên toàn bộ dòng bán và mặt hàng, kèm ngoại lệ theo IQR trên log10."""
        line = self.q("SELECT *, price * qty AS amount FROM sales_line WHERE price > 0")
        k = self.sku
        fields = [("Giá bán (USD)", line["price"], line["n"]), ("Lượng mỗi dòng bán", line["qty"], line["n"]),
                  ("Doanh thu mỗi dòng (USD)", line["amount"], line["n"])]
        fields += [(t, k.loc[k[c].gt(0) & np.isfinite(k[c]), c], None) for t, c in (
            ("Lượng bán mỗi mặt hàng", "sold"), ("Tồn cuối mỗi mặt hàng", "end_qty"),
            ("Vốn tồn mỗi mặt hàng (USD)", "stock_value"), ("Số ngày tồn", "cover"))]
        po = self.q("SELECT po_amount::DOUBLE AS a, days_to_full_receipt::INT AS d FROM w.mart_01_procurement")
        fr = self.q("SELECT freight_rate::DOUBLE * 100 AS f FROM w.mart_02_freight_ap")
        fields += [("Giá trị đơn mua (USD)", po["a"], None), ("Số ngày nhận đủ hàng", po["d"], None),
                   ("Cước trên tiền hàng (%)", fr["f"], None)]
        rows = []
        for name, x, w in fields:
            x = x.to_numpy(float)
            w = np.ones(len(x)) if w is None else w.to_numpy(float)
            o = np.argsort(x)
            x, w = x[o], w[o]
            cum, n = np.cumsum(w), w.sum()
            p25, med, p75, p99 = (x[np.searchsorted(cum, p * n)] for p in (0.25, 0.5, 0.75, 0.99))
            mean = (x * w).sum() / n
            sd = np.sqrt((w * (x - mean) ** 2).sum() / (n - 1))
            lx, lo, hi = np.log10(x), np.log10(p25), np.log10(p75)
            out = w[(lx < lo - 1.5 * (hi - lo)) | (lx > hi + 1.5 * (hi - lo))].sum()
            rows.append((name, int(n), mean, sd, p25, med, p75, p99, x[-1], (w * (x - mean) ** 3).sum() / n / sd ** 3, out / n * 100))
        _table(pd.DataFrame(rows, columns=["Trường", "n", "Trung bình", "Độ lệch chuẩn", "P25", "Trung vị", "P75", "P99",
                                           "Lớn nhất", "Skew", "% ngoại lệ (IQR, log)"]), "2_1_thong_ke_mo_ta")

    def histograms(self) -> None:
        self.q("SELECT * FROM sales_line WHERE price > 0").to_csv(TMP / "sales_line.csv", index=False)
        self._export_cover()
        _run_r("histograms", "2_1_phan_phoi")

    def _export_cover(self) -> None:
        self.sku.loc[np.isfinite(self.sku["cover"]) & self.sku["cover"].gt(0), ["abc", "cover"]].to_csv(TMP / "cover.csv", index=False)

    def pareto_vendor(self, top: int = 18) -> None:
        d = self.q("""SELECT v.vendor_name AS vendor, sum(sales_cents)::DOUBLE / 100 AS revenue
            FROM w.fact_sales_daily JOIN w.dim_vendor v USING (vendor_key) GROUP BY v.vendor_number, 1 ORDER BY 2 DESC""")
        d["share"] = d["revenue"] / d["revenue"].sum() * 100
        d["cum"] = d["share"].cumsum()
        _table(d.set_axis(["Nhà cung cấp", "Doanh thu (USD)", "Tỷ trọng %", "Lũy kế %"], axis=1), "2_2_pareto_nha_cung_cap", show=False)
        n80 = int((d["cum"] < 80).sum()) + 1
        fig, ax = _figure(f"{n80} trong {len(d)} nhà cung cấp tạo 80% doanh thu", size=(16, 7))
        h = d.head(top)
        ax.bar(range(top), h["revenue"] / 1e6, width=0.62, color=[NAVY if i < n80 else GRAY for i in range(top)])
        for x, v in enumerate(h["revenue"] / 1e6):
            ax.text(x, v + 0.8, vn(v, 1), ha="center", fontsize=13)
        ax.set_xticks(range(top), [self._short_vendor(n) for n in h["vendor"]], fontsize=11)
        ax.set(ylabel="Doanh thu (triệu USD)", ylim=(0, 105))
        ax2 = ax.twinx()
        ax2.plot(range(top), h["cum"], color=ACCENT, marker="o", ms=8)
        ax2.axhline(80, color=GRAY, lw=1.5, zorder=0)
        ax2.set(ylim=(0, 105), ylabel="% doanh thu lũy kế")
        ax2.spines["right"].set_visible(True)
        ax2.yaxis.label.set_color(ACCENT)
        ax2.text(top - 0.6, h["cum"].iloc[-1] + 3, f"{vn(h['cum'].iloc[-1])}%", ha="right", color=ACCENT, fontweight="bold")
        _save(fig, "2_2_pareto_nha_cung_cap")

    @staticmethod
    def _short_vendor(name: str) -> str:
        drop = {"INC", "LLC", "CORP", "CO", "COMPANY", "COMPANIES", "USA", "NORTH", "AMERICA", "OF", "NE", "LTD", "E", "&", "J"}
        words = [w for w in name.replace("/", " ").replace(".", "").split() if w not in drop]
        return "\n".join(textwrap.wrap(" ".join(words[:3]).title(), 9, break_long_words=False, break_on_hyphens=True)[:2])

    def pareto_sku(self) -> None:
        d = self.sku.sort_values("revenue", ascending=False)
        x = np.arange(1, len(d) + 1) / len(d) * 100
        rev, stock = ((d[c].fillna(0).cumsum() / d[c].sum() * 100).to_numpy() for c in ("revenue", "stock_value"))
        grid = np.arange(5, 101, 5)
        pos = np.minimum(np.searchsorted(x, grid - 1e-9), len(d) - 1)
        _table(pd.DataFrame({"% mặt hàng": grid, "% doanh thu": rev[pos], "% vốn tồn": stock[pos]}), "2_3_pareto_mat_hang", show=False)
        at = pos[3]
        fig, ax = _figure(f"20% mặt hàng đầu tạo {vn(rev[at])}% doanh thu nhưng chỉ giữ {vn(stock[at])}% vốn tồn")
        ax.axvline(20, color=GRAY, lw=1.5, zorder=0)
        for s, c, t, x0, dy, ha in ((rev, NAVY, "Doanh thu", 18.5, 6, "right"), (stock, ACCENT, "Vốn tồn cuối", 22.5, -8, "left")):
            ax.plot(x, s, color=c)
            ax.plot(20, s[at], "o", color=c, ms=10)
            ax.text(x0, s[at] + dy, f"{t} {vn(s[at])}%", color=c, fontsize=16, fontweight="bold", ha=ha)
        ax.set(xlim=(0, 100), ylim=(0, 103), ylabel="% lũy kế",
               xlabel=f"% mặt hàng, xếp từ doanh thu cao xuống thấp ({vn(len(d))} mặt hàng)")
        _save(fig, "2_3_pareto_mat_hang")

    # ------------------------------------------------------------ 3. đặc trưng
    def categories(self) -> None:
        rows = []
        for t, c in (("Nhóm hàng", "category"), ("Quy cách", "size"), ("Dải giá (USD)", "price_band"),
                     ("Nhà cung cấp", "vendor"), ("Hạng ABC", "abc")):
            g = self.sku.groupby(c).agg(sku=("brand", "size"), revenue=("revenue", "sum"), stock=("stock_value", "sum"))
            g = (g / g.sum() * 100).rename_axis("value").reset_index()
            rows.append(g.assign(field=t, distinct=len(g)))
        d = pd.concat(rows)[["field", "distinct", "value", "sku", "revenue", "stock"]]
        head = ["Trường", "Số giá trị", "Giá trị", "% mặt hàng", "% doanh thu", "% vốn tồn"]
        _table(d.set_axis(head, axis=1), "3_1_dac_trung_phan_loai", show=False)
        top = d.sort_values("revenue", ascending=False).drop_duplicates("field")
        _table(top.set_axis([*head[:2], "Giá trị doanh thu cao nhất", *head[3:]], axis=1), "3_2_gia_tri_noi_bat")
        s = d[d["field"] == "Quy cách"].set_index("value").loc["1750mL"]
        fig, axes = _figure(f"Chai 1750mL chỉ chiếm {vn(s['sku'], 1)}% mặt hàng nhưng tạo {vn(s['revenue'])}% doanh thu", 1, 3,
                            size=(15, 6), width_ratios=[2, 5, 4])
        for ax, f in zip(axes, ("Nhóm hàng", "Quy cách", "Dải giá (USD)")):
            g = d[d["field"] == f].set_index("value")
            g = (g.reindex(["Dưới 10", "10 đến 20", "20 đến 50", "Từ 50"]) if f.startswith("Dải")
                 else g.sort_values("revenue", ascending=False).head(5))
            x = np.arange(len(g))
            for off, c, col, lab in ((-0.2, "sku", GRAY, "% mặt hàng"), (0.2, "revenue", NAVY, "% doanh thu")):
                ax.bar(x + off, g[c], 0.4, color=col, label=lab)
                for i, v in zip(x, g[c]):
                    ax.text(i + off, v + 1, vn(v, int(v < 10)), ha="center", fontsize=12)
            ax.set_xticks(x, [str(i).replace(" đến ", "–") for i in g.index], fontsize=13)
            ax.set(title=f + (" (5 loại đầu)" if f == "Quy cách" else ""), ylim=(0, 92))
        axes[0].set_ylabel("%")
        axes[2].legend(loc="upper right")
        _save(fig, "3_1_dac_trung_phan_loai")

    def abc_mix(self) -> None:
        k = self.sku
        d = pd.DataFrame({"Số mặt hàng": k.groupby("abc").size(), "Doanh thu": k.groupby("abc")["revenue"].sum(),
                          "Lượng tồn tăng ròng": (k["end_qty"] - k["begin_qty"]).groupby(k["abc"]).sum(),
                          "Vốn tồn cuối": k.groupby("abc")["stock_value"].sum(),
                          "Vốn tồn chậm": k[k["slow"]].groupby("abc")["stock_value"].sum()}).reindex(list("ABC")).fillna(0)
        p = d / d.sum() * 100
        _table(p.T.rename_axis("Chỉ tiêu (%)").reset_index(), "3_3_co_cau_abc", show=False)
        sens = []
        for t in (120, SLOW_DAYS, 270):
            v = k.loc[(k["end_qty"] > 0) & (k["active_days"] >= MIN_ACTIVE) & (k["cover"] >= t), "stock_value"]
            sens.append((t, len(v), v.sum() / 1e6, v.sum() / k["stock_value"].sum() * 100))
        _table(pd.DataFrame(sens, columns=["Ngưỡng ngày tồn", "Số mặt hàng chậm", "Vốn (triệu USD)", "% vốn tồn"]),
               "3_4_do_nhay_nguong_cham")
        fig, ax = _figure(f"Hàng dư chủ yếu ở hạng A ({vn(p.loc['A', 'Lượng tồn tăng ròng'])}%), còn "
                          f"{vn(d['Vốn tồn chậm'].sum() / 1e6, 1)} triệu USD tồn chậm dồn vào hạng C ({vn(p.loc['C', 'Vốn tồn chậm'])}%)",
                          size=(13, 6.8))
        left = np.zeros(p.shape[1])
        for c, col in zip("ABC", (NAVY, LIGHT, ACCENT)):
            v = p.loc[c].to_numpy()
            ax.barh(p.columns, v, left=left, color=col, height=0.62, label=f"Hạng {c}")
            for y, (a, b) in enumerate(zip(left, v)):
                if b >= 4:
                    ax.text(a + b / 2, y, f"{vn(b)}%", ha="center", va="center", fontsize=16, fontweight="bold",
                            color=INK if c == "B" else "white")
            left += v
        ax.invert_yaxis()
        ax.set(xlim=(0, 100), xlabel=f"% (tồn chậm: đủ bán từ {SLOW_DAYS} ngày, đã kinh doanh ít nhất {MIN_ACTIVE} ngày)")
        fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncols=3)
        _save(fig, "3_2_co_cau_abc")

    def cover_box(self) -> None:
        self._export_cover()
        _run_r("cover_box", "3_3_ngay_ton_theo_abc")

    def fact_correlation(self) -> None:
        names = {"price": "Giá bán", "margin": "Biên đơn vị", "begin_qty": "Tồn đầu", "received": "Nhập", "sold": "Bán",
                 "revenue": "Doanh thu", "end_qty": "Tồn cuối", "cover": "Số ngày tồn"}
        x = self.sku[list(names)].replace(np.inf, np.nan).rename(columns=names)
        x["Số ngày tồn"] = x["Số ngày tồn"].where(x["Tồn cuối"] > 0)   # hàng đã hết không có số ngày tồn
        x = x[x["Giá bán"] > 0]
        r = x.corr("spearman")
        _table(r.rename_axis("Trường").reset_index(), "3_5_tuong_quan_fact", show=False)
        fig, ax = _figure(f"Nhập bám sát bán (ρ = {vn(r.loc['Nhập', 'Bán'], 2)}); hàng bán càng ít thì "
                          f"số ngày tồn càng dài (ρ = {vn(r.loc['Số ngày tồn', 'Bán'], 2)})", size=(13.5, 7.6))
        low = r.iloc[1:, :-1]
        sns.heatmap(low, mask=np.triu(np.ones(low.shape, bool), 1), cmap=DIV, vmin=-1, vmax=1, ax=ax, linewidths=2,
                    annot=low.map(lambda v: vn(v, 2)), fmt="", annot_kws={"size": 16},
                    cbar_kws={"label": f"Spearman ρ, {vn(len(x))} mặt hàng", "format": _ticks(d=1), "ticks": [-1, -0.5, 0, 0.5, 1]})
        ax.set(xlabel="", ylabel="")
        ax.tick_params(length=0, rotation=0)
        _save(fig, "3_4_tuong_quan_fact")

    def dim_association(self) -> None:
        """Dim với fact: eta bình phương trên hạng. Dim với dim: Cramér V hiệu chỉnh."""
        a = self.q("""SELECT store_key AS "Cửa hàng", p.brand, b.begin_qty::DOUBLE AS "Tồn đầu", b.received_qty::DOUBLE AS "Nhập",
            b.sold_qty::DOUBLE AS "Bán", b.end_qty::DOUBLE AS "Tồn cuối"
            FROM w.agg_stock_balance b JOIN w.dim_product p USING (product_key)""")
        dims = {"category": "Nhóm hàng", "size": "Quy cách", "price_band": "Dải giá", "vendor": "Nhà cung cấp"}
        a = a.merge(self.sku[["brand", *dims]].rename(columns=dims), on="brand")
        t = self.q("""SELECT d.month AS "Tháng", d.weekday AS "Thứ", store_key AS "Cửa hàng", coalesce(s.qty, 0)::DOUBLE AS "Bán",
            coalesce(r.qty, 0)::DOUBLE AS "Nhập" FROM sales_day s FULL JOIN receipt_day r USING (date_key, store_key)
            JOIN w.dim_date d USING (date_key)""")
        facts = ["Tồn đầu", "Nhập", "Bán", "Tồn cuối"]
        e1 = pd.DataFrame({f: {g: correlation_ratio(a[f], a[g]) for g in ["Cửa hàng", *dims.values()]} for f in facts})
        e2 = pd.DataFrame({f: {"Cửa hàng": correlation_ratio(t[f], t["Cửa hàng"])} | {
            g: correlation_ratio(t[f], t[g], within=t["Cửa hàng"]) for g in ("Tháng", "Thứ")} for f in ("Nhập", "Bán")})
        k, dd = self.sku.rename(columns=dims | {"abc": "Hạng ABC"}), [*dims.values(), "Hạng ABC"]
        v = pd.DataFrame({i: {j: 1.0 if i == j else cramers_v(k[i], k[j]) for j in dd} for i in dd})
        for m, n in ((e1, "3_6_dim_fact_mat_hang"), (e2, "3_7_dim_fact_ngay"), (v, "3_8_dim_dim")):
            _table(m.rename_axis("Chiều").reset_index(), n, show=False)
        fig, axes = _figure(f"Trong từng cửa hàng, thứ giải thích {vn(e2.loc['Thứ', 'Bán'] * 100)}% khác biệt thứ hạng lượng bán, "
                            f"tháng {vn(e2.loc['Tháng', 'Bán'] * 100)}%", 1, 3, size=(17, 6.6), width_ratios=[4, 2.4, 4.6])
        low = v.iloc[1:, :-1]
        for ax, m, title, mask in (
                (axes[0], e1, "Dim và fact: mặt hàng (η²)", None),
                (axes[1], e2, "Dim và fact: ngày (η²)*", None),
                (axes[2], low, "Dim và dim (Cramér V)", np.triu(np.ones(low.shape, bool), 1))):
            sns.heatmap(m, mask=mask, cmap=SEQ, vmin=0, vmax=1, ax=ax, linewidths=2, annot=m.map(lambda x: vn(x, 2)), fmt="",
                        annot_kws={"size": 15}, cbar=ax is axes[2], cbar_kws={"format": _ticks(d=1)})
            ax.set_title(title, fontsize=15)
            ax.set(xlabel="", ylabel="")
            ax.set_xticks(ax.get_xticks(), [str(c).replace(" ", "\n", 1) for c in m.columns], rotation=0, fontsize=13)
            ax.set_yticks(ax.get_yticks(), [str(c).replace(" ", "\n", 1) for c in m.index], rotation=0, fontsize=13)
            ax.tick_params(length=0)
        fig.supxlabel("η² tính trên thứ hạng. * Tháng và Thứ tính trong từng cửa hàng", fontsize=14)
        _save(fig, "3_5_lien_he_dim")

    def sku_scatter(self) -> None:
        k = self.sku[(self.sku["sold"] > 0) & (self.sku["end_qty"] > 0)]
        rest, slow, total = k[~k["slow"]], k[k["slow"]], self.sku[self.sku["slow"]]
        _table(total.nlargest(20, "stock_value")[["brand", "description", "vendor", "abc", "sold", "end_qty", "cover", "stock_value"]]
               .replace(np.inf, np.nan).set_axis(["Brand", "Mặt hàng", "Nhà cung cấp", "Hạng", "Bán", "Tồn cuối", "Số ngày tồn",
                                                  "Vốn tồn (USD)"], axis=1), "3_9_top_ton_cham", show=False)
        share = total["stock_value"].sum() / self.sku["stock_value"].sum() * 100
        fig, ax = _figure(f"{vn(len(total))} mặt hàng đủ bán từ {SLOW_DAYS} ngày đang giữ {vn(share)}% vốn tồn", size=(12.5, 7))
        ax.scatter(rest["daily_sold"], rest["end_qty"], s=14, color=BLUE, alpha=0.35, lw=0, label="Còn lại", rasterized=True)
        ax.scatter(slow["daily_sold"], slow["end_qty"], s=16, color=ACCENT, alpha=0.55, lw=0, label="Tồn chậm", rasterized=True)
        x = np.array([2e-3, 1000])
        for days, at in ((30, 400), (SLOW_DAYS, 90)):
            ax.plot(x, x * days, color=INK, lw=1.6)
            ax.text(at, at * days * (1.5 if days > 30 else 0.45), f"{days} ngày", ha="right" if days > 30 else "left", fontsize=14)
        ax.set(xscale="log", yscale="log", xlim=(2e-3, 1500), ylim=(0.8, 4e4), xlabel="Lượng bán bình quân ngày (thang log)",
               ylabel="Tồn cuối (đơn vị, thang log)")
        for a in (ax.xaxis, ax.yaxis):
            a.set_major_formatter(FuncFormatter(lambda v, _: vn(v, max(0, -int(np.floor(np.log10(v)))))))
        ax.legend(markerscale=3, loc="upper left")
        _save(fig, "3_6_toc_do_ban_va_ton")

    def excel_regression(self) -> None:
        """Descriptive Statistics, Correlation, Regression của Excel; loại cửa hàng 46 đã đóng (tồn cuối bằng 0)."""
        from .excel_tool import run_toolpak

        d = self.store[self.store["end_qty"] > 0].reset_index(drop=True)
        png = FIG / "3_7_hoi_quy_cua_hang_excel.png"
        res = run_toolpak(d, TAB / "3_10_excel_data_analysis.xlsx", png, PDF / f"{png.stem}.pdf", FOCUS_STORES)
        fit = stats.linregress(d["daily_sold"], d["end_qty"])
        if not np.allclose([res["slope"], res["intercept"], res["r2"]], [fit.slope, fit.intercept, fit.rvalue ** 2], rtol=1e-6):
            raise ValueError("Hồi quy Excel khác SciPy")
        d["residual"] = d["end_qty"] - fit.intercept - fit.slope * d["daily_sold"]
        _table(d.nlargest(5, "residual")[["store", "city", "daily_sold", "end_qty", "residual"]]
               .set_axis(["Cửa hàng", "Thành phố", "Bán bình quân ngày", "Tồn cuối", "Vượt mức dự báo"], axis=1), "3_11_cua_hang_vuot_muc")
        display(Image(png, width=1000))

    def store_change(self) -> None:
        d = self.store.sort_values("change", ascending=False).reset_index(drop=True)
        hot = d["store"].isin(FOCUS_STORES)
        _table(d, "3_12_ton_theo_cua_hang", show=False)
        fig, ax = _figure(f"Ba cửa hàng {', '.join(map(str, FOCUS_STORES))} chiếm {vn(d.loc[hot, 'change'].sum() / d['change'].sum() * 100)}% "
                          "lượng tồn tăng ròng")
        ax.bar(d.index, d["change"] / 1e3, width=0.75, color=np.where(hot, ACCENT, BLUE))
        ax.axhline(0, color=INK, lw=1.6)
        notes = {46: "Cửa hàng 46 (ngừng bán cuối tháng 7)", 81: "Cửa hàng 81 (bán từ cuối tháng 8)"}
        for i, s in d.iterrows():
            label = notes.get(s["store"], f"Cửa hàng {int(s['store'])}")
            if hot[i]:
                ax.text(i + 0.7, s["change"] / 1e3, f"{label}: +{vn(s['change'])}", va="center", fontsize=14, color=ACCENT, fontweight="bold")
            elif s["store"] == 46:
                ax.text(i - 0.8, s["change"] / 1e3, f"{label}: −{vn(-s['change'])}", ha="right", va="center", fontsize=14)
        ax.set(ylabel="Tồn cuối trừ tồn đầu (nghìn đơn vị)", xlabel=f"{len(d)} cửa hàng, xếp từ tăng nhiều đến giảm nhiều", xticks=[])
        ax.yaxis.set_major_formatter(_ticks())
        _save(fig, "3_8_ton_tang_theo_cua_hang")

    # ------------------------------------------------------------ 4. khuynh hướng, mùa vụ
    def monthly_flow(self) -> None:
        m = self.day.groupby("month")[["received", "sold", "revenue"]].sum()
        m["net"] = m["received"] - m["sold"]
        open_days = self.day[self.day["revenue"] > 0]
        m["index"] = open_days.groupby("month")["revenue"].mean() / open_days["revenue"].mean() * 100
        _table(m.reset_index().set_axis(["Tháng", "Nhập", "Bán", "Doanh thu (USD)", "Nhập trừ bán", "Chỉ số mùa vụ"], axis=1),
               "4_1_nhap_ban_thang")
        hot = int(m["net"].idxmax())
        by = self.q(f"""SELECT store, sum(q)::DOUBLE AS net FROM (SELECT date_key, store_key, qty AS q FROM receipt_day UNION ALL
                SELECT date_key, store_key, -qty FROM sales_day) JOIN w.dim_date d USING (date_key)
            JOIN (SELECT store_key, store_number AS store FROM w.dim_store) USING (store_key)
            WHERE d.month = {hot} GROUP BY 1 ORDER BY 2 DESC""")
        _table(by.set_axis(["Cửa hàng", f"Nhập trừ bán tháng {hot}"], axis=1), "4_5_nhap_du_thang_theo_cua_hang", show=False)
        two = by.head(2)
        fig, (a, b) = _figure(f"Tháng {hot} nhập dư {vn(m.loc[hot, 'net'])} đơn vị, riêng cửa hàng {' và '.join(str(int(x)) for x in two['store'])} "
                              f"góp {vn(two['net'].sum() / m.loc[hot, 'net'] * 100)}%", 2, 1, size=(13, 7.6),
                              sharex=True, height_ratios=[3, 2])
        for c, col, t, dy in (("received", ACCENT, "Nhập", -0.05), ("sold", NAVY, "Bán", 0.05)):
            a.plot(m.index, m[c] / 1e6, color=col, marker="o", ms=8)
            a.text(12.15, m.loc[12, c] / 1e6 + dy, t, color=col, va="center", fontsize=16, fontweight="bold")
        a.set(ylabel="Triệu đơn vị", ylim=(0, 4.2))
        b.bar(m.index, m["net"] / 1e3, width=0.6, color=[ACCENT if i == hot else BLUE for i in m.index])
        b.axhline(0, color=INK, lw=1.6)
        for i, v in m["net"].items():
            b.text(i, v / 1e3 + (15 if v > 0 else -15), vn(v / 1e3), ha="center", va="bottom" if v > 0 else "top", fontsize=13)
        b.set(ylabel="Nhập trừ bán\n(nghìn đơn vị)", xlabel="Tháng năm 2024", ylim=(-500, 560), xlim=(0.5, 12.8))
        b.set_xticks(m.index)
        a.yaxis.set_major_formatter(_ticks(d=1))
        b.yaxis.set_major_formatter(_ticks())
        _save(fig, "4_1_nhap_ban_theo_thang")

    def stl(self) -> None:
        self.day[["date", "revenue"]].to_csv(TMP / "day.csv", index=False)
        _run_r("stl", "4_2_xu_huong_chu_ky_tuan")
        g = self.day.groupby(np.arange(len(self.day)) // 7)["revenue"].agg(["sum", "size"])
        t = mk.hamed_rao_modification_test(g.loc[g["size"] == 7, "sum"])
        s = pd.read_csv(TMP / "stl_strength.csv").iloc[0]
        _table(pd.DataFrame([("Mann-Kendall (Hamed-Rao) trên doanh thu tuần, p", t.p), ("Độ dốc Sen (USD mỗi tuần, gồm cả mùa vụ vì chỉ có một năm)", t.slope),
                             ("Độ mạnh xu hướng STL (0 đến 1)", s["trend"]), ("Độ mạnh chu kỳ tuần STL (0 đến 1)", s["weekly"])],
                            columns=["Chỉ tiêu", "Giá trị"]), "4_2_kiem_dinh_xu_huong")

    def weekday_month(self) -> None:
        d = self.day[self.day["revenue"] > 0].assign(wd=lambda x: (x["weekday"] - 4) % 7)
        p = d.pivot_table(index="wd", columns="month", values="revenue", aggfunc="mean") / 1e6
        p.index = WEEKDAYS
        _table(p.rename_axis("Thứ hiệu chỉnh").reset_index(), "4_3_doanh_thu_thu_thang", show=False)
        late = d["wd"].isin([4, 5])
        ratio = d.loc[late, "revenue"].mean() / d.loc[~late, "revenue"].mean()
        fig, ax = _figure(f"Nhịp tuần lặp lại cả năm: Thứ Sáu, Thứ Bảy bán gấp {vn(ratio, 1)} lần các ngày khác", size=(13.5, 6.4))
        sns.heatmap(p, cmap=SEQ, ax=ax, linewidths=2, annot=p.map(lambda v: vn(v, 1)), fmt="", annot_kws={"size": 15},
                    cbar_kws={"label": "Triệu USD mỗi ngày", "format": _ticks(d=1), "ticks": [0.5, 1, 1.5, 2, 2.5]})
        ax.set(xlabel="Tháng năm 2024", ylabel="Thứ hiệu chỉnh (giả định lịch 2016)")
        ax.tick_params(length=0, rotation=0)
        _save(fig, "4_3_thu_va_thang")

    def store_focus(self, store: int = 50) -> None:
        d = self.q(f"""SELECT d.month, sum(r)::DOUBLE AS received, sum(s)::DOUBLE AS sold FROM (
                SELECT date_key, store_key, qty AS r, 0 AS s FROM receipt_day UNION ALL
                SELECT date_key, store_key, 0, qty FROM sales_day) JOIN w.dim_date d USING (date_key)
            JOIN w.dim_store st USING (store_key) WHERE st.store_number = {int(store)} GROUP BY 1 ORDER BY 1""").set_index("month")
        net = d["received"] - d["sold"]
        hot = int(net.idxmax())
        _table(d.assign(net=net).reset_index().set_axis(["Tháng", "Nhập", "Bán", "Nhập trừ bán"], axis=1), f"4_4_cua_hang_{store}", show=False)
        top = self.q(f"""SELECT d.full_date::DATE AS date, r.qty::DOUBLE AS qty FROM receipt_day r JOIN w.dim_date d USING (date_key)
            JOIN w.dim_store st USING (store_key) WHERE st.store_number = {int(store)} ORDER BY r.qty DESC LIMIT 1""").iloc[0]
        fig, ax = _figure(f"Riêng ngày {top['date']:%d/%m}, cửa hàng {store} nhận {vn(top['qty'])} đơn vị, gấp "
                          f"{vn(top['qty'] / d.loc[hot, 'sold'], 1)} lần lượng bán cả tháng {hot}", size=(13.5, 6.4))
        for c, col, t, dy in (("received", ACCENT, "Nhập", -9), ("sold", NAVY, "Bán", 9)):
            ax.plot(d.index, d[c] / 1e3, color=col, marker="o", ms=8)
            ax.text(12.15, d.loc[12, c] / 1e3 + dy, t, color=col, va="center", fontsize=16, fontweight="bold")
        ax.text(hot + 0.2, d.loc[hot, "received"] / 1e3, f"Nhập {vn(d.loc[hot, 'received'])}, dư {vn(net[hot])}\n({vn(net[hot] / self.store['change'].sum() * 100)}% lượng dư cả năm của chuỗi)", color=ACCENT, va="center",
                fontsize=15, fontweight="bold")
        ax.text(hot, d.loc[hot, "sold"] / 1e3 - 24, f"Bán {vn(d.loc[hot, 'sold'])}", color=NAVY, ha="center", fontsize=15, fontweight="bold")
        ax.set(ylabel="Nghìn đơn vị", xlabel="Tháng năm 2024", ylim=(0, 350), xlim=(0.7, 12.9), xticks=d.index)
        _save(fig, f"4_4_cua_hang_{store}")
