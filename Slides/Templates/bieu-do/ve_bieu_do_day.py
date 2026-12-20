"""Sinh năm hình LaTeX dùng TikZ và toán tử vector của XeLaTeX.

Các biểu đồ R lưu nhãn bằng đường viền glyph. Giữ nguyên đường viền và
khung cắt. Hai đồ thị QQ và đồ thị phân tán vẽ từng điểm từ sku_slide.csv.
"""
from pathlib import Path
import re

import numpy as np
import pandas as pd
import pymupdf
from scipy import stats

DIR = Path(__file__).resolve().parent
SKU = DIR.parents[2] / "data/interim/eda/sku_slide.csv"
PALETTE = {
    "27517D": "27517C", "CC4802": "CC4702", "0D2F52": "0D2E52",
    "6DA4D0": "6CA3D0", "7A8794": "5082A8", "7A7672": "5082A8",
}


def rgb(code):
    return " ".join(f"{v/255:.6f}" for v in bytes.fromhex(code))


def recolor(m):
    code = bytes(round(255*float(v)) for v in m[1].split()).hex().upper()
    return rgb(PALETTE[code]) + " " + m[2] if code in PALETTE else m[0]


def vector(cmd):
    return "\\special{pdf:content q\n" + cmd.strip() + "\nQ}%\n"


def r_chart(page):
    # Chỉ có các đường vẽ, không có ảnh, font hoặc tham chiếu ngoài.
    cmd = page.read_contents().decode("ascii")
    cmd = re.sub(r"([\d.]+ [\d.]+ [\d.]+) (rg|RG)", recolor, cmd)
    assert set(re.findall(r"/\w+", cmd)) <= {"/a0", "/a1"}
    for i, alpha in enumerate(("1", "0.25098")):
        cmd = cmd.replace(f"/a{i} gs", f"/pgf@CA{alpha} gs /pgf@ca{alpha} gs")
    return (r"\pgfsetstrokeopacity{0.25098}\pgfsetfillopacity{0.25098}"
            r"\pgfsetstrokeopacity{1}\pgfsetfillopacity{1}%" + "\n" + vector(cmd))


def positions(v, a, b, x0, x1):
    return x0 + ((v-a)/(b-a))*(x1-x0)


def points(x, y, size, color, opacity=1):
    # Đoạn có hai đầu tròn trùng nhau là một điểm tròn.
    cmd = [f"1 J {size**0.5:.4f} w {rgb(color)} RG"]
    for i, (a, b) in enumerate(zip(x, y, strict=True)):
        cmd.append(f"{a:.3f} {b:.3f} m {a:.3f} {b:.3f} l")
        if i % 32 == 31 or opacity < 1:
            cmd.append("S")
    cmd.append("S")
    return "\\pgfsetstrokeopacity{" + str(opacity) + "}%\n" + vector("\n".join(cmd)) + "\\pgfsetstrokeopacity{1}%\n"


def sku_chart(page, stem, data):
    h = page.rect.height
    paths = page.get_drawings()
    box = paths[1]["rect"]
    left, bottom = box.x0, h-box.y1
    right, top = box.x1, h-box.y0
    data = data[data.sold > 0]
    tex = ""
    if stem.startswith("qq"):
        v = data.sold/1000 if stem == "qq-goc" else np.log10(data.sold)
        (x, y), (a, b, _) = stats.probplot(v)
        lo, hi = min(y.min(), a*x.min()+b), max(y.max(), a*x.max()+b)
        pad = (hi-lo)*.05
        xp = positions(x, x.min(), x.max(), left+box.width/22, right-box.width/22)
        yp = positions(y, lo-pad, hi+pad, bottom, top)
        tex += points(xp, yp, 5, "27517C")
    else:
        data = data[data.end_qty > 0]
        for slow, color in ((False, "27517C"), (True, "CC4702")):
            d = data[data.slow == slow]
            xp = positions(np.log(d.daily_sold), np.log(.002), np.log(1500), left, right)
            yp = positions(np.log(d.end_qty), np.log(.8), np.log(4e4), bottom, top)
            tex += points(xp, yp, 3, color, 0.4)

    for path in paths[2:]:
        r = path["rect"]
        if path["type"] == "f":
            color = "guideBlue" if path["fill"][0] < .5 else "guideOrange"
            tex += rf"\fill[{color}] ({(r.x0+r.x1)/2:.3f},{h-(r.y0+r.y1)/2:.3f}) circle[radius={r.width/2:.3f}bp];" + "\n"
            continue
        color = "guideOrange" if path["color"][0] > .6 else ("guideBlue" if path["color"][0] > .4 else "black")
        for typ, a, b in path["items"]:
            assert typ == "l"
            line = rf"\draw[{color},line width={path['width']:.3f}bp] ({a.x:.3f},{h-a.y:.3f}) -- ({b.x:.3f},{h-b.y:.3f});"
            if a.y < box.y0 or b.y < box.y0 or max(a.y,b.y) > box.y1+4:
                line = rf"\begin{{scope}}\clip ({left:.3f},{bottom:.3f}) rectangle ({right:.3f},{top:.3f});" + line + r"\end{scope}"
            tex += line + "\n"
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for s in line["spans"]:
                x, y = s["origin"]
                rot = 90 if line["dir"][1] else 0
                weight = r"\bfseries " if "Bold" in s["font"] else ""
                label = s["text"]
                tex += rf"\node[anchor=base west,rotate={rot},font=\sffamily\fontsize{{{s['size']}bp}}{{12bp}}\selectfont{weight}] at ({x:.3f},{h-y:.3f}) {{{label}}};" + "\n"
    return tex


def main():
    data = pd.read_csv(SKU)
    for stem in ("qq-goc", "qq-log", "phan-tan-mat-hang", "phan-bo", "stl"):
        page = pymupdf.open(DIR / f"{stem}.pdf")[0]
        w, h = page.rect.width, page.rect.height
        body = sku_chart(page, stem, data) if page.get_images() else r_chart(page)
        tex = (r"\begin{tikzpicture}[x=1bp,y=1bp,inner sep=0pt,outer sep=0pt]" + "\n"
               + rf"\path[use as bounding box] (0,0) rectangle ({w:.4f},{h:.4f});" + "\n"
               + "\\begin{pgfinterruptboundingbox}\n" + body
               + "\\end{pgfinterruptboundingbox}\n\\end{tikzpicture}%\n")
        (DIR / f"{stem}.tex").write_text(tex, encoding="utf8")


if __name__ == "__main__":
    main()

