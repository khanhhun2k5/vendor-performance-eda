"""Danh mục kiểm tra chất lượng theo stage (load, match, warehouse) và số đối chiếu tham chiếu.

Mỗi kiểm tra là một câu SQL trả về một số: lượng vi phạm. Vi phạm lớn hơn 0 là không đạt.
Chạy hết kiểm tra của stage, ghi dq_result, rồi mới ném QualityError liệt kê mọi lỗi BLOCK.
Stage warehouse chạy trên kết nối warehouse.db có staging.db gắn với bí danh ``stg``.
"""
from __future__ import annotations

import sqlite3
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .config import ORDER_WEEK_ANCHOR, SOURCES
from .db import QualityError, WarehouseError, log


@dataclass(frozen=True)
class Check:
    code: str
    stage: str        # "load" | "match" | "warehouse"
    level: str        # "BLOCK" | "WARN"
    description: str
    sql: str          # trả về 1 số: lượng vi phạm


# Lệch số lượng và tiền giữa vendor_sales_summary và dữ liệu giao dịch, chỉ trên cặp NCC x Brand có trong summary.
_SUMMARY_JOIN = """
FROM vendor_sales_summary m
LEFT JOIN (SELECT vendor_number, brand, SUM(quantity) q, SUM(dollars_cents) d
           FROM purchases GROUP BY vendor_number, brand) p
  ON p.vendor_number = m.vendor_number AND p.brand = m.brand
LEFT JOIN (SELECT vendor_number, brand, SUM(sales_quantity) q, SUM(sales_dollars_cents) d
           FROM sales GROUP BY vendor_number, brand) s
  ON s.vendor_number = m.vendor_number AND s.brand = m.brand
"""
_SQL_L12 = ("SELECT COUNT(*) " + _SUMMARY_JOIN +
            "WHERE COALESCE(p.q, 0) <> m.total_purchase_quantity OR COALESCE(s.q, 0) <> m.total_sales_quantity")
_SQL_L13 = ("SELECT COUNT(*) " + _SUMMARY_JOIN +
            "WHERE ABS(COALESCE(p.d, 0) - m.total_purchase_dollars * 100.0) > 1 "
            "OR ABS(COALESCE(s.d, 0) - m.total_sales_dollars * 100.0) > 1 "
            "OR m.total_purchase_dollars IS NULL OR m.total_sales_dollars IS NULL")


def _diff(fact: str, src: str, pairs: list[tuple[str, str]]) -> str:
    """Tổng |lệch| của số dòng và tổng từng cột giữa fact và nguồn staging."""
    parts = [f"ABS((SELECT COUNT(*) FROM {fact}) - (SELECT COUNT(*) FROM {src}))"]
    for f, s in pairs:
        parts.append(f"ABS((SELECT COALESCE(SUM({f}), 0) FROM {fact}) - (SELECT COALESCE(SUM({s}), 0) FROM {src}))")
    return "SELECT " + " + ".join(parts)


def _sum(table: str, col: str, where: str = "") -> str:
    return f"(SELECT COALESCE(SUM({col}), 0) FROM {table} {where})"


_INV_UNION = ("(SELECT on_hand, price_cents FROM stg.begin_inventory UNION ALL "
              "SELECT on_hand, price_cents FROM stg.end_inventory)")

def _week(col: str) -> str:
    """Số thứ tự tuần đặt (thứ Tư đến thứ Ba); cộng 70000 ngày để phép chia nguyên đúng cả với ngày trước mốc."""
    return f"(CAST(julianday({col}) - julianday('{ORDER_WEEK_ANCHOR}') AS INTEGER) + 70000) / 7"


# Tuần đặt (theo purchases) có trên 5% số cặp lệch số PO.
_SQL_M05 = ("SELECT COUNT(*) FROM (SELECT 1 FROM audit_po_match WHERE diff_po_number IS NOT NULL "
            f"GROUP BY {_week('po_order_date')} HAVING AVG(diff_po_number) > 0.05)")
