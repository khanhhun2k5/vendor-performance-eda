"""Mỗi kiểm tra DQ phải bắt được dữ liệu hỏng (vô hiệu một kiểm tra là test đỏ), và khóa fact khớp staging."""
from __future__ import annotations

import shutil
import sqlite3
from contextlib import closing

import pytest

from warehouse.db import QualityError, attach_readonly, connect
from warehouse.quality import run_checks

# (mã kiểm tra, stage, câu SQL làm hỏng một bảng trên bản sao của db đã dựng đúng)
STAGING_CASES = [
    ("L01", "load", "UPDATE load_audit SET rows_read = rows_read + 1 WHERE source = 'sales'"),
    ("L02", "load", "UPDATE load_audit SET rows_loaded = 0 WHERE source = 'sales'"),
    ("L04", "load", "UPDATE purchases SET vendor_number = 99 WHERE row_no = 1"),
    ("L05", "load", "UPDATE end_inventory SET snapshot_date = '2023-01-01'"),
    ("L05", "load", "UPDATE begin_inventory SET snapshot_date = '2024-02-02' WHERE row_no = 1"),
    ("L06", "load", "UPDATE load_audit SET rows_rejected = 3 WHERE source = 'sales'"),
    ("L07", "load", "UPDATE purchases SET pay_date = '2024-02-12' WHERE row_no = 1"),
    ("L08", "load", "UPDATE sales SET sales_date = '2023-06-01' WHERE row_no = 1"),
    ("L09", "load", "UPDATE sales SET sales_dollars_cents = 1 WHERE row_no = 1"),
    ("L09", "load", "UPDATE purchases SET dollars_cents = 1 WHERE row_no = 1"),
    ("L10", "load", "UPDATE sales SET sales_price_cents = 0 WHERE row_no = 1"),
    ("L10", "load", "UPDATE purchase_prices SET purchase_price_cents = 0 WHERE row_no = 1"),
    ("L11", "load", "UPDATE purchases SET purchase_price_cents = 9999 WHERE row_no = 1"),
    ("L12", "load", "UPDATE vendor_sales_summary SET total_sales_quantity = 99 WHERE row_no = 1"),
    ("L12", "load", "UPDATE vendor_sales_summary SET total_purchase_quantity = 99 WHERE row_no = 1"),
    ("L13", "load", "UPDATE vendor_sales_summary SET total_purchase_dollars = 121 WHERE row_no = 1"),
    ("L13", "load", "UPDATE vendor_sales_summary SET total_sales_dollars = 100 WHERE row_no = 2"),
    ("L13", "load", "UPDATE vendor_sales_summary SET total_sales_dollars = NULL WHERE row_no = 1"),
    ("L14", "load", "UPDATE sales SET vendor_name = 'TÊN KHÁC' WHERE row_no = 1"),
    ("L14", "load", "UPDATE end_inventory SET city = 'KHÁC' WHERE row_no = 1"),
    ("L15", "load", "UPDATE purchases SET receiving_date = '2023-12-01' WHERE row_no = 1"),
    ("L15", "load", "UPDATE vendor_invoice SET pay_date = '2024-01-01' WHERE row_no = 1"),
    ("M01", "match", "DELETE FROM audit_po_match WHERE match_id = 1"),
    ("M02", "match", "UPDATE audit_po_match SET method = 'unmatched_po' WHERE match_id = 1"),
    ("M03", "match", "UPDATE audit_po_match SET needs_review = 1 WHERE match_id = 1"),
]
WAREHOUSE_CASES = [
    ("W01", "UPDATE fact_sales_daily SET sales_cents = sales_cents + 1 WHERE source_row_no = 1"),
    ("W02", "DELETE FROM fact_purchase_receipt WHERE source_row_no = 1"),
    ("W03", "UPDATE fact_inventory_snapshot SET on_hand = on_hand + 1 WHERE snapshot_key = 1"),
    ("W04", "UPDATE fact_ap_invoice SET freight_cents = freight_cents + 1 WHERE source_row_no = 1"),
    ("W05", "UPDATE fact_sales_daily SET store_key = 0 WHERE source_row_no = 1"),
    ("W05", "UPDATE fact_purchase_receipt SET po_key = 0 WHERE source_row_no = 1"),
    ("W06", "UPDATE fact_sales_daily SET date_key = 19990101 WHERE source_row_no = 1"),
    ("W07", "DELETE FROM dim_date WHERE full_date = '2024-06-15'"),
    ("W08", "UPDATE agg_sales_month SET quantity = quantity + 1 WHERE year_month = '2024-01'"),
    ("W08", "UPDATE agg_po_receipt SET amount_cents = amount_cents + 1 WHERE po_key = 1"),
    ("W08", "DELETE FROM agg_po_receipt WHERE po_key = 1"),
    ("W08", "UPDATE fact_ap_invoice SET po_key = 999 WHERE source_row_no = 1"),      # mart_02 mất một hóa đơn
    ("W08", "UPDATE dim_po SET vendor_number = 77 WHERE po_key = 1"),                # mart_01 mất một PO
    ("W09", "UPDATE agg_stock_balance SET end_qty = end_qty + 1 WHERE begin_qty = 10"),
    ("W10", "UPDATE dim_product SET purchase_price_cents = NULL WHERE brand = 100"),
    ("W10", "UPDATE dim_product SET purchase_price_cents = 0 WHERE brand = 100"),
]


def failed_codes(con, stage):
    try:
        run_checks(con, stage, None)
    except QualityError:
        pass
    return {c for (c,) in con.execute("SELECT check_code FROM dq_result WHERE stage = ? AND passed = 0", (stage,))}


