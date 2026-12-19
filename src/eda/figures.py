"""Hình cho EDA: vẽ bằng seaborn, missingno, statsmodels; chỉ chỉnh trình bày ở đây.

Nguyên tắc (skill scientific-figure-making; Guide to becoming a Data Storyteller, InfoCepts):
- Font CMU Sans Serif = Computer Modern Sans, font mặc định của lớp Beamer; đủ dấu tiếng Việt.
- Màu đậm để chiếu slide: một màu chính (xanh đậm), một màu nhấn (đỏ sẫm) cho điểm cần chú ý;
  không phối đỏ với xanh lá; thang phân kỳ đỏ sẫm, trắng, xanh đậm.
- Chỉ nét liền (Guide tr. 30), nhãn trục nằm ngang (tr. 27), không nền hay dải tô (tr. 28, 36),
  histogram không khe (tr. 45), chú giải không khung, ghi nhãn trực tiếp lên đường tham chiếu.
- Mỗi hình chỉ có tiêu đề thông điệp, không phụ đề giải thích; diễn giải đặt ở markdown notebook.
- Xuất PNG 300 dpi và PDF (chữ nhúng dạng TrueType).
"""
from __future__ import annotations

from collections.abc import Sequence
import dataclasses
import logging
import sys
import textwrap
from pathlib import Path

import matplotlib

if "ipykernel" not in sys.modules:   # chạy CLI/test: không cần cửa sổ; notebook giữ backend inline
    matplotlib.use("Agg")
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
import matplotlib.font_manager as fm  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import MaxNLocator, StrMethodFormatter  # noqa: E402
import missingno as msno  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from scipy import stats  # noqa: E402

NAVY, BLUE, MID = "#08306B", "#0F4D92", "#4A7FC1"
INK, GRAY, LGRAY, ALERT = "#1A1A1A", "#595959", "#A6A6A6", "#B2182B"
FORMATS = ("png", "pdf")

FONT = ["CMU Sans Serif", "Latin Modern Sans", "DejaVu Sans"]
# Bản Bold của CMU Sans Serif khai báo độ rộng "expanded" nên matplotlib chọn nhầm bản thường khi in đậm.
fm.fontManager.ttflist = [dataclasses.replace(f, stretch="normal") if f.name == FONT[0] else f
                          for f in fm.fontManager.ttflist]
fm.fontManager._findfont_cached.cache_clear()
STYLE = {
    "font.family": FONT,               # danh sách = font dự phòng từng ký tự (matplotlib ≥ 3.6)
    "font.sans-serif": FONT,
    "mathtext.fontset": "custom",
    "mathtext.rm": "CMU Sans Serif",
    "mathtext.it": "CMU Sans Serif:italic",
    "mathtext.bf": "CMU Sans Serif:bold",
    "font.size": 13,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.titlecolor": NAVY,
    "axes.labelsize": 13,
    "axes.labelcolor": INK,
    "axes.edgecolor": INK,
    "axes.linewidth": 1.2,
    "xtick.color": INK,
    "ytick.color": INK,
    "xtick.labelsize": 11.5,
    "ytick.labelsize": 11.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "lines.linewidth": 2.0,
    "legend.frameon": False,
    "legend.fontsize": 11.5,
    "axes.unicode_minus": True,
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
    "figure.dpi": 100,
    "savefig.dpi": 300,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
}
plt.rcParams.update(STYLE)
REF = {"color": LGRAY, "lw": 1.2, "zorder": 1}          # đường tham chiếu: nét liền, xám
THOUSANDS = StrMethodFormatter("{x:,.0f}")


def headline(fig: plt.Figure, title: str) -> None:
    """Tiêu đề thông điệp ở góc trên trái (Guide tr. 10: header đọc trước)."""
    if title:
        fig.suptitle(title, x=0.01, ha="left", fontsize=17, fontweight="bold", color=NAVY)


def _axes(ax: plt.Axes | None, figsize) -> tuple[plt.Figure, plt.Axes, bool]:
    """Vẽ lên ``ax`` có sẵn (hình gộp nhiều panel) hoặc tạo hình riêng."""
    if ax is None:
        fig, ax = plt.subplots(figsize=figsize)
        return fig, ax, True
    return ax.figure, ax, False


def _finish(fig: plt.Figure, ax: plt.Axes, own: bool, title: str) -> plt.Figure:
    """Hình riêng: tiêu đề thông điệp; panel trong hình gộp: tiêu đề ngắn trên trục."""
    if own:
        headline(fig, title)
        fig.set_layout_engine("constrained")
    elif title:
        ax.set_title(title, loc="left")
    return fig


def _wrap(labels, width: int = 12) -> list[str]:
    return [textwrap.fill(str(x), width) for x in labels]


def _ref_label(ax: plt.Axes, x: float, text: str, y: float = 1.0) -> None:
    """Ghi nhãn trực tiếp cho đường tham chiếu dọc (thay cho câu giải thích dưới tiêu đề)."""
    ax.text(x, y, f" {text}", transform=ax.get_xaxis_transform(), ha="left", va="top", fontsize=10.5, color=GRAY)


