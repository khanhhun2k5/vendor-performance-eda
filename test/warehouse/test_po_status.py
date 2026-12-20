"""Đánh dấu chỗ lệch, trạng thái PO, ngày hiệu lực, bảng tháng và lớp chỉ số trên bộ dữ liệu nhỏ tính tay."""
from __future__ import annotations

from contextlib import closing

import pytest

from warehouse.build import build_warehouse
from warehouse.config import PO_RESOLUTION_CSV
from warehouse.db import QualityError, SourceError, attach_readonly, connect
from warehouse.quality import CHECKS
from warehouse.resolution import read_resolution
from warehouse.staging import build_staging

from .conftest import build_all, write_raw, write_resolution
from .test_build import q

STATUS = "SELECT po_number, po_status, chosen_side FROM dim_po WHERE po_key <> 0 ORDER BY po_number"


@pytest.fixture
def three_days_apart(cfg, raw_frames):
    """PO 8005 và hóa đơn 5 (ghi PO 8999) khác nhau cả ba ngày."""
    raw_frames["vendor_invoice"][4] |= {"InvoiceDate": "2024-04-10", "PayDate": "2024-05-20"}
    write_raw(cfg.raw_dir, raw_frames)
    build_staging(cfg)
    return cfg


def test_danh_dau_cho_lech_tung_cot(three_days_apart):
    rows = q(three_days_apart, "SELECT invoice_row_no, diff_po_number, diff_order_date, diff_invoice_date, diff_pay_date, has_diff, "
                               "po_pay_date, invoice_pay_date FROM audit_po_match ORDER BY invoice_row_no", "staging_db")
    assert [r[:6] for r in rows] == [(1, 0, 0, 0, 0, 0), (2, 0, 0, 0, 0, 0), (3, 1, 1, 0, 0, 1), (4, 1, 1, 0, 0, 1), (5, 1, 1, 1, 1, 1)]
    assert rows[4][6:] == ("2024-05-08", "2024-05-20")


def test_chi_lech_ngay_tra_van_la_tranh_chap(cfg, raw_frames):
    raw_frames["vendor_invoice"][0]["PayDate"] = "2024-02-12"
    write_raw(cfg.raw_dir, raw_frames)
    build_all(cfg)
    assert q(cfg, "SELECT method, needs_review, diff_po_number, diff_pay_date, has_diff FROM audit_po_match WHERE invoice_row_no = 1") \
        == [("exact", 0, 0, 1, 1)]
    assert q(cfg, STATUS)[0] == (8001, "tranh_chap", None)


def test_trang_thai_khi_chua_co_quyet_dinh(built):
    assert q(built, STATUS) == [(8001, "da_khop", None), (8002, "da_khop", None), (8003, "tranh_chap", None),
                                (8004, "tranh_chap", None), (8005, "tranh_chap", None)]


@pytest.mark.parametrize("side,order,invoice,pay,to_receipt,to_pay", [
    (None, "2024-04-01", "2024-04-10", "2024-05-20", 4, 40),          # quy ước tạm: đặt theo nhận hàng, còn lại theo hóa đơn
    ("nhan_hang", "2024-04-01", "2024-04-08", "2024-05-08", 4, 30),
    ("hoa_don", "2024-04-02", "2024-04-10", "2024-05-20", 3, 40)])
