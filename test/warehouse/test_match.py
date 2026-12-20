"""Test ghép PO với hóa đơn (match.sql) trên SQLite bộ nhớ với dữ liệu tự dựng."""
from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

from warehouse.config import SOURCES
from warehouse.db import run_sql
from warehouse.staging import match_purchase_orders, table_ddl


def po(po_number, vendor=10, order="2024-01-02", qty=10, cents=5000, invoice="2024-01-12"):
    return dict(po_number=po_number, vendor_number=vendor, po_date=order, quantity=qty, dollars_cents=cents,
                invoice_date=invoice)


def inv(po_number, vendor=10, order="2024-01-02", qty=10, cents=5000, invoice="2024-01-12"):
    return dict(po_number=po_number, vendor_number=vendor, po_date=order, quantity=qty, dollars_cents=cents,
                invoice_date=invoice)


def run(pos, invoices, max_day_gap=7):
    """Tạo purchases, vendor_invoice, chạy ghép; trả về các dòng audit dưới dạng dict."""
    con = sqlite3.connect(":memory:", isolation_level=None)
    con.row_factory = sqlite3.Row
    run_sql(con, "staging")
    con.execute(table_ddl(SOURCES["purchases"]))
    con.execute(table_ddl(SOURCES["vendor_invoice"]))
    for n, p in enumerate(pos, 1):
        con.execute("INSERT INTO purchases VALUES (?, 'x', 1, 1, NULL, NULL, ?, NULL, ?, ?, '2024-01-20', ?, '2024-03-01', 1, ?, ?, NULL)",
                    (n, p["vendor_number"], p["po_number"], p["po_date"], p["invoice_date"], p["quantity"],
                     p["dollars_cents"]))
    for n, i in enumerate(invoices, 1):
        con.execute("INSERT INTO vendor_invoice VALUES (?, ?, NULL, ?, ?, ?, '2024-03-01', ?, ?, 0, NULL)",
                    (n, i["vendor_number"], i["invoice_date"], i["po_number"], i["po_date"], i["quantity"],
                     i["dollars_cents"]))
    match_purchase_orders(con, max_day_gap)
    with closing(con):
        return [dict(r) for r in con.execute("SELECT * FROM audit_po_match ORDER BY match_id")]


def pairs(rows):
    return {(r["invoice_row_no"], r["po_number"]): r["method"] for r in rows}


# 9. bộ nhỏ: 2 exact, 1 unique_group, 2 date_order
def test_bo_nho_hai_exact_mot_unique_hai_date_order():
    pos = [po(8001, 10, "2024-01-02", 12, 9600, "2024-01-12"), po(8002, 20, "2024-02-01", 10, 3250, "2024-02-08"),
           po(8003, 20, "2024-03-01", 10, 3250, "2024-03-10"), po(8004, 20, "2024-03-04", 10, 3250, "2024-03-12"),
           po(8005, 10, "2024-04-01", 3, 2400, "2024-04-08")]
    invoices = [inv(8001, 10, "2024-01-02", 12, 9600, "2024-01-12"), inv(8002, 20, "2024-02-01", 10, 3250, "2024-02-08"),
                inv(8103, 20, "2024-03-02", 10, 3250, "2024-03-10"), inv(8104, 20, "2024-03-05", 10, 3250, "2024-03-12"),
                inv(8999, 10, "2024-04-02", 3, 2400, "2024-04-08")]
    rows = run(pos, invoices)
    assert pairs(rows) == {(1, 8001): "exact", (2, 8002): "exact", (3, 8003): "date_order",
                           (4, 8004): "date_order", (5, 8005): "unique_group"}
    by_method = {r["method"]: r for r in rows}
    assert by_method["exact"]["confidence"] == "high" and by_method["exact"]["needs_review"] == 0
    assert by_method["date_order"]["confidence"] == "low" and by_method["date_order"]["needs_review"] == 1
    assert by_method["unique_group"]["confidence"] == "medium"
    # số PO gốc trên hóa đơn được giữ nguyên, không bị sửa theo PO ghép
    assert {r["invoice_row_no"]: r["invoice_po_number"] for r in rows} == {1: 8001, 2: 8002, 3: 8103, 4: 8104, 5: 8999}
    assert {r["invoice_row_no"]: r["order_gap_days"] for r in rows} == {1: 0, 2: 0, 3: 1, 4: 1, 5: 1}