@pytest.mark.parametrize("code,stage,sabotage", STAGING_CASES, ids=lambda v: v if len(str(v)) < 12 else None)
def test_kiem_tra_staging_bat_duoc_du_lieu_hong(built, tmp_path, code, stage, sabotage):
    copy = tmp_path / "staging.db"
    shutil.copy(built.staging_db, copy)
    with closing(connect(copy)) as con:
        if code == "M03":                                   # bộ nhỏ vốn có 3 cặp cần xác minh: bỏ đánh dấu để so sánh
            con.execute("UPDATE audit_po_match SET needs_review = 0")
        assert code not in failed_codes(con, stage), "bản gốc đã sai sẵn, test vô nghĩa"
        con.execute(sabotage)
        assert code in failed_codes(con, stage)


@pytest.mark.parametrize("code,sabotage", WAREHOUSE_CASES, ids=lambda v: v if len(str(v)) < 5 else None)
def test_kiem_tra_warehouse_bat_duoc_du_lieu_hong(built, tmp_path, code, sabotage):
    copy = tmp_path / "warehouse.db"
    shutil.copy(built.warehouse_db, copy)
    with closing(connect(copy)) as con:
        attach_readonly(con, built.staging_db, "stg")
        assert code not in failed_codes(con, "warehouse")
        con.execute(sabotage)
        assert code in failed_codes(con, "warehouse")


def test_moi_khoa_va_ngay_cua_fact_khop_staging(built):
    """Đối chiếu từng dòng fact với dòng staging cùng source_row_no, bằng khóa tự nhiên tính độc lập."""
    key = lambda d: int(d.replace("-", ""))
    with closing(sqlite3.connect(built.staging_db)) as stg, closing(sqlite3.connect(built.warehouse_db)) as wh:
        store = dict(wh.execute("SELECT store_number, store_key FROM dim_store WHERE store_key <> 0"))
        prod = dict(wh.execute("SELECT brand, product_key FROM dim_product WHERE product_key <> 0"))
        vend = dict(wh.execute("SELECT vendor_number, vendor_key FROM dim_vendor WHERE vendor_key <> 0"))
        po = dict(wh.execute("SELECT po_number, po_key FROM dim_po WHERE po_key <> 0"))

        want = {r[0]: (key(r[1]), store[r[2]], prod[r[3]], vend[r[4]], r[5], r[6], r[7], r[8]) for r in stg.execute(
            "SELECT row_no, sales_date, store, brand, vendor_number, sales_quantity, sales_price_cents, "
            "sales_dollars_cents, excise_tax_cents FROM sales")}
        got = {r[0]: r[1:] for r in wh.execute(
            "SELECT source_row_no, date_key, store_key, product_key, vendor_key, quantity, unit_price_cents, "
            "sales_cents, excise_tax_cents FROM fact_sales_daily")}
        assert got == want and len(got) == 5

        want = {r[0]: (key(r[1]), key(r[2]), store[r[3]], prod[r[4]], vend[r[5]], po[r[6]], r[7], r[8], r[9])
                for r in stg.execute("SELECT row_no, receiving_date, po_date, store, brand, vendor_number, po_number, "
                                     "quantity, purchase_price_cents, dollars_cents FROM purchases")}
        got = {r[0]: r[1:] for r in wh.execute(
            "SELECT source_row_no, receipt_date_key, order_date_key, store_key, product_key, vendor_key, po_key, "
            "quantity, unit_cost_cents, amount_cents FROM fact_purchase_receipt")}
        assert got == want and len(got) == 7
        assert any(v[0] != v[1] for v in got.values())        # ngày nhận khác ngày đặt: phép so có sức phân biệt

        want = {}
        for kind, table in (("BEGIN", "begin_inventory"), ("END", "end_inventory")):
            for r in stg.execute(f"SELECT row_no, inventory_id, snapshot_date, store, brand, on_hand, price_cents FROM {table}"):
                want[(kind, r[0])] = (r[1], key(r[2]), store[r[3]], prod[r[4]], r[5], r[6])
        got = {(r[0], r[1]): r[2:] for r in wh.execute(
            "SELECT snapshot_type, source_row_no, inventory_id, date_key, store_key, product_key, on_hand, "
            "unit_price_cents FROM fact_inventory_snapshot")}
        assert got == want and len(got) == 6
        assert {v[1] for k, v in got.items() if k[0] == "BEGIN"} == {20240101}
        assert {v[1] for k, v in got.items() if k[0] == "END"} == {20241231}

        # PO ghép theo tính tay: hóa đơn i ghép PO tương ứng (số ghi trên hóa đơn khác ở hóa đơn 3, 4, 5)
        invoice_to_po = {1: 8001, 2: 8002, 3: 8003, 4: 8004, 5: 8005}
        method = {1: "exact", 2: "exact", 3: "date_order", 4: "date_order", 5: "unique_group"}
        want = {r[0]: (vend[r[1]], po[invoice_to_po[r[0]]], r[2], key(r[3]), key(r[4]), key(r[5]), r[6], r[7], r[8],
                       int(r[9] is not None), method[r[0]], int(method[r[0]] != "exact"))
                for r in stg.execute("SELECT row_no, vendor_number, po_number, po_date, invoice_date, pay_date, "
                                     "quantity, dollars_cents, freight_cents, approval FROM vendor_invoice")}
        got = {r[0]: r[1:] for r in wh.execute(
            "SELECT source_row_no, vendor_key, po_key, invoice_po_number, order_date_key, invoice_date_key, "
            "pay_date_key, quantity, amount_cents, freight_cents, has_approval, match_method, match_needs_review "
            "FROM fact_ap_invoice")}
        assert got == want and len(got) == 5
        assert any(v[3] != v[4] for v in got.values())       # ngày đặt khác ngày lập hóa đơn
