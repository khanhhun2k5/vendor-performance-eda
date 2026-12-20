"""Phần tính riêng của các module đối soát, hồi quy, chuỗi thời gian, mô hình và trình bày của EDA."""
import ast
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
import statsmodels.formula.api as smf

from eda import kpi, models, po, po_side, regression, series, style

SRC = style.ROOT / "src" / "eda"


def _bills():
    cols = dict(po_date="2024-10-01", invoice_date="2024-10-10", pay_date="2024-11-10")
    p = pd.DataFrame({"po_number": [1, 2, 3], "vendor_number": [10, 20, 30], "quantity": [5, 6, 7], "amount": [50.0, 60.0, 70.0]}).assign(**cols)
    i = pd.DataFrame({"row_no": [1, 2, 3], "invoice_po_number": [2, 1, 3], "vendor_number": [10, 20, 30], "quantity": [5, 6, 7],
                      "amount": [50.0, 60.0, 70.0]}).assign(**cols)
    return p, i


def test_compare_exposes_swapped_po_numbers_hidden_by_totals():
    p, i = _bills()
    by_number = i[["invoice_po_number", "row_no"]].rename(columns={"invoice_po_number": "po_number"})
    d = po.compare(p, i, by_number)
    assert d["lech_tien"].sum() == 0                       # tổng kiểm soát không thấy lỗi
    assert d["sai_vendor_number"].sum() == d["sai_amount"].sum() == 2
    right = po.compare(p, i, pd.DataFrame({"po_number": [1, 2, 3], "row_no": [1, 2, 3]}))
    assert right[[f"sai_{c}" for c in po.CHECKS]].to_numpy().sum() == 0


def test_compare_keeps_unmatched_records_of_both_sides():
    p, i = _bills()
    d = po.compare(p, i, pd.DataFrame({"po_number": [1], "row_no": [1]}))
    assert d["_merge"].value_counts().to_dict() == {"left_only": 2, "right_only": 2, "both": 1}
    assert d["sai_amount"].sum() == 0


def test_zero_error_sample_matches_rule_of_three():
    assert kpi.zero_error_sample(10**6, 0.05) == 59          # tổng thể lớn: ln(0,05) / ln(0,95)
    assert kpi.zero_error_sample(100, 0.05) < 59


def test_change_point_finds_planted_break():
    cut, gain = po_side.change_point([0] * 60 + [1] * 40)
    assert cut == 60 and gain > 50


def test_shuffle_keeps_values_inside_each_week():
    d = pd.DataFrame({"week": [0] * 5 + [1] * 5, "x": range(10)})
    v = po_side.shuffle(d, "x", np.random.default_rng(0))
    assert sorted(v[:5]) == [0, 1, 2, 3, 4] and sorted(v[5:]) == [5, 6, 7, 8, 9]


def test_week_rank_corr_ignores_differences_between_weeks():
    d = pd.DataFrame({"week": np.repeat([0, 1], 4), "a": [1, 2, 3, 4, 11, 12, 13, 14], "b": [4, 3, 2, 1, 14, 13, 12, 11]})
    assert po_side.week_rank_corr(d, "a", "b") == pytest.approx(-1)


def test_influence_flags_planted_outlier():
    rng = np.random.default_rng(1)
    d = pd.DataFrame({"x": np.linspace(0, 10, 40)})
    d["y"] = 2 * d["x"] + rng.normal(0, 0.3, 40)
    d.loc[39, "y"] += 8
    z = regression.influence(smf.ols("y ~ x", d).fit(), pd.Series(range(40)))
    assert z.loc[z["cook"].idxmax(), "store"] == 39
    assert z.loc[39, "p_bonf"] < 0.01 and z["high_cook"][39]
    assert z["leverage"].sum() == pytest.approx(2)         # tổng leverage bằng số hệ số


def test_residual_tests_detect_heteroscedasticity():
    rng = np.random.default_rng(2)
    d = pd.DataFrame({"x": np.linspace(1, 10, 300)})
    d["y"] = d["x"] + rng.normal(0, d["x"])
    p = regression.residual_tests(smf.ols("y ~ x", d).fit())
    assert p["Breusch-Pagan (phương sai đều)"] < 0.01