def test_date_order_ghep_theo_thu_tu_ngay_khong_theo_so():
    # PO số lớn đặt sớm hơn: hóa đơn sớm nhất phải ghép với PO sớm nhất
    pos = [po(9100, order="2024-01-02"), po(9001, order="2024-01-05")]
    invoices = [inv(7001, order="2024-01-05", invoice="2024-01-15"), inv(7002, order="2024-01-02")]
    rows = run(pos, invoices)
    assert pairs(rows) == {(1, 9001): "date_order", (2, 9100): "date_order"}


# 10. hai hóa đơn tranh một PO
def test_hai_hoa_don_tranh_mot_po_khong_gan_kep():
    rows = run([po(9001)], [inv(9001), inv(9002)])
    assert pairs(rows) == {(1, 9001): "exact", (2, None): "unmatched_invoice"}
    assert sum(1 for r in rows if r["po_number"] == 9001) == 1


def test_nhom_lech_kich_thuoc_de_unmatched_hai_phia():
    # 3 hóa đơn, 2 PO cùng lượng và tiền: thiếu một bản ghi làm lệch mọi cặp sau, nên không ghép cặp nào
    pos = [po(9001, order="2024-01-02"), po(9002, order="2024-01-03")]
    invoices = [inv(7001, order="2024-01-02"), inv(7002, order="2024-01-03"), inv(7003, order="2024-01-04")]
    rows = run(pos, invoices)
    assert pairs(rows) == {(1, None): "unmatched_invoice", (2, None): "unmatched_invoice",
                           (3, None): "unmatched_invoice", (None, 9001): "unmatched_po", (None, 9002): "unmatched_po"}
    assert all(r["needs_review"] == 1 and r["confidence"] == "none" for r in rows)


def test_phan_tranh_chap_khong_gan_hoa_don_exact_van_ghep():
    # PO 9001 khớp exact với hóa đơn 1; hóa đơn 2, 3 cùng nhóm với PO 9002 nhưng lệch kích thước (2 so với 1)
    pos = [po(9001, qty=5, cents=100), po(9002, order="2024-01-03")]
    invoices = [inv(9001, qty=5, cents=100), inv(7002, order="2024-01-03"), inv(7003, order="2024-01-03")]
    rows = run(pos, invoices)
    assert pairs(rows) == {(1, 9001): "exact", (2, None): "unmatched_invoice", (3, None): "unmatched_invoice",
                           (None, 9002): "unmatched_po"}


# 11. PO không có hóa đơn
def test_po_khong_co_hoa_don_la_unmatched_po():
    rows = run([po(9001), po(9002, vendor=20, cents=777)], [inv(9001)])
    assert pairs(rows) == {(1, 9001): "exact", (None, 9002): "unmatched_po"}
    r = next(r for r in rows if r["method"] == "unmatched_po")
    assert (r["confidence"], r["needs_review"], r["invoice_po_number"], r["quantity"], r["amount_cents"]) == ("none", 1, None, 10, 777)


# 12. trần lệch ngày
@pytest.mark.parametrize("gap,matched", [(0, True), (3, True), (4, False)])
def test_tran_lech_ngay(gap, matched):
    # PO đặt 01-10, hóa đơn ghi ngày đặt sau gap ngày; ngày lập hóa đơn luôn sau PO
    order = f"2024-01-{10 + gap:02d}"
    rows = run([po(9001, order="2024-01-10", invoice="2024-01-25")],
               [inv(7777, order=order, invoice="2024-01-25")], max_day_gap=3)
    if matched:
        assert pairs(rows) == {(1, 9001): "unique_group"}
    else:
        assert pairs(rows) == {(1, None): "unmatched_invoice", (None, 9001): "unmatched_po"}


