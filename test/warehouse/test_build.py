"""Test dựng warehouse.db: dim, fact, agg, mart và view trên bộ dữ liệu nhỏ tính tay."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import date

import pytest

from warehouse.build import date_rows

from .conftest import V10, build_all, write_raw


def q(cfg, sql, db="warehouse_db"):
    with closing(sqlite3.connect(getattr(cfg, db))) as con:
        return con.execute(sql).fetchall()


def build_with(cfg, raw_frames):
    write_raw(cfg.raw_dir, raw_frames)
    build_all(cfg)


# 16. số dòng, thành viên 0, khóa ngoại, dim_date
def test_so_dong_dim_va_fact(built):
    count = lambda t: q(built, f"SELECT COUNT(*) FROM {t}")[0][0]
    assert [count(t) for t in ("dim_product", "dim_store", "dim_vendor", "dim_po")] == [4, 3, 3, 6]   # gồm thành viên 0
    assert [count(t) for t in ("fact_sales_daily", "fact_purchase_receipt", "fact_inventory_snapshot",
                               "fact_ap_invoice")] == [5, 7, 6, 5]
    assert [count(t) for t in ("mart_01_procurement", "mart_02_freight_ap", "mart_03_inventory_balance",
                               "mart_04_sales_margin")] == [5, 5, 4, 4]
    assert q(built, "SELECT COUNT(*) FROM audit_po_match")[0][0] == 5


def test_thanh_vien_0_va_khong_co_khoa_0_trong_fact(built):
    assert q(built, "SELECT product_key, brand, classification_name, in_price_list FROM dim_product WHERE product_key = 0") \
        == [(0, None, "Không xác định", 0)]
    assert q(built, "SELECT vendor_key, vendor_number, vendor_name, name_count FROM dim_vendor WHERE vendor_key = 0") \
        == [(0, None, "Không xác định", 0)]
    assert q(built, "SELECT store_key, store_number, city FROM dim_store WHERE store_key = 0") == [(0, None, "Không xác định")]
    assert q(built, "SELECT COUNT(*) FROM fact_sales_daily WHERE store_key = 0 OR product_key = 0 OR vendor_key = 0") == [(0,)]
    assert q(built, "SELECT COUNT(*) FROM dim_date WHERE date_key = 0") == [(0,)]


def test_khoa_ngoai_va_dim_date_lien_tuc(built):
    assert q(built, "PRAGMA foreign_key_check") == []
    assert q(built, "SELECT COUNT(*), MIN(full_date), MAX(full_date) FROM dim_date") == [(366, "2024-01-01", "2024-12-31")]
    assert q(built, "SELECT COUNT(*) FROM dim_date WHERE full_date = '2024-02-29'") == [(1,)]
    assert q(built, "SELECT weekday, weekday_name, is_weekend, month_name, year_month, quarter FROM dim_date "
                    "WHERE full_date = '2024-01-01'") == [(1, "Thứ Hai", 0, "Tháng 1", "2024-01", 1)]
    assert q(built, "SELECT weekday_name, is_weekend FROM dim_date WHERE full_date = '2024-01-07'") == [("Chủ Nhật", 1)]
    assert q(built, "SELECT date_key FROM dim_date WHERE full_date = '2024-12-31'") == [(20241231,)]


def test_date_rows_nam_nhuan_va_nam_thuong():
    assert len(list(date_rows(date(2024, 1, 1), date(2024, 12, 31)))) == 366
    assert len(list(date_rows(date(2023, 1, 1), date(2023, 12, 31)))) == 365
    assert [r[1] for r in date_rows(date(2024, 2, 28), date(2024, 3, 1))] == ["2024-02-28", "2024-02-29", "2024-03-01"]
    assert [r[1] for r in date_rows(date(2023, 2, 28), date(2023, 3, 1))] == ["2023-02-28", "2023-03-01"]
    assert list(date_rows(date(2024, 5, 1), date(2024, 4, 1))) == []


def test_dim_date_phu_tron_nam_nho_nhat_den_nam_lon_nhat(cfg, raw_frames):
    raw_frames["sales"][4]["SalesDate"] = "2026-02-01"      # nằm ngoài hai mốc tồn: chỉ là cảnh báo L08
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT COUNT(*), MIN(full_date), MAX(full_date) FROM dim_date") == [(366 + 365 + 365, "2024-01-01", "2026-12-31")]
    assert q(cfg, "SELECT violations FROM dq_result WHERE check_code = 'L08'") == [(1,)]


# 17. cửa hàng 46
def test_thanh_pho_cua_hang_46_va_cap_tom_mot_dong(built):
    assert q(built, "SELECT city, city_source FROM dim_store WHERE store_number = 46") == [("TYWARDREATH", "begin_inventory")]
    assert q(built, "SELECT city, city_source FROM dim_store WHERE store_number = 1") == [("ĐÀ LẠT", "begin_inventory")]
    assert q(built, "SELECT COUNT(*) FROM mart_03_inventory_balance WHERE store_number = 46") == [(1,)]
    # hai InventoryId khác nhau giữa hai mốc vẫn là một cặp; mã gốc được giữ ở fact
    assert q(built, "SELECT inventory_id FROM fact_inventory_snapshot f JOIN dim_store s USING (store_key) "
                    "WHERE s.store_number = 46 ORDER BY snapshot_type") == [("46_TYWARDREATH_100",), ("46__100",)]


def test_city_chi_co_o_mot_moc_thi_lay_moc_do(cfg, raw_frames):
    raw_frames["begin_inventory"][1]["City"] = ""
    raw_frames["end_inventory"][2]["City"] = "TYWARDREATH"
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT city, city_source FROM dim_store WHERE store_number = 46") == [("TYWARDREATH", "end_inventory")]


def test_city_khong_co_o_ca_hai_moc_la_null(cfg, raw_frames):
    raw_frames["begin_inventory"][1]["City"] = ""
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT city, city_source FROM dim_store WHERE store_number = 46") == [(None, None)]


# 18. dim_product, dim_vendor
def test_dim_product_volume_size_va_nhom(built):
    assert q(built, "SELECT brand, volume_ml, size, classification_code, classification_name, list_price_cents, "
                    "purchase_price_cents, in_price_list FROM dim_product WHERE brand IS NOT NULL ORDER BY brand") == [
        (100, 750.0, "750mL", "1", "Nhóm 1", 1200, 800, 1),
        (200, None, None, "2", "Nhóm 2", 550, 325, 1),             # Unknown thành NULL
        (300, 750.0, "750mL", "1", "Nhóm 1", 2000, 1500, 1)]


def test_dim_vendor_hai_ten_chon_ten_nhieu_dong_hon(cfg, raw_frames):
    raw_frames["sales"][0]["VendorName"] = "TÊN KHÁC"
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT vendor_name, name_count FROM dim_vendor WHERE vendor_number = 10") == [(V10.strip(), 2)]
    assert q(cfg, "SELECT vendor_name, name_count FROM dim_vendor WHERE vendor_number = 20") == [("BEER CO", 1)]
    assert q(cfg, "SELECT violations FROM dq_result WHERE check_code = 'L14'") == [(1,)]


def test_dim_vendor_hoa_ten_chon_theo_bang_chu_cai(cfg, raw_frames):
    # NCC 20 có 9 dòng tên BEER CO; đổi 4 dòng purchases và 1 dòng sales sang "ACE" để còn 4 dòng BEER CO
    for r in raw_frames["purchases"][3:6]:
        r["VendorName"] = "ACE"
    raw_frames["purchases"][6]["VendorNumber"] = "10"                    # PO 8005 vốn đã là NCC 10
    raw_frames["vendor_invoice"][1]["VendorName"] = "ACE"
    raw_frames["vendor_invoice"][2]["VendorName"] = "ACE"
    # còn lại: BEER CO = prices 1 + sales 1 + invoice 1 = 3 dòng; ACE = 3 + 2 = 5 dòng  -> ACE thắng
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT vendor_name, name_count FROM dim_vendor WHERE vendor_number = 20") == [("ACE", 2)]


def test_brand_ngoai_danh_muc_duoc_them_voi_gia_null(cfg, raw_frames):
    extra = dict(raw_frames["sales"][0], Brand="999", Description="  Hàng lạ  ", Size="Unknown",
                 SalesDate="2024-06-01", InventoryId="1_ĐÀ LẠT_999")
    raw_frames["sales"].append(extra)
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT description, size, classification_name, list_price_cents, purchase_price_cents, in_price_list "
                  "FROM dim_product WHERE brand = 999") == [("Hàng lạ", None, "Nhóm 1", None, None, 0)]


# 19. mart_01
def test_mart_01_so_ngay_nhan_du_va_phe_duyet(built):
    rows = q(built, "SELECT po_number, days_to_full_receipt, po_amount, has_approval, match_method, receipt_lines, "
                    "store_count, sku_count, quantity FROM mart_01_procurement ORDER BY po_number")
    assert [r[:2] for r in rows] == [(8001, 8), (8002, 4), (8003, 5), (8004, 4), (8005, 4)]
    assert rows[0][2] == 96.0 and rows[0][5:] == (3, 2, 1, 12)
    assert [r[3] for r in rows] == [0, 1, 0, 0, 0]                       # chỉ PO 8002 có tên người duyệt
    assert [r[4] for r in rows] == ["exact", "exact", "date_order", "date_order", "unique_group"]


# 20. mart_02
def test_mart_02_cuoc_khong_bi_nhan_theo_dong_nhan(built):
    rows = q(built, "SELECT invoice_id, po_number, invoice_po_number, days_to_pay, freight_amount FROM mart_02_freight_ap "
                    "ORDER BY invoice_id")
    assert len(rows) == 5
    assert [r[3] for r in rows] == [30, 30, 30, 40, 30]
    assert [r[1:3] for r in rows] == [(8001, 8001), (8002, 8002), (8003, 8103), (8004, 8104), (8005, 8999)]
    assert round(sum(r[4] for r in rows), 2) == 3.25                    # PO 8001 có 3 dòng nhận mà cước chỉ tính một lần
    assert q(built, "SELECT ROUND(freight_rate, 6) FROM mart_02_freight_ap WHERE invoice_id = 1") == [(0.015625,)]


def test_mart_02_hoa_don_chua_ghep_va_tien_0_cho_freight_rate_null(cfg, raw_frames):
    raw_frames["vendor_invoice"][4]["Dollars"] = "0.00"                 # hóa đơn 5 không còn khớp PO 8005
    build_with(cfg, raw_frames)
    row = q(cfg, "SELECT po_number, invoice_po_number, freight_rate, match_method, match_needs_review "
                 "FROM mart_02_freight_ap WHERE invoice_id = 5")
    assert row == [(None, 8999, None, "unmatched_invoice", 1)]
    assert q(cfg, "SELECT COUNT(*) FROM mart_02_freight_ap")[0][0] == 5
    # PO 8005 thành PO chưa có hóa đơn: vẫn có dòng ở mart_01 với has_approval NULL
    assert q(cfg, "SELECT has_approval, match_method FROM mart_01_procurement WHERE po_number = 8005") == [(None, None)]
    assert q(cfg, "SELECT passed, violations FROM dq_result WHERE check_code = 'M02'") == [(0, 2)]


# 21. mart_03
def test_mart_03_bon_cap_khong_lech(built):
    rows = q(built, "SELECT store_number, brand, begin_qty, received_qty, sold_qty, end_qty, difference_qty, is_balanced, "
                    "in_begin, in_receipt, in_sales, in_end FROM mart_03_inventory_balance ORDER BY store_number, brand")
    assert rows == [(1, 100, 10, 10, 5, 15, 0, 1, 1, 1, 1, 1),
                    (1, 200, 0, 30, 25, 5, 0, 1, 0, 1, 1, 1),
                    (1, 300, 4, 0, 4, 0, 0, 1, 1, 0, 1, 0),             # không có ở mốc cuối: 0 là giả định, in_end = 0
                    (46, 100, 5, 5, 4, 6, 0, 1, 1, 1, 1, 1)]


def test_mart_03_lech_mot_van_phat_hanh_kem_canh_bao(cfg, raw_frames):
    raw_frames["end_inventory"][0]["onHand"] = "14"
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT difference_qty, is_balanced FROM mart_03_inventory_balance WHERE store_number = 1 AND brand = 100") \
        == [(-1, 0)]
    assert q(cfg, "SELECT passed, violations, level FROM dq_result WHERE check_code = 'W09'") == [(0, 1, "WARN")]
    assert cfg.warehouse_db.exists()


# 22. mart_04
def test_mart_04_bien_theo_nhom(built):
    rows = q(built, "SELECT classification_name, SUM(sales_amount), SUM(estimated_cost), SUM(estimated_gross_margin) "
                    "FROM mart_04_sales_margin GROUP BY classification_name ORDER BY 1")
    assert rows == [("Nhóm 1", 188.0, 132.0, 56.0), ("Nhóm 2", 137.5, 81.25, 56.25)]
    assert q(built, "SELECT year_month, selling_days, quantity FROM mart_04_sales_margin WHERE brand = 100 ORDER BY 1") \
        == [("2024-01", 2, 5), ("2024-04", 1, 4)]


def test_mart_04_brand_ban_khong_co_trong_danh_muc_thi_chi_phi_va_bien_la_null(cfg, raw_frames):
    raw_frames["sales"].append(dict(raw_frames["sales"][0], Brand="999", SalesDate="2024-06-01",
                                    InventoryId="1_ĐÀ LẠT_999"))
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT sales_amount, estimated_cost, estimated_gross_margin, estimated_margin_rate "
                  "FROM mart_04_sales_margin WHERE brand = 999") == [(36.0, None, None, None)]
    assert q(cfg, "SELECT passed, violations FROM dq_result WHERE check_code = 'W10'") == [(0, 1)]


# 23. tổng cent và view thập phân
def test_tong_cent_fact_bang_staging_va_gia_tri_tay(built):
    assert q(built, "SELECT SUM(sales_cents), SUM(excise_tax_cents), SUM(quantity) FROM fact_sales_daily") == [(32550, 268, 38)]
    assert q(built, "SELECT SUM(amount_cents), SUM(quantity) FROM fact_purchase_receipt") == [(21750, 45)]
    assert q(built, "SELECT SUM(freight_cents), SUM(amount_cents) FROM fact_ap_invoice") == [(325, 21750)]
    assert q(built, "SELECT SUM(on_hand) FROM fact_inventory_snapshot WHERE snapshot_type = 'BEGIN'") == [(19,)]
    assert q(built, "SELECT SUM(on_hand) FROM fact_inventory_snapshot WHERE snapshot_type = 'END'") == [(26,)]
    stg = q(built, "SELECT (SELECT SUM(sales_dollars_cents) FROM sales), (SELECT SUM(dollars_cents) FROM purchases)",
            db="staging_db")
    assert stg == [(32550, 21750)]


def test_view_v_fact_dung_thap_phan(built):
    assert q(built, "SELECT ROUND(SUM(sales_amount), 2), ROUND(SUM(excise_tax), 2) FROM v_fact_sales_daily") == [(325.5, 2.68)]
    assert q(built, "SELECT ROUND(SUM(amount), 2), ROUND(SUM(unit_cost * quantity), 2) FROM v_fact_purchase_receipt") == [(217.5, 217.5)]
    assert q(built, "SELECT ROUND(SUM(freight_amount), 2), ROUND(SUM(amount), 2) FROM v_fact_ap_invoice") == [(3.25, 217.5)]
    assert q(built, "SELECT ROUND(MIN(unit_price), 2), ROUND(MAX(unit_price), 2) FROM v_fact_inventory_snapshot") == [(5.5, 20.0)]
    assert q(built, "SELECT list_price, purchase_price FROM v_dim_product WHERE brand = 200") == [(5.5, 3.25)]
    cols = [r[1] for r in q(built, "PRAGMA table_info(v_fact_sales_daily)")]
    assert not any(c.endswith("_cents") for c in cols)


def test_agg_stock_balance_va_tong_agg(built):
    assert q(built, "SELECT SUM(begin_qty), SUM(received_qty), SUM(sold_qty), SUM(end_qty) FROM agg_stock_balance") == [(19, 45, 38, 26)]
    assert q(built, "SELECT SUM(quantity), SUM(sales_cents) FROM agg_sales_month") == [(38, 32550)]
    assert q(built, "SELECT COUNT(*) FROM agg_po_receipt") == [(5,)]


# 24. dữ liệu cá nhân
def test_ten_nguoi_duyet_khong_co_trong_warehouse(built):
    name = "Nguyễn Văn Ánh".encode("utf-8")
    assert name in built.staging_db.read_bytes()                        # kiểm chứng phép dò có tác dụng
    assert name not in built.warehouse_db.read_bytes()


def test_dung_5_dim_4_fact_4_mart(built):
    names = {n for (n,) in q(built, "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")}
    assert {n for n in names if n.startswith("dim_")} == {"dim_product", "dim_store", "dim_vendor", "dim_date", "dim_po"}
    assert {n for n in names if n.startswith("fact_")} == {"fact_sales_daily", "fact_purchase_receipt",
                                                           "fact_inventory_snapshot", "fact_ap_invoice"}
    assert {n for n in names if n.startswith("mart_")} == {"mart_01_procurement", "mart_02_freight_ap",
                                                           "mart_03_inventory_balance", "mart_04_sales_margin"}


def test_mart_04_ty_le_bien_tinh_tay(built):
    # 2024-01 brand 100: bán 60, vốn 5 x 8 = 40 -> biên 20 / 60; 2024-03 brand 200: 56,25 / 137,50
    got = q(built, "SELECT year_month, brand, ROUND(estimated_margin_rate, 6) FROM mart_04_sales_margin "
                   "WHERE brand IN (100, 200) ORDER BY 1, 2")
    assert got == [("2024-01", 100, 0.333333), ("2024-03", 200, 0.409091), ("2024-04", 100, 0.333333)]


def test_hai_cua_hang_ban_cung_sku_cung_ngay_selling_days_dem_ngay_phan_biet(cfg, raw_frames):
    raw_frames["sales"].append(dict(raw_frames["sales"][0], Store="46", SalesQuantity="1", SalesDollars="12.00",
                                    ExciseTax="0.11", InventoryId="46_TYWARDREATH_100"))   # cùng 2024-01-15 với cửa hàng 1
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT quantity, selling_days, sales_amount, round(estimated_margin_rate, 6) "
                  "FROM mart_04_sales_margin WHERE brand = 100 AND year_month = '2024-01'") == [(6, 2, 72.0, 0.333333)]


def test_gia_mua_0_trong_danh_muc_la_thieu_gia_von_o_mart_04(cfg, raw_frames):
    raw_frames["purchase_prices"][1]["PurchasePrice"] = "0.00"            # brand 200
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT sales_amount, estimated_cost, estimated_gross_margin, estimated_margin_rate "
                  "FROM mart_04_sales_margin WHERE brand = 200") == [(137.5, None, None, None)]
    assert q(cfg, "SELECT purchase_price_cents FROM dim_product WHERE brand = 200") == [(0,)]   # dim giữ giá gốc
    assert q(cfg, "SELECT purchase_price FROM v_dim_product WHERE brand = 200") == [(0.0,)]
    assert q(cfg, "SELECT passed, violations FROM dq_result WHERE check_code = 'W10'") == [(0, 1)]


def test_l14_city_mau_thuan_trong_cung_mot_moc(cfg, raw_frames):
    raw_frames["begin_inventory"][2]["City"] = "DA LAT"                  # cửa hàng 1 có hai tên ở mốc đầu
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT violations FROM dq_result WHERE check_code = 'L14'") == [(1,)]


def test_l14_dat_khi_du_lieu_sach(built):
    assert q(built, "SELECT passed FROM dq_result WHERE check_code IN ('L14', 'L13', 'W10')") == [(1,), (1,), (1,)]


def test_brand_ngoai_danh_muc_lay_volume_tu_sales(cfg, raw_frames):
    raw_frames["sales"].append(dict(raw_frames["sales"][0], Brand="999", Volume="1750.0", SalesDate="2024-06-01"))
    raw_frames["sales"].append(dict(raw_frames["sales"][0], Brand="998", Volume="Unknown", SalesDate="2024-06-01"))
    build_with(cfg, raw_frames)
    assert q(cfg, "SELECT brand, volume_ml FROM dim_product WHERE brand IN (998, 999) ORDER BY brand") == [(998, None), (999, 1750.0)]
