"""Vẽ biểu đồ EDA theo đúng cỡ in trên slide, từ bảng kết quả của notebooks/EDA.ipynb.

Chạy ở thư mục gốc: python Slides/Templates/bieu-do/ve_bieu_do.py
Đọc report/table (gồm kết quả Excel Data Analysis) và data/interim/eda/*.csv do notebook tạo.
Biểu đồ tần suất và STL do ve_bieu_do.R vẽ bằng R. Dữ liệu từng mặt hàng lấy từ kho ở lần chạy đầu.
Font, bảng màu và cách ghi số dùng chung với src/eda/style.py.
"""
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from eda.style import ACCENT, AutoTicks, BLUE, DIV, GRAY, INK, LIGHT, NAVY, SEQ, font_files, log_ticks, ticks, use_style, vn  # noqa: E402

OUT, TAB, RAW = Path(__file__).parent, ROOT / "report/table", ROOT / "data/interim/eda"
MM = 1 / 25.4
WIDE, HALF, FULL = (114, 92), (84, 54), (178, 68)      # cỡ in trên slide, mm


def read(name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(TAB / f"{name}.csv", encoding="utf-8-sig", **kw)


def canvas(size, *grid, **kw):
    return plt.subplots(*grid, figsize=(size[0] * MM, size[1] * MM), layout="constrained", **kw)


def save(fig, name: str) -> None:
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)


def bare(ax, side: str) -> None:
    """Bỏ trục giá trị khi đã ghi số trực tiếp trên hình."""
    ax.spines[side].set_visible(False)
    (ax.yaxis if side == "left" else ax.xaxis).set_visible(False)


def can_doi_ton() -> None:
    v = read("1_5_can_doi_ton").set_index("Chỉ tiêu")["Giá trị"] / 1e6
    b, n, s, e = (v[k] for k in ("Tồn đầu", "Nhập", "Bán", "Tồn cuối"))
    fig, ax = canvas(HALF)
    ax.bar(range(4), [b, n, s, e], bottom=[0, b, e, 0], color=[LIGHT, ACCENT, NAVY, LIGHT], width=0.66)
    for x, y in ((0, b), (1, b + n), (2, e)):
        ax.plot([x + 0.33, x + 0.67], [y, y], color=GRAY, lw=1)
    for x, y, t in ((0, b, vn(b, 2)), (1, b + n, "+" + vn(n, 2)), (2, b + n, "−" + vn(s, 2)), (3, e, vn(e, 2))):
        ax.text(x, y + 0.6, t, ha="center", va="bottom", fontweight="bold")
    ax.set_xticks(range(4), ["Tồn đầu", "Nhập", "Bán", "Tồn cuối"])
    ax.set_ylim(0, (b + n) * 1.1)
    bare(ax, "left")
    save(fig, "can-doi-ton")


def po_theo_thang() -> None:
    d = read("1_6_po_sai_theo_thang")
    fig, ax = canvas(HALF)
    x = range(len(d))
    ax.bar(x, d["Đúng số PO"], color=BLUE, width=0.74, label="Khớp số PO")
    ax.bar(x, d["Sai số PO"], bottom=d["Đúng số PO"], color=ACCENT, width=0.74, label="Khác số PO")
    for i, r in enumerate(d.itertuples(index=False)):
        if r[2]:
            ax.text(i, r[1] + r[2] + 8, vn(r[2]), ha="center", va="bottom", color=ACCENT, fontweight="bold", fontsize=8)
    ax.set_xticks(x, [m[-2:].lstrip("0") for m in d["Tháng đặt"]])
    ax.set(xlabel="Tháng đặt hàng, 12/2023 đến 12/2024", ylim=(0, 720))
    ax.tick_params(axis="x", length=0)
    bare(ax, "left")
    ax.legend(loc="upper left", ncols=2, handlelength=1, borderpad=0)
    save(fig, "po-theo-thang")


