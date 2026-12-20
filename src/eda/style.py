"""Trình bày chung cho hình và bảng EDA: font Beamer, màu, số kiểu Việt Nam, lưu hình, gọi R.

Beamer mặc định dùng Latin Modern Sans cho cả chữ lẫn chữ cái, chữ số trong công thức; chữ Hy Lạp lấy từ
Computer Modern Math Italic. ``mathtext`` dưới đây được đặt đúng như vậy.
"""
from __future__ import annotations

import glob
import os
import re
import shutil
import subprocess
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import Image, display
from matplotlib import font_manager as fm
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import Formatter, FuncFormatter

ROOT = Path(__file__).resolve().parents[2]
FIG, PDF, TAB = (ROOT / "report" / d for d in ("figure", "pdf", "table"))
TMP = ROOT / "data" / "interim" / "eda"

# Màu lấy mẫu từ Guide to becoming a Data Storyteller tr. 12, chọn phía đậm để chiếu slide.
NAVY, BLUE, LIGHT = "#0D2F52", "#27517D", "#6DA4D0"
ACCENT, GRAY, INK = "#CC4802", "#B3AFAB", "#1A1A1A"
SEQ = LinearSegmentedColormap.from_list("seq", ["#EAF3FB", "#91C9EE", "#5082A8", "#27517D", "#0D2F52"])
DIV = LinearSegmentedColormap.from_list("div", ["#6D0000", "#C32110", "#F4EFEC", "#28517D", "#0D2F52"])

FONT = "LM Sans 10"
FONT_FILES = {"LM_REGULAR": "lmsans10-regular.otf", "LM_BOLD": "lmsans10-bold.otf", "LM_ITALIC": "lmsans10-oblique.otf"}
STYLE = {
    "font.family": [FONT, "DejaVu Sans"], "mathtext.fontset": "custom", "mathtext.rm": FONT,
    "mathtext.it": f"{FONT}:italic", "mathtext.bf": f"{FONT}:bold", "mathtext.fallback": "cm",
    "font.size": 15, "axes.titlesize": 16, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "axes.labelsize": 15, "axes.linewidth": 1.6, "axes.edgecolor": INK,
    "axes.spines.top": False, "axes.spines.right": False, "xtick.labelsize": 14, "ytick.labelsize": 14,
    "legend.frameon": False, "legend.fontsize": 14, "lines.linewidth": 3,
    "pdf.fonttype": 3,          # font OTF (CFF) nhúng kiểu 42 bị sai khai báo, một số trình đọc PDF không hiện chữ
    "figure.dpi": 80, "savefig.dpi": 300,
}


def font_files() -> dict[str, str]:
    """Đường dẫn ba tệp Latin Modern Sans: lấy từ font đã cài, nếu không có thì hỏi bản TeX."""
    installed = {Path(f.fname).name: f.fname for f in fm.fontManager.ttflist}
    out = {}
    for key, name in FONT_FILES.items():
        path = installed.get(name)
        if path is None and shutil.which("kpsewhich"):
            path = subprocess.run(["kpsewhich", name], capture_output=True, text=True).stdout.strip()
        if not path:
            raise RuntimeError(f"Thiếu font {name}. Cài gói lm của TeX hoặc Latin Modern từ gust.org.pl")
        out[key] = Path(path).as_posix()
    return out


def use_style() -> None:
    """Nạp font Beamer và đặt rcParams cho mọi hình vẽ sau đó."""
    known = {f.name for f in fm.fontManager.ttflist}
    files = font_files()
    if FONT not in known:
        for path in files.values():
            fm.fontManager.addfont(path)
            fm.fontManager.ttflist[-1].name = FONT
    plt.rcParams.update(STYLE)


# ---------------------------------------------------------------- số và nhãn
def vn(x: float, d: int = 0) -> str:
    """Số kiểu Việt Nam: 1.234,5."""
    return f"{x:,.{d}f}".translate(str.maketrans(",.-", ".,−"))


def math(tex: str) -> str:
    """Công thức mathtext; dấu phẩy thập phân không bị chèn khoảng trắng như dấu ngăn cách."""
    return "$" + re.sub(r"(?<=\d),(?=\d)", "{,}", tex.replace("−", "-")) + "$"


def pv(p: float) -> str:
    """p-value kiểu Việt Nam; dưới 0,001 ghi "<0,001"."""
    return "" if pd.isna(p) else "<0,001" if p < 0.001 else vn(p, 3)


def ticks(scale: float = 1, d: int = 0) -> FuncFormatter:
    return FuncFormatter(lambda v, _: vn(v / scale, d))


class AutoTicks(Formatter):
    """Nhãn trục kiểu Việt Nam, số chữ số thập phân vừa đủ để hai vạch liền nhau không trùng nhãn."""

    def __call__(self, x, pos=None):
        step = np.diff(np.sort(self.locs)).min() if len(self.locs) > 1 else 1
        d = next((k for k in range(6) if np.isclose(step * 10 ** k, np.round(step * 10 ** k), atol=1e-6) and step * 10 ** k >= 0.999), 6)
        return vn(x if abs(x) > 1e-12 else 0, d)


def log_ticks() -> FuncFormatter:
    """Nhãn trục log: đủ chữ số thập phân cho giá trị dưới 1."""
    return FuncFormatter(lambda v, _: vn(v, max(0, -int(np.floor(np.log10(v))))) if v > 0 else "")


# ---------------------------------------------------------------- hình, bảng, R
def figure(caption: str, nrows: int = 1, ncols: int = 1, size=(12.5, 6.2), **kw):
    """Khung hình có caption. Caption chỉ nêu đây là biểu đồ gì; nhận định viết ở ô markdown của notebook."""
    fig, ax = plt.subplots(nrows, ncols, figsize=size, layout="constrained", **kw)
    fig.suptitle(caption, x=0.01, ha="left", fontsize=20, fontweight="bold", color=NAVY)
    return fig, ax


def save(fig: plt.Figure, name: str) -> None:
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight")
    fig.savefig(PDF / f"{name}.pdf", bbox_inches="tight")
    plt.show()
    plt.close(fig)


def table(df: pd.DataFrame, name: str, show: bool = True) -> None:
    df.to_csv(TAB / f"{name}.csv", index=False, encoding="utf-8-sig")
    if show:
        display(df.style.hide(axis="index").format(precision=3, thousands=".", decimal=",", na_rep=""))


def run_r(script: str, name: str, show: bool = True) -> None:
    """Chạy ``src/eda/r/<script>.R``; tham số ``name`` là tên hình hoặc tên bảng mà script ghi ra."""
    exe = shutil.which("Rscript") or max(glob.glob("C:/Program Files/R/*/bin/Rscript.exe"), default=None)
    if exe is None:
        raise RuntimeError("Cần R (gói ggplot2, gridExtra, showtext, psych) cho bước này")
    run = subprocess.run([exe, f"src/eda/r/{script}.R", name], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                         env=os.environ | font_files())
    if run.returncode:
        raise RuntimeError(f"{script}.R lỗi:\n{run.stderr}")
    if show:
        display(Image(FIG / f"{name}.png", width=1000))
