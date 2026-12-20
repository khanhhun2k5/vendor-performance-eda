"""Sinh TikZ theo tọa độ PDF gốc, với ô bản đồ nhiệt từ CSV EDA.

Chạy python Slides/Templates/bieu-do/tao_tikz.py. XeLaTeX chỉ cần các tệp .tex.
"""
from pathlib import Path
import math

import pandas as pd
import pymupdf

OUT = Path(__file__).resolve().parent
TABLE = OUT.parents[2] / "report/table"
CHARTS = """can-doi-ton co-cau-abc cua-hang-50 hoi-quy-cua-hang nhap-tru-ban
nhap-va-ban pareto-mat-hang pareto-ncc phan-loai ton-tang-cua-hang""".split()
MAPS = {
    "tuong-quan": ("3_5_tuong_quan_fact", 1),
    "dim-dim": ("3_8_dim_dim", 1),
    "dim-fact-mat-hang": ("3_6_dim_fact_mat_hang", .7),
    "dim-fact-ngay": ("3_7_dim_fact_ngay", .7),
    "thu-va-thang": ("4_3_doanh_thu_thu_thang", 2.6),
}
# InfoCepts, Guide to becoming a Data Storyteller, trang PDF 14.
SEQ = "BDDBF4 91C8ED 6CA3D0 5082A8 27517C 0D2E52 000000".split()
DIV = "6C0000 C32010 FD6E1B DECDC6 749ED7 28517C 000615".split()
INK = {"27517D":"guideBlue", "CC4802":"guideOrange", "0D2F52":"guideDark",
       "6DA4D0":"storySky", "B3AFAB":"guideGray", "7A8794":"storyAxis",
       "1A1A1A":"black", "000000":"black", "FFFFFF":"white"}


def point(p):
    return f"({p[0]:.3f},{p[1]:.3f})"


def path(shape):
    opts = []
    for key, mode in (("fill","fill"),("color","draw")):
        if shape[key]:
            rgb = "".join(f"{round(v*255):02X}" for v in shape[key])
            opts.append(mode+"="+INK[rgb])
    if shape["color"]:
        opts.append(f"line width={shape['width']:.3f}bp")
    items = shape["items"]
    if len(items)==8 and all(i[0]=="c" for i in items):
        box = shape["rect"]
        assert abs(box.width-box.height)<.01
        geom = point((box.tl+box.br)/2) + f" circle[radius={box.width/2:.3f}bp]"
    else:
        geom = ""
        last = None
        for kind, start, *tail in items:
            if kind == "re":
                geom += point(start.tl)+" rectangle "+point(start.br)
            else:
                if start != last:
                    geom += point(start)
                if kind == "l":
                    geom += " -- "+point(tail[0])
                elif kind == "c":
                    geom += " .. controls "+point(tail[0])+" and "+point(tail[1])+" .. "+point(tail[2])
                else:
                    raise ValueError(kind)
                last = tail[-1]
    return r"\path["+",".join(opts)+"] "+geom+";"


def cells(name, rect, labels):
    filename, vmax = MAPS[name]
    table = pd.read_csv(TABLE/(filename+".csv"), index_col=0)
    if name=="tuong-quan":
        table = table.drop(index="Biên đơn vị", columns="Biên đơn vị")
    lower = name in ("dim-dim","tuong-quan")
    if lower:
        table = table.iloc[1:,:-1]
    palette = DIV if name=="tuong-quan" else SEQ
    draws = [rf"\definecolor{{scale{k}}}{{HTML}}{{{color}}}" for k,color in enumerate(palette)]
    dx, dy = rect.width/table.shape[1], rect.height/table.shape[0]
    digits = 1 if name=="thu-va-thang" else 2
    for i, row in enumerate(table.to_numpy(float)):
        for j, val in enumerate(row):
            if (lower and i<j) or not math.isfinite(val):
                continue
            x, y = rect.x0+j*dx, rect.y0+i*dy
            ratio = (val+1)/2 if palette is DIV else val/vmax
            z = max(0,min(6,ratio*6))
            k = min(5,int(z))
            mix = f"scale{k}!{100*(1+k-z):.3f}!scale{k+1}"
            draws.append(r"\fill["+mix+"] "+point((x,y))+" rectangle "+point((x+dx,y+dy))+";")
            label = min(labels, key=lambda s: math.dist(((s['bbox'][0]+s['bbox'][2])/2,s['origin'][1]),(x+dx/2,y+dy/2)))
            expected = f"{val:.{digits}f}".replace(".",",").replace("-","−")
            assert label["text"]==expected,(name,i,j,expected,label["text"])
            # Chọn chữ đen/trắng có tỷ lệ tương phản cao hơn cho mỗi ô.
            a, b = bytes.fromhex(palette[k]), bytes.fromhex(palette[k+1])
            rgb = [(u+(v-u)*(z-k))/255 for u,v in zip(a,b)]
            linear = [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
            luminance = sum(w*v for w,v in zip((.2126,.7152,.0722),linear))
            label["color"] = 0xFFFFFF if luminance<.179 else 0
    return draws


def chart(name):
    doc = pymupdf.open(OUT/(name+".pdf"))
    page = doc[0]
    shapes = page.get_drawings()
    labels = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines",[]):
            for s in line["spans"]:
                if s["text"].strip():
                    s["angle"] = {(1.,0.):0, (0.,-1.):90}[line["dir"]]
                    labels.append(s)
    lines = [r"\begin{tikzpicture}[x=1bp,y=-1bp,inner sep=0pt,outer sep=0pt]",
             r"\definecolor{storySky}{HTML}{6CA3D0}",r"\definecolor{storyAxis}{HTML}{5082A8}",
             r"\path[use as bounding box] (0,0) rectangle "+point(page.rect.br)+";",
             r"\clip (0,0) rectangle "+point(page.rect.br)+";"]
    if name in MAPS:
        lines.extend(cells(name, shapes[1]["rect"],labels))
    for shape in shapes:
        if shape["fill"] != (1.,1.,1.):
            lines.append(path(shape))
    for s in labels:
        txt = s["text"].replace("&",r"\&").replace("%",r"\%").replace("≥",r"$\geq$").replace("−",r"$-$")
        font = r"\sffamily"+(r"\bfseries" if "Bold" in s["font"] else r"\mdseries")
        font += rf"\fontsize{{{s['size']:.2f}bp}}{{12bp}}\selectfont"
        color = INK[f"{s['color']:06X}"]
        lines.append(rf"\node[anchor=base west,rotate={s['angle']},text={color},font={{{font}}}] at {point(s['origin'])} {{{txt}}};")
    lines.append(r"\end{tikzpicture}%")
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    for stem in [*CHARTS,*MAPS]:
        (OUT/(stem+".tex")).write_text(chart(stem),encoding="utf-8")