def mat_hang() -> pd.DataFrame:
    """Số liệu từng mặt hàng, tính bằng chính lớp Story của notebook và lưu lại cho lần sau."""
    cache = RAW / "sku_slide.csv"
    if not cache.exists():
        from eda.story import Story
        Story().sku[["sold", "daily_sold", "end_qty", "slow"]].to_csv(cache, index=False)
    return pd.read_csv(cache)


def qq() -> None:
    sold = mat_hang().query("sold > 0")["sold"]
    for name, v, unit in (("qq-goc", sold / 1e3, "Nghìn đơn vị"), ("qq-log", np.log10(sold), "log10 lượng bán")):
        (x, y), (slope, icept, _) = stats.probplot(v)
        fig, ax = canvas(HALF)
        ax.plot(x, icept + slope * x, color=ACCENT, lw=1.6)
        ax.scatter(x, y, s=5, color=BLUE, lw=0, rasterized=True)
        ax.text(0.03, 0.96, f"Độ lệch (skew) {vn(stats.skew(v), 2)}", transform=ax.transAxes, va="top", fontweight="bold")
        ax.set(xlabel="Phân vị chuẩn lý thuyết", ylabel=unit)
        ax.yaxis.set_major_formatter(AutoTicks())
        ax.set_xticks([-4, -2, 0, 2, 4])
        fig.savefig(OUT / f"{name}.pdf", dpi=300)
        plt.close(fig)


def pareto() -> None:
    d = read("2_2_pareto_nha_cung_cap")
    short = {"DIAGEO NORTH AMERICA INC": "Diageo", "MARTIGNETTI COMPANIES": "Martignetti",
             "PERNOD RICARD USA": "Pernod Ricard", "JIM BEAM BRANDS COMPANY": "Jim Beam", "BACARDI USA INC": "Bacardi",
             "CONSTELLATION BRANDS INC": "Constellation", "E & J GALLO WINERY": "E&J Gallo",
             "BROWN-FORMAN CORP": "Brown-Forman", "ULTRA BEVERAGE COMPANY LLP": "Ultra Beverage",
             "M S WALKER INC": "M S Walker"}
    d = d.head(10)
    fig, ax = canvas(HALF)
    y = range(len(d))
    ax.barh(y, d["Tỷ trọng %"], color=[NAVY] * 3 + [LIGHT] * 7, height=0.72)
    for i, r in zip(y, d.itertuples(index=False)):
        ax.text(r[2] + 0.25, i, vn(r[2], 1), va="center")
        ax.text(20.5, i, vn(r[3]), va="center", ha="right", color=ACCENT, fontweight="bold")
    ax.text(20.5, -0.95, "Lũy kế", ha="right", va="center", color=ACCENT, fontweight="bold")
    ax.set_yticks(y, [short[n] for n in d["Nhà cung cấp"]])
    ax.set_ylim(9.6, -1.5)
    ax.set_xlim(0, 20.6)
    ax.tick_params(axis="y", length=0)
    bare(ax, "bottom")
    save(fig, "pareto-ncc")

    d = read("2_3_pareto_mat_hang").set_index("% mặt hàng")
    fig, ax = canvas(HALF)
    for c, color, y, name in (("% doanh thu", NAVY, 56, "Doanh thu"), ("% vốn tồn", ACCENT, 44, "Vốn tồn")):
        ax.plot([0, *d.index], [0, *d[c]], color=color, lw=2.2)
        ax.plot(20, d.loc[20, c], "o", color=color, ms=6)
        ax.text(26, y, f"{name} {vn(d.loc[20, c])}%", color=color, fontweight="bold", va="center")
    ax.axvline(20, color=GRAY, lw=1, zorder=0)
    ax.set(xlim=(0, 100), ylim=(0, 104), xlabel="% mặt hàng, doanh thu giảm dần", ylabel="% lũy kế")
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    save(fig, "pareto-mat-hang")


