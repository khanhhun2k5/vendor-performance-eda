"""Xuất dữ liệu công bố từ ``warehouse.db`` ra Parquet cho Power BI.

Chỉ xuất bảng gom và cột được phép công bố. Vòng quay, biên gộp, số ngày tồn và tỷ lệ tiêu thụ không có trong tệp
xuất, vì mục A04 của tài liệu nghiệp vụ chưa cho công bố (``kpi_definition.can_publish = 0``).
"""
from __future__ import annotations

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
WAREHOUSE = ROOT / "data" / "processed" / "warehouse.db"
OUT = ROOT / "data" / "processed" / "public"

# Thứ lấy theo lịch 2016: hai ngày không bán (27/03, 24/11) là Phục Sinh và Lễ Tạ ơn của 2016, xem mục 1 của notebook EDA.
WEEKDAY_YEAR = 2016
ABC_LIMITS = (0.80, 0.95)          # ngưỡng lũy kế doanh thu, giống abc_class trong src/eda/story.py

SETUP = f"""
CREATE TEMP TABLE product AS
WITH s AS (SELECT product_key, SUM(sales_cents) AS c FROM w.agg_sales_month GROUP BY 1),
r AS (SELECT product_key, c, SUM(c) OVER (ORDER BY c DESC, product_key) - c AS before, SUM(c) OVER () AS total FROM s),
v AS (SELECT product_key, vendor_key FROM w.fact_purchase_receipt GROUP BY 1, 2
      QUALIFY ROW_NUMBER() OVER (PARTITION BY product_key ORDER BY SUM(amount_cents) DESC, vendor_key) = 1)
SELECT d.product_key, d.brand, d.description, d.size, d.list_price_cents / 100.0 AS price, v.vendor_key,
       COALESCE(d.classification_name, 'Không xác định') AS class,
       CASE WHEN r.c IS NULL OR r.c = 0 THEN 'Chưa bán' WHEN before < {ABC_LIMITS[0]} * total THEN 'A'
            WHEN before < {ABC_LIMITS[1]} * total THEN 'B' ELSE 'C' END AS abc
FROM w.dim_product d LEFT JOIN r USING (product_key) LEFT JOIN v USING (product_key);
CREATE TEMP TABLE segment AS
SELECT ROW_NUMBER() OVER (ORDER BY class, abc) AS segment_key, class, abc FROM (SELECT DISTINCT class, abc FROM product);
CREATE TEMP TABLE pseg AS SELECT p.product_key, s.segment_key FROM product p JOIN segment s USING (class, abc);
"""
MONTH = "CAST({} || '-01' AS DATE)"
DAY = "CAST(strptime(CAST({} AS VARCHAR), '%Y%m%d') AS DATE)"

