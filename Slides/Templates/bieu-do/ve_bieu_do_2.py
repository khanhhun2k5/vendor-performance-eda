"""Vẽ các biểu đồ EDA bổ sung và biểu đồ của phần Câu chuyện dữ liệu, theo đúng cỡ in trên slide.

Chạy ở thư mục gốc: python Slides/Templates/bieu-do/ve_bieu_do_2.py [tên hình ...]
EDA đọc report/table và data/interim/eda (lay_so_lieu.py ghi slide_*.csv).
Câu chuyện dữ liệu đọc data/processed/public, cùng nguồn với dashboard/KhoDuLieu.pbix.
Mỗi hình lưu PDF rồi chuyển sang TikZ, nên XeLaTeX chỉ cần tệp .tex.
"""
import sys
from functools import lru_cache

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pymupdf

from ve_bieu_do import (ACCENT, AutoTicks, BLUE, DIV, GRAY, HALF, INK, LIGHT, NAVY, OUT, RAW, ROOT, WIDE, bare, canvas,
                        log_ticks, po_theo_thang, read, save, ticks, use_style, vn)

PUB = ROOT / "data/processed/public"
MONTHS = range(1, 13)
GUIDE = {"27517D": "27517C", "CC4802": "CC4702", "0D2F52": "0D2E52", "6DA4D0": "6CA3D0", "B3AFAB": "DFDEDC"}


# ---------------------------------------------------------------- PDF sang TikZ
def to_tex(name: str) -> None:
    page = pymupdf.open(OUT / f"{name}.pdf")[0]
    colors, body = {}, []

    def color(code: str) -> str:
        code = GUIDE.get(code, code)
        return colors.setdefault(code, f"m{code}")

    def xy(p) -> str:
        return f"({p[0]:.2f},{p[1]:.2f})"

    for s in page.get_drawings():
        if s["type"] == "f" and s["fill"] == (1.0, 1.0, 1.0):
            continue
        opt = []
        for key, mode in (("fill", "fill"), ("color", "draw")):
            if s.get(key) is not None:
                opt.append(f"{mode}=" + color("".join(f"{round(v * 255):02X}" for v in s[key])))
        if s.get("color") is not None:
            opt.append(f"line width={s['width']:.2f}bp")
        if len(s["items"]) == 8 and all(i[0] == "c" for i in s["items"]):
            r = s["rect"]
            geom = xy((r.tl + r.br) / 2) + f" circle[radius={r.width / 2:.2f}bp]"
        else:
            geom, last = "", None
            for kind, a, *tail in s["items"]:
                if kind == "re":
                    geom += xy(a.tl) + " rectangle " + xy(a.br)
                    continue
                if kind == "qu":
                    geom += " -- ".join(xy(p) for p in (a.ul, a.ur, a.lr, a.ll)) + " -- cycle"
                    continue
                geom += "" if last == a else xy(a)
                geom += " -- " + xy(tail[0]) if kind == "l" else f" .. controls {xy(tail[0])} and {xy(tail[1])} .. {xy(tail[2])}"
                last = tail[-1]
        body.append(r"\path[" + ",".join(opt) + "] " + geom + ";")

    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            angle = 0 if abs(line["dir"][0]) > 0.5 else 90
            for s in line["spans"]:
                run, start, end = "", None, None
                for c in [*s["chars"], None]:
                    # PyMuPDF có thể nối hai nhãn đứng sát nhau: tách khi khoảng trống lớn bất thường
                    if c is None or (start is not None and angle == 0 and c["origin"][0] - end > 1.2):
                        if run.strip():
                            t = run.strip().replace("&", r"\&").replace("%", r"\%")
                            for u, v in (("≥", r"$\geq$"), ("≤", r"$\leq$"), ("−", "$-$"), ("²", r"\textsuperscript{2}"), ("→", r"$\to$")):
                                t = t.replace(u, v)
                            bold = r"\bfseries" if "Bold" in s["font"] else r"\mdseries"
                            body.append(rf"\node[anchor=base west,rotate={angle},text={color(f'{s['color']:06X}')},"
                                        rf"font={{\sffamily{bold}\fontsize{{{s['size']:.1f}bp}}{{12bp}}\selectfont}}] at {xy(start)} {{{t}}};")
                        run, start = "", None
                    if c is None:
                        break
                    if start is None:
                        if c["c"].isspace():
                            end = c["bbox"][2]
                            continue
                        start = c["origin"]
                    run, end = run + c["c"], c["bbox"][2]
    head = [r"\begin{tikzpicture}[x=1bp,y=-1bp,inner sep=0pt,outer sep=0pt]",
            *(rf"\definecolor{{{v}}}{{HTML}}{{{k}}}" for k, v in colors.items()),
            rf"\path[use as bounding box] (0,0) rectangle {xy(page.rect.br)};", rf"\clip (0,0) rectangle {xy(page.rect.br)};"]
    (OUT / f"{name}.tex").write_text("\n".join([*head, *body, r"\end{tikzpicture}%", ""]), encoding="utf-8")


