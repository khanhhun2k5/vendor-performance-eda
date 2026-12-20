"""Lấy dãy số của các hình chẩn đoán trong notebooks/EDA.ipynb để vẽ lại theo cỡ slide.

Chạy ở thư mục gốc: python Slides/Templates/bieu-do/lay_so_lieu.py
Gọi đúng các hàm của notebook, đọc số từ hình rồi ghi data/interim/eda/slide_*.csv. Không ghi đè report/.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as md
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "data/interim/eda"


def write(name: str, **cols) -> None:
    pd.DataFrame(cols).to_csv(OUT / f"slide_{name}.csv", index=False)


def stems(ax) -> list[float]:
    return [seg[1][1] for seg in ax.collections[0].get_segments()]


def days(x):
    return [d.date() for d in md.num2date(md.date2num(x))]


def extract(figs: dict) -> None:
    ax = figs["3_9_chan_doan_phan_du"].axes
    for name, a in (("phan_du_m1", ax[0]), ("phan_du_m4", ax[4])):
        x, y = a.collections[0].get_offsets().data.T
        write(name, fitted=x, resid=y)
    ax = figs["3_14_phan_cum_cua_hang"].axes[1]
    pts = [(*p, k) for k, c in enumerate(ax.collections, 1) for p in c.get_offsets().data]
    write("cum_cua_hang", cover=[p[0] for p in pts], change=[p[1] for p in pts], cluster=[p[2] for p in pts])
    ax = figs["4_5_acf_pacf"].axes
    write("acf", lag=range(1, 36), acf=stems(ax[0]), pacf=stems(ax[1]), acf_diff=stems(ax[2]), pacf_diff=stems(ax[3]))
    ax = figs["4_6_chan_doan_arima"].axes
    write("arima", date=days(ax[0].lines[1].get_xdata()), z=ax[0].lines[1].get_ydata())
    write("arima_acf", lag=range(1, 29), resid=stems(ax[2]), resid2=stems(ax[3]))
    ax = figs["4_7_garch"].axes[0]
    write("garch", date=days(ax.lines[0].get_xdata()), sigma=ax.lines[0].get_ydata(),
          resid=stems(ax), const=ax.lines[1].get_ydata()[0])


if __name__ == "__main__":
    from eda import models, po, po_side, regression, series, story

    figs = {}

    def keep(fig, name):
        fig.canvas.draw()
        figs[name] = fig

    for m in (story, models, po, po_side, regression, series):
        m.save, m.table, m.display = keep, lambda *a, **k: None, lambda *a, **k: None
    s = story.Story()
    for f in ("regression_diagnostics", "cluster_store", "acf", "arima_diagnostics", "garch"):
        getattr(s, f)()
    extract(figs)
    plt.close("all")
