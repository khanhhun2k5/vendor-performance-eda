"""Nạp 7 CSV gốc (chỉ đọc) vào eda_extension/work/vpa.duckdb.

Kiểu cột khai báo chặt: nếu một ô không ép được kiểu, DuckDB báo lỗi và dừng
(không âm thầm bỏ dòng). Ngày giữ dạng DATE; chuỗi giữ nguyên khoảng trắng.
Mỗi bảng có thêm row_no = số thứ tự bản ghi trong file (1 = bản ghi đầu sau header),
dùng làm mã truy vết dòng nguồn ổn định (E069).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib.common import RAW, WORK, DB_PATH, SOURCES  # noqa: E402

import duckdb  # noqa: E402

TYPES = {
    "begin_inventory": dict(InventoryId="VARCHAR", Store="BIGINT", City="VARCHAR", Brand="BIGINT", Description="VARCHAR",
                            Size="VARCHAR", onHand="BIGINT", Price="DOUBLE", startDate="DATE"),
    "end_inventory": dict(InventoryId="VARCHAR", Store="BIGINT", City="VARCHAR", Brand="BIGINT", Description="VARCHAR",
                          Size="VARCHAR", onHand="BIGINT", Price="DOUBLE", endDate="DATE"),
    "purchase_prices": dict(Brand="BIGINT", Description="VARCHAR", Price="DOUBLE", Size="VARCHAR", Volume="VARCHAR",
                            Classification="BIGINT", PurchasePrice="DOUBLE", VendorNumber="BIGINT", VendorName="VARCHAR"),
    "purchases": dict(InventoryId="VARCHAR", Store="BIGINT", Brand="BIGINT", Description="VARCHAR", Size="VARCHAR",
                      VendorNumber="BIGINT", VendorName="VARCHAR", PONumber="BIGINT", PODate="DATE", ReceivingDate="DATE",
                      InvoiceDate="DATE", PayDate="DATE", PurchasePrice="DOUBLE", Quantity="BIGINT", Dollars="DOUBLE",
                      Classification="BIGINT"),
    "sales": dict(InventoryId="VARCHAR", Store="BIGINT", Brand="BIGINT", Description="VARCHAR", Size="VARCHAR",
                  SalesQuantity="BIGINT", SalesDollars="DOUBLE", SalesPrice="DOUBLE", SalesDate="DATE", Volume="DOUBLE",
                  Classification="BIGINT", ExciseTax="DOUBLE", VendorNo="BIGINT", VendorName="VARCHAR"),
    "vendor_invoice": dict(VendorNumber="BIGINT", VendorName="VARCHAR", InvoiceDate="DATE", PONumber="BIGINT",
                           PODate="DATE", PayDate="DATE", Quantity="BIGINT", Dollars="DOUBLE", Freight="DOUBLE",
                           Approval="VARCHAR"),
    "vendor_sales_summary": dict(VendorNumber="BIGINT", VendorName="VARCHAR", Brand="BIGINT", Description="VARCHAR",
                                 PurchasePrice="DOUBLE", ActualPrice="DOUBLE", Volume="DOUBLE",
                                 TotalPurchaseQuantity="BIGINT", TotalPurchaseDollars="DOUBLE",
                                 TotalSalesQuantity="DOUBLE", TotalSalesPrice="DOUBLE", TotalSalesDollars="DOUBLE",
                                 TotalExciseTax="DOUBLE", FreightCost="DOUBLE", GrossProfit="DOUBLE",
                                 ProfitMargin="DOUBLE", StockTurnover="DOUBLE", SalestoPurchaseRatio="DOUBLE"),
}

READ_OPTS = "header=true, delim=',', quote='\"', escape='\"', strict_mode=true, null_padding=false, nullstr=''"


def build(force: bool = False) -> dict:
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "tmp").mkdir(exist_ok=True)
    if DB_PATH.exists() and not force:
        return json.loads((WORK / "load_log.json").read_text(encoding="utf-8"))
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(str(DB_PATH))
    con.execute("SET threads TO 8")
    con.execute("SET preserve_insertion_order = true")
    log = {"duckdb": duckdb.__version__, "read_opts": READ_OPTS, "tables": {}}
    for t, f in SOURCES.items():
        cols = ", ".join(f"'{k}': '{v}'" for k, v in TYPES[t].items())
        path = (RAW / f).as_posix()
        t0 = time.perf_counter()
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv('{path}', {READ_OPTS}, columns={{{cols}}})")
        con.execute(f"ALTER TABLE {t} ADD COLUMN row_no BIGINT")
        con.execute(f"UPDATE {t} SET row_no = rowid + 1")
        n = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
        log["tables"][t] = {"file": f"data/raw/{f}", "rows": n, "seconds": round(time.perf_counter() - t0, 2)}
        print(t, n, log["tables"][t]["seconds"], flush=True)
    con.close()
    (WORK / "load_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    return log


if __name__ == "__main__":
    print(build(force="--force" in sys.argv))