def test_ngay_hieu_luc_doi_theo_phia_duoc_chon(three_days_apart, side, order, invoice, pay, to_receipt, to_pay):
    c = three_days_apart
    if side:
        write_resolution(c.po_resolution, f"8005,8999,da_xac_minh,{side},CT-01,Kế toán công nợ,2024-12-20")
    build_warehouse(c)
    assert q(c, "SELECT eff_order_date, eff_invoice_date, eff_pay_date FROM dim_po WHERE po_number = 8005") == [(order, invoice, pay)]
    assert q(c, "SELECT order_date, days_to_full_receipt, po_status, chosen_side FROM mart_01_procurement WHERE po_number = 8005") \
        == [(order, to_receipt, "da_xac_minh" if side else "tranh_chap", side)]
    assert q(c, "SELECT invoice_date, pay_date, days_to_pay FROM mart_02_freight_ap WHERE po_number = 8005") == [(invoice, pay, to_pay)]
    # các cặp khác, ngày gốc trong hai bảng sự kiện và tổng tiền không đổi
    assert [r[1] for r in q(c, STATUS)[:4]] == ["da_khop", "da_khop", "tranh_chap", "tranh_chap"]
    assert q(c, "SELECT order_date_key, invoice_date_key, pay_date_key FROM fact_ap_invoice WHERE source_row_no = 5") \
        == [(20240402, 20240410, 20240520)]
    assert q(c, "SELECT DISTINCT order_date_key FROM fact_purchase_receipt JOIN dim_po USING (po_key) WHERE po_number = 8005") == [(20240401,)]
    assert q(c, "SELECT SUM(amount_cents), SUM(freight_cents) FROM fact_ap_invoice") == [(21750, 325)]
    assert q(c, "SELECT ROUND(SUM(po_amount), 2) FROM mart_01_procurement") == [(217.5,)]


def test_suy_ra_tu_mau_la_trang_thai_rieng(cfg):
    write_resolution(cfg.po_resolution, "8003,8103,suy_ra_tu_mau,nhan_hang,MAU-01,Kế toán công nợ,2024-12-20")
    build_all(cfg)
    assert q(cfg, STATUS)[2] == (8003, "suy_ra_tu_mau", "nhan_hang")
    assert q(cfg, "SELECT disputed_invoices FROM kpi_purchasing WHERE scope = 'chain'") == [(2,)]
    # M04 đếm cặp có chỗ lệch nên không đổi; W16 đếm cặp còn tranh chấp nên giảm
    assert q(cfg, "SELECT check_code, violations FROM dq_result WHERE check_code IN ('M04', 'W16') ORDER BY 1") == [("M04", 3), ("W16", 2)]


def test_khoa_doi_chung_bao_cap_ghep_duoc_ma_de_chua_ghep(cfg, raw_frames):
    # PO 8006 cùng NCC, lượng, tiền với 8002 nhưng khác tuần làm nhóm lệch kích thước: match.sql để cả nhóm chưa ghép
    raw_frames["purchases"].append(dict(raw_frames["purchases"][3], PONumber="8006", PODate="2024-05-01", ReceivingDate="2024-05-06",
                                        InvoiceDate="2024-05-08", PayDate="2024-06-07"))
    raw_frames["vendor_invoice"][1]["PONumber"] = "8992"
    write_raw(cfg.raw_dir, raw_frames)
    build_staging(cfg)
    assert ("unmatched_po",) in q(cfg, "SELECT method FROM audit_po_match WHERE po_number = 8002", "staging_db")
    assert q(cfg, "SELECT violations FROM dq_result WHERE check_code = 'M06'", "staging_db")[0][0] > 2      # bộ gốc có 2


def test_chua_ghep_dung_ngay_cua_phia_dang_co(cfg, raw_frames):
    raw_frames["vendor_invoice"][4] |= {"Dollars": "0.00", "InvoiceDate": "2024-04-10", "PayDate": "2024-05-20"}
    write_raw(cfg.raw_dir, raw_frames)
    build_all(cfg)
    assert q(cfg, "SELECT po_status, inv_po_number, eff_order_date, eff_invoice_date, eff_pay_date FROM dim_po WHERE po_number = 8005") \
        == [("chua_ghep", None, "2024-04-01", "2024-04-08", "2024-05-08")]
    assert q(cfg, "SELECT po_status, invoice_date, pay_date, days_to_pay FROM mart_02_freight_ap WHERE invoice_id = 5") \
        == [("chua_ghep", "2024-04-10", "2024-05-20", 40)]
    assert q(cfg, "SELECT has_diff FROM audit_po_match WHERE method LIKE 'unmatched%'") == [(None,), (None,)]


# tệp po_resolution.csv
@pytest.mark.parametrize("line,message", [
    ("8005,8999,xong,hoa_don,CT-01,Kế toán,2024-12-20", "status"),
    ("8005,8999,da_xac_minh,ca_hai,CT-01,Kế toán,2024-12-20", "chosen_side"),
    ("8005,8999,da_xac_minh,hoa_don,  ,Kế toán,2024-12-20", "evidence_ref: thiếu giá trị"),
    ("8005,8999,da_xac_minh,hoa_don,CT-01,Kế toán,20/12/2024", "decided_on"),
    ("8005,8999,da_xac_minh,hoa_don,CT-01,Kế toán,2099-12-20", "tương lai"),
    ("8005,8999,da_xac_minh,hoa_don,CT-01,Kế toán", "có 6 cột, cần 7")])