def co_cau_abc() -> None:
    d = read("3_3_co_cau_abc").set_index("Chỉ tiêu (%)")
    fig, ax = canvas(HALF)
    left = np.zeros(len(d))
    for c, color, ink in (("A", NAVY, "white"), ("B", LIGHT, INK), ("C", ACCENT, "white")):
        ax.barh(range(len(d)), d[c], left=left, color=color, label=f"Hạng {c}", height=0.66)
        for i, (v, x) in enumerate(zip(d[c], left)):
            ax.text(x + v / 2, i, vn(v), ha="center", va="center", color=ink, fontweight="bold")
        left += d[c].to_numpy()
    ax.set_yticks(range(len(d)), [s.replace("Lượng tồn", "Tồn") for s in d.index])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    bare(ax, "bottom")
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncols=3, handlelength=1)
    save(fig, "co-cau-abc")


def phan_loai() -> None:
    d = read("3_1_dac_trung_phan_loai")
    fig, axes = canvas(FULL, 1, 3, width_ratios=[2, 5, 4])
    for ax, f in zip(axes, ("Nhóm hàng", "Quy cách", "Dải giá (USD)")):
        g = d[d["Trường"] == f].set_index("Giá trị")
        g = (g.reindex(["Dưới 10", "10 đến 20", "20 đến 50", "Từ 50"]) if f.startswith("Dải")
             else g.nlargest(5, "% doanh thu"))
        x = np.arange(len(g))
        for off, c, color in ((-0.2, "% mặt hàng", GRAY), (0.2, "% doanh thu", NAVY)):
            ax.bar(x + off, g[c], 0.38, color=color, label=c)
            for i, v in zip(x, g[c]):
                ax.text(i + off, v + 1, vn(v), ha="center", va="bottom")
        ax.set_xticks(x, [str(i).replace(" đến ", "–").replace("Dưới ", "<").replace("Từ ", "≥").replace("mL", "") for i in g.index])
        ax.tick_params(axis="x", length=0)
        ax.set(title="Quy cách (mL), 5 loại đầu" if f == "Quy cách" else f, ylim=(0, 92))
        bare(ax, "left")
    axes[2].legend(loc="upper right", handlelength=1, borderpad=0)
    save(fig, "phan-loai")


def tuong_quan() -> None:
    d = read("3_5_tuong_quan_fact").set_index("Trường").drop(index="Biên đơn vị", columns="Biên đơn vị")
    m = d.to_numpy()[1:, :-1]
    n = len(m)
    fig, ax = canvas(WIDE)
    ax.imshow(np.where(np.tri(n, dtype=bool), m, np.nan), cmap=DIV, vmin=-1, vmax=1, aspect="auto")
    for i in range(n):
        for j in range(i + 1):
            ax.text(j, i, vn(m[i, j], 2), ha="center", va="center", color="white" if abs(m[i, j]) > 0.42 else INK)
    ax.set_xticks(range(n), [c.replace(" ", "\n") for c in d.columns[:-1]])
    ax.set_yticks(range(n), d.index[1:])
    ax.set_xticks(np.arange(n + 1) - 0.5, minor=True)
    ax.set_yticks(np.arange(n + 1) - 0.5, minor=True)
    ax.grid(which="minor", color="white", lw=1.5)
    ax.tick_params(which="both", length=0)
    ax.spines[:].set_visible(False)
    save(fig, "tuong-quan")


def heat(size, m: pd.DataFrame, name: str, vmax: float, d: int = 2, lower: bool = False, xlabel: str = "") -> None:
    a = m.to_numpy(float)
    if lower:
        a = np.where(np.tri(*a.shape, dtype=bool), a, np.nan)
    fig, ax = canvas(size)
    ax.imshow(a, cmap=SEQ, vmin=0, vmax=vmax, aspect="auto")
    for (i, j), v in np.ndenumerate(a):
        if np.isfinite(v):
            ax.text(j, i, vn(v, d), ha="center", va="center", color="white" if v > vmax * 0.45 else INK)
    ax.set_xticks(range(a.shape[1]), [str(c).replace(" ", "\n", 1) for c in m.columns])
    ax.set_yticks(range(a.shape[0]), m.index)
    ax.set_xticks(np.arange(a.shape[1] + 1) - 0.5, minor=True)
    ax.set_yticks(np.arange(a.shape[0] + 1) - 0.5, minor=True)
    ax.grid(which="minor", color="white", lw=1.5)
    ax.tick_params(which="both", length=0)
    ax.spines[:].set_visible(False)
    ax.set_xlabel(xlabel)
    save(fig, name)