# Khóa NCC, tuần đặt, lượng, tiền: số nhóm trùng ở từng phía, cộng số cặp đã ghép mà hai phía khác tuần đặt,
# cộng số cặp mà khóa ghép được nhưng match.sql để chưa ghép.
_SQL_M06 = ("SELECT " + " + ".join(
    f"(SELECT COUNT(*) FROM (SELECT 1 FROM audit_po_match WHERE {key} IS NOT NULL "
    f"GROUP BY vendor_number, {_week(day)}, quantity, amount_cents HAVING COUNT(*) > 1))"
    for key, day in (("po_number", "po_order_date"), ("invoice_row_no", "invoice_order_date")))
    + f" + (SELECT COUNT(*) FROM audit_po_match WHERE {_week('po_order_date')} <> {_week('invoice_order_date')})"
    + " + (SELECT COUNT(*) FROM audit_po_match p JOIN audit_po_match i USING (vendor_number, quantity, amount_cents) "
      "WHERE p.method = 'unmatched_po' AND i.method = 'unmatched_invoice' "
      f"AND {_week('p.po_order_date')} = {_week('i.invoice_order_date')})")

# Tồn của tháng cuối khác mốc tồn cuối kỳ (cặp vắng ở mốc cuối coi là 0).
_SQL_STOCK_END = ("SELECT COUNT(*) FROM agg_stock_month m JOIN agg_stock_balance b USING (store_key, product_key) "
                  "WHERE m.year_month = (SELECT MAX(year_month) FROM agg_stock_month) AND m.end_qty <> b.end_qty")
_SQL_STOCK_NEG = "SELECT COUNT(*) FROM agg_stock_month WHERE end_qty < 0"

_W08 = "SELECT " + " + ".join(f"ABS({a} - {b})" for a, b in [
    (_sum("agg_po_receipt", "quantity"), _sum("fact_purchase_receipt", "quantity")),
    (_sum("agg_po_receipt", "amount_cents"), _sum("fact_purchase_receipt", "amount_cents")),
    (_sum("agg_sales_month", "quantity"), _sum("fact_sales_daily", "quantity")),
    (_sum("agg_sales_month", "sales_cents"), _sum("fact_sales_daily", "sales_cents")),
    (_sum("agg_sales_month", "excise_tax_cents"), _sum("fact_sales_daily", "excise_tax_cents")),
    (_sum("agg_stock_balance", "sold_qty"), _sum("fact_sales_daily", "quantity")),
    (_sum("agg_stock_balance", "received_qty"), _sum("fact_purchase_receipt", "quantity")),
    (_sum("agg_stock_balance", "begin_qty"), _sum("fact_inventory_snapshot", "on_hand", "WHERE snapshot_type = 'BEGIN'")),
    (_sum("agg_stock_balance", "end_qty"), _sum("fact_inventory_snapshot", "on_hand", "WHERE snapshot_type = 'END'")),
    (_sum("agg_sales_store_month", "quantity"), _sum("fact_sales_daily", "quantity")),
    (_sum("agg_sales_store_month", "sales_cents"), _sum("fact_sales_daily", "sales_cents")),
    (_sum("agg_store_month", "sales_qty"), _sum("fact_sales_daily", "quantity")),
    (_sum("agg_store_month", "sales_cents"), _sum("fact_sales_daily", "sales_cents")),
    (_sum("agg_store_month", "end_qty"), _sum("agg_stock_month", "end_qty")),
    ("(SELECT COUNT(*) FROM agg_stock_month)",
     "(SELECT COUNT(*) FROM agg_stock_balance WHERE in_begin = 1 OR in_receipt = 1 OR in_sales = 1)"
     " * (SELECT COUNT(DISTINCT year_month) FROM agg_stock_month)"),
    ("(SELECT COUNT(*) FROM mart_01_procurement)", "(SELECT COUNT(*) FROM dim_po WHERE po_key <> 0)"),
    ("(SELECT COUNT(*) FROM mart_02_freight_ap)", "(SELECT COUNT(*) FROM fact_ap_invoice)"),
])