def test_dong_quyet_dinh_sai_thi_dung_va_neu_ro_cot(tmp_path, line, message):
    with pytest.raises(SourceError, match=message) as e:
        read_resolution(write_resolution(tmp_path / "po.csv", line))
    assert "dòng 2" in str(e.value)


def test_cap_lap_lai_hoac_thieu_tep_thi_dung(tmp_path):
    line = "8005,8999,da_xac_minh,hoa_don,CT-01,Kế toán,2024-12-20"
    with pytest.raises(SourceError, match="đã có ở dòng trước"):
        read_resolution(write_resolution(tmp_path / "po.csv", line, line))
    with pytest.raises(SourceError, match="thiếu tệp"):
        read_resolution(tmp_path / "khong-co.csv")


def test_tep_quyet_dinh_cua_du_an_doc_duoc():
    read_resolution(PO_RESOLUTION_CSV)


@pytest.mark.parametrize("pair", ["8001,8001", "8005,8103", "1,2"])      # đã khớp; hai số của hai cặp khác nhau; không tồn tại
def test_quyet_dinh_khong_tro_vao_cap_co_cho_lech_bi_chan_va_giu_kho_cu(cfg, pair):
    build_all(cfg)
    old = cfg.warehouse_db.read_bytes()
    write_resolution(cfg.po_resolution, f"{pair},da_xac_minh,hoa_don,CT-01,Kế toán,2024-12-20")
    with pytest.raises(QualityError, match="W12"):
        build_warehouse(cfg)
    assert cfg.warehouse_db.read_bytes() == old


# bảng tháng
def test_ton_cuoi_thang_tinh_tay(built):
    stock = lambda store, brand: [r[0] for r in q(built, "SELECT end_qty FROM agg_stock_month JOIN dim_store USING (store_key) "
                                                  f"JOIN dim_product USING (product_key) WHERE store_number = {store} AND brand = {brand} ORDER BY year_month")]
    assert stock(1, 100) == [15] * 12                                   # 10 + 10 - 5 trong tháng 1
    assert stock(1, 200) == [0, 10] + [5] * 10                          # +10 tháng 2; +20 - 25 tháng 3
    assert stock(1, 300) == [4] * 4 + [0] * 8                           # vắng ở mốc cuối vẫn có đủ 12 tháng
    assert stock(46, 100) == [7] * 3 + [6] * 9
    assert q(built, "SELECT SUM(end_qty) FROM agg_stock_month WHERE year_month = '2024-12'") == [(26,)]


def test_phat_sinh_sau_moc_cuoi_khong_tinh_vao_ton_nhung_van_co_doanh_thu(cfg, raw_frames):
    raw_frames["sales"][4]["SalesDate"] = "2025-02-01"
    write_raw(cfg.raw_dir, raw_frames)
    build_all(cfg)
    assert q(cfg, "SELECT COUNT(DISTINCT year_month), MAX(year_month) FROM agg_stock_month") == [(12, "2024-12")]
    assert q(cfg, "SELECT sales_cents, end_qty FROM agg_store_month WHERE year_month = '2025-02'") == [(8000, None)]
    assert q(cfg, "SELECT sales_amount FROM kpi_sales_stock WHERE scope = 'chain'") == [(325.5,)]