def test_reset_does_not_depend_on_units():
    rng = np.random.default_rng(5)
    d = pd.DataFrame({"x": rng.uniform(100, 4000, 80)})
    d["y"] = 12000 + 43 * d["x"] + rng.normal(0, 2e4, 80)
    small = d / [1e3, 1e5]
    a, b = (regression.residual_tests(smf.ols("y ~ x", v).fit())["Ramsey RESET (đúng dạng hàm)"] for v in (d, small))
    assert a == pytest.approx(b, rel=1e-6)


def test_stationarity_labels_random_walk_and_noise():
    e = np.random.default_rng(3).normal(size=400)
    walk, noise = (series._stationarity(pd.DataFrame({"y": v}))["Nhận định"] for v in (np.cumsum(e), e))
    assert walk[0] == "Không dừng" and walk[2] == "Dừng" and noise[0] == "Dừng"


def test_holidays_cover_fixed_dates_only():
    h = series._holidays(pd.date_range("2024-01-01", "2024-12-31"))
    assert h["christmas"].sum() == 1 and h["pre_christmas"].sum() == 5
    assert h.loc["2024-12-25", "christmas"] == 1


def test_pick_k_ignores_two_clusters():
    q = pd.DataFrame({"k": [2, 3, 4], "Silhouette": [0.9, 0.3, 0.4]})
    assert models.pick_k(q) == 4


def test_choose_k_finds_three_separated_blobs():
    rng = np.random.default_rng(4)
    z = np.vstack([rng.normal(c, 0.2, (40, 2)) for c in (0, 4, 8)])
    q = models.choose_k(z, models._kmeans, ks=range(2, 6), boots=5)
    assert models.pick_k(q) == 3
    assert q.set_index("k").loc[3, "Ổn định (ARI bootstrap)"] == pytest.approx(1)


def test_best_cut_maximises_f1():
    assert models._best_cut(pd.Series([0, 0, 1, 1]), np.array([0.1, 0.4, 0.6, 0.9])) == pytest.approx(0.6)


def test_features_exclude_year_end_fields():
    used = {*models.NUMERIC, *models.CATEGORICAL}
    assert not used & {"end_qty", "sold", "received", "revenue", "cover", "daily_sold", "abc", "slow", "slow_h2", "stock_value"}


def test_beamer_font_resolves_for_text_and_math():
    style.use_style()
    assert "lmsans10" in plt.matplotlib.font_manager.findfont(plt.rcParams["font.family"][0], fallback_to_default=False).lower()
    assert plt.rcParams["mathtext.it"].startswith(style.FONT)


def test_math_keeps_decimal_comma_tight():
    assert style.math("R^2 = 0,72") == "$R^2 = 0{,}72$"


@pytest.mark.parametrize("locs, labels", [([0, 0.25, 0.5], ["0,00", "0,25", "0,50"]), ([0, 500, 1000], ["0", "500", "1.000"]), ([-2, 0, 2], ["−2", "0", "2"])])
def test_auto_ticks_never_repeats_labels(locs, labels):
    f = style.AutoTicks()
    f.set_locs(locs)
    assert [f(x) for x in locs] == labels


def test_captions_name_the_chart_only():
    kinds = ("Biểu đồ", "Bản đồ nhiệt", "Đồ thị", "Đường cong", "Phân cụm", "Phân lớp")
    found = []
    for name in ("story", "po", "po_side", "regression", "series", "models"):
        for node in ast.walk(ast.parse((SRC / f"{name}.py").read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "figure":
                cap = node.args[0]
                text = cap.value if isinstance(cap, ast.Constant) else cap.values[0].value
                found.append(text)
    for f in (SRC / "r").glob("*.R"):
        found += re.findall(r'headline\("([^"]+)"\)', f.read_text(encoding="utf-8"))
    for text in found:
        assert text.startswith(kinds), text
        assert not re.search(r"cho thấy|chiếm|gấp|vượt|tạo ra|chủ yếu|đáng ngờ|\d+%(?! )", re.sub(r"100%|tin cậy 95%", "", text)), text
    assert len(found) >= 25