def save_figure(fig: plt.Figure, path: Path, formats: Sequence[str] = FORMATS, close: bool = True) -> list[Path]:
    """Lưu PNG 300 dpi và PDF cùng tên gốc; ``close=False`` giữ hình để notebook hiển thị."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = []
    for ext in formats:
        p = path.with_suffix("." + ext)
        fig.savefig(p, bbox_inches="tight", pad_inches=0.08)
        out.append(p)
    if close:
        plt.close(fig)
    return out


# --------------------------------------------------------------------------
# 1.1 Dữ liệu thiếu
# --------------------------------------------------------------------------
def missing_bar(profile: pd.DataFrame, title: str | None = None, ax: plt.Axes | None = None,
                threshold: float = 0.10) -> plt.Figure:
    """Tỷ lệ thiếu theo nguồn.cột (chỉ cột có thiếu); nhấn màu cột vượt ngưỡng (Hair RoT 2-1)."""
    p = profile[profile["n_missing"] > 0].copy()
    p["label"] = p["source"] + "." + p["column"]
    p = p.sort_values("missing_rate")
    fig, ax, own = _axes(ax, (9, 0.5 * max(len(p), 2) + 1.4))
    colors = [ALERT if r >= threshold else BLUE for r in p["missing_rate"]]
    ax.barh(p["label"], p["missing_rate"] * 100, color=colors, height=0.6)
    for y, (r, n) in enumerate(zip(p["missing_rate"], p["n_missing"], strict=True)):
        ax.text(r * 100, y, f"  {r:.2%} ({n:,})", va="center", fontsize=11, color=INK)
    ax.axvline(threshold * 100, **REF)
    _ref_label(ax, threshold * 100, f"{threshold:.0%}")
    ax.set_xlim(0, max(p["missing_rate"].max() * 100 * 1.3, threshold * 100 * 1.5))
    ax.set_xlabel("% ô thiếu (NULL, trắng hoặc token thiếu ẩn)")
    return _finish(fig, ax, own, title or "Thiếu dữ liệu tập trung ở vài cột")


def missing_matrix(sample: pd.DataFrame, title: str) -> plt.Figure:
    """Ma trận vị trí ô thiếu trên mẫu (missingno): nhìn khuôn mẫu thiếu theo dòng."""
    ax = msno.matrix(sample, figsize=(11, 4.5), fontsize=11,
                     color=tuple(int(BLUE[i:i + 2], 16) / 255 for i in (1, 3, 5)), sparkline=False)
    fig = ax.get_figure()
    headline(fig, title)
    return fig


def missing_by_group_plot(table: pd.DataFrame, group: str, title: str) -> plt.Figure:
    """Tỷ lệ thiếu theo nhóm (thanh ngang để nhãn nằm ngang); chỉ các nhóm có thiếu."""
    t = table.sort_values("missing_rate", ascending=False)
    t = t[t["n_missing"] > 0].head(20) if (t["n_missing"] > 0).any() else t.head(20)
    t = t.iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 0.42 * max(len(t), 3) + 1.6))
    ax.barh(t["grp"].astype(str), t["missing_rate"] * 100, color=BLUE, height=0.6)
    ax.set_ylabel(group)
    ax.set_xlabel("% thiếu trong nhóm")
    return _finish(fig, ax, True, title)


# --------------------------------------------------------------------------
# 1.7 Bất thường
# --------------------------------------------------------------------------
def outlier_scatter(frame: pd.DataFrame, x: str, y: str, flags: pd.Series, title: str,
                    log: bool = True, ax: plt.Axes | None = None) -> plt.Figure:
    """Phân tán hai biến; điểm có D² vượt ngưỡng tô màu nhấn."""
    f = frame[[x, y]].assign(flag=flags.reindex(frame.index).fillna(False).astype(bool))
    fig, ax, own = _axes(ax, (7, 5.5))
    ax.scatter(f.loc[~f["flag"], x], f.loc[~f["flag"], y], color=MID, s=9, alpha=0.45, linewidths=0,
               label=f"trong ngưỡng ({int((~f['flag']).sum()):,})")
    ax.scatter(f.loc[f["flag"], x], f.loc[f["flag"], y], color=ALERT, s=16, linewidths=0,
               label=f"cần xác minh ({int(f['flag'].sum()):,})")
    if log:
        ax.set_xscale("symlog")
        ax.set_yscale("symlog")
    ax.set(xlabel=x + (" (symlog)" if log else ""), ylabel=y + (" (symlog)" if log else ""))
    ax.legend(loc="upper left", markerscale=2)
    return _finish(fig, ax, own, title)


def chi2_plot(d2: pd.Series, df: int, title: str, ax: plt.Axes | None = None) -> plt.Figure:
    """Chi-square plot (Johnson & Wichern §4.6): D² sắp xếp so với phân vị χ²(df)."""
    v = pd.to_numeric(d2, errors="coerce").dropna().to_numpy()
    fig, ax, own = _axes(ax, (6, 5.5))
    (osm, osr), _ = stats.probplot(v, dist=stats.chi2, sparams=(df,), fit=True)
    lim = [0, max(osm.max(), 1)]
    ax.plot(lim, lim, **REF, label="y = x (chuẩn đa biến)")
    ax.scatter(osm, osr, s=8, color=BLUE, alpha=0.6, linewidths=0, label="D² quan sát")
    ax.set_xlabel(f"Phân vị χ²({df})")
    ax.set_ylabel("D² đã sắp xếp")
    ax.legend(loc="upper left", markerscale=2)
    return _finish(fig, ax, own, title)


# --------------------------------------------------------------------------
# 2. Phân phối
# --------------------------------------------------------------------------
def _hist(ax: plt.Axes, x: np.ndarray, label: str | None = None) -> None:
    """Histogram mật độ, cột liền nhau (không khe) và đường chuẩn cùng μ, σ."""
    bins = min(len(np.histogram_bin_edges(x, bins="fd")) - 1, 120) if stats.iqr(x) > 0 else min(len(np.unique(x)), 30)
    ax.hist(x, bins=max(bins, 1), density=True, color=MID, edgecolor=MID, linewidth=0.3, label=label)
    g = np.linspace(x.min(), x.max(), 300)
    ax.plot(g, stats.norm.pdf(g, x.mean(), x.std()), color=NAVY, lw=2, label="chuẩn cùng μ, σ")


def hist_qq(s: pd.Series, name: str, title: str, transform_label: str = "") -> plt.Figure:
    """Hình 5 bước 1: histogram + đường cong chuẩn, và Q-Q plot."""
    x = pd.to_numeric(s, errors="coerce").dropna().to_numpy(float)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8))
    _hist(a1, x)
    a1.axvline(np.median(x), color=ALERT, lw=1.8, label="trung vị")
    a1.set_xlabel(name + (f" ({transform_label})" if transform_label else ""))
    a1.set_ylabel("Mật độ")
    a1.legend(loc="upper right")
    a1.text(0.98, 0.6, f"n = {len(x):,}\nđộ lệch {stats.skew(x):.2f}\nđộ nhọn dư {stats.kurtosis(x):.2f}",
            transform=a1.transAxes, ha="right", va="top", fontsize=11, color=INK)
    sm.qqplot(x, line="s", ax=a2, markersize=3, markerfacecolor=BLUE, markeredgecolor=BLUE, alpha=0.5)
    a2.get_lines()[1].set(color=ALERT, lw=1.8)
    a2.set_xlabel("Phân vị lý thuyết N(0, 1)")
    a2.set_ylabel("Phân vị mẫu")
    return _finish(fig, a1, True, title)


def box_by_group(frame: pd.DataFrame, value: str, group: str, title: str,
                 log: bool = True, top: int = 15, ax: plt.Axes | None = None) -> plt.Figure:
    """Hình 4 nhánh trái: một hộp cho mỗi nhóm (các nhóm đông nhất), hộp nằm ngang để nhãn đọc ngang."""
    keep = frame[group].value_counts().head(top).index
    f = frame[frame[group].isin(keep)].copy()
    f[group] = f[group].astype(str)
    order = f.groupby(group, observed=True)[value].median().sort_values(ascending=False).index
    fig, ax, own = _axes(ax, (10, 0.45 * len(keep) + 1.8))
    sns.boxplot(data=f, y=group, x=value, order=order, orient="h", color="white", linecolor=BLUE, linewidth=1.4,
                flierprops={"marker": ".", "markersize": 3, "markerfacecolor": GRAY, "markeredgecolor": GRAY},
                ax=ax)
    if log:
        ax.set_xscale("symlog")
    ax.set_xlabel(value + (" (symlog)" if log else ""))
    return _finish(fig, ax, own, title)


def pair_matrix(frame: pd.DataFrame, columns: Sequence[str], title: str, n: int = 5000,
                seed: int = 2024, log: bool = True) -> plt.Figure:
    """Hình 4 nhánh phải: ma trận phân tán (seaborn ``pairplot``) trên mẫu con."""
    data = frame[list(columns)].apply(pd.to_numeric, errors="coerce").dropna()
    if len(data) > n:
        data = data.sample(n, random_state=seed)
    if log:
        data = np.log1p(data.clip(lower=0)).add_prefix("log1p ")
    g = sns.pairplot(data, corner=True, plot_kws={"s": 6, "alpha": 0.4, "color": BLUE, "linewidth": 0},
                     diag_kws={"color": MID, "edgecolor": MID})
    g.figure.set_size_inches(2.6 * len(columns), 2.6 * len(columns))
    headline(g.figure, title)
    g.figure.tight_layout(rect=(0, 0, 1, 0.94))
    return g.figure


# --------------------------------------------------------------------------
# 3. Đặc trưng: mức tập trung
# --------------------------------------------------------------------------
def pareto_curve(pareto: pd.DataFrame, title: str, label: str, ax: plt.Axes | None = None) -> plt.Figure:
    """Đường tỷ trọng tích lũy theo % khóa đã xếp hạng; đánh dấu điểm đạt 80 %."""
    fig, ax, own = _axes(ax, (8, 5))
    x = np.concatenate([[0], pareto["cum_key_share"].to_numpy() * 100])
    y = np.concatenate([[0], pareto["cum_share"].to_numpy() * 100])
    ax.plot([0, 100], [0, 100], **REF)
    ax.text(62, 55, "phân bổ đều", rotation=0, fontsize=10.5, color=GRAY)
    ax.plot(x, y, color=BLUE, lw=2.5)
    k = int((pareto["cum_share"] < 0.8).sum())
    if k < len(pareto):
        px, py = pareto["cum_key_share"].iat[k] * 100, pareto["cum_share"].iat[k] * 100
        ax.scatter([px], [py], color=ALERT, zorder=3, s=45)
        ax.annotate(f"{k + 1:,} {label} ({px:.1f} %) tạo 80 %", (px, py), xytext=(10, -18),
                    textcoords="offset points", fontsize=11.5, color=ALERT)
    ax.set_xlabel(f"% {label} (xếp theo đóng góp giảm dần)")
    ax.set_ylabel("% tổng tích lũy")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 102)
    return _finish(fig, ax, own, title)


# --------------------------------------------------------------------------
# 4. Tương quan
# --------------------------------------------------------------------------
# Thang phân kỳ không dùng đỏ–xanh lá: đỏ sẫm (âm), trắng, xanh đậm (dương).
DIVERGING = sns.blend_palette([ALERT, "#FFFFFF", BLUE], as_cmap=True)
SEQUENTIAL = sns.blend_palette(["#FFFFFF", MID, NAVY], as_cmap=True)


def _relabel(m: pd.DataFrame, labels: dict[str, str] | None) -> pd.DataFrame:
    return m.rename(index=labels, columns=labels) if labels else m


def _heat_ticks(ax: plt.Axes, m: pd.DataFrame) -> None:
    ax.set_xticks(np.arange(m.shape[1]) + 0.5, _wrap(m.columns, 9), rotation=0, fontsize=10.5)
    ax.set_yticks(np.arange(m.shape[0]) + 0.5, list(m.index), rotation=0, fontsize=11)


def corr_heatmap(matrices: dict[str, pd.DataFrame], title: str,
                 labels: dict[str, str] | None = None, axes: Sequence[plt.Axes] | None = None) -> plt.Figure:
    """Các ma trận tam giác cạnh nhau, cùng thang. dCor dùng thang 0…1 một chiều."""
    own = axes is None
    if own:
        fig, axes = plt.subplots(1, len(matrices), figsize=(6.2 * len(matrices), 6))
    axes = np.atleast_1d(axes)
    fig = axes[0].figure
    for ax, (name, m) in zip(axes, matrices.items(), strict=True):
        m = _relabel(m, labels)
        mask = np.triu(np.ones_like(m, dtype=bool), k=1)
        is_d = name.lower().startswith("dcor") or name.lower().startswith("distance")
        sns.heatmap(m, mask=mask, vmin=0 if is_d else -1, vmax=1, center=None if is_d else 0,
                    cmap=SEQUENTIAL if is_d else DIVERGING, annot=True, fmt=".2f", annot_kws={"size": 10.5},
                    square=True, linewidths=0.6, linecolor="white", cbar=False, ax=ax)
        _heat_ticks(ax, m)
        ax.set_title(name, loc="left")
    if own:
        headline(fig, title)
        fig.set_layout_engine("constrained")
    return fig


def corr_clustermap(m: pd.DataFrame, title: str, labels: dict[str, str] | None = None) -> plt.Figure:
    """Ma trận Spearman sắp theo phân cụm thứ bậc (1 − |r|) để thấy các khối biến đi cùng nhau."""
    from scipy.cluster.hierarchy import linkage
    from scipy.spatial.distance import squareform
    m = _relabel(m, labels)
    dist = squareform(1 - m.abs().to_numpy(), checks=False)
    link = linkage(dist, method="average")
    g = sns.clustermap(m, row_linkage=link, col_linkage=link, vmin=-1, vmax=1, center=0, cmap=DIVERGING,
                       annot=True, fmt=".2f", annot_kws={"size": 10.5}, linewidths=0.6, figsize=(9, 9),
                       dendrogram_ratio=0.12, cbar_pos=None, tree_kws={"colors": INK, "linewidths": 1.2})
    order = g.dendrogram_row.reordered_ind
    g.ax_heatmap.set_xticks(np.arange(len(order)) + 0.5, _wrap(m.columns[order], 9), rotation=0, fontsize=10.5)
    g.ax_heatmap.set_yticks(np.arange(len(order)) + 0.5, list(m.index[order]), rotation=0, fontsize=11)
    headline(g.figure, title)
    g.figure.subplots_adjust(top=0.92)
    return g.figure


def _pair_labels(table: pd.DataFrame, labels: dict[str, str] | None) -> list[str]:
    lab = labels or {}
    return [f"{lab.get(a, a)} – {lab.get(b, b)}" for a, b in zip(table["X"], table["Y"], strict=True)]


def nonlinearity_dumbbell(table: pd.DataFrame, title: str, labels: dict[str, str] | None = None,
                          top: int = 12, ax: plt.Axes | None = None) -> plt.Figure:
    """|Pearson| và dCor từng cặp: khoảng cách lớn = phụ thuộc phi tuyến hoặc do ngoại lệ."""
    t = table.head(top).iloc[::-1]
    fig, ax, own = _axes(ax, (9, 0.5 * len(t) + 1.6))
    y = np.arange(len(t))
    ax.hlines(y, t["pearson"].abs(), t["dcor"], color=LGRAY, lw=3)
    ax.scatter(t["pearson"].abs(), y, color=GRAY, s=50, label="|Pearson|", zorder=3)
    ax.scatter(t["dcor"], y, color=BLUE, s=50, label="Distance correlation", zorder=3)
    ax.set_yticks(y, _pair_labels(t, labels))
    ax.set_xlim(0, 1)
    ax.set_xlabel("Độ mạnh quan hệ")
    ax.legend(loc="lower right")
    return _finish(fig, ax, own, title)


def partial_vs_raw(table: pd.DataFrame, title: str, labels: dict[str, str] | None = None,
                   ax: plt.Axes | None = None) -> plt.Figure:
    """Tương quan thô (xám) sang riêng phần (xanh) cho từng cặp có biến nhiễu."""
    fig, ax, own = _axes(ax, (9, 0.8 * len(table) + 1.8))
    t = table.reset_index(drop=True)
    y = np.arange(len(t))
    ax.axvline(0, **REF)
    for i, r in t.iterrows():
        ax.annotate("", xy=(r["r_partial"], i), xytext=(r["r_raw"], i),
                    arrowprops={"arrowstyle": "-|>", "color": NAVY, "lw": 1.6, "shrinkA": 5, "shrinkB": 5})
    ax.scatter(t["r_raw"], y, color=GRAY, s=55, zorder=3, label="thô")
    ax.scatter(t["r_partial"], y, color=BLUE, s=55, zorder=3, label="riêng phần")
    ctrl = [", ".join((labels or {}).get(x.strip(), x.strip()) for x in str(c).split("+"))
            for c in t["controls"]]
    lab = [f"{p}\n(kiểm soát {c})" for p, c in zip(_pair_labels(t, labels), ctrl, strict=True)]
    ax.set_yticks(y, lab, fontsize=11)
    ax.set_xlim(-1, 1)
    ax.set_ylim(-0.6, len(t) - 0.4)
    ax.set_xlabel("Spearman r")
    ax.legend(loc="lower left", ncols=2)
    return _finish(fig, ax, own, title)


def within_between(table: pd.DataFrame, title: str, labels: dict[str, str] | None = None,
                   ax: plt.Axes | None = None) -> plt.Figure:
    """So r gộp, r trong cửa hàng (rm_corr) và r giữa trung bình cửa hàng: dấu hiệu Simpson."""
    t = table.copy()
    t["pair"] = _pair_labels(t, labels)
    long = t.melt(id_vars="pair", value_vars=["r_pooled", "r_within", "r_between_means"],
                  var_name="kind", value_name="r")
    long["kind"] = long["kind"].map({"r_pooled": "gộp", "r_within": "trong cửa hàng",
                                     "r_between_means": "giữa cửa hàng"})
    fig, ax, own = _axes(ax, (9, 0.9 * len(t) + 1.8))
    sns.barplot(data=long, y="pair", x="r", hue="kind", palette=[GRAY, BLUE, MID], ax=ax, orient="h")
    ax.axvline(0, color=INK, lw=1)
    ax.set_xlim(-1, 1)
    ax.set(ylabel="", xlabel="Spearman r trên log(1 + x)")
    ax.legend(title=None, loc="lower right")
    return _finish(fig, ax, own, title)


def lead_lag_plot(ccf_df: pd.DataFrame, title: str, xlabel: str, ax: plt.Axes | None = None) -> plt.Figure:
    fig, ax, own = _axes(ax, (9, 4.4))
    bound = ccf_df.attrs.get("bound", np.nan)
    best = ccf_df.loc[ccf_df["ccf"].abs().idxmax()]
    colors = [ALERT if lag == best["lag"] else BLUE for lag in ccf_df["lag"]]
    ax.bar(ccf_df["lag"], ccf_df["ccf"], color=colors, width=0.6)
    ax.axhline(0, color=INK, lw=1)
    if np.isfinite(bound):
        for b in (-bound, bound):
            ax.axhline(b, **REF)
        ax.text(1.0, bound, " ±1,96/√n", transform=ax.get_yaxis_transform(), va="bottom", ha="right",
                fontsize=10.5, color=GRAY)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Tương quan chéo")
    return _finish(fig, ax, own, title)


# --------------------------------------------------------------------------
# 5. Khuynh hướng và mùa vụ
# --------------------------------------------------------------------------
def daily_trend(s: pd.Series, dec: pd.DataFrame, title: str, ylabel: str,
                segments: pd.DataFrame | None = None, ax: plt.Axes | None = None) -> plt.Figure:
    """Chuỗi ngày + xu hướng MSTL + mức trung bình từng đoạn giữa các điểm gãy PELT."""
    fig, ax, own = _axes(ax, (13, 4.8))
    ax.plot(s.index, s.to_numpy(), color=MID, lw=0.9, alpha=0.8, label="theo ngày")
    ax.plot(dec.index, dec["trend"], color=NAVY, lw=2.6, label="xu hướng (MSTL)")
    if segments is not None and len(segments) > 1:
        for i, r in segments.iterrows():
            a, b = pd.Timestamp(r["start"]), pd.Timestamp(r["end"])
            ax.hlines(r["mean"], a, b, color=ALERT, lw=2.2, label="mức trung bình đoạn (PELT)" if i == 0 else None)
            if i > 0:
                ax.axvline(a, color=ALERT, lw=0.9, alpha=0.6)
    gaps = s.index[s.isna()]
    if len(gaps):
        ax.scatter(gaps, np.full(len(gaps), np.nanmin(s.to_numpy())), marker="|", s=250, color=INK,
                   label=f"ngày không có bản ghi ({len(gaps)})")
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(THOUSANDS)
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper left", ncols=4)
    return _finish(fig, ax, own, title)


def decomposition_panels(dec: pd.DataFrame, title: str) -> plt.Figure:
    """Các tầng: quan sát, xu hướng, từng mùa vụ, phần dư."""
    seas = [c for c in dec.columns if c.startswith("seasonal_")]
    rows = ["observed", "trend", *seas, "resid"]
    names = {"observed": "Quan sát", "trend": "Xu hướng", "resid": "Phần dư",
             **{c: f"Mùa vụ\n{c.split('_')[1]} ngày" for c in seas}}
    fig, axes = plt.subplots(len(rows), 1, figsize=(13, 2 * len(rows)), sharex=True)
    for ax, col in zip(axes, rows, strict=True):
        if col == "resid":
            ax.axhline(0, **REF)
            ax.scatter(dec.index, dec[col], s=6, color=GRAY)
        else:
            ax.plot(dec.index, dec[col], color=NAVY if col == "trend" else BLUE if col in seas else MID, lw=1.5)
        ax.set_ylabel(names[col], rotation=0, ha="right", va="center")
    headline(fig, title)
    fig.set_layout_engine("constrained")
    return fig


def periodogram_plot(pg_df: pd.DataFrame, title: str, ax: plt.Axes | None = None) -> plt.Figure:
    fig, ax, own = _axes(ax, (9, 4.4))
    ax.plot(pg_df["period_days"], pg_df["power"], color=BLUE, lw=1.6)
    pk = pg_df[pg_df["is_peak"]].nlargest(3, "power")
    ax.scatter(pk["period_days"], pk["power"], color=ALERT, zorder=3, s=40)
    for _, r in pk.iterrows():
        ax.annotate(f"{r['period_days']:.1f} ngày", (r["period_days"], r["power"]), xytext=(5, 4),
                    textcoords="offset points", fontsize=11, color=ALERT)
    ax.set_xscale("log")
    ax.set_xticks([3.5, 7, 14, 30, 60, 120], ["3,5", "7", "14", "30", "60", "120"])
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Chu kỳ (ngày, thang log)")
    ax.set_ylabel("Công suất chuẩn hóa")
    return _finish(fig, ax, own, title)


def calendar_heatmap(s: pd.Series, title: str, unit: str, ax: plt.Axes | None = None) -> plt.Figure:
    """Lịch tuần × thứ: mỗi ô một ngày; ô trắng = ngày không có bản ghi."""
    from .trend import WEEKDAYS_VI
    d = pd.DataFrame({"v": s.to_numpy()}, index=s.index)
    d["week"] = (d.index - d.index[0] + pd.Timedelta(days=d.index[0].dayofweek)).days // 7
    d["dow"] = d.index.dayofweek
    grid = d.pivot_table(index="dow", columns="week", values="v", dropna=False).reindex(range(7))
    fig, ax, own = _axes(ax, (14, 3.6))
    sns.heatmap(grid, cmap=SEQUENTIAL, cbar_kws={"label": unit, "shrink": 0.85}, ax=ax,
                linewidths=0.5, linecolor="white")
    ax.set_yticks(np.arange(7) + 0.5, WEEKDAYS_VI, rotation=0, fontsize=10.5)
    months = pd.Series(d["week"].to_numpy(), index=d.index).groupby(d.index.month).min()
    ax.set_xticks(months.to_numpy() + 0.5, [f"T{m}" for m in months.index], rotation=0, fontsize=10.5)
    ax.set_xlabel("")
    ax.set_ylabel("")
    return _finish(fig, ax, own, title)


def store_weekday_heatmap(idx: pd.DataFrame, title: str, top: int = 40) -> plt.Figure:
    """Chỉ số thứ trong tuần theo cửa hàng, sắp theo phân cụm để thấy nhóm cửa hàng có mùa vụ khác."""
    from scipy.cluster.hierarchy import leaves_list, linkage
    m = idx.head(top) if len(idx) > top else idx
    order = leaves_list(linkage(m.to_numpy(), method="ward")) if len(m) > 2 else np.arange(len(m))
    m = m.iloc[order]
    fig, ax = plt.subplots(figsize=(8.5, 0.24 * len(m) + 2))
    sns.heatmap(m, cmap=DIVERGING, center=1, annot=False, cbar_kws={"label": "chỉ số (1 = trung bình tuần)"},
                linewidths=0.3, linecolor="white", ax=ax)
    ax.tick_params(axis="y", labelsize=9, rotation=0)
    ax.set_xticks(np.arange(m.shape[1]) + 0.5, _wrap(m.columns, 8), rotation=0, fontsize=10.5)
    ax.set_ylabel("Cửa hàng")
    headline(fig, title)
    fig.tight_layout(rect=(0, 0, 1, 0.95))   # constrained layout lỗi chia 0 khi ít cửa hàng
    return fig


def weekday_bars(profile: pd.DataFrame, title: str, ylabel: str, ax: plt.Axes | None = None) -> plt.Figure:
    fig, ax, own = _axes(ax, (8, 4.4))
    top = profile["mean"].idxmax()
    ax.bar(_wrap(profile["weekday"], 5), profile["mean"],
           color=[ALERT if i == top else BLUE for i in profile.index], width=0.6)
    mean = profile["mean"].mean()
    ax.axhline(mean, **REF)
    ax.text(1.0, mean, "TB tuần", transform=ax.get_yaxis_transform(), ha="right", va="bottom",
            fontsize=10.5, color=GRAY)
    ax.yaxis.set_major_formatter(THOUSANDS)
    ax.set_ylabel(ylabel)
    return _finish(fig, ax, own, title)


def monthly_bars(profile: pd.DataFrame, title: str, ylabel: str, ax: plt.Axes | None = None) -> plt.Figure:
    fig, ax, own = _axes(ax, (9, 4.4))
    top = profile["mean_per_day"].idxmax()
    ax.bar(profile["month"].str[-2:], profile["mean_per_day"],
           color=[ALERT if i == top else BLUE for i in profile.index], width=0.6)
    for i, r in profile.iterrows():
        if r["days_with_data"] < r["days_in_month"]:
            ax.text(i, r["mean_per_day"], f"{int(r['days_with_data'])}/{int(r['days_in_month'])} ngày",
                    ha="center", va="bottom", fontsize=10, color=INK)
    ax.set_xlabel("Tháng")
    ax.yaxis.set_major_formatter(THOUSANDS)
    ax.set_ylabel(ylabel)
    return _finish(fig, ax, own, title)


def acf_plot(acf_df: pd.DataFrame, title: str, ax: plt.Axes | None = None) -> plt.Figure:
    fig, ax, own = _axes(ax, (8, 4.2))
    a = acf_df[acf_df["lag"] > 0]
    ax.step(a["lag"], a["ci_low"], where="mid", **REF)
    ax.step(a["lag"], a["ci_high"], where="mid", **REF, label="dải tin cậy 95 %")
    ax.bar(a["lag"], a["acf"], color=[ALERT if lag % 7 == 0 else BLUE for lag in a["lag"]], width=0.5)
    ax.axhline(0, color=INK, lw=1)
    ax.set_xlabel("Độ trễ (ngày)")
    ax.set_ylabel("Tự tương quan")
    ax.legend(handles=[Line2D([], [], **REF, label="dải tin cậy 95 %"),
                       Patch(color=ALERT, label="trễ bội số 7")], loc="upper right")
    return _finish(fig, ax, own, title)


# --------------------------------------------------------------------------
# Panel dùng chung cho hình gộp (notebook)
# --------------------------------------------------------------------------
def rank_bar(labels: Sequence[str], values: Sequence[float], title: str, xlabel: str,
             threshold: float | None = None, pct: bool = False, top: int = 12,
             ax: plt.Axes | None = None, empty_text: str = "Tất cả bằng 0") -> plt.Figure:
    """Thanh ngang xếp hạng; chỉ thanh vượt ``threshold`` mang màu nhấn."""
    d = pd.DataFrame({"l": list(labels), "v": list(values)}).nlargest(top, "v").iloc[::-1]
    fig, ax, own = _axes(ax, (8, 0.45 * max(len(d), 2) + 1.4))
    v = d["v"] * (100 if pct else 1)
    if not len(v) or float(v.max()) == 0:
        ax.set_axis_off()
        ax.text(0.5, 0.5, empty_text if len(v) else "Không có dữ liệu",
                transform=ax.transAxes, ha="center", va="center", fontsize=13, color=INK)
        return _finish(fig, ax, own, title)
    ax.barh(_wrap(d["l"], 52), v, color=[ALERT if threshold is not None and x >= threshold else BLUE
                                         for x in d["v"]], height=0.6)
    for y, x in enumerate(v):
        ax.text(x, y, f" {x:,.1f} %" if pct else f" {x:,.0f}", va="center", fontsize=10.5, color=INK)
    if threshold is not None:
        ax.axvline(threshold * (100 if pct else 1), **REF)
        _ref_label(ax, threshold * (100 if pct else 1), f"{threshold * 100:.0f} %" if pct else f"{threshold:,}")
    ax.set_xlim(0, max(float(v.max()) * 1.25, 1e-9))
    ax.xaxis.set_major_locator(MaxNLocator(4))
    ax.xaxis.set_major_formatter(THOUSANDS)
    ax.tick_params(axis="y", labelsize=10.5)
    ax.set_xlabel(xlabel)
    return _finish(fig, ax, own, title)


def pareto_overlay(paretos: dict[str, pd.DataFrame], title: str, ax: plt.Axes | None = None) -> plt.Figure:
    """Nhiều đường Pareto trên một trục; nhấn đường tập trung nhất."""
    fig, ax, own = _axes(ax, (7, 5))
    k80 = {n: float(p["cum_key_share"].iat[min(int((p["cum_share"] < 0.8).sum()), len(p) - 1)])
           for n, p in paretos.items()}
    top = min(k80, key=k80.get)
    shades = sns.blend_palette([MID, NAVY], n_colors=max(len(paretos), 2))
    ax.plot([0, 100], [0, 100], **REF)
    ax.axhline(80, **REF)
    ax.text(100, 80, "80 %", ha="right", va="bottom", fontsize=10.5, color=GRAY)
    for (n, p), c in zip(paretos.items(), shades, strict=False):
        x = np.r_[0, p["cum_key_share"].to_numpy() * 100]
        y = np.r_[0, p["cum_share"].to_numpy() * 100]
        ax.plot(x, y, color=ALERT if n == top else c, lw=2.6 if n == top else 1.8,
                label=f"{n}: {k80[n]:.0%} khóa tạo 80 %")
    ax.set(xlim=(0, 100), ylim=(0, 102), xlabel="% khóa (xếp giảm dần)", ylabel="% tổng tích lũy")
    ax.legend(loc="lower right", fontsize=10.5)
    return _finish(fig, ax, own, title)


def normality_grid(frame: pd.DataFrame, assessments: dict, title: str) -> plt.Figure:
    """Hình 5 cho nhiều biến: hàng trên histogram sau biến đổi + đường chuẩn, hàng dưới Q-Q gốc và sau biến đổi."""
    from .distribution import transforms
    cols = list(assessments)
    fig, axes = plt.subplots(2, len(cols), figsize=(3.8 * len(cols), 7.6), squeeze=False)
    for j, m in enumerate(cols):
        a = assessments[m]
        x = pd.to_numeric(frame[m], errors="coerce").dropna().to_numpy(float)
        best = next((t for t in a.tried if t["transform"] == a.chosen), None)
        tx = transforms(x)[best["key"]][0] if best else x
        h, q = axes[0, j], axes[1, j]
        _hist(h, tx)
        h.set(xlabel="", ylabel="Mật độ" if j == 0 else "")
        h.set_title(f"{m}\n{a.chosen}", loc="left", fontsize=12.5)
        q.plot([-4, 4], [-4, 4], **REF)
        for v, c, lab in ((x, GRAY, "gốc"), (tx, BLUE, "sau biến đổi")):
            (osm, osr), _ = stats.probplot(stats.zscore(v), fit=True)
            step = max(len(osm) // 2000, 1)
            q.scatter(osm[::step], osr[::step], s=5, color=c, alpha=0.75, linewidths=0, label=lab)
        q.set(xlim=(-4.2, 4.2), ylim=(-4.2, 8), xlabel="Phân vị N(0, 1)", ylabel="Phân vị chuẩn hóa" if j == 0 else "")
        if j == 0:
            q.legend(loc="upper left", markerscale=3)
    headline(fig, title)
    fig.set_layout_engine("constrained")
    return fig


def finish_grid(fig: plt.Figure, axd: dict[str, plt.Axes], title: str) -> plt.Figure:
    for k, ax in axd.items():
        if ax.axison:
            ax.text(-0.02, 1.04, f"({k})", transform=ax.transAxes, ha="right", va="bottom", fontsize=14,
                    fontweight="bold", color=NAVY)
    headline(fig, title)
    fig.set_layout_engine("constrained", h_pad=0.15, w_pad=0.15)
    return fig
