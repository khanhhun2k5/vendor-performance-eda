"""Các phép tính riêng của eda.story: hạng ABC, eta bình phương, Cramér V, số kiểu Việt Nam."""
import numpy as np
import pandas as pd
import pytest

from eda import story


def test_abc_class_cuts_at_80_and_95_percent():
    revenue = pd.Series([5.0, 70.0, 15.0, 10.0, 0.0], index=list("abcde"))
    assert story.abc_class(revenue).to_dict() == {"b": "A", "c": "A", "d": "B", "a": "C", "e": "C"}


def test_correlation_ratio_bounds():
    values, groups = pd.Series([1.0, 1, 5, 5]), pd.Series(list("xxyy"))
    assert story.correlation_ratio(values, groups) == pytest.approx(1)
    assert story.correlation_ratio(values, pd.Series(list("xyxy"))) == pytest.approx(0)


def test_correlation_ratio_within_removes_group_level():
    store = pd.Series(list("aabb"))
    values, month = pd.Series([1.0, 2, 10, 11]), pd.Series([1, 2, 1, 2])
    assert story.correlation_ratio(values, month) < 0.5
    assert story.correlation_ratio(values, month, within=store) == pytest.approx(1)


def test_cramers_v_separates_dependent_and_independent():
    rng = np.random.default_rng(0)
    a = pd.Series(rng.integers(0, 4, 4000))
    assert story.cramers_v(a, a) == pytest.approx(1, abs=1e-6)
    assert story.cramers_v(a, pd.Series(rng.integers(0, 4, 4000))) < 0.05


def test_vietnamese_number_format():
    assert story.vn(1234567.891, 1) == "1.234.567,9"
    assert story.vn(-5) == "−5"