def _checks() -> list[Check]:
    c = [
        Check("L01", "load", "BLOCK", "đọc khác nạp + cách ly ở một nguồn nào đó",
              "SELECT COUNT(*) FROM load_audit WHERE rows_read <> rows_loaded + rows_rejected"),
        Check("L02", "load", "BLOCK", "nguồn nghiệp vụ không nạp được dòng nào",
              "SELECT COUNT(*) FROM load_audit WHERE is_reference_only = 0 AND rows_loaded = 0"),
    ]
    for s in SOURCES.values():
        keys = ", ".join(s.key)
        c.append(Check(f"L03_{s.name}", "load", "BLOCK", f"nhóm trùng khóa ({keys}) trong {s.name}",
                       f"SELECT COUNT(*) FROM (SELECT 1 FROM {s.name} GROUP BY {keys} HAVING COUNT(*) > 1)"))
    c += [
        Check("L04", "load", "BLOCK", "PO có nhiều NCC hoặc nhiều PODate trong purchases",
              "SELECT COUNT(*) FROM (SELECT 1 FROM purchases GROUP BY po_number "
              "HAVING COUNT(DISTINCT vendor_number) > 1 OR COUNT(DISTINCT po_date) > 1)"),
        Check("L05", "load", "BLOCK", "tồn có hơn 1 ngày mốc, hoặc ngày đầu không trước ngày cuối",
              "SELECT (SELECT COUNT(DISTINCT snapshot_date) > 1 FROM begin_inventory)"
              " + (SELECT COUNT(DISTINCT snapshot_date) > 1 FROM end_inventory)"
              " + COALESCE((SELECT MAX(snapshot_date) FROM begin_inventory)"
              " >= (SELECT MIN(snapshot_date) FROM end_inventory), 0)"),
        Check("L06", "load", "WARN", "dòng bị cách ly", "SELECT COALESCE(SUM(rows_rejected), 0) FROM load_audit"),
        Check("L07", "load", "WARN", "PO có nhiều InvoiceDate hoặc PayDate trong purchases",
              "SELECT COUNT(*) FROM (SELECT 1 FROM purchases GROUP BY po_number "
              "HAVING COUNT(DISTINCT invoice_date) > 1 OR COUNT(DISTINCT pay_date) > 1)"),
        Check("L08", "load", "WARN", "ngày bán hoặc nhận ngoài khoảng hai mốc tồn",
              "SELECT (SELECT COUNT(*) FROM sales WHERE sales_date < (SELECT MIN(snapshot_date) FROM begin_inventory)"
              " OR sales_date > (SELECT MAX(snapshot_date) FROM end_inventory))"
              " + (SELECT COUNT(*) FROM purchases WHERE receiving_date < (SELECT MIN(snapshot_date) FROM begin_inventory)"
              " OR receiving_date > (SELECT MAX(snapshot_date) FROM end_inventory))"),
        Check("L09", "load", "WARN", "thành tiền khác lượng x đơn giá (sales, purchases)",
              "SELECT (SELECT COUNT(*) FROM sales WHERE sales_dollars_cents <> sales_quantity * sales_price_cents)"
              " + (SELECT COUNT(*) FROM purchases WHERE dollars_cents <> quantity * purchase_price_cents)"),
        Check("L10", "load", "WARN", "dòng giá 0 (sales, purchases, purchase_prices)",
              "SELECT (SELECT COUNT(*) FROM sales WHERE sales_price_cents = 0)"
              " + (SELECT COUNT(*) FROM purchases WHERE purchase_price_cents = 0)"
              " + (SELECT COUNT(*) FROM purchase_prices WHERE price_cents = 0 OR purchase_price_cents = 0)"),
        Check("L11", "load", "WARN", "giá mua trên purchases khác purchase_prices cùng Brand",
              "SELECT COUNT(*) FROM purchases p JOIN purchase_prices pp ON pp.brand = p.brand "
              "WHERE p.purchase_price_cents <> pp.purchase_price_cents"),
        Check("L12", "load", "WARN", "summary lệch lượng mua hoặc bán khi gom NCC x Brand", _SQL_L12),
        Check("L13", "load", "WARN", "summary lệch tiền mua hoặc bán trên 1 cent", _SQL_L13),
        Check("L14", "load", "WARN", "NCC có nhiều tên; City của một Store khác nhau giữa hai mốc",
              "SELECT (SELECT COUNT(*) FROM (SELECT vendor_number FROM ("
              "SELECT vendor_number, TRIM(vendor_name) n FROM purchase_prices WHERE TRIM(vendor_name) <> '' UNION "
              "SELECT vendor_number, TRIM(vendor_name) FROM purchases WHERE TRIM(vendor_name) <> '' UNION "
              "SELECT vendor_number, TRIM(vendor_name) FROM sales WHERE TRIM(vendor_name) <> '' UNION "
              "SELECT vendor_number, TRIM(vendor_name) FROM vendor_invoice WHERE TRIM(vendor_name) <> '') "
              "GROUP BY vendor_number HAVING COUNT(*) > 1))"
              " + (SELECT COUNT(*) FROM (SELECT store FROM ("
              "SELECT store, TRIM(city) AS c FROM begin_inventory WHERE TRIM(city) <> '' UNION "
              "SELECT store, TRIM(city) FROM end_inventory WHERE TRIM(city) <> '') "
              "GROUP BY store HAVING COUNT(*) > 1))"),
        Check("L15", "load", "WARN", "ngày sai thứ tự: nhận trước đặt, trả trước hóa đơn",
              "SELECT (SELECT COUNT(*) FROM purchases WHERE receiving_date < po_date OR pay_date < invoice_date)"
              " + (SELECT COUNT(*) FROM vendor_invoice WHERE pay_date < invoice_date)"),
        Check("M01", "match", "BLOCK", "số dòng audit có hóa đơn hoặc có PO khác số hóa đơn, số PO",
              "SELECT ABS((SELECT COUNT(*) FROM audit_po_match WHERE invoice_row_no IS NOT NULL)"
              " - (SELECT COUNT(*) FROM vendor_invoice))"
              " + ABS((SELECT COUNT(*) FROM audit_po_match WHERE po_number IS NOT NULL)"
              " - (SELECT COUNT(DISTINCT po_number) FROM purchases))"),
        Check("M02", "match", "WARN", "hóa đơn hoặc PO chưa ghép",
              "SELECT COUNT(*) FROM audit_po_match WHERE method IN ('unmatched_invoice', 'unmatched_po')"),
        Check("M03", "match", "WARN", "cặp đã ghép cần xác minh",
              "SELECT COUNT(*) FROM audit_po_match WHERE needs_review = 1 "
              "AND method NOT IN ('unmatched_invoice', 'unmatched_po')"),
        Check("M04", "match", "WARN", "cặp đã ghép có số PO hoặc ngày khác nhau giữa hai phía",
              "SELECT COUNT(*) FROM audit_po_match WHERE has_diff = 1"),
        Check("M05", "match", "WARN", "tuần đặt có trên 5% số cặp lệch số PO", _SQL_M05),
        Check("M06", "match", "WARN", "khóa đối chứng NCC, tuần đặt, lượng, tiền bị trùng hoặc khác cặp đã ghép", _SQL_M06),
        Check("W01", "warehouse", "BLOCK", "fact_sales_daily lệch staging (dòng, lượng, cent)",
              _diff("fact_sales_daily", "stg.sales", [
                  ("quantity", "sales_quantity"), ("unit_price_cents", "sales_price_cents"),
                  ("sales_cents", "sales_dollars_cents"), ("excise_tax_cents", "excise_tax_cents")])),
        Check("W02", "warehouse", "BLOCK", "fact_purchase_receipt lệch staging (dòng, lượng, cent)",
              _diff("fact_purchase_receipt", "stg.purchases", [
                  ("quantity", "quantity"), ("unit_cost_cents", "purchase_price_cents"),
                  ("amount_cents", "dollars_cents")])),
        Check("W03", "warehouse", "BLOCK", "fact_inventory_snapshot lệch staging (dòng, tồn, cent)",
              _diff("fact_inventory_snapshot", _INV_UNION, [
                  ("on_hand", "on_hand"), ("unit_price_cents", "price_cents")])),
        Check("W04", "warehouse", "BLOCK", "fact_ap_invoice lệch staging (dòng, lượng, cent, cước)",
              _diff("fact_ap_invoice", "stg.vendor_invoice", [
                  ("quantity", "quantity"), ("amount_cents", "dollars_cents"), ("freight_cents", "freight_cents")])),
        Check("W05", "warehouse", "BLOCK", "khóa 0 ở product, store, vendor của fact; po_key 0 ở receipt",
              "SELECT (SELECT COUNT(*) FROM fact_sales_daily WHERE store_key = 0 OR product_key = 0 OR vendor_key = 0)"
              " + (SELECT COUNT(*) FROM fact_purchase_receipt WHERE store_key = 0 OR product_key = 0"
              " OR vendor_key = 0 OR po_key = 0)"
              " + (SELECT COUNT(*) FROM fact_inventory_snapshot WHERE store_key = 0 OR product_key = 0)"
              " + (SELECT COUNT(*) FROM fact_ap_invoice WHERE vendor_key = 0)"),
        Check("W06", "warehouse", "BLOCK", "vi phạm khóa ngoại", "SELECT COUNT(*) FROM pragma_foreign_key_check"),
        Check("W07", "warehouse", "BLOCK", "dim_date không liên tục",
              "SELECT CAST(ABS(COUNT(*) - (julianday(MAX(full_date)) - julianday(MIN(full_date)) + 1)) AS INTEGER) "
              "FROM dim_date"),
        Check("W08", "warehouse", "BLOCK", "tổng agg lệch fact, hoặc số dòng mart khác số PO, số hóa đơn", _W08),
        Check("W09", "warehouse", "WARN", "cặp cửa hàng-SKU lệch cân đối tồn",
              "SELECT COUNT(*) FROM mart_03_inventory_balance WHERE NOT is_balanced"),
        Check("W10", "warehouse", "WARN", "SKU có bán nhưng thiếu giá vốn (giá mua NULL hoặc 0)",
              "SELECT COUNT(DISTINCT a.product_key) FROM agg_sales_month a "
              "JOIN dim_product d ON d.product_key = a.product_key "
              "WHERE d.purchase_price_cents IS NULL OR d.purchase_price_cents = 0"),
        Check("W12", "warehouse", "BLOCK", "dòng po_resolution không trỏ vào một cặp có chỗ lệch",
              "SELECT COUNT(*) FROM po_resolution r WHERE NOT EXISTS (SELECT 1 FROM audit_po_match a "
              "WHERE a.po_number = r.receipt_po_number AND a.invoice_po_number = r.invoice_po_number AND a.has_diff = 1)"),
        Check("W13", "warehouse", "BLOCK", "PO thiếu ngày hiệu lực, hoặc trạng thái không khớp phía được chọn",
              "SELECT COUNT(*) FROM dim_po WHERE po_key <> 0 AND (eff_order_date IS NULL OR eff_invoice_date IS NULL "
              "OR eff_pay_date IS NULL OR (po_status IN ('da_xac_minh', 'suy_ra_tu_mau')) <> (chosen_side IS NOT NULL))"),
        Check("W14", "warehouse", "WARN", "cặp cửa hàng-SKU-tháng có tồn cuối tháng âm", _SQL_STOCK_NEG),
        Check("W15", "warehouse", "WARN", "cặp có tồn tháng cuối khác mốc tồn cuối kỳ", _SQL_STOCK_END),
        Check("W16", "warehouse", "WARN", "PO còn tranh chấp, chưa chọn phía",
              "SELECT COUNT(*) FROM dim_po WHERE po_status = 'tranh_chap'"),
        Check("W17", "warehouse", "WARN", "số ngày âm theo ngày hiệu lực: nhận cuối trước ngày đặt, hoặc trả trước hóa đơn",
              "SELECT COUNT(*) FROM dim_po WHERE last_receipt_date < eff_order_date OR eff_pay_date < eff_invoice_date"),
    ]
    return c


