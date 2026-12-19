"""Các hàm của eda.notebook chạy trọn chuỗi mục 1–5 và mỗi mục lớn cho đúng một hình gộp."""
import matplotlib.pyplot as plt

import eda.notebook as nb


def test_notebook_sections_run_end_to_end(raw_dir):
    plt.close("all")
    R = nb.start(raw_dir=raw_dir, sample_rows=2000, batch_rows=500)
    for f in (nb.preprocessing, nb.missing_data, nb.data_types, nb.format_checks, nb.validity,
              nb.consistency, nb.linkage_checks, nb.outlier_checks):
        f(R)
    figs = [plt.gcf()]
    nb.univariate(R)
    nb.groups_and_pairs(R)
    figs.append(nb.normality(R))
    nb.concentration(R)
    nb.pareto_top(R)
    figs.append(nb.frequencies(R))
    for f in (nb.item_month, nb.item_month_summary, nb.coefficients, nb.confounding):
        f(R)
    figs.append(nb.lead_lag(R))
    nb.choose_series(R, 0)
    for f in (nb.build_series, nb.decomposition, nb.trend_tests):
        f(R)
    figs.append(nb.cycles(R))
    assert len(plt.get_fignums()) == 5
    assert all(len(f.axes) >= 2 for f in figs)
    for name in ("1_1_missing_decision", "1_6_invoice_vs_purchases_summary", "2_normality",
                 "3_frequency", "4_partial", "5_trend_tests"):
        assert len(R.table(name)), name
    plt.close("all")
