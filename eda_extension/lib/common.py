"""Hạ tầng dùng chung cho eda_extension.

- Nguồn: 7 CSV trong data/raw/ (chỉ đọc). Không ghi gì vào data/.
- CSDL làm việc: eda_extension/work/vpa.duckdb (sinh lại được, bị gitignore).
- Bằng chứng: eda_extension/evidence/NN/*.csv|md|png.
- Nhật ký: mỗi nhóm trả về list[Item]; run_all.py hợp nhất thành progress.csv.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Iterable

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / "eda_extension"
RAW = ROOT / "data" / "raw"
STAGING_DB = ROOT / "data" / "interim" / "staging.db"
WORK = EXT / "work"
DB_PATH = WORK / "vpa.duckdb"
EVID = EXT / "evidence"
PROGRESS = EXT / "progress.csv"
CHECKLIST = ROOT / "docs" / "CHECKLIST_EDA_400.md"

SOURCES = {
    "begin_inventory": "begin_inventory.csv",
    "end_inventory": "end_inventory.csv",
    "purchase_prices": "purchase_prices.csv",
    "purchases": "purchases.csv",
    "sales": "sales.csv",
    "vendor_invoice": "vendor_invoice.csv",
    "vendor_sales_summary": "vendor_sales_summary.csv",
}

# Thứ tự cột theo từ điển §3 (để so E024/E026)
DICT_COLUMNS = {
    "begin_inventory": ["InventoryId", "Store", "City", "Brand", "Description", "Size", "onHand", "Price", "startDate"],
    "end_inventory": ["InventoryId", "Store", "City", "Brand", "Description", "Size", "onHand", "Price", "endDate"],
    "purchase_prices": ["Brand", "Description", "Price", "Size", "Volume", "Classification", "PurchasePrice", "VendorNumber", "VendorName"],
    "purchases": ["InventoryId", "Store", "Brand", "Description", "Size", "VendorNumber", "VendorName", "PONumber", "PODate",
                  "ReceivingDate", "InvoiceDate", "PayDate", "PurchasePrice", "Quantity", "Dollars", "Classification"],
    "sales": ["InventoryId", "Store", "Brand", "Description", "Size", "SalesQuantity", "SalesDollars", "SalesPrice", "SalesDate",
              "Volume", "Classification", "ExciseTax", "VendorNo", "VendorName"],
    "vendor_invoice": ["VendorNumber", "VendorName", "InvoiceDate", "PONumber", "PODate", "PayDate", "Quantity", "Dollars",
                       "Freight", "Approval"],
    "vendor_sales_summary": ["VendorNumber", "VendorName", "Brand", "Description", "PurchasePrice", "ActualPrice", "Volume",
                             "TotalPurchaseQuantity", "TotalPurchaseDollars", "TotalSalesQuantity", "TotalSalesPrice",
                             "TotalSalesDollars", "TotalExciseTax", "FreightCost", "GrossProfit", "ProfitMargin",
                             "StockTurnover", "SalestoPurchaseRatio"],
}
DICT_ROWS = {"begin_inventory": 206529, "end_inventory": 224489, "purchase_prices": 12261, "purchases": 2372474,
             "sales": 12825363, "vendor_invoice": 5543, "vendor_sales_summary": 10692}

STATUSES = ("TODO", "RUNNING", "BLOCKED", "DONE", "NA")
FIELDS = ["id", "status", "run_id", "input", "method", "expected", "observed", "delta", "evidence", "next_action"]


@dataclass
class Item:
    id: str
    status: str
    input: str = ""
    method: str = ""
    expected: str = ""
    observed: str = ""
    delta: str = ""
    evidence: str = ""
    next_action: str = ""
    run_id: str = ""

    def __post_init__(self):
        assert self.status in STATUSES, self.status
        if self.status == "DONE":
            assert self.evidence, f"{self.id}: DONE cần bằng chứng"


class Ctx:
    """Ngữ cảnh chạy một nhóm: kết nối DuckDB, thư mục bằng chứng, danh sách mục."""

    def __init__(self, group: int, con: duckdb.DuckDBPyConnection, run_id: str):
        self.group = group
        self.con = con
        self.run_id = run_id
        self.dir = EVID / f"{group:02d}"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.items: list[Item] = []
        self.queries: list[tuple[str, str]] = []
        self.figures: list[dict] = []  # siêu dữ liệu hình (E395)

    # ---------- truy vấn ----------
    def q(self, sql: str, tag: str | None = None) -> pd.DataFrame:
        if tag:
            self.queries.append((tag, sql.strip()))
        return self.con.execute(sql).df()

    def one(self, sql: str, tag: str | None = None):
        if tag:
            self.queries.append((tag, sql.strip()))
        r = self.con.execute(sql).fetchone()
        return r[0] if r is not None and len(r) == 1 else r

    # ---------- bằng chứng ----------
    def save(self, df: pd.DataFrame, name: str) -> str:
        p = self.dir / name
        df.to_csv(p, index=False, encoding="utf-8")
        return self.rel(p)

    def note(self, name: str, text: str) -> str:
        p = self.dir / name
        p.write_text(text.strip() + "\n", encoding="utf-8")
        return self.rel(p)

    def fig(self, figure, name: str, *, unit: str, period: str = "2024", scope: str, source: str) -> str:
        """Lưu hình theo phong cách xuất bản (PNG 300 dpi + PDF) kèm chú thích nguồn bắt buộc."""
        from lib.figstyle import add_source_note, finalize_figure
        add_source_note(figure, unit=unit, period=period, scope=scope, source=source)
        saved = finalize_figure(figure, self.dir / Path(name).stem)
        self.figures.append({"file": self.rel(saved[0]), "unit": unit, "period": period, "scope": scope, "source": source})
        return self.rel(saved[0])

    @staticmethod
    def rel(p: Path) -> str:
        return p.relative_to(EXT).as_posix()

    def add(self, id_: str, status: str, **kw) -> Item:
        it = Item(id=id_, status=status, run_id=self.run_id, **{k: _s(v) for k, v in kw.items()})
        self.items.append(it)
        return it

    def flush_queries(self) -> str:
        """Lưu mọi truy vấn có gắn tag vào evidence/NN/queries.sql để tái lập."""
        lines = [f"-- Nhóm {self.group:02d}, run {self.run_id}. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.\n"]
        for tag, sql in self.queries:
            lines.append(f"-- [{tag}]\n{sql};\n")
        p = self.dir / "queries.sql"
        p.write_text("\n".join(lines), encoding="utf-8")
        return self.rel(p)


def _s(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        return f"{v:.6g}"
    if isinstance(v, (dict, list, tuple)):
        return json.dumps(v, ensure_ascii=False, default=str)
    return str(v).replace("\n", " ").strip()


def fmt(x, nd=2) -> str:
    import numbers
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "NULL"
    if isinstance(x, numbers.Integral) or (isinstance(x, float) and float(x).is_integer() and abs(x) < 1e15):
        return f"{int(x):,}".replace(",", " ")
    return f"{x:,.{nd}f}".replace(",", " ")


def connect(read_only: bool = True) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(DB_PATH), read_only=read_only)
    con.execute("SET threads TO 8")
    con.execute("SET memory_limit='8GB'")
    con.execute(f"SET temp_directory='{(WORK / 'tmp').as_posix()}'")
    return con


def sha256(path: Path, buf: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(buf):
            h.update(chunk)
    return h.hexdigest()


def write_progress(items: Iterable[Item]) -> None:
    rows = {}
    if PROGRESS.exists():
        with open(PROGRESS, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                rows[r["id"]] = r
    for it in items:
        rows[it.id] = asdict(it)
    for n in range(1, 401):
        k = f"E{n:03d}"
        rows.setdefault(k, {f: "" for f in FIELDS} | {"id": k, "status": "TODO"})
    with open(PROGRESS, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for k in sorted(rows):
            w.writerow({f: rows[k].get(f, "") for f in FIELDS})