# lớp chỉ số
def test_chi_so_ban_va_ton_tinh_tay(built):
    # vốn: 9 x 8 + 25 x 3,25 + 4 x 15 = 213,25; tồn đầu 10 x 8 + 5 x 8 + 4 x 15 = 180
    # cuối tháng: cửa hàng 1: SKU 100 = 12 x 120, SKU 200 = 32,5 + 10 x 16,25, SKU 300 = 4 x 60; cửa hàng 46 = 3 x 56 + 9 x 48
    month_ends = 1440 + 195 + 240 + 168 + 432
    avg = (180 + month_ends) / 13
    avg2 = (180 + 120 + 16.25 + 48) / 2
    row = q(built, "SELECT sales_amount, sales_qty, estimated_cost, estimated_gross_margin, avg_stock_cost, turnover, days_of_stock, gmroi, "
                   "avg_stock_cost_2_points, turnover_2_points, sell_through, out_of_stock_rate FROM kpi_sales_stock WHERE scope = 'chain'")[0]
    assert row == pytest.approx((325.5, 38, 213.25, 112.25, avg, 213.25 / avg, 366 * avg / 213.25, 112.25 / avg,
                                 avg2, 213.25 / avg2, 38 / 64, 0))
    store = q(built, "SELECT sales_amount, estimated_cost, avg_stock_cost, turnover, sell_through FROM kpi_sales_stock WHERE store_number = 46")[0]
    assert store == pytest.approx((48, 32, 640 / 13, 32 * 13 / 640, 0.4))
    assert q(built, "SELECT COUNT(*), ROUND(SUM(sales_amount), 2) FROM kpi_sales_stock WHERE scope = 'store'") == [(2, 325.5)]


def test_cua_hang_khong_du_ky_duoc_danh_dau(cfg, raw_frames):
    base = raw_frames["sales"][0]                                         # cửa hàng 1, SKU 100: bán thêm cho đủ 12 tháng
    raw_frames["begin_inventory"][0]["onHand"] = "100"
    raw_frames["sales"] += [dict(base, SalesDate=f"2024-{m:02d}-20") for m in range(2, 13)]
    write_raw(cfg.raw_dir, raw_frames)
    build_all(cfg)
    assert q(cfg, "SELECT scope, store_number, selling_months, is_full_period FROM kpi_sales_stock ORDER BY scope, store_number") \
        == [("chain", None, 12, 1), ("store", 1, 12, 1), ("store", 46, 1, 0)]


def test_thang_ban_ngoai_ky_khong_bu_cho_thang_thieu(cfg, raw_frames):
    base = raw_frames["sales"][0]                                         # bán tháng 1-11, thiếu tháng 12, có thêm 2025-02
    raw_frames["begin_inventory"][0]["onHand"] = "100"
    raw_frames["sales"] += [dict(base, SalesDate=f"2024-{m:02d}-20") for m in range(2, 12)] + [dict(base, SalesDate="2025-02-01")]
    write_raw(cfg.raw_dir, raw_frames)
    build_all(cfg)
    assert q(cfg, "SELECT selling_months, is_full_period FROM kpi_sales_stock WHERE store_number = 1") == [(11, 0)]


def test_duckdb_doc_duoc_moi_bang_va_view_bao_cao(built):
    duckdb = pytest.importorskip("duckdb")
    with duckdb.connect() as con:
        con.execute("LOAD sqlite")
        con.execute(f"ATTACH '{built.warehouse_db.as_posix()}' AS w (TYPE sqlite, READ_ONLY)")
        for (name,) in q(built, "SELECT name FROM sqlite_master WHERE type IN ('table', 'view') AND "
                                "(name LIKE 'kpi_%' OR name LIKE 'mart_%' OR name LIKE 'v_%' OR name LIKE 'dim_%' OR name LIKE 'agg_%')"):
            assert len(con.execute(f"SELECT * FROM w.{name}").fetchall()) == q(built, f"SELECT COUNT(*) FROM {name}")[0][0], name
        assert con.execute("SELECT turnover FROM w.kpi_sales_stock WHERE scope = 'chain'").fetchall()[0][0] == pytest.approx(
            q(built, "SELECT turnover FROM kpi_sales_stock WHERE scope = 'chain'")[0][0])


def test_sku_thieu_gia_von_bi_loai_khoi_bien_gop(cfg, raw_frames):
    raw_frames["purchase_prices"][1]["PurchasePrice"] = "0.00"            # SKU 200, doanh thu 137,5
    write_raw(cfg.raw_dir, raw_frames)
    build_all(cfg)
    row = q(cfg, "SELECT sales_amount, estimated_cost, estimated_gross_margin, estimated_margin_rate FROM kpi_sales_stock WHERE scope = 'chain'")[0]
    assert row == pytest.approx((325.5, 132, 56, 56 / 188))