def lien_he_dim() -> None:
    a, b, v = (read(n).set_index("Chiều") for n in ("3_6_dim_fact_mat_hang", "3_7_dim_fact_ngay", "3_8_dim_dim"))
    heat(HALF, a, "dim-fact-mat-hang", 0.7)
    heat(HALF, b, "dim-fact-ngay", 0.7)
    heat(WIDE, v.iloc[1:, :-1], "dim-dim", 1, lower=True)


def phan_tan() -> None:
    k = mat_hang().query("sold > 0 and end_qty > 0")
    fig, ax = canvas(WIDE)
    for part, color, label in ((k[~k["slow"]], BLUE, "Còn lại"), (k[k["slow"]], ACCENT, "Tồn chậm")):
        ax.scatter(part["daily_sold"], part["end_qty"], s=3, color=color, alpha=0.4, lw=0, label=label, rasterized=True)
    x = np.array([2e-3, 1500])
    for days, at, up, ha in ((180, 40, 1.7, "right"), (30, 130, 0.5, "left")):
        ax.plot(x, x * days, color=INK, lw=1)
        ax.text(at, at * days * up, f"{days} ngày", ha=ha, va="center", fontweight="bold")
    ax.set(xscale="log", yscale="log", xlim=x, ylim=(0.8, 4e4), xlabel="Lượng bán bình quân ngày, thang log",
           ylabel="Tồn cuối, thang log")
    ax.set_xticks([0.01, 1, 100])
    ax.set_yticks([1, 100, 10000])
    ax.minorticks_off()
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_formatter(log_ticks())
    legend = ax.legend(loc="upper left", markerscale=4, handletextpad=0.2, borderpad=0)
    for h in legend.legend_handles:
        h.set_alpha(1)
    fig.savefig(OUT / "phan-tan-mat-hang.pdf", dpi=300)
    plt.close(fig)


def hoi_quy_excel() -> None:
    """Đường hồi quy lấy hệ số từ sheet Regression do Excel Data Analysis ghi ra."""
    book = TAB / "3_10_excel_data_analysis.xlsx"
    reg = pd.read_excel(book, sheet_name="Regression", header=None, index_col=0)[1]
    d = pd.read_excel(book, sheet_name="Data")
    hot = d["Cửa hàng"].isin([50, 74, 81])
    fig, ax = canvas((104, 88))
    for part, color, size in ((~hot, BLUE, 14), (hot, ACCENT, 34)):
        ax.scatter(d.loc[part, "Bán bình quân ngày"], d.loc[part, "Tồn cuối"] / 1e3, s=size, color=color, lw=0)
    x = np.array([0, d["Bán bình quân ngày"].max()])
    ax.plot(x, (reg["Intercept"] + reg["Bán bình quân ngày"] * x) / 1e3, color=INK, lw=1.2)
    for r in d[hot].itertuples(index=False):
        ax.text(r[1], r[2] / 1e3 + 8, f"CH {int(r[0])}", ha="center", va="bottom", color=ACCENT, fontweight="bold")
    ax.set(xlim=(0, 4500), ylim=(0, 300), xlabel="Lượng bán bình quân ngày", ylabel="Tồn cuối (nghìn đơn vị)")
    ax.xaxis.set_major_formatter(ticks())
    save(fig, "hoi-quy-cua-hang")