QUERIES = {
    "ngay": f"""
        SELECT CAST(d AS DATE) AS "Ngày", year(d) AS "Năm", 'Q' || quarter(d) || '/' || year(d) AS "Quý",
               year(d) * 10 + quarter(d) AS "Thứ tự quý",
               'T' || month(d) || CASE WHEN year(d) = 2024 THEN '' ELSE '/' || year(d) % 100 END AS "Tháng",
               year(d) * 100 + month(d) AS "Thứ tự tháng", CAST(date_trunc('month', d) AS DATE) AS "Đầu tháng",
               CASE isodow(make_date({WEEKDAY_YEAR}, month(d), day(d))) WHEN 7 THEN 'CN'
                    ELSE 'Thứ ' || (isodow(make_date({WEEKDAY_YEAR}, month(d), day(d))) + 1) END AS "Thứ",
               isodow(make_date({WEEKDAY_YEAR}, month(d), day(d))) AS "Thứ tự thứ"
        FROM generate_series(DATE '2024-01-01', DATE '2025-01-31', INTERVAL 1 DAY) t(d)""",
    "cua_hang": """
        SELECT s.store_key, s.store_number AS "Số cửa hàng", upper(s.city[1]) || lower(s.city[2:]) AS "Thành phố",
               'CH ' || lpad(CAST(s.store_number AS VARCHAR), 2, '0') || ' ' || upper(s.city[1]) || lower(s.city[2:]) AS "Cửa hàng",
               CASE WHEN k.is_full_period = 1 THEN 'Bán đủ 12 tháng' ELSE 'Không đủ 12 tháng' END AS "Kỳ hoạt động"
        FROM w.dim_store s JOIN w.kpi_sales_stock k ON k.store_number = s.store_number WHERE s.store_key <> 0""",
    "nha_cung_cap": """
        SELECT vendor_key, vendor_number AS "Mã nhà cung cấp", vendor_name AS "Nhà cung cấp" FROM w.dim_vendor WHERE vendor_key IN
          (SELECT vendor_key FROM w.fact_purchase_receipt UNION SELECT vendor_key FROM w.fact_ap_invoice
           UNION SELECT vendor_key FROM w.fact_sales_daily)""",
    "phan_khuc": 'SELECT segment_key, class AS "Nhóm hàng", abc AS "Hạng ABC" FROM segment',
    "mat_hang": """
        SELECT p.product_key, pseg.segment_key, p.brand AS "Mã hàng",
               p.description || COALESCE(' ' || p.size, '') || ' (' || p.brand || ')' AS "Mặt hàng",
               CASE WHEN price IS NULL OR price <= 0 THEN 'Chưa có giá' WHEN price < 10 THEN 'Dưới 10 USD' WHEN price < 20 THEN '10 đến 20 USD'
                    WHEN price < 50 THEN '20 đến 50 USD' ELSE 'Từ 50 USD' END AS "Dải giá",
               CASE WHEN price IS NULL OR price <= 0 THEN 5 WHEN price < 10 THEN 1 WHEN price < 20 THEN 2 WHEN price < 50 THEN 3 ELSE 4 END AS "Thứ tự giá"
        FROM product p JOIN pseg USING (product_key)""",
    "ban_ngay": f"""
        SELECT {DAY.format('f.date_key')} AS "Ngày", f.store_key, p.segment_key, CAST(SUM(f.quantity) AS BIGINT) AS quantity,
               CAST(SUM(f.sales_cents) / 100 AS DOUBLE) AS amount
        FROM w.fact_sales_daily f JOIN pseg p USING (product_key) GROUP BY ALL""",
    "ban_thang": """
        SELECT make_date(CAST(f.date_key // 10000 AS INT), CAST(f.date_key // 100 % 100 AS INT), 1) AS "Ngày", f.store_key, f.product_key,
               f.vendor_key, CAST(SUM(f.quantity) AS BIGINT) AS quantity, CAST(SUM(f.sales_cents) / 100 AS DOUBLE) AS amount
        FROM w.fact_sales_daily f GROUP BY ALL""",
    "nhap_thang": """
        SELECT make_date(CAST(f.receipt_date_key // 10000 AS INT), CAST(f.receipt_date_key // 100 % 100 AS INT), 1) AS "Ngày",
               f.store_key, f.vendor_key, p.segment_key, CAST(SUM(f.quantity) AS BIGINT) AS quantity,
               CAST(SUM(f.amount_cents) / 100 AS DOUBLE) AS amount
        FROM w.fact_purchase_receipt f JOIN pseg p USING (product_key) GROUP BY ALL""",
    # Chỉ có số lượng: giá trị nhập theo mặt hàng sẽ lộ giá vốn, mục A04 chưa cho công bố.
    "nhap_mat_hang": """
        SELECT make_date(CAST(f.receipt_date_key // 10000 AS INT), CAST(f.receipt_date_key // 100 % 100 AS INT), 1) AS "Ngày",
               f.store_key, f.product_key, f.vendor_key, CAST(SUM(f.quantity) AS BIGINT) AS quantity
        FROM w.fact_purchase_receipt f GROUP BY ALL""",
    "ton_thang": f"""
        SELECT {MONTH.format('m.year_month')} AS "Ngày", m.store_key, p.segment_key, CAST(SUM(m.end_qty) AS BIGINT) AS quantity
        FROM w.agg_stock_month m JOIN pseg p USING (product_key) GROUP BY ALL""",
    "ton_ky": """
        WITH e AS (SELECT store_key, product_key, SUM(on_hand * unit_price_cents) / 100 AS v
                   FROM w.fact_inventory_snapshot WHERE snapshot_type = 'END' GROUP BY ALL)
        SELECT b.store_key, b.product_key, b.begin_qty, b.received_qty, b.sold_qty, b.end_qty, b.in_end,
               CAST(COALESCE(e.v, 0) AS DOUBLE) AS end_value
        FROM w.agg_stock_balance b LEFT JOIN e USING (store_key, product_key)""",
    "hoa_don": """
        SELECT f.po_number AS "Số PO", v.vendor_key, CAST(f.invoice_date AS DATE) AS "Ngày hóa đơn", CAST(m.order_date AS DATE) AS "Ngày đặt",
               CAST(m.days_to_full_receipt AS INT) AS days_receipt, CAST(f.days_to_pay AS INT) AS days_pay,
               CAST(f.invoice_amount AS DOUBLE) AS amount, CAST(f.freight_amount AS DOUBLE) AS freight, a.has_approval,
               CASE f.po_status WHEN 'da_khop' THEN 'Đã khớp' WHEN 'tranh_chap' THEN 'Đang tranh chấp' ELSE f.po_status END AS "Trạng thái PO",
               CASE WHEN CAST(f.invoice_amount AS DOUBLE) < 1000 THEN 'Dưới 1,000 USD' WHEN CAST(f.invoice_amount AS DOUBLE) < 10000 THEN '1,000 đến 10,000'
                    WHEN CAST(f.invoice_amount AS DOUBLE) < 100000 THEN '10,000 đến 100,000' ELSE 'Từ 100,000 USD' END AS "Cỡ đơn",
               CASE WHEN CAST(f.invoice_amount AS DOUBLE) < 1000 THEN 1 WHEN CAST(f.invoice_amount AS DOUBLE) < 10000 THEN 2
                    WHEN CAST(f.invoice_amount AS DOUBLE) < 100000 THEN 3 ELSE 4 END AS "Thứ tự cỡ đơn"
        FROM w.mart_02_freight_ap f JOIN w.fact_ap_invoice a ON a.source_row_no = f.invoice_id
        JOIN w.dim_vendor v ON v.vendor_number = f.vendor_number LEFT JOIN w.mart_01_procurement m ON m.po_number = f.po_number""",
    "kiem_tra": """
        SELECT check_code AS "Mã kiểm tra", CASE stage WHEN 'load' THEN '1. Nạp nguồn' WHEN 'match' THEN '2. Ghép PO' ELSE '3. Dựng kho' END AS "Giai đoạn",
               CASE level WHEN 'BLOCK' THEN 'Chặn' ELSE 'Cảnh báo' END AS "Mức", passed, violations, description AS "Nội dung kiểm tra"
        FROM w.dq_result""",
    "dinh_nghia": """
        SELECT name AS "Chỉ số", replace(formula, '. Luôn hiện cạnh disputed_invoices', '') AS "Cách tính", unit AS "Đơn vị"
        FROM w.kpi_definition
        WHERE can_publish = 1 AND column_name NOT IN ('selling_months', 'is_full_period', 'disputed_invoices') AND name NOT LIKE '%phê duyệt%'
        UNION ALL VALUES
            ('Tỷ trọng giá trị có phê duyệt', 'Giá trị PO có thông tin phê duyệt / tổng giá trị PO. Không có thông tin chưa có nghĩa là chưa duyệt', 'tỷ lệ'),
            ('Đơn nhận chậm', 'Số PO có thời gian nhận đủ hàng lớn hơn ngưỡng người xem chọn, mặc định 12 ngày', 'PO'),
            ('PO cước cao', 'Số PO có cước trên 10 USD cho mỗi 1,000 USD hàng, gấp đôi mức chung', 'PO'),
            ('Công nợ cuối tháng', 'Tiền hàng của hóa đơn đã lập nhưng chưa trả ở ngày cuối tháng', 'USD'),
            ('Cặp lệch', 'Số cặp cửa hàng và SKU có tồn đầu + nhập - bán khác tồn cuối', 'cặp'),
            ('Mặt hàng tồn vượt bán', 'Số mặt hàng có tồn cuối năm lớn hơn lượng bán cả năm', 'mặt hàng'),
            ('Tăng trưởng tháng', '(Doanh thu tháng này - tháng trước) / tháng trước', 'tỷ lệ')""",
    "lan_chay": """SELECT CAST(left(built_at, 10) AS DATE) AS "Ngày dựng kho" FROM w.etl_run""",
}
TABLES = {"dim_date": "Chiều", "dim_store": "Chiều", "dim_product": "Chiều", "dim_vendor": "Chiều", "dim_po": "Chiều",
          "fact_sales_daily": "Sự kiện", "fact_purchase_receipt": "Sự kiện", "fact_inventory_snapshot": "Sự kiện", "fact_ap_invoice": "Sự kiện",
          "agg_stock_month": "Bảng gom", "agg_sales_store_month": "Bảng gom", "agg_sales_month": "Bảng gom", "agg_stock_balance": "Bảng gom",
          "agg_po_receipt": "Bảng gom", "agg_store_month": "Bảng gom"}


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    # sqlite_all_varchar tắt: cột tính của view không khai kiểu nên mọi phép tính ở trên đều CAST rõ ràng.
    con.execute(f"INSTALL sqlite; LOAD sqlite; ATTACH '{WAREHOUSE.as_posix()}' AS w (TYPE sqlite, READ_ONLY)")
    con.execute(SETUP)
    return con


