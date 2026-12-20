"""Mục 2–5 (phân phối, đặc trưng, tương quan, khuynh/mùa), hình, PDF và pipeline."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from eda import correlation, distribution, features, figures, report, trend
from eda.config import RunConfig
from eda.pipeline import run

RNG = np.random.default_rng(42)


# ---------------------------------------------------------------- 2. phân phối
def test_normal_sample_not_material():
    a = distribution.assess_normality(pd.Series(RNG.normal(50, 5, 3000)), "x")
    assert a.original["material"] is False
    assert a.chosen == "giữ nguyên"


def test_lognormal_gets_interpretable_transform_and_rechecked():
    a = distribution.assess_normality(pd.Series(RNG.lognormal(1, 1, 3000)), "x")
    assert a.original["material"] is True
    assert a.chosen.startswith("log")
    best = next(t for t in a.tried if t["transform"] == a.chosen)
    assert abs(best["skewness"]) < abs(a.original["skewness"])


def test_normality_handles_constant_and_short():
    assert distribution.normality(pd.Series([3.0] * 20))["material"] is None
    assert distribution.normality(pd.Series([1.0, 2.0]))["n"] == 2


def test_describe_mean_sd_ratio_and_empty():
    d = distribution.describe(pd.Series([1.0, 2.0, 3.0, np.nan]))
    assert d["n"] == 3 and d["median"] == 2.0
    assert distribution.describe(pd.Series([], dtype=float)) == {"n": 0}


def test_group_compare_detects_variance_difference():
    df = pd.DataFrame({"g": ["a"] * 300 + ["b"] * 300,
                       "v": np.r_[RNG.normal(0, 1, 300), RNG.normal(0, 5, 300)]})
    tab, test = distribution.group_compare(df, "v", "g")
    assert len(tab) == 2 and test["p_levene"] < 0.01


# ---------------------------------------------------------------- 3. đặc trưng
def test_concentration_indices_extremes(con):
    par = features.concentration(con, "sales", "Store", "SalesDollars")
    idx = features.concentration_indices(par)
    assert par["cum_share"].iat[-1] == pytest.approx(1.0)
    assert 0 <= idx["gini"] < 0.5 and idx["hhi"] == pytest.approx((par["share"] ** 2).sum())
    eq = pd.DataFrame({"table": "t", "by": "k", "measure": "m", "share": [0.25] * 4, "cum_share": [.25, .5, .75, 1.]})
    assert features.concentration_indices(eq)["gini"] == pytest.approx(0.0, abs=1e-9)


# ---------------------------------------------------------------- 4. tương quan
def test_dcor_catches_nonlinear_dependence():
    x = RNG.uniform(-1, 1, 3000)
    df = pd.DataFrame({"x": x, "y": x ** 2 + RNG.normal(0, 0.02, 3000), "z": RNG.normal(size=3000)})
    m = correlation.distance_correlation_matrix(df, ["x", "y", "z"], n=2000)
    pear = df.corr()
    assert abs(pear.loc["x", "y"]) < 0.1 and m.loc["x", "y"] > 0.3 and m.loc["x", "z"] < 0.1
    nl = correlation.nonlinearity_table({"pearson": pear, "spearman": df.corr("spearman")}, m)
    assert {nl["X"].iat[0], nl["Y"].iat[0]} == {"x", "y"}


def test_partial_correlation_removes_confounder():
    z = RNG.normal(size=2000)
    df = pd.DataFrame({"a": z + RNG.normal(0, .3, 2000), "b": z + RNG.normal(0, .3, 2000), "z": z})
    out = correlation.partial_correlations(df, specs=(("a", "b", ["z"], "test"),), method="pearson")
    assert out["r_raw"].iat[0] > 0.8 and abs(out["r_partial"].iat[0]) < 0.1


def test_within_store_differs_from_pooled_simpson():
    rows = []
    for s in range(6):                                  # giữa cửa hàng dương, trong cửa hàng âm
        x = RNG.uniform(0, 1, 40) + s
        rows.append(pd.DataFrame({"Store": s, "x": x, "y": -x + 3 * s + RNG.normal(0, .05, 40)}))
    out = correlation.within_store_correlation(pd.concat(rows), "x", "y", log=False)
    assert out["r_within"] < -0.9 and out["r_pooled"] > 0.5
    few = correlation.within_store_correlation(rows[0], "x", "y", log=False)
    assert np.isnan(few["r_within"])


def test_lead_lag_recovers_planted_delay():
    idx = pd.date_range("2024-01-01", periods=300)
    x = pd.Series(RNG.normal(size=305)).rolling(1).mean().to_numpy()
    s_x = pd.Series(x[5:], index=idx)
    s_y = pd.Series(x[:300] + RNG.normal(0, .1, 300), index=idx)  # y_t = x_{t-5}
    ll = correlation.lead_lag(s_x, s_y, max_lag=10)
    assert int(ll.loc[ll["ccf"].idxmax(), "lag"]) == 5
    g = correlation.granger(s_x, s_y, max_lag=6)
    assert g.loc[g["lag"] == 6, "p_value"].iat[0] < 0.01


# ---------------------------------------------------------------- 5. khuynh/mùa
@pytest.fixture(scope="module")
def series():
    idx = pd.date_range("2024-01-01", "2024-12-31")
    t = np.arange(len(idx))
    weekly = np.tile([0, 0, 0, 1, 3, 5, 2], len(idx) // 7 + 1)[: len(idx)]
    level = np.where(t < 200, 100, 130)                 # điểm gãy ngày 200
    v = level + 0.05 * t + 8 * weekly + RNG.normal(0, 2, len(idx))
    s = pd.Series(v, index=idx)
    s.iloc[[86, 330]] = np.nan                          # ngày trống
    return s


def test_decompose_strength_and_imputed_mark(series):
    dec = trend.decompose(series)
    assert {"trend", "resid", "seasonal_7", "seasonal_30"} <= set(dec.columns)
    assert dec["imputed"].sum() == 2 and dec["observed"].isna().sum() == 2
    st = trend.strength(dec)
    assert st["strength_seasonal_7"] > 0.8


def test_trend_and_change_point(series):
    r = trend.trend_test(series)
    assert r["mk_trend"] == "increasing" and r["n_days"] == 364
    cp = trend.change_points(series)
    starts = pd.to_datetime(cp["start"])
    assert any(abs((d - series.index[200]).days) <= 10 for d in starts[1:])


def test_periodogram_peak_near_week(series):
    pg_ = trend.periodogram(series)
    best = pg_.loc[pg_["power"].idxmax(), "period_days"]
    assert best == pytest.approx(7, abs=0.3)


def test_weekday_effect_and_store_index(series):
    assert trend.weekday_test(series)["friedman_p"] < 1e-6
    prof = trend.weekday_profile(series)
    assert prof.loc[prof["mean"].idxmax(), "weekday"] == "Thứ Bảy"
    frame = pd.DataFrame({"Store": np.repeat([1, 2, 3], len(series)), "day": np.tile(series.index, 3),
                          "v": np.tile(series.to_numpy(), 3)})
    idx = trend.store_weekday_index(trend.store_day_matrix(frame, "v", "2024-01-01", "2024-12-31"))
    assert idx.shape == (3, 7) and idx.to_numpy().mean() == pytest.approx(1.0, abs=1e-9)


def test_daily_series_keeps_gaps_as_nan(con):
    fr = trend.daily_store_frame(con, "sales", "SalesDate", ["SalesDollars"], "2024-01-01", "2024-12-31")
    s = trend.daily_series(fr, "SalesDollars", "2024-01-01", "2024-12-31")
    assert len(s) == 366 and np.isnan(s.loc["2024-03-27"])


def test_stationarity_returns_verdict(series):
    assert trend.stationarity(series)["stationarity"]


# ---------------------------------------------------------------- hình, PDF
def test_save_figure_and_pdf_with_vietnamese(tmp_path, series):
    fig = figures.weekday_bars(trend.weekday_profile(series), "Thứ Bảy bán nhiều nhất — tiếng Việt", "USD")
    paths = figures.save_figure(fig, tmp_path / "fig" / "w")
    assert {p.suffix for p in paths} == {".png", ".pdf"} and all(p.stat().st_size > 0 for p in paths)
    c = report.ReportContent("Báo cáo thử — Đà Lạt", "phụ đề")
    c.figures.append(report.FigureItem("5", "Hình thử", paths[0]))
    c.tables.append(report.TableItem("5", "Bảng thử", pd.DataFrame({"cột": ["giá trị <&>"], "n": [1]})))
    c.findings["5"] = ["điểm chính có dấu"]
    out = report.build_pdf(c, tmp_path / "pdf" / "r.pdf")
    assert out.read_bytes()[:4] == b"%PDF"


# ---------------------------------------------------------------- pipeline đầu–cuối
def test_pipeline_end_to_end(tmp_path, raw_dir):
    cfg = RunConfig(raw_dir=raw_dir, table_dir=tmp_path / "table", figure_dir=tmp_path / "figure",
                    pdf_dir=tmp_path / "pdf", sample_rows=2000, batch_rows=500)
    r = run(cfg, log=lambda _: None)
    tables = {p.stem for p in (tmp_path / "table").glob("*.csv")}
    for need in ("0_preprocess_log", "1_1_missing_profile", "1_2_types", "1_3_format_screen", "1_4_5_rule_screen",
                 "1_6_keys", "1_6_invoice_vs_purchases_summary", "1_7_mahalanobis", "2_normality",
                 "3_concentration_index", "4_matrix_dcor", "4_partial", "4_lead_lag", "5_trend_tests",
                 "5_change_points", "error_events", "run_info"):
        assert need in tables, need
    assert (tmp_path / "pdf" / "EDA_bao_cao.pdf").stat().st_size > 10_000
    assert any(p.name.startswith("5_mstl_") for p in (tmp_path / "figure").glob("*.png"))
    assert any(p.name.startswith("4_corr_") for p in (tmp_path / "figure").glob("*.png"))
    raw_text = (raw_dir / "sales.csv").read_text(encoding="utf-8")
    assert "JIM BEAM BRANDS COMPANY    " in raw_text      # raw không bị sửa
    assert r.files


def test_lead_lag_same_transform_for_both_series():
    idx = pd.date_range("2024-01-01", periods=300)
    walk = pd.Series(RNG.normal(size=300).cumsum(), index=idx)      # có nghiệm đơn vị
    noise = pd.Series(RNG.normal(size=300), index=idx)              # đã dừng
    ll = correlation.lead_lag(walk, noise, max_lag=5)
    assert ll.attrs["transform"] == "sai phân bậc 1" and ll.attrs["n"] == 299


def test_pipeline_quality_tiny_sample_does_not_crash(tmp_path, raw_dir):
    cfg = RunConfig(raw_dir=raw_dir, table_dir=tmp_path / "t", figure_dir=tmp_path / "f",
                    pdf_dir=tmp_path / "p", max_rows=3, sample_rows=3, batch_rows=500)
    run(cfg, steps=("quality",), log=lambda _: None, pdf=False)
    dec = pd.read_csv(tmp_path / "t" / "1_1_missing_decision.csv")
    assert not dec.empty