def khuynh_huong() -> None:
    d = read("4_1_nhap_ban_thang")
    fig, ax = canvas(HALF)
    for c, color, dy in (("Bán", NAVY, 0.07), ("Nhập", ACCENT, -0.07)):
        ax.plot(d["Tháng"], d[c] / 1e6, "o-", color=color, lw=2, ms=4)
        ax.text(12.3, d[c].iloc[-1] / 1e6 + dy, c, color=color, fontweight="bold", va="center")
    ax.set(xlim=(0.6, 14), ylim=(0, 4.1), xlabel="Tháng năm 2024", ylabel="Triệu đơn vị")
    ax.set_xticks(range(1, 13))
    save(fig, "nhap-va-ban")

    v = d["Nhập trừ bán"] / 1e3
    fig, ax = canvas(HALF)
    ax.bar(d["Tháng"], v, color=[ACCENT if x == v.max() else BLUE for x in v], width=0.72)
    ax.axhline(0, color=INK, lw=0.8)
    for x, y in zip(d["Tháng"], v):
        ax.text(x, y + (10 if y > 0 else -10), vn(y), ha="center", va="bottom" if y > 0 else "top", fontsize=9.5,
                fontweight="bold" if y == v.max() else "normal")
    ax.set_xticks(d["Tháng"])
    ax.tick_params(axis="x", length=0)
    ax.set(xlabel="Tháng năm 2024", ylim=(-450, 500))
    ax.spines["bottom"].set_visible(False)
    bare(ax, "left")
    save(fig, "nhap-tru-ban")

    heat(WIDE, read("4_3_doanh_thu_thu_thang").set_index("Thứ hiệu chỉnh"), "thu-va-thang", 2.6, d=1, xlabel="Tháng năm 2024")


def cua_hang() -> None:
    d = read("3_12_ton_theo_cua_hang").nlargest(8, "change")
    fig, ax = canvas(HALF)
    ax.barh(range(8), d["change"] / 1e3, color=[ACCENT] * 3 + [BLUE] * 5, height=0.72)
    for i, v in enumerate(d["change"] / 1e3):
        ax.text(v + 2, i, vn(v, 0), va="center", fontweight="bold" if i < 3 else "normal")
    ax.set_yticks(range(8), [f"CH {s}" for s in d["store"]])
    ax.invert_yaxis()
    ax.set_xlim(0, 190)
    ax.tick_params(axis="y", length=0)
    bare(ax, "bottom")
    save(fig, "ton-tang-cua-hang")

    d = read("4_4_cua_hang_50")
    fig, ax = canvas(HALF)
    for c, color, dy in (("Bán", NAVY, 14), ("Nhập", ACCENT, -14)):
        ax.plot(d["Tháng"], d[c] / 1e3, "o-", color=color, lw=2, ms=4)
        ax.text(12.3, d[c].iloc[-1] / 1e3 + dy * 0.6, c, color=color, fontweight="bold", va="center")
    ax.text(8.35, 317, "Nhập 318, bán 84", color=ACCENT, fontweight="bold", va="center")
    ax.set(xlim=(0.6, 14), ylim=(0, 345), xlabel="Tháng năm 2024", ylabel="Nghìn đơn vị")
    ax.set_xticks(range(1, 13))
    ax.yaxis.set_major_formatter(ticks())
    save(fig, "cua-hang-50")


if __name__ == "__main__":
    mat_hang()          # gọi trước vì Story đặt lại style cho cỡ hình của notebook
    use_style()
    plt.rcParams.update({"font.size": 10.5, "axes.titlesize": 11, "axes.labelsize": 10.5, "xtick.labelsize": 10.5,
                         "ytick.labelsize": 10.5, "legend.fontsize": 10.5, "axes.linewidth": 0.8,
                         "axes.edgecolor": "#7A8794", "xtick.color": INK, "ytick.color": INK})
    for draw in (can_doi_ton, po_theo_thang, qq, pareto, phan_loai, co_cau_abc, tuong_quan, lien_he_dim, phan_tan,
                 hoi_quy_excel, khuynh_huong, cua_hang):
        draw()
    exe = shutil.which("Rscript") or max(glob.glob("C:/Program Files/R/*/bin/Rscript.exe"))
    subprocess.run([exe, "Slides/Templates/bieu-do/ve_bieu_do.R", "slide"], cwd=ROOT, check=True, env=os.environ | font_files())
