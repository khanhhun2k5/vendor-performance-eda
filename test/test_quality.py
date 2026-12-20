"""Mục 1 — chất lượng dữ liệu trên CSV raw giả lập (có lỗi cài sẵn trong conftest)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from eda.config import SOURCES
from eda.io import q, raw_view
from eda.preprocess import preprocess_log
from eda.quality import formats, linkage, missing, outliers, rules, screens, types

from .conftest import reg

S = SOURCES


# ---------------------------------------------------------------- io / tiền xử lý
def test_q_escapes_quotes():
    assert q('a"b') == '"a""b"'


def test_preprocess_keeps_raw_and_cleans_view(con):
    raw = con.execute(f"SELECT Volume FROM {q(raw_view(S['purchase_prices']))} WHERE Brand = '58'").fetchone()[0]
    clean = con.execute("SELECT Volume FROM purchase_prices WHERE Brand = 58").fetchone()[0]
    assert raw == "Unknown" and clean is None
    log = preprocess_log(con, S["purchase_prices"], raw_view(S["purchase_prices"]))
    row = log[(log.column == "Volume") & (log.operation == "cast_to_null")]
    assert int(row["n_cells"].iat[0]) == 1


def test_trailing_spaces_trimmed_in_view(con):
    name = con.execute("SELECT DISTINCT VendorName FROM sales").fetchone()[0]
    assert name == "JIM BEAM BRANDS COMPANY"


# ---------------------------------------------------------------- 1.1 thiếu
def test_missing_profile_counts_null_and_token(con):
    p = missing.missing_profile(con, S["purchase_prices"]).set_index("column")
    assert p.loc["Volume", "n_token"] == 1
    e = missing.missing_profile(con, S["end_inventory"]).set_index("column")
    assert e.loc["City", "n_null"] == 5


def test_missing_profile_vietnamese_and_blank(frame_con):
    df = pd.DataFrame({"VendorNumber": ["1", "2", "3"], "VendorName": ["Công ty Đà Lạt", "  ", None],
                       "InvoiceDate": ["2024-01-01"] * 3, "PONumber": ["1", "2", "3"],
                       "PODate": ["2024-01-01"] * 3, "PayDate": ["2024-02-01"] * 3, "Quantity": ["1"] * 3,
                       "Dollars": ["1.0"] * 3, "Freight": ["0.1"] * 3, "Approval": ["N/A", None, "Nguyễn Văn A"]})
    reg(frame_con, "vendor_invoice", df)
    p = missing.missing_profile(frame_con, S["vendor_invoice"]).set_index("column")
    assert (p.loc["VendorName", "n_blank"], p.loc["VendorName", "n_null"]) == (1, 1)
    assert (p.loc["Approval", "n_token"], p.loc["Approval", "n_null"]) == (1, 1)


def test_missing_by_group_detects_concentration(con):
    tab, test = missing.missing_by_group(con, S["end_inventory"], "City", "Store")
    assert test["p_value"] < 0.05
    assert tab.loc[tab["n_missing"] > 0, "grp"].tolist() == ["3"]


@pytest.mark.parametrize("rate,kw,expect", [
    (0.0, {}, "không cần xử lý"),
    (0.3, {"ignorable": True}, "kỹ thuật chuyên biệt"),
    (0.05, {"randomness_p": 0.001}, "EM"),
    (0.05, {"randomness_p": 0.6}, "quan sát đầy đủ"),
    (0.25, {"randomness_p": 0.6, "want_impute": True}, "hồi quy"),
    (0.05, {"randomness_p": None}, "chẩn đoán lại"),
])
def test_decide_missing_follows_figure_1_1(rate, kw, expect):
    assert expect in missing.decide_missing("x", rate, **kw).action


def test_decide_missing_flags_drop_candidate():
    d = missing.decide_missing("x", 0.18, randomness_p=0.5)
    assert any("ứng viên loại biến" in s for s in d.steps)


# ---------------------------------------------------------------- 1.2 kiểu, 1.3 định dạng
def test_type_check_counts_cast_failures_and_leading_zero(frame_con):
    df = pd.DataFrame({"Brand": ["058", "60", "abc"], "Description": ["a", "b", "c"], "Price": ["1.5", "x", "2"],
                       "Size": ["750mL"] * 3, "Volume": ["750", "Unknown", "1"], "Classification": ["1"] * 3,
                       "PurchasePrice": ["1"] * 3, "VendorNumber": ["1"] * 3, "VendorName": ["v"] * 3})
    reg(frame_con, "purchase_prices", df)
    t = types.type_check(frame_con, S["purchase_prices"]).set_index("column")
    assert t.loc["Brand", "n_cast_fail"] == 1 and t.loc["Brand", "n_leading_zero"] == 1
    assert t.loc["Price", "n_cast_fail"] == 1 and "'x'" in t.loc["Price", "cast_fail_examples"]
    assert t.loc["Description", "n_cast_fail"] == 0


def test_format_screen_flags_whitespace_and_slash_dates(frame_con):
    df = pd.DataFrame({"VendorNumber": ["1", "2"], "VendorName": ["A ", "B"], "InvoiceDate": ["03/04/2024", "2024-01-02"],
                       "PONumber": ["1", "2"], "PODate": ["2024-01-01"] * 2, "PayDate": ["2024-02-01"] * 2,
                       "Quantity": ["1", "2"], "Dollars": ["1,000.5", "2.0"], "Freight": ["0.1"] * 2, "Approval": [None, None]})
    src = S["vendor_invoice"]
    reg(frame_con, "vendor_invoice", df)
    summ, ev = screens.run_schema(frame_con, formats.format_sql(src), formats.format_schema(src),
                                  source=src.name, stage="1.3")
    got = set(zip(summ["column"], summ["check"]))
    assert ("VendorName", "khoang_trang_dau_cuoi") in got
    assert any(c == "InvoiceDate" for c, _ in got) and any(c == "Dollars" for c, _ in got)
    assert ev["csv_line"].min() == 2            # dòng dữ liệu đầu tiên là dòng 2 của tệp
    conv = formats.date_conventions(frame_con, src).set_index("column")
    assert conv.loc["InvoiceDate", "slash_ambiguous"] == 1
    assert conv.loc["InvoiceDate", "convention"] == "cần xác nhận"


def test_text_variants_counts_merges(frame_con):
    df = pd.DataFrame({"Brand": ["1", "2", "3"], "Description": ["Jim  Beam", "JIM BEAM", "Đà Lạt"],
                       "Price": ["1"] * 3, "Size": ["750mL"] * 3, "Volume": ["750"] * 3, "Classification": ["1"] * 3,
                       "PurchasePrice": ["1"] * 3, "VendorNumber": ["1"] * 3, "VendorName": ["v"] * 3})
    reg(frame_con, "purchase_prices", df)
    tv = formats.text_variants(frame_con, S["purchase_prices"]).set_index("column")
    assert tv.loc["Description", "n_variants_merged"] == 1


# ---------------------------------------------------------------- 1.4, 1.5 quy tắc
def _screen(con, name, stage):
    src = S[name]
    schema = rules.validity_schema(src, ("2024-01-01", "2024-12-31")) if stage == "v" else rules.consistency_schema(src)
    summ, _ = screens.run_schema(con, rules.typed_sql(src), schema, source=name, stage=stage, batch_rows=97)
    return {(r.column, r.check): r.n_fail for r in summ.itertuples()}


def test_validity_flags_planted_errors(con):
    got = _screen(con, "sales", "v")
    assert got[("SalesQuantity", "greater_than(0)")] == 1


def test_consistency_flags_planted_errors_across_batches(con):
    got = _screen(con, "sales", "c")
    assert got[("(dòng)", "SalesDollars=SalesQuantity*SalesPrice")] >= 1
    assert got[("(dòng)", "InventoryId~Store,Brand")] == 1
    p = _screen(con, "purchases", "c")
    assert p[("(dòng)", "InvoiceDate<=PayDate")] == 1


def test_date_order_ignores_missing():
    df = pd.DataFrame({"a": pd.to_datetime(["2024-01-02", None]), "b": pd.to_datetime(["2024-01-01", "2024-01-01"])})
    ok = rules.date_order("a", "b")._check_fn(df)
    assert ok.tolist() == [False, True]


# ---------------------------------------------------------------- 1.6 liên kết
def test_key_profile_and_duplicates(frame_con):
    df = pd.DataFrame({"VendorNumber": ["1"] * 3, "VendorName": ["v"] * 3, "InvoiceDate": ["2024-01-05"] * 3,
                       "PONumber": ["7", "7", None], "PODate": ["2024-01-01"] * 3, "PayDate": ["2024-02-01"] * 3,
                       "Quantity": ["1"] * 3, "Dollars": ["1"] * 3, "Freight": ["0.1"] * 3, "Approval": [None] * 3})
    reg(frame_con, "vendor_invoice", df)
    k = linkage.key_profile(frame_con, "vendor_invoice", ["PONumber"])
    assert (k["n_null_key"], k["n_duplicated_key"], k["n_rows_in_duplicates"], k["is_unique"]) == (1, 1, 2, False)
    assert linkage.duplicate_rows(frame_con, "vendor_invoice")["n_duplicate_rows"] == 1


def test_orphans_fanout_and_reconcile(con):
    o = linkage.orphan_check(con, "sales", ["Brand"], "purchase_prices", ["Brand"])
    assert o["n_orphan_keys"] >= 1                      # brand 66 và 99999 không có trong danh mục
    f = linkage.join_fanout(con, "sales", ["Brand"], "purchase_prices", ["Brand"])
    assert f["n_extra_rows"] == 0
    rec = linkage.reconcile(con, linkage.INVOICE_VS_PURCHASES_LEFT, linkage.INVOICE_VS_PURCHASES_RIGHT,
                            ["VendorNumber", "PONumber"], ["Quantity", "Dollars"])
    assert (rec["status"] == "lệch").sum() == 1
    assert (rec["status"] == "khớp").sum() == len(rec) - 1


def test_calendar_gaps_finds_planted_day(con):
    gaps = linkage.calendar_gaps(con, "sales", "SalesDate", "2024-03-20", "2024-03-30")
    assert gaps["missing_date"].astype(str).tolist() == ["2024-03-27"]


def test_inventory_balance_marks_coverage(con):
    bal = linkage.inventory_balance(con, "2024-01-01", "2024-12-31")
    assert {"has_begin", "has_end", "unexplained_qty"} <= set(bal.columns)
    assert (~bal["has_end"]).any()                      # store 3 đổi mã InventoryId ở cuối kỳ


# ---------------------------------------------------------------- 1.7 bất thường
def test_univariate_flags_planted_outlier():
    x = pd.Series(np.r_[np.random.default_rng(0).normal(10, 1, 200), 60.0])
    f = outliers.univariate_flags(x)
    assert f["flag_iqr"].iat[-1] and f["flag_z"].iat[-1] and f["flag_robust_z"].iat[-1]
    assert f.attrs["z_threshold"] == 4.0
    assert outliers.z_threshold(50) == 2.5


def test_mahalanobis_flags_multivariate_but_not_univariate_outlier():
    rng = np.random.default_rng(1)
    a = rng.normal(size=500)
    df = pd.DataFrame({"a": a, "b": a + rng.normal(scale=0.1, size=500)})
    df.loc[500] = [1.5, -1.5]                             # bình thường theo từng biến, lạ khi xét chung
    fl = outliers.mahalanobis_flags(df, ["a", "b"])
    assert bool(fl["flag"].iat[-1])
    assert fl["flag"].mean() < 0.05


def test_mahalanobis_handles_tiny_input():
    fl = outliers.mahalanobis_flags(pd.DataFrame({"a": [1, 2], "b": [1, 3]}), ["a", "b"])
    assert not fl["flag"].any()


def test_iqr_fences_sql_matches_pandas(con):
    r = outliers.iqr_fences_sql(con, "sales", "SalesQuantity")
    x = con.execute("SELECT SalesQuantity FROM sales").df()["SalesQuantity"]
    assert r["q1"] == pytest.approx(x.quantile(0.25))
    assert r["n_below"] + r["n_above"] == int(((x < r["lower_fence"]) | (x > r["upper_fence"])).sum())


# ---------------------------------------------------------------- hồi quy sau review
def test_reconcile_null_key_keeps_side(con):
    left = "SELECT * FROM (VALUES (NULL::INT, 1.0), (2, 5.0)) t(k, v)"
    right = "SELECT * FROM (VALUES (2, 5.0)) t(k, v)"
    rec = linkage.reconcile(con, left, right, ["k"], ["v"])
    assert rec.loc[rec["k"].isna(), "status"].iat[0] == "chỉ bên trái"
    assert rec.loc[rec["k"] == 2, "status"].iat[0] == "khớp"


def test_id_text_token_becomes_null(con):
    from eda.config import Kind
    from eda.preprocess import clean_expr
    out = con.execute(f"SELECT {clean_expr('x', Kind.ID_TEXT)} AS v FROM (VALUES (' Unknown '), ('00123 ')) t(x)").df()
    assert out["v"].isna().iat[0] and out["v"].iat[1] == "00123"
