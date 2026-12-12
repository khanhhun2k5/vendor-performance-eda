"""Phong cách biểu đồ xuất bản cho eda_extension (theo skill scientific-figure-making).

- rcParams tối giản: bỏ viền trên/phải, chú giải không khung, font sans, svg giữ chữ.
- Bảng màu ngữ nghĩa: xanh dương = đối tượng chính, xanh lá = cải thiện/dương,
  đỏ = đối chứng/âm/cảnh báo, xám = nền.
- Xuất PNG 300 dpi + PDF, tight_layout(pad=2).
- Mọi hình xuất bản phải có chú thích nguồn: đơn vị, kỳ, phạm vi lọc, nguồn (E395) → add_source_note().
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import logging

import matplotlib

matplotlib.use("Agg")
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

PALETTE = {
    "blue_main": "#0F4D92", "blue_secondary": "#3775BA",
    "green_1": "#DDF3DE", "green_2": "#AADCA9", "green_3": "#8BCF8B",
    "red_1": "#F6CFCB", "red_2": "#E9A6A1", "red_strong": "#B64342",
    "neutral": "#CFCECE", "highlight": "#FFD700",
    "teal": "#42949E", "violet": "#9A4D8E",
    "gray_dark": "#4D4D4D",
}
DEFAULT_COLORS = [PALETTE[k] for k in ("blue_main", "green_3", "red_strong", "teal", "violet", "neutral")]


@dataclass(frozen=True)
class FigureStyle:
    font_size: int = 15
    axes_linewidth: float = 2.0
    use_tex: bool = False
    font_family: tuple[str, ...] = ("Arial", "DejaVu Sans", "sans-serif")  # Arial có đủ dấu tiếng Việt; Helvetica không có trên máy


def apply_publication_style(style: FigureStyle | None = None) -> None:
    s = style or FigureStyle()
    plt.rcParams.update({
        "font.family": list(s.font_family), "font.size": s.font_size,
        "axes.spines.right": False, "axes.spines.top": False, "axes.linewidth": s.axes_linewidth,
        "legend.frameon": False, "svg.fonttype": "none", "pdf.fonttype": 42,
        "text.usetex": s.use_tex, "axes.titlesize": s.font_size, "axes.labelsize": s.font_size,
        "xtick.labelsize": s.font_size - 2, "ytick.labelsize": s.font_size - 2, "legend.fontsize": s.font_size - 2,
        "figure.facecolor": "white", "savefig.facecolor": "white",
    })


def create_subplots(nrows: int = 1, ncols: int = 1, figsize=None, **kw):
    fig, axes = plt.subplots(nrows, ncols, figsize=figsize or (7 * ncols, 4.8 * nrows), squeeze=False, **kw)
    return fig, axes.ravel()


def add_source_note(fig, *, unit: str, period: str, scope: str, source: str) -> None:
    """Dòng chú thích bắt buộc dưới mỗi hình (E395)."""
    fig.text(0.01, -0.02, f"Đơn vị: {unit} · Kỳ: {period} · Phạm vi: {scope} · Nguồn: {source}",
             ha="left", va="top", fontsize=max(plt.rcParams["font.size"] - 5, 8), color=PALETTE["gray_dark"])


def finalize_figure(fig, out_path, formats: Sequence[str] = ("png", "pdf"), dpi: int = 300, close: bool = True,
                    pad: float = 2.0) -> list[Path]:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(pad=pad)
    saved = []
    for fmt in formats:
        p = out.with_suffix(f".{fmt}")
        fig.savefig(p, dpi=dpi, bbox_inches="tight", pad_inches=0.1)
        saved.append(p)
    if close:
        plt.close(fig)
    return saved


def make_grouped_bar(ax, categories, series, labels, ylabel="Value", colors=None, annotate=False, fmt="{:.2f}"):
    series = [np.asarray(s, dtype=float) for s in series]
    for s in series:
        assert len(s) == len(categories), "mỗi chuỗi phải dài bằng số nhóm"
    colors = colors or DEFAULT_COLORS
    x = np.arange(len(categories))
    w = 0.8 / len(series)
    bars = None
    for i, (s, lab) in enumerate(zip(series, labels)):
        bars = ax.bar(x + (i - (len(series) - 1) / 2) * w, s, w, label=lab, color=colors[i % len(colors)],
                      edgecolor="black", linewidth=1.2)
        if annotate:
            annotate_bars(ax, bars, fmt=fmt)
    ax.set_xticks(x, categories)
    ax.set_ylabel(ylabel)
    if len(series) > 1:
        ax.legend()
    return bars


def annotate_bars(ax, bars, fmt="{:.2f}", fontsize=10, padding=3):
    for b in bars:
        ax.annotate(fmt.format(b.get_height()), (b.get_x() + b.get_width() / 2, b.get_height()),
                    xytext=(0, padding), textcoords="offset points", ha="center", va="bottom", fontsize=fontsize)


def make_trend(ax, x, y_series, labels, colors=None, ylabel=None, xlabel=None, lw=2.2):
    colors = colors or DEFAULT_COLORS
    for i, (y, lab) in enumerate(zip(y_series, labels)):
        y = np.asarray(y, dtype=float)
        assert len(y) == len(x), "chuỗi phải dài bằng trục x"
        ax.plot(x, y, label=lab, color=colors[i % len(colors)], lw=lw)
    if ylabel:
        ax.set_ylabel(ylabel)
    if xlabel:
        ax.set_xlabel(xlabel)
    if len(labels) > 1:
        ax.legend()


def make_heatmap(ax, matrix, x_labels=None, y_labels=None, cmap="Blues", cbar_label=None, annotate=False, fmt="{:.0f}"):
    m = np.asarray(matrix, dtype=float)
    im = ax.imshow(m, aspect="auto", cmap=cmap)
    if x_labels is not None:
        ax.set_xticks(range(len(x_labels)), x_labels, rotation=45, ha="right")
    if y_labels is not None:
        ax.set_yticks(range(len(y_labels)), y_labels)
    cb = ax.figure.colorbar(im, ax=ax)
    if cbar_label:
        cb.set_label(cbar_label)
    if annotate:
        for (i, j), v in np.ndenumerate(m):
            if np.isfinite(v):
                ax.text(j, i, fmt.format(v), ha="center", va="center", fontsize=9)
    return im


def make_scatter(ax, x, y, label=None, color=None, size=30, alpha=0.6):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    assert x.shape == y.shape
    ax.scatter(x, y, s=size, alpha=alpha, color=color or PALETTE["blue_main"], label=label, edgecolors="none")


apply_publication_style()