def test_chi_so_mua_hang_theo_thang_hoa_don_hieu_luc(built):
    rows = q(built, "SELECT scope, year_month, invoices, disputed_invoices, invoice_amount, days_to_full_receipt, days_to_pay FROM kpi_purchasing "
                    "ORDER BY scope, year_month")
    assert rows == [("chain", None, 5, 3, 217.5, 5.0, 32.0), ("month", "2024-01", 1, 0, 96.0, 8.0, 30.0), ("month", "2024-02", 1, 0, 32.5, 4.0, 30.0),
                    ("month", "2024-03", 2, 2, 65.0, 4.5, 35.0), ("month", "2024-04", 1, 1, 24.0, 4.0, 30.0)]


def test_tu_dien_chi_so_tro_vao_cot_co_that(built):
    for view in ("kpi_sales_stock", "kpi_purchasing"):
        cols = {r[1] for r in q(built, f"PRAGMA table_info({view})")} - {"scope", "store_number", "city", "year_month"}
        assert {r[0] for r in q(built, f"SELECT column_name FROM kpi_definition WHERE source_table = '{view}'")} == cols


# kiểm tra chất lượng mới: bản tốt thì đạt, làm hỏng thì bắt được
CLEAN = {"M04": "UPDATE audit_po_match SET has_diff = 0", "M05": "UPDATE audit_po_match SET diff_po_number = 0",
         "M06": "UPDATE audit_po_match SET amount_cents = match_id", "W16": "UPDATE dim_po SET po_status = 'da_khop'"}


@pytest.mark.parametrize("code,db,sabotage", [
    ("M04", "staging_db", "UPDATE audit_po_match SET has_diff = 1 WHERE match_id = 1"),
    ("M05", "staging_db", "UPDATE audit_po_match SET diff_po_number = 1 WHERE match_id = 1"),
    ("M06", "staging_db", "UPDATE audit_po_match SET invoice_order_date = '2024-01-03' WHERE match_id = 1"),    # sang tuần khác
    ("M06", "staging_db", "UPDATE audit_po_match SET amount_cents = 7, vendor_number = 1, quantity = 1, po_order_date = '2024-01-03', "
                          "invoice_order_date = '2024-01-09' WHERE match_id < 3"),                              # trùng khóa
    ("W12", "warehouse_db", "INSERT INTO po_resolution VALUES (8001, 8001, 'da_xac_minh', 'hoa_don', 'x', 'x', '2024-12-20')"),
    ("W13", "warehouse_db", "UPDATE dim_po SET eff_pay_date = NULL WHERE po_key = 1"),
    ("W13", "warehouse_db", "UPDATE dim_po SET po_status = 'da_xac_minh' WHERE po_key = 1"),
    ("W14", "warehouse_db", "UPDATE agg_stock_month SET end_qty = -1 WHERE year_month = '2024-05'"),
    ("W16", "warehouse_db", "UPDATE dim_po SET po_status = 'tranh_chap' WHERE po_key = 1"),
    ("W17", "warehouse_db", "UPDATE dim_po SET eff_order_date = '2024-12-31' WHERE po_key = 1"),
    ("W15", "warehouse_db", "UPDATE agg_stock_month SET end_qty = end_qty + 1 WHERE year_month = '2024-12'"),
    ("W08", "warehouse_db", "DELETE FROM agg_stock_month WHERE year_month = '2024-05' AND product_key = 1"),
    ("W08", "warehouse_db", "UPDATE agg_store_month SET sales_cents = sales_cents + 1 WHERE year_month = '2024-01'")])
def test_kiem_tra_moi_bat_duoc_du_lieu_hong(built, tmp_path, code, db, sabotage):
    copy = tmp_path / "x.db"
    copy.write_bytes(getattr(built, db).read_bytes())
    sql = next(c.sql for c in CHECKS if c.code == code)
    with closing(connect(copy)) as con:
        attach_readonly(con, built.staging_db, "stg")
        if code in CLEAN:
            con.execute(CLEAN[code])
        assert con.execute(sql).fetchone()[0] == 0, "bản gốc đã sai sẵn, test vô nghĩa"
        con.execute(sabotage)
        assert con.execute(sql).fetchone()[0] > 0
