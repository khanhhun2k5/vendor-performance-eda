"""Kiểm tra tổng tần số của biểu đồ trên trục log."""
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from src.visualization import hist


def test_log_hist_preserves_both_endpoints():
    values = pd.Series([0.49] * 43 + [12.99, 4999.99, 13999.90, 0, -1, np.nan])
    ax = Figure().subplots()
    hist(ax, values, bins=45, log_x=True)
    assert sum(bar.get_height() for bar in ax.patches) == (values > 0).sum()
    assert ax.patches[0].get_height() == 43
    assert ax.patches[-1].get_height() == 1