# ---------------------------------------------------------------- khung dùng chung
def rows(name, labels, values, colors=BLUE, d=0, size=HALF, unit="", room=1.2, text=None, err=None) -> None:
    """Thanh ngang ghi số ở đầu thanh."""
    v = np.asarray(values, float)
    fig, ax = canvas(size)
    ax.barh(range(len(v)), v, color=colors, height=0.7)
    for i, x in enumerate(v):
        t = text[i] if text is not None else vn(x, d) + unit
        ax.text(x + v.max() * 0.015, i, t, va="center", fontweight="bold" if not isinstance(colors, str) and colors[i] == ACCENT else "normal")
    ax.set_yticks(range(len(v)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, v.max() * room)
    ax.tick_params(axis="y", length=0)
    bare(ax, "bottom")
    save(fig, name)


def bars(name, x, y, colors=BLUE, d=0, size=HALF, xlabel="", text=None, top=1.14, fs=9.5, width=0.74, bottom=0) -> None:
    """Cột đứng ghi số trên đầu cột."""
    y = np.asarray(y, float)
    fig, ax = canvas(size)
    ax.bar(range(len(y)), y, color=colors, width=width)
    for i, v in enumerate(y):
        ax.text(i, v + y.max() * 0.015, text[i] if text is not None else vn(v, d), ha="center", va="bottom", fontsize=fs,
                fontweight="bold" if not isinstance(colors, str) and colors[i] == ACCENT else "normal")
    ax.set_xticks(range(len(y)), [str(i) for i in x])
    ax.set(xlabel=xlabel, ylim=(bottom, y.max() * top))
    ax.tick_params(axis="x", length=0)
    bare(ax, "left")
    save(fig, name)


def mark(values, hot) -> list[str]:
    return [ACCENT if v in hot else BLUE for v in values]


# ---------------------------------------------------------------- EDA 1. Chất lượng
@lru_cache
def invoices() -> pd.DataFrame:
    d = pd.read_parquet(PUB / "hoa_don.parquet")
    d["po"] = d["Số PO"].astype(int)
    d["month"] = pd.to_datetime(d["Ngày hóa đơn"]).dt.month
    return d


def po_tien_hang() -> None:
    r = read("1_16_ket_qua_ra_po")
    d = r.set_index("Số PO phía nhận hàng")["Tiền hàng (USD)"].to_frame("a").join(r.set_index("Số PO phía hóa đơn")["Tiền hàng (USD)"].rename("b"))
    fig, ax = canvas(HALF)
    ax.scatter(d["a"], d["b"], s=4, color=ACCENT, lw=0)
    ax.plot([1, 2e6], [1, 2e6], color=NAVY, lw=2)
    ax.text(1.5, 1.5e7, "1.336 PO lệch", color=ACCENT, fontweight="bold", va="center")
    ax.text(2.4e6, 2.4, "4.207 PO khớp", color=NAVY, fontweight="bold", ha="right", va="center")
    ax.set(xscale="log", yscale="log", xlim=(1, 3e6), ylim=(1, 4e7), xlabel="Tiền nhận hàng (USD), thang log", ylabel="Tiền hóa đơn (USD)")
    for a in (ax.xaxis, ax.yaxis):
        a.set_ticks([1, 100, 1e4, 1e6])
        a.set_major_formatter(log_ticks())
    ax.minorticks_off()
    save(fig, "po-tien-hang")


def po_tieu_chi() -> None:
    d = read("1_9_doi_soat_tieu_chi").set_index("Chỉ tiêu")
    keys = ["Sai mã nhà cung cấp", "Sai lượng", "Sai tiền hàng", "Sai ngày đặt", "Sai ngày hóa đơn", "Sai ngày trả tiền"]
    fig, ax = canvas(HALF)
    y = np.arange(len(keys))
    for off, c, col, lab in ((-0.2, "Nối theo số PO", ACCENT, "Theo số PO"), (0.2, "Nối qua bảng ghép", BLUE, "Qua bảng ghép")):
        v = pd.to_numeric(d.loc[keys, c]).to_numpy()
        ax.barh(y + off, v, 0.38, color=col, label=lab)
        for i, x in enumerate(v):
            ax.text(x + 20, i + off, vn(x), va="center", fontsize=9)
    ax.set_yticks(y, [k.replace("Sai ", "").capitalize() for k in keys])
    ax.invert_yaxis()
    ax.set_xlim(0, 1600)
    ax.tick_params(axis="y", length=0)
    bare(ax, "bottom")
    fig.legend(*ax.get_legend_handles_labels(), loc="outside upper right", ncols=2, handlelength=1, borderpad=0)
    save(fig, "po-tieu-chi")


def po_diem_gay() -> None:
    bad = set(read("1_16_ket_qua_ra_po")["Số PO phía nhận hàng"])
    po = invoices()["po"]
    g = po.isin(bad).groupby(po // 100 * 100).mean() * 100
    fig, ax = canvas(HALF)
    ax.bar(g.index + 50, g, width=86, color=[ACCENT if v > 0 else GRAY for v in g])
    ax.plot([8100, 12200], [0, 0], color=BLUE, lw=2.4)
    ax.text(8200, 8, "0% đến PO 12.251", color=BLUE, fontweight="bold")
    ax.text(12200, 100, "Từ PO 12.311", color=ACCENT, fontweight="bold", ha="right", va="top")
    ax.set(xlabel="Số PO, nhóm 100 đơn", ylabel="% khác số PO", ylim=(0, 104), xlim=(8050, 13750))
    ax.xaxis.set_major_formatter(ticks())
    ax.set_xticks([9000, 10000, 11000, 12000, 13000])
    save(fig, "po-diem-gay")


def nhan_thu() -> None:
    d = read("1_7_kiem_tra_nhan_thu").set_index("Thứ theo lịch 2016")
    d = d.loc[["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]]
    lab = [f"{a.replace('Thứ ', '').replace('Chủ Nhật', 'CN')}\n({b.replace('Thứ ', '').replace('Chủ Nhật', 'CN')})"
           for a, b in zip(d.index, d["Thứ theo dim_date"])]
    size = (84, 54)
    bars("nhan-thu-ban", lab, d["Doanh thu bình quân ngày"] / 1e6, mark(d.index, {"Thứ Sáu", "Thứ Bảy"}), 2, size,
         "Thứ đã hiệu chỉnh, trong ngoặc là nhãn gốc", fs=10)
    bars("nhan-thu-nhap", lab, d["Lượng nhập bình quân ngày"] / 1e3, mark(d.index, {"Thứ Bảy", "Chủ Nhật"}), 0, size,
         "Thứ đã hiệu chỉnh, trong ngoặc là nhãn gốc", fs=10)


# ---------------------------------------------------------------- EDA 3. Đặc trưng
def hop_abc() -> None:
    d = pd.read_csv(RAW / "cover.csv")
    fig, ax = canvas(HALF)
    for i, (k, col) in enumerate((("A", NAVY), ("B", LIGHT), ("C", ACCENT))):
        v = d.loc[d["abc"] == k, "cover"]
        q1, q2, q3 = np.log10(v).quantile([0.25, 0.5, 0.75])
        lo = 10 ** np.log10(v)[np.log10(v) >= q1 - 1.5 * (q3 - q1)].min()
        hi = 10 ** np.log10(v)[np.log10(v) <= q3 + 1.5 * (q3 - q1)].max()
        ax.plot([lo, 10 ** q1], [i, i], color=col, lw=1.4)
        ax.plot([10 ** q3, hi], [i, i], color=col, lw=1.4)
        ax.barh(i, 10 ** q3 - 10 ** q1, left=10 ** q1, height=0.46, color=col)
        ax.plot([10 ** q2] * 2, [i - 0.23, i + 0.23], color="#FFFEFE", lw=2)
        ax.text(10 ** q2, i - 0.3, f"{vn(v.median(), 1)} ngày", ha="center", va="bottom", fontweight="bold")
    for a, b in ((-0.6, -0.5), (-0.23, 0.45), (0.77, 1.45), (1.77, 2.5)):
        ax.plot([180, 180], [a, b], color=INK, lw=0.8)
    ax.text(210, -0.48, "180 ngày", va="center")
    ax.set(xscale="log", xlim=(1, 5000), ylim=(2.5, -0.75), xlabel="Số ngày tồn, thang log")
    ax.set_yticks(range(3), ["Hạng A", "Hạng B", "Hạng C"])
    ax.set_xticks([1, 10, 100, 1000])
    ax.xaxis.set_major_formatter(log_ticks())
    ax.minorticks_off()
    ax.tick_params(axis="y", length=0)
    save(fig, "ngay-ton-abc")


def nhom_eps() -> None:
    d = read("3_14_kiem_dinh_nhom").sort_values("Epsilon bình phương", ascending=False)
    v = d["Epsilon bình phương"] * 100
    rows("nhom-eps", d["Nhóm theo"], v, [ACCENT] + [BLUE] * 4, 1, unit="%")


def ton_cham() -> None:
    d = read("3_4_do_nhay_nguong_cham")
    bars("ton-cham-nguong", [f"Từ {int(k)} ngày" for k in d.iloc[:, 0]], d["Vốn (triệu USD)"], [BLUE, ACCENT, BLUE], 1,
         text=[f"{vn(a, 1)} triệu USD\n{vn(b)} mặt hàng" for a, b in zip(d["Vốn (triệu USD)"], d["Số mặt hàng chậm"])], top=1.28, fs=10.5, width=0.6)
    d = read("3_9_top_ton_cham").head(8)
    rows("ton-cham-dau-bang", [s.replace("Johnnie Walker Gold Rsv", "J. Walker Gold Rsv").replace("Talisker 10-Yr Single Malt", "Talisker 10-Yr").replace("Silver Oak Cab Svgn Napa", "Silver Oak Cab")
                               for s in d["Mặt hàng"]], d["Vốn tồn (USD)"] / 1e3, [ACCENT] * 3 + [BLUE] * 5, room=2.55,
         text=[f"{vn(a / 1e3)} ({vn(b)} ngày)" for a, b in zip(d["Vốn tồn (USD)"], d["Số ngày tồn"])])


def cua_hang_80() -> None:
    d = read("3_12_ton_theo_cua_hang").sort_values("change", ascending=False)
    v = d["change"].to_numpy() / 1e3
    fig, ax = canvas((178, 56))
    ax.bar(range(80), v, color=[ACCENT if i < 3 else BLUE if x > 0 else GRAY for i, x in enumerate(v)], width=0.8)
    ax.axhline(0, color=INK, lw=0.8)
    for i in range(3):
        ax.text(5.4, 158 - i * 19, f"CH {d['store'].iloc[i]}: +{vn(v[i])}", color=ACCENT, fontweight="bold", va="center")
    ax.text(30, 22, "51 cửa hàng tăng", ha="center", color=BLUE, fontweight="bold")
    ax.text(65, 12, f"{(v < 0).sum()} cửa hàng giảm", ha="center", fontweight="bold")
    ax.text(79.4, v[-1] - 4, f"CH {d['store'].iloc[-1]}: {vn(v[-1])}", ha="right", va="top")
    ax.set(xlim=(-0.8, 79.8), ylim=(-45, 175), ylabel="Nghìn đơn vị")
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.yaxis.set_major_formatter(ticks())
    save(fig, "cua-hang-80")


# ---------------------------------------------------------------- EDA 4. Tương quan
def tuong_quan_rieng() -> None:
    d = read("3_16_kiem_dinh_tuong_quan").set_index(["Chỉ tiêu 1", "Chỉ tiêu 2"])
    pairs = [("Nhập", "Tồn cuối"), ("Tồn đầu", "Tồn cuối"), ("Giá bán", "Tồn cuối"), ("Nhập", "Số ngày tồn"), ("Tồn đầu", "Số ngày tồn"),
             ("Giá bán", "Số ngày tồn"), ("Tồn cuối", "Số ngày tồn")]
    fig, ax = canvas(WIDE)
    for i, p in enumerate(pairs):
        a, b = d.loc[p, "Spearman"], d.loc[p, "Tương quan riêng, giữ Bán"]
        ax.plot([a, b], [i, i], color=GRAY, lw=3, zorder=1)
        ax.plot(a, i, "o", color=BLUE, ms=8)
        ax.plot(b, i, "o", color=ACCENT, ms=8)
        for x, o, c in ((a, b, BLUE), (b, a, ACCENT)):
            ax.text(x + (0.05 if x > o else -0.05), i, vn(x, 2), color=c, ha="left" if x > o else "right", va="center", fontweight="bold")
    ax.axvline(0, color="#B4C0CB", lw=1, zorder=0)
    ax.text(0.8, -0.55, "Thường", color=BLUE, ha="left", fontweight="bold")
    ax.text(0.6, -0.55, "Giữ lượng bán", color=ACCENT, ha="right", fontweight="bold")
    ax.set_yticks(range(len(pairs)), [f"{a} và {b.lower()}" for a, b in pairs])
    ax.set(xlim=(-0.9, 1.12), ylim=(6.5, -0.9), xlabel="Hệ số tương quan hạng Spearman")
    ax.set_xticks([-0.5, 0, 0.5, 1])
    ax.xaxis.set_major_formatter(AutoTicks())
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    save(fig, "tuong-quan-rieng")


# ---------------------------------------------------------------- EDA 5. Mô hình
def phan_du() -> None:
    for name, xl, k in (("phan_du_m1", "Tồn ước lượng (nghìn đơn vị)", 1), ("phan_du_m4", "log tồn ước lượng", 4)):
        d = pd.read_csv(RAW / f"slide_{name}.csv")
        hot = d["resid"].abs() > 3
        fig, ax = canvas(HALF)
        ax.axhline(0, color=INK, lw=0.8)
        ax.scatter(d["fitted"][~hot], d["resid"][~hot], s=12, color=BLUE, lw=0)
        ax.scatter(d["fitted"][hot], d["resid"][hot], s=26, color=ACCENT, lw=0)
        if k == 1:
            for r, lab in zip(d[hot].sort_values("resid", ascending=False).itertuples(), ("CH 50", "CH 74")):
                ax.text(r.fitted + 5, r.resid, lab, color=ACCENT, fontweight="bold", va="center")
        ax.set(xlabel=xl, ylabel="Phần dư chuẩn hóa", ylim=(-3.2, 6))
        ax.xaxis.set_major_formatter(AutoTicks())
        save(fig, f"phan-du-m{k}")


def he_so() -> None:
    d = read("3_20_he_so_rieng_chung")
    short = {"Riêng (một biến)": "Riêng", "Chung (OLS, HC3)": "Chung", "Chung (Huber)": "Chung, Huber", "Chung (bỏ điểm Cook > 4/n)": "Chung, bỏ điểm Cook"}
    fig, ax = canvas(HALF)
    y = 0
    pos, lab = [], []
    for v, title in (("log bán bình quân ngày", "log bán mỗi ngày"), ("log số mặt hàng có bán", "log số mặt hàng")):
        pos.append(y)
        lab.append(title)
        y += 0.9
        for r in d[d["Biến"] == v].itertuples(index=False):
            c = BLUE if r[1].startswith("Riêng") else ACCENT
            ax.plot([r[3], r[4]], [y, y], color=c, lw=2)
            ax.plot(r[2], y, "o", color=c, ms=5)
            ax.text(1.75, y, vn(r[2], 2), ha="right", va="center", color=c, fontweight="bold")
            pos.append(y)
            lab.append(short[r[1]])
            y += 0.9
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_yticks(pos, lab, fontsize=9.5)
    for tick in ax.get_yticklabels():
        tick.set_fontweight("bold" if tick.get_text().startswith("log") else "normal")
    ax.set(ylim=(y - 0.4, -0.6), xlim=(-0.2, 1.78), xlabel="Hệ số và khoảng tin cậy 95%")
    ax.set_xticks([0, 0.5, 1, 1.5])
    ax.xaxis.set_major_formatter(AutoTicks())
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    save(fig, "he-so")


def he_so_nhom() -> None:
    d = read("3_21_he_so_theo_nhom_hang")
    fig, ax = canvas(HALF)
    for i, r in enumerate(d.itertuples(index=False)):
        c = GRAY if "Gộp" in r[0] else (ACCENT if i == 0 else BLUE)
        ax.plot([r[3], r[4]], [i, i], color=c, lw=3)
        ax.plot(r[2], i, "o", color=c, ms=8)
        ax.text(r[2], i - 0.18, vn(r[2], 3), ha="center", va="bottom", fontweight="bold")
    ax.set_yticks(range(3), [f"{s.replace('Riêng: ', '')}\n{vn(n)} mặt hàng" for s, n in zip(d["Mẫu"], d["n"])])
    ax.set(ylim=(2.5, -0.6), xlim=(0.64, 0.8), xlabel="Độ co giãn và khoảng tin cậy 95%")
    ax.xaxis.set_major_formatter(AutoTicks())
    ax.set_xticks([0.65, 0.7, 0.75, 0.8])
    ax.tick_params(axis="y", length=0)
    save(fig, "he-so-nhom")


def cells(name, m: pd.DataFrame, cmap, vmin, vmax, d=2, size=HALF, strong=0.5) -> None:
    a = m.to_numpy(float)
    fig, ax = canvas(size)
    norm = plt.Normalize(vmin, vmax)
    for (i, j), v in np.ndenumerate(a):
        ax.barh(i, 0.96, left=j + 0.02, height=0.92, color=cmap(norm(v)), lw=0)
        ax.text(j + 0.5, i, vn(v, d), ha="center", va="center", color="#FFFEFE" if abs(v) > strong else INK)
    ax.set_xticks(np.arange(a.shape[1]) + 0.5, m.columns)
    ax.set_yticks(range(a.shape[0]), m.index)
    ax.set(xlim=(0, a.shape[1]), ylim=(a.shape[0] - 0.5, -0.5))
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    save(fig, name)


def pca() -> None:
    d = read("3_23_pca_phuong_sai")
    bars("pca-phuong-sai", d["Thành phần"], d["% phương sai"], [ACCENT] + [BLUE] * 2 + [GRAY] * 5, 0, text=[vn(v, 1) for v in d["% phương sai"]], fs=10)
    cells("pca-he-so", read("3_24_pca_he_so_tai").set_index("Biến"), DIV, -1, 1, strong=0.42)


def nhan_to() -> None:
    d = pd.read_csv(RAW / "fa_parallel.csv")
    fig, ax = canvas(HALF)
    ax.plot(d["i"], d["fa"], "o-", color=ACCENT, lw=2, ms=5)
    ax.plot(d["i"], d["fa_sim"], "o-", color=BLUE, lw=2, ms=5)
    ax.text(1.15, 3.6, "Dữ liệu", color=ACCENT, fontweight="bold")
    ax.text(3, 0.3, "Ngẫu nhiên", color=BLUE, fontweight="bold")
    ax.set(xlabel="Nhân tố", ylabel="Trị riêng", ylim=(-0.2, 4))
    ax.set_xticks(d["i"])
    save(fig, "fa-song-song")
    d = read("3_26_fa_he_so_tai").sort_values("F1", ascending=False)
    rows("fa-he-so", d["Biến"], d["F1"], [ACCENT] * 2 + [BLUE] * 3, 2, room=1.85,
         text=[f"{vn(a, 2)} (giữ {vn(b * 100)}%)" for a, b in zip(d["F1"], d["Communality"])])


def cum() -> None:
    d = read("3_27_chon_k_mat_hang")
    fig, ax = canvas(HALF)
    for c, col, dy, lab in (("Ổn định (ARI bootstrap)", BLUE, 0.07, "Độ ổn định (ARI)"), ("Silhouette", ACCENT, 0.07, "Silhouette")):
        ax.plot(d["k"], d[c], "o-", color=col, lw=2, ms=5)
        ax.text(8.1, d[c].iloc[-1] + dy, lab, color=col, fontweight="bold", ha="right", va="bottom")
        ax.text(4, d[c].iloc[2] - 0.05, vn(d[c].iloc[2], 2), ha="center", va="top", color=col, fontweight="bold")
    ax.axvline(4, color=GRAY, lw=6, zorder=0)
    ax.set(xlabel="Số cụm k", ylim=(0, 1.15), xlim=(1.8, 8.3))
    ax.set_xticks(range(2, 9))
    ax.yaxis.set_major_formatter(AutoTicks())
    save(fig, "cum-k")

    d = read("3_28_ho_so_cum_mat_hang")
    d["% mặt hàng"] = d["Số mặt hàng"] / d["Số mặt hàng"].sum() * 100
    d["% hàng tồn chậm"] = d["Số mặt hàng"] * d["% tồn chậm"]
    d["% hàng tồn chậm"] *= 100 / d["% hàng tồn chậm"].sum()
    keys = ["% mặt hàng", "% doanh thu", "% vốn tồn", "% hàng tồn chậm"]
    fig, ax = canvas(HALF)
    left = np.zeros(4)
    for i, col, ink in ((0, GRAY, INK), (1, NAVY, "#FFFEFE"), (2, LIGHT, INK), (3, ACCENT, "#FFFEFE")):
        v = d.loc[i, keys].to_numpy(float)
        ax.barh(range(4), v, left=left, color=col, height=0.66, label=f"Cụm {i + 1}")
        for j, x in enumerate(v):
            if x >= 4.5:
                ax.text(left[j] + x / 2, j, vn(x), ha="center", va="center", color=ink, fontweight="bold")
        left += v
    ax.set_yticks(range(4), ["Mặt hàng", "Doanh thu", "Vốn tồn", "Hàng tồn chậm"])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    bare(ax, "bottom")
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncols=4, handlelength=1, columnspacing=1)
    save(fig, "cum-ho-so")

    d = pd.read_csv(RAW / "slide_cum_cua_hang.csv")
    fig, ax = canvas(HALF)
    for k, col, size in ((1, BLUE, 12), (2, LIGHT, 12), (3, ACCENT, 34)):
        g = d[d["cluster"] == k]
        ax.scatter(g["cover"], g["change"], s=size, color=col, lw=0)
    ax.axhline(0, color=INK, lw=0.8)
    ax.text(31, 17, "Cụm 3: CH 44, 50, 74", color=ACCENT, fontweight="bold", va="center")
    ax.text(31, 12.2, "Cụm 1: 61 cửa hàng", color=BLUE, fontweight="bold")
    ax.text(215, -2.6, "Cụm 2: 14 cửa hàng", color="#3F7CB0", fontweight="bold", ha="right")
    ax.set(xscale="log", xlim=(30, 220), ylim=(-4, 21), xlabel="Số ngày tồn, thang log", ylabel="Tồn tăng trên bán (%)")
    ax.set_xticks([30, 50, 100, 200])
    ax.xaxis.set_major_formatter(log_ticks())
    ax.minorticks_off()
    save(fig, "cum-cua-hang")

    d = read("3_31_ho_so_cum_cua_hang")
    rows("cum-ton-tang", [f"Cụm {k}\n{n} cửa hàng" for k, n in zip(d["Cụm"], d["Số cửa hàng"])], d["Tồn tăng ròng"] / 1e3, [BLUE, LIGHT, ACCENT],
         text=[f"+{vn(v / 1e3)}" for v in d["Tồn tăng ròng"]])


def phan_lop() -> None:
    d = read("3_33_phan_lop_so_mo_hinh").set_index("Mô hình")
    keys = ["Rừng ngẫu nhiên", "Gradient boosting", "Cây quyết định", "Hồi quy logistic", "Quy tắc: tồn tháng 6 đủ bán từ 180 ngày", "Mốc: tỷ lệ lớp"]
    v = d.loc[keys, "PR-AUC test"]
    rows("phan-lop-pr", [k.replace("Quy tắc: tồn tháng 6 đủ bán từ 180 ngày", "Quy tắc 180 ngày").replace("Mốc: t", "T") for k in keys], v,
         [ACCENT] + [BLUE] * 3 + [NAVY, GRAY], 2)
    d = read("3_35_phan_lop_dac_trung").head(7)
    rows("phan-lop-dac-trung", [s.replace(", nửa đầu năm", "") for s in d["Đặc trưng"]], d["Giảm PR-AUC"], [ACCENT] + [BLUE] * 6, 3)


# ---------------------------------------------------------------- EDA 6. Khuynh hướng, mùa vụ
def stem(name, v, n, title_y, ylim, hot=lambda k: k % 7 == 0) -> None:
    fig, ax = canvas(HALF)
    ci = 1.96 / np.sqrt(n)
    ax.axhspan(-ci, ci, color="#E3EBF2", lw=0)
    ax.bar(range(1, len(v) + 1), v, color=[ACCENT if hot(k) else BLUE for k in range(1, len(v) + 1)], width=0.6)
    ax.axhline(0, color=INK, lw=0.8)
    ax.set(xlabel="Độ trễ (ngày)", ylabel=title_y, ylim=ylim, xlim=(0, len(v) + 1))
    ax.set_xticks(range(7, len(v) + 1, 7))
    ax.yaxis.set_major_formatter(AutoTicks())
    save(fig, name)


def chuoi() -> None:
    d = pd.read_csv(RAW / "slide_acf.csv")
    stem("acf-goc", d["acf"], 364, "ACF", (-0.5, 0.8))
    stem("acf-sai-phan", d["acf_diff"], 363, "ACF", (-0.5, 0.8))
    d = pd.read_csv(RAW / "slide_arima_acf.csv")
    stem("arima-acf", d["resid"], 358, "ACF", (-0.3, 0.3), lambda k: False)
    starts = pd.date_range("2024-01-01", periods=12, freq="MS")
    d = pd.read_csv(RAW / "slide_arima.csv", parse_dates=["date"])
    fig, ax = canvas(HALF)
    ax.axhline(0, color=INK, lw=0.8)
    ax.plot(d["date"], d["z"], color=BLUE, lw=0.8)
    big = d[d["z"].abs() > 3]
    ax.scatter(big["date"], big["z"], s=14, color=ACCENT, lw=0, zorder=3)
    ax.set_xticks(starts, [str(m.month) for m in starts])
    ax.set(xlabel="Tháng năm 2024", ylabel="Phần dư chuẩn hóa", ylim=(-5.2, 5.2))
    ax.set_yticks([-4, -2, 0, 2, 4])
    ax.yaxis.set_major_formatter(AutoTicks())
    save(fig, "arima-phan-du")
    print("phần dư |z| > 3:", [(str(a.date()), round(b, 1)) for a, b in zip(big["date"], big["z"])])
    d = pd.read_csv(RAW / "slide_garch.csv", parse_dates=["date"])
    fig, ax = canvas(WIDE)
    ax.bar(d["date"], d["resid"], width=1.0, color="#B4C0CB")
    ax.plot(d["date"], d["sigma"], color=ACCENT, lw=1.6)
    ax.plot(d["date"], d["const"], color=NAVY, lw=1.6)
    ax.text(pd.Timestamp("2024-01-12"), 83, "Độ lệch chuẩn theo GARCH(1,1)", color=ACCENT, fontweight="bold", va="center")
    ax.text(pd.Timestamp("2024-01-12"), 77, "Phương sai hằng", color=NAVY, fontweight="bold", va="center")
    ax.text(pd.Timestamp("2024-01-12"), 71, "Cột xám: độ lớn phần dư", color="#6F6B67", fontweight="bold", va="center")
    ax.set_xticks(starts, [str(m.month) for m in starts])
    ax.set(xlabel="Tháng năm 2024", ylabel="Điểm log × 100", ylim=(0, 88), xlim=(d["date"].min(), d["date"].max()))
    save(fig, "garch")


# ---------------------------------------------------------------- Câu chuyện dữ liệu, nguồn của dashboard
@lru_cache
def balance() -> pd.DataFrame:
    return pd.read_parquet(PUB / "ton_ky.parquet")


def by_month(table: str) -> pd.Series:
    d = pd.read_parquet(PUB / f"{table}.parquet", columns=["Ngày", "quantity"])
    return d.groupby(pd.to_datetime(d["Ngày"]).dt.month)["quantity"].sum()


def ks_ton_thang() -> None:
    begin = balance()["begin_qty"].sum() / 1e6
    end = by_month("ton_thang") / 1e6
    v = [begin, *end]
    bars("ks-ton-thang", ["Đầu năm", *MONTHS], v, [GRAY] + [ACCENT if i == 8 else BLUE for i in MONTHS], 2, (178, 50), "Cuối tháng, năm 2024", fs=10.5)


def ks_doanh_thu() -> None:
    d = read("4_1_nhap_ban_thang")
    bars("ks-doanh-thu", MONTHS, d["Doanh thu (USD)"] / 1e6, mark(MONTHS, {7, 12}), 0, xlabel="Tháng năm 2024", fs=10.5)
    v = d["Chỉ số mùa vụ"]
    fig, ax = canvas(HALF)
    ax.bar(MONTHS, v - 100, bottom=100, color=mark(MONTHS, {7, 12}), width=0.74)
    ax.axhline(100, color=INK, lw=0.8)
    for x, y in zip(MONTHS, v):
        ax.text(x, y + (1.2 if y > 100 else -1.2), vn(y), ha="center", va="bottom" if y > 100 else "top", fontweight="bold" if x in (7, 12) else "normal")
    ax.set_xticks(MONTHS)
    ax.set(xlabel="Tháng năm 2024", ylim=(68, 146))
    ax.tick_params(axis="x", length=0)
    ax.spines["bottom"].set_visible(False)
    bare(ax, "left")
    save(fig, "ks-mua-vu")


def ks_thac_nuoc() -> None:
    b = balance()
    start, end = b["begin_qty"].sum() / 1e3, b["end_qty"].sum() / 1e3
    diff = (by_month("nhap_thang") - by_month("ban_thang")) / 1e3
    assert abs(start + diff.sum() - end) < 0.01
    fig, ax = canvas((114, 86))
    base = 3900
    ax.bar(0, start - base, bottom=base, color=NAVY, width=0.9)
    level = start
    for m, v in diff.items():
        ax.bar(m, abs(v), bottom=min(level, level + v), color=ACCENT if m == 8 else LIGHT if v > 0 else GRAY, width=0.76)
        ax.plot([m - 0.62, m - 0.38], [level, level], color=INK, lw=0.6)
        level += v
        up = v > 0
        ax.text(m, level + (12 if up else -12), ("+" if up else "") + vn(v), ha="center", va="bottom" if up else "top", fontsize=9.5,
                fontweight="bold" if m == 8 else "normal", color=ACCENT if m == 8 else INK)
    ax.plot([12.38, 12.62], [level, level], color=INK, lw=0.6)
    ax.bar(13, end - base, bottom=base, color=NAVY, width=0.9)
    ax.set_xticks(range(14), [f"Đầu\n{vn(start)}", *MONTHS, f"Cuối\n{vn(end)}"])
    ax.set(ylim=(base, 5420), xlabel="Tháng năm 2024")
    ax.tick_params(axis="x", length=0)
    bare(ax, "left")
    save(fig, "ks-thac-nuoc")


def ks_cua_hang() -> None:
    code = pd.read_parquet(PUB / "cua_hang.parquet").set_index("store_key")["Số cửa hàng"]       # khóa kho khác mã cửa hàng
    b = balance().groupby("store_key")[["begin_qty", "end_qty"]].sum()
    v = ((b["end_qty"] - b["begin_qty"]) / 1e3).sort_values(ascending=False)
    top = v.head(6)
    rows("ks-cua-hang", [f"CH {code[k]}" for k in top.index], top, [ACCENT] * 3 + [BLUE] * 3, text=[f"+{vn(x)}" for x in top])
    r, s = (pd.read_parquet(PUB / f"{t}.parquet", columns=["Ngày", "store_key", "quantity"]) for t in ("nhap_thang", "ban_thang"))
    r, s = (d[pd.to_datetime(d["Ngày"]).dt.month == 8].groupby("store_key")["quantity"].sum() for d in (r, s))
    d = (r.sub(s, fill_value=0) / 1e3).sort_values(ascending=False)
    rest = d.iloc[3:].sum()
    rows("ks-thang-8", [*(f"CH {code[k]}" for k in d.index[:3]), f"{len(d) - 3} cửa hàng còn lại"], [*d.iloc[:3], rest], [ACCENT, BLUE, BLUE, GRAY],
         text=[f"{vn(x)} ({vn(x / d.sum() * 100)}%)" for x in [*d.iloc[:3], rest]], room=1.42)


def ks_vuot_ban() -> None:
    b = balance().groupby("product_key")[["sold_qty", "end_qty", "end_value"]].sum().reset_index()
    p = pd.read_parquet(PUB / "mat_hang.parquet")
    b = b.merge(p[["product_key", "segment_key", "Dải giá", "Thứ tự giá"]], on="product_key")
    seg = pd.read_parquet(PUB / "phan_khuc.parquet")
    b = b.merge(seg, on="segment_key")
    over = b[(b["end_qty"] > 0) & (b["end_qty"] > b["sold_qty"])]
    abc = next(c for c in seg.columns if "ABC" in c or "Hạng" in c)
    g = over.groupby(abc).agg(v=("end_value", "sum"), n=("end_value", "size")).sort_values("v", ascending=False)
    print(g, over["end_value"].sum(), len(over))
    rows("ks-vuot-abc", [str(k) if "Hạng" in str(k) or "ưa" in str(k) else f"Hạng {k}" for k in g.index], g["v"] / 1e6, [ACCENT] + [BLUE] * (len(g) - 1),
         text=[f"{vn(a / 1e6, 2)} ({vn(n)} mặt hàng)" for a, n in zip(g["v"], g["n"])], room=1.95)
    g = over.groupby(["Thứ tự giá", "Dải giá"]).agg(v=("end_value", "sum"), n=("end_value", "size")).sort_index(ascending=False)
    rows("ks-vuot-gia", [k[1] for k in g.index], g["v"] / 1e6, [ACCENT] + [BLUE] * (len(g) - 1),
         text=[f"{vn(a / 1e6, 2)} ({vn(n)} mặt hàng)" for a, n in zip(g["v"], g["n"])], room=2.75)


def ks_mua_hang() -> None:
    d = invoices().merge(pd.read_parquet(PUB / "nha_cung_cap.parquet"), on="vendor_key")
    name = {"DIAGEO": "Diageo", "MARTIGNETTI": "Martignetti", "PERNOD": "Pernod Ricard", "JIM": "Jim Beam", "BACARDI": "Bacardi",
            "CONSTELLATION": "Constellation", "GALLO": "E&J Gallo", "BROWN": "Brown-Forman", "ULTRA": "Ultra Beverage", "WALKER": "M S Walker"}
    g = d.groupby("Nhà cung cấp")["amount"].sum().nlargest(8) / 1e6
    total = d["amount"].sum() / 1e6
    lab = [next(v for k, v in name.items() if k in s.upper()) for s in g.index]
    rows("ks-ncc", lab, g, [ACCENT] + [BLUE] * 7, text=[f"{vn(v, 1)} ({vn(v / total * 100, 1)}%)" for v in g], room=1.38)

    g = d.groupby(["Thứ tự cỡ đơn", "Cỡ đơn"])["amount"].agg(["size", "sum"])
    a, b = g["size"] / g["size"].sum() * 100, g["sum"] / g["sum"].sum() * 100
    fig, ax = canvas(HALF)
    y = np.arange(4)
    for off, v, col, lab in ((-0.2, a, GRAY, "% số đơn"), (0.2, b, ACCENT, "% tiền hàng")):
        ax.barh(y + off, v, 0.38, color=col, label=lab)
        for i, x in enumerate(v):
            ax.text(x + 1, i + off, vn(x, 1), va="center", fontweight="bold" if col == ACCENT and i == 3 else "normal")
    ax.set_yticks(y, [k[1].replace(" USD", "") for k in g.index])
    ax.invert_yaxis()
    ax.set_xlim(0, 92)
    ax.tick_params(axis="y", length=0)
    bare(ax, "bottom")
    fig.legend(*ax.get_legend_handles_labels(), loc="outside upper right", ncols=2, handlelength=1, borderpad=0)
    save(fig, "ks-co-don")

    g = d.groupby("days_receipt").size()
    bars("ks-nhan-hang", g.index, g, [ACCENT if k > 12 else BLUE for k in g.index], xlabel="Số ngày từ đặt hàng đến nhận đủ", fs=9.5)


def ks_chi_phi() -> None:
    d = invoices()
    start = pd.to_datetime(d["Ngày hóa đơn"])
    paid = start + pd.to_timedelta(d["days_pay"], unit="D")
    ends = pd.date_range("2024-01-31", periods=12, freq="ME")
    v = [d.loc[(start <= e) & (paid > e), "amount"].sum() / 1e6 for e in ends]
    bars("ks-cong-no", MONTHS, v, mark(MONTHS, {8}), 0, xlabel="Cuối tháng, năm 2024", fs=10)
    print("công nợ", [round(x, 2) for x in v])
    g = d.groupby("month")[["freight", "amount"]].sum()
    g = g[g["amount"] > 0]
    r = g["freight"] / g["amount"] * 1000
    print("cước/1000", r.round(2).to_dict(), d["month"].value_counts().sort_index().to_dict())
    high = d[d["freight"] / d["amount"] * 1000 > 10]
    n = high.groupby("month").size().reindex(MONTHS, fill_value=0)
    print("PO cước cao", n.to_dict(), high["freight"].sum(), high["amount"].sum())
    bars("ks-cuoc", r.index, r, [ACCENT if k == r.idxmax() else BLUE for k in r.index], 1, xlabel="Tháng hóa đơn, năm 2024", fs=10)


def po_thang() -> None:
    po_theo_thang()
    to_tex("po-theo-thang")


CHARTS = {"po": (po_thang, po_tien_hang, po_tieu_chi, po_diem_gay), "thu": (nhan_thu,), "dt": (hop_abc, nhom_eps, ton_cham, cua_hang_80),
          "tq": (tuong_quan_rieng,), "mh": (phan_du, he_so, he_so_nhom, pca, nhan_to, cum, phan_lop), "ch": (chuoi,),
          "ks": (ks_ton_thang, ks_doanh_thu, ks_thac_nuoc, ks_cua_hang, ks_vuot_ban, ks_mua_hang, ks_chi_phi)}

if __name__ == "__main__":
    use_style()
    plt.rcParams.update({"font.size": 10.5, "axes.titlesize": 11, "axes.labelsize": 10.5, "xtick.labelsize": 10.5, "ytick.labelsize": 10.5,
                         "legend.fontsize": 10.5, "axes.linewidth": 0.8, "axes.edgecolor": "#7A8794", "xtick.color": INK, "ytick.color": INK})
    made = []
    base_save = save

    def save(fig, name):                                    # noqa: F811
        base_save(fig, name)
        to_tex(name)
        made.append(name)

    for key in sys.argv[1:] or CHARTS:
        for draw in CHARTS[key]:
            draw()
    print(len(made), *made)