def test_lech_ngay_am_trong_tran_van_ghep_va_can_xac_minh():
    rows = run([po(9001, order="2024-01-10")], [inv(7777, order="2024-01-08", invoice="2024-01-20")], max_day_gap=3)
    assert pairs(rows) == {(1, 9001): "unique_group"}
    assert rows[0]["order_gap_days"] == -2 and rows[0]["needs_review"] == 1


def test_hoa_don_lap_truoc_ngay_dat_po_khong_ghep():
    rows = run([po(9001, order="2024-01-10")], [inv(7777, order="2024-01-11", invoice="2024-01-09")])
    assert pairs(rows) == {(1, None): "unmatched_invoice", (None, 9001): "unmatched_po"}


# 13. tiền lệch 1 cent hoặc khác NCC
@pytest.mark.parametrize("sua", [dict(cents=5001), dict(qty=11), dict(vendor=20)])
def test_khac_tien_luong_hoac_ncc_khong_ghep(sua):
    rows = run([po(9001)], [inv(9001, **sua)])
    assert {r["method"] for r in rows} == {"unmatched_invoice", "unmatched_po"}


# 14. hóa đơn ghi trùng số của PO khác
def test_hoa_don_ghi_so_cua_po_khac_theo_audit_khong_theo_so_ghi():
    pos = [po(8001, order="2024-01-02", qty=12, cents=9600), po(8007, order="2024-01-03", qty=5, cents=4000)]
    rows = run(pos, [inv(8001, order="2024-01-03", qty=5, cents=4000)])
    assert pairs(rows) == {(1, 8007): "unique_group", (None, 8001): "unmatched_po"}
    matched = next(r for r in rows if r["invoice_row_no"] == 1)
    assert (matched["po_number"], matched["invoice_po_number"]) == (8007, 8001)


# 15. unique_group: cột cần xác minh theo ngày đặt
def test_unique_group_cung_ngay_dat_khong_can_xac_minh_khac_ngay_can():
    same = run([po(9001, order="2024-01-10")], [inv(7777, order="2024-01-10")])
    diff = run([po(9001, order="2024-01-10")], [inv(7777, order="2024-01-12")])
    assert (same[0]["method"], same[0]["needs_review"]) == ("unique_group", 0)
    assert (diff[0]["method"], diff[0]["needs_review"]) == ("unique_group", 1)


def test_invoice_gap_days_la_bang_chung_khong_dung_de_ghep():
    # lệch ngày lập hóa đơn 40 ngày vẫn ghép được và ghi lại khoảng lệch
    rows = run([po(9001, invoice="2024-01-12")], [inv(9001, invoice="2024-02-21")])
    assert rows[0]["method"] == "exact" and rows[0]["invoice_gap_days"] == 40
    # InvoiceDate theo purchases và theo hóa đơn không bị đảo chỗ
    assert (rows[0]["po_invoice_date"], rows[0]["invoice_date"]) == ("2024-01-12", "2024-02-21")


def test_ngay_lap_hoa_don_o_tang_hai_khong_bi_dao():
    rows = run([po(9001, order="2024-01-10", invoice="2024-01-20")], [inv(7777, order="2024-01-10", invoice="2024-01-23")])
    assert rows[0]["method"] == "unique_group"
    assert (rows[0]["po_invoice_date"], rows[0]["invoice_date"], rows[0]["invoice_gap_days"]) == ("2024-01-20", "2024-01-23", 3)
    assert (rows[0]["po_order_date"], rows[0]["invoice_order_date"]) == ("2024-01-10", "2024-01-10")
