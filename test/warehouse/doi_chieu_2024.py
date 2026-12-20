"""Tính lại số đối chiếu của bảng tháng và chỉ số từ staging.db bằng DuckDB, không dùng mã SQL của kho.

Chạy tay từ thư mục gốc khi đổi bộ dữ liệu: ``python test/warehouse/doi_chieu_2024.py``. In theo tên trong
``src/warehouse/reference_2024.toml`` và báo số nào khác.
"""
import sys
import tomllib
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]

PAIRS = """SELECT store, brand FROM g.begin_inventory UNION SELECT store, brand FROM g.purchases UNION SELECT store, brand FROM g.sales"""
MOVES = """SELECT brand, 0 AS m, on_hand::BIGINT AS q FROM g.begin_inventory
    UNION ALL SELECT brand, month(receiving_date::DATE), quantity FROM g.purchases
    UNION ALL SELECT brand, month(sales_date::DATE), -sales_quantity FROM g.sales"""


def main() -> int:
    c = duckdb.connect()
    c.execute("LOAD sqlite")
    c.execute(f"ATTACH '{(ROOT / 'data/interim/staging.db').as_posix()}' AS g (TYPE sqlite, READ_ONLY)")
    c.execute("CREATE TABLE price AS SELECT brand, nullif(purchase_price_cents, 0)::BIGINT AS p FROM g.purchase_prices")
    one = lambda sql: c.execute(sql).fetchall()[0]
    cost, costed = one("SELECT sum(sales_quantity * p), sum(sales_dollars_cents) FILTER (p IS NOT NULL) FROM g.sales LEFT JOIN price USING (brand)")
    quantity, month_end, begin = one(f"""WITH x AS (SELECT m, sum(q) AS q, sum(q * p) AS v FROM ({MOVES}) LEFT JOIN price USING (brand) GROUP BY m),
        y AS (SELECT m, sum(q) OVER (ORDER BY m) AS q, sum(v) OVER (ORDER BY m) AS v FROM x)
        SELECT sum(q) FILTER (m > 0), sum(v) FILTER (m > 0), sum(v) FILTER (m = 0) FROM y""")
    got = {"sales_store_month_rows": one("SELECT count(*) FROM (SELECT DISTINCT month(sales_date::DATE), store, brand FROM g.sales)")[0],
           "stock_month_rows": 12 * one(f"SELECT count(*) FROM ({PAIRS})")[0],
           "stock_month_quantity": quantity, "kpi_cost_cents": cost, "kpi_costed_sales_cents": costed,
           "kpi_begin_stock_cents": begin, "kpi_month_end_stock_cents": month_end}
    want = tomllib.loads((ROOT / "src/warehouse/reference_2024.toml").read_text(encoding="utf-8"))["expected"]
    for name, value in got.items():
        print(f"{name} = {int(value)}", "" if int(value) == want[name] else f"  KHÁC, tệp tham chiếu ghi {want[name]}")
    return int(any(int(v) != want[n] for n, v in got.items()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