CHECKS: list[Check] = _checks()


def _count(table: str, where: str = "") -> str:
    return f"SELECT COUNT(*) FROM {table} {where}"


def _metrics() -> dict[str, tuple[str, str]]:
    m: dict[str, tuple[str, str]] = {
        "total_rows_read": ("load", "SELECT COALESCE(SUM(rows_read), 0) FROM load_audit"),
        "rejected_rows": ("load", "SELECT COALESCE(SUM(rows_rejected), 0) FROM load_audit"),
        "sales_quantity": ("load", "SELECT COALESCE(SUM(sales_quantity), 0) FROM sales"),
        "sales_cents": ("load", "SELECT COALESCE(SUM(sales_dollars_cents), 0) FROM sales"),
        "excise_tax_cents": ("load", "SELECT COALESCE(SUM(excise_tax_cents), 0) FROM sales"),
        "purchase_quantity": ("load", "SELECT COALESCE(SUM(quantity), 0) FROM purchases"),
        "purchase_cents": ("load", "SELECT COALESCE(SUM(dollars_cents), 0) FROM purchases"),
        "freight_cents": ("load", "SELECT COALESCE(SUM(freight_cents), 0) FROM vendor_invoice"),
        "summary_quantity_mismatch": ("load", _SQL_L12),
        "match_exact": ("match", _count("audit_po_match", "WHERE method = 'exact'")),
        "match_unique_group": ("match", _count("audit_po_match", "WHERE method = 'unique_group'")),
        "match_date_order": ("match", _count("audit_po_match", "WHERE method = 'date_order'")),
        "match_unmatched": ("match", _count("audit_po_match", "WHERE method IN ('unmatched_invoice', 'unmatched_po')")),
        "diff_po_number": ("match", _count("audit_po_match", "WHERE diff_po_number = 1")),
        "diff_order_date": ("match", _count("audit_po_match", "WHERE diff_order_date = 1")),
        "diff_invoice_date": ("match", _count("audit_po_match", "WHERE diff_invoice_date = 1")),
        "diff_pay_date": ("match", _count("audit_po_match", "WHERE diff_pay_date = 1")),
        "diff_any": ("match", _count("audit_po_match", "WHERE has_diff = 1")),
        "order_week_key_conflict": ("match", _SQL_M06),
        "products": ("warehouse", _count("dim_product", "WHERE product_key <> 0")),
        "stores": ("warehouse", _count("dim_store", "WHERE store_key <> 0")),
        "vendors": ("warehouse", _count("dim_vendor", "WHERE vendor_key <> 0")),
        "purchase_orders": ("warehouse", _count("dim_po", "WHERE po_key <> 0")),
        "balance_pairs": ("warehouse", _count("agg_stock_balance")),
        "balance_mismatch": ("warehouse", _count("mart_03_inventory_balance", "WHERE NOT is_balanced")),
        "begin_on_hand": ("warehouse", "SELECT COALESCE(SUM(on_hand), 0) FROM fact_inventory_snapshot "
                                       "WHERE snapshot_type = 'BEGIN'"),
        "end_on_hand": ("warehouse", "SELECT COALESCE(SUM(on_hand), 0) FROM fact_inventory_snapshot "
                                     "WHERE snapshot_type = 'END'"),
        "sales_store_month_rows": ("warehouse", _count("agg_sales_store_month")),
        "stock_month_rows": ("warehouse", _count("agg_stock_month")),
        "stock_month_quantity": ("warehouse", "SELECT COALESCE(SUM(end_qty), 0) FROM agg_stock_month"),
        "stock_month_negative": ("warehouse", _SQL_STOCK_NEG),
        "stock_month_end_mismatch": ("warehouse", _SQL_STOCK_END),
        "kpi_cost_cents": ("warehouse", "SELECT cost_cents FROM kpi_component WHERE scope = 'chain'"),
        "kpi_costed_sales_cents": ("warehouse", "SELECT costed_sales_cents FROM kpi_component WHERE scope = 'chain'"),
        "kpi_begin_stock_cents": ("warehouse", "SELECT begin_cost_cents FROM kpi_component WHERE scope = 'chain'"),
        "kpi_month_end_stock_cents": ("warehouse", "SELECT month_end_cost_cents FROM kpi_component WHERE scope = 'chain'"),
    }
    for s in SOURCES.values():
        m[f"rows_{s.name}"] = ("load", f"SELECT rows_loaded FROM load_audit WHERE source = '{s.name}'")
    return m