def check(con: duckdb.DuckDBPyConnection) -> None:
    """Tổng của tệp xuất phải bằng tổng của bảng sự kiện trong kho."""
    def one(sql: str):
        return con.execute(sql).fetchall()[0]

    def pq(name: str) -> str:
        return f"read_parquet('{(OUT / name).as_posix()}.parquet')"

    sales = one("SELECT SUM(quantity), SUM(sales_cents) FROM w.fact_sales_daily")
    for name in ("ban_ngay", "ban_thang"):
        got = one(f"SELECT SUM(quantity), CAST(ROUND(SUM(amount) * 100) AS HUGEINT) FROM {pq(name)}")
        assert got == sales, (name, got, sales)
    receipt = one("SELECT SUM(quantity), SUM(amount_cents) FROM w.fact_purchase_receipt")
    got = one(f"SELECT SUM(quantity), CAST(ROUND(SUM(amount) * 100) AS HUGEINT) FROM {pq('nhap_thang')}")
    assert got == receipt, ("nhap_thang", got, receipt)
    got = one(f"SELECT SUM(quantity) FROM {pq('nhap_mat_hang')}")
    assert got == receipt[:1], ("nhap_mat_hang", got, receipt)
    begin, received, sold, end = one(f"SELECT SUM(begin_qty), SUM(received_qty), SUM(sold_qty), SUM(end_qty) FROM {pq('ton_ky')}")
    assert begin + received - sold == end
    last = one(f"""SELECT SUM(quantity) FROM {pq('ton_thang')} WHERE "Ngày" = DATE '2024-12-01'""")[0]
    assert last == end, ("ton_thang", last, end)
    inv = one("SELECT COUNT(*), SUM(amount_cents), SUM(freight_cents) FROM w.fact_ap_invoice")
    got = one(f"SELECT COUNT(*), CAST(ROUND(SUM(amount) * 100) AS HUGEINT), CAST(ROUND(SUM(freight) * 100) AS HUGEINT) FROM {pq('hoa_don')}")
    assert got == inv, ("hoa_don", got, inv)


def export() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    con = connect()
    # Đếm bằng SQLite: DuckDB không đếm được bảng WITHOUT ROWID.
    count = " UNION ALL ".join(f"SELECT '{t}', '{k}', COUNT(*) FROM {t}" for t, k in TABLES.items()).replace("'", "''")
    rows = f"""SELECT * FROM sqlite_query('w', '{count}') AS t("Bảng", "Loại bảng", rows)"""
    for name, sql in {**QUERIES, "bang_kho": rows}.items():
        path = OUT / f"{name}.parquet"
        con.execute(f"COPY ({sql}) TO '{path.as_posix()}' (FORMAT parquet, COMPRESSION snappy)")
        n = con.execute(f"SELECT COUNT(*) FROM read_parquet('{path.as_posix()}')").fetchall()[0][0]
        print(f"{name:14}{n:>10,} dòng {path.stat().st_size / 1e6:8.1f} MB")
    check(con)
    print("Đối chiếu tổng với kho: đạt")


if __name__ == "__main__":
    export()