METRICS: dict[str, tuple[str, str]] = _metrics()


def load_reference(path: Path | None) -> dict[str, int]:
    """Đọc [expected] từ TOML; tên lạ là lỗi cấu hình."""
    if path is None:
        return {}
    try:
        with open(path, "rb") as f:
            expected = tomllib.load(f).get("expected")
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise WarehouseError(f"không đọc được tệp tham chiếu {path}: {e}") from e
    if not isinstance(expected, dict) or not expected:
        raise WarehouseError(f"tệp tham chiếu {path} thiếu hoặc rỗng mục [expected]")
    bad = sorted(k for k, v in expected.items() if type(v) is not int)   # bool và số thực đều bị loại
    if bad:
        raise WarehouseError(f"tệp tham chiếu {path}: giá trị phải là số nguyên: {bad}")
    unknown = sorted(set(expected) - set(METRICS))
    if unknown:
        raise WarehouseError(f"tệp tham chiếu {path} có tên số liệu không biết: {unknown}")
    return expected


def _scalar(con: sqlite3.Connection, sql: str) -> int:
    return int(con.execute(sql).fetchone()[0] or 0)


def run_checks(con: sqlite3.Connection, stage: str, reference: Path | None) -> None:
    expected = load_reference(reference)
    failed: list[str] = []

    def record(code, level, passed, violations, exp, act, desc):
        con.execute("INSERT OR REPLACE INTO dq_result VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (code, stage, level, int(passed), violations, exp, act, desc))
        if passed:
            log.info("  %-28s đạt   %s", code, desc)
        else:
            log.warning("  %-28s %-5s %s (vi phạm %s)", code, "LỖI" if level == "BLOCK" else "CẢNH BÁO",
                        desc, violations)
            if level == "BLOCK":
                failed.append(f"{code}: {desc} (vi phạm {violations}"
                              + (f", mong đợi {exp}, thực tế {act}" if exp is not None else "") + ")")

    for chk in CHECKS:
        if chk.stage == stage:
            v = _scalar(con, chk.sql)
            record(chk.code, chk.level, v == 0, v, None, None, chk.description)
    for name, exp in expected.items():
        st, sql = METRICS[name]
        if st == stage:
            act = _scalar(con, sql)
            record(f"REF_{name}", "BLOCK", act == exp, abs(act - exp), exp, act, f"tham chiếu {name}")
    if stage == "warehouse":
        result = con.execute("PRAGMA quick_check").fetchall()
        ok = result == [("ok",)]
        record("W11", "BLOCK", ok, 0 if ok else len(result), None, None, "PRAGMA quick_check")
    if failed:
        raise QualityError("kiểm tra chất lượng không đạt:\n  " + "\n  ".join(failed))
