"""Tạo font icon nét mảnh cho slide từ gói UIcons (kiểu thin rounded) của Flaticon.

Chuẩn bị: ``npm pack @flaticon/flaticon-uicons`` rồi giải nén. Cách chạy:
    python icon/tao_font_icon.py <đường dẫn tới thư mục package/css>
Thêm icon: tra tên ở https://www.flaticon.com/uicons, ghi vào NAMES rồi chạy lại.
"""
import re
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

NAMES = """
house-chimney diagram-project database chart-histogram land-layers computer bulb puzzle-piece rectangle-list
route sitemap table-layout bullseye tags exchange network search-alt chart-mixed chart-line-up chart-scatter
chart-waterfall chart-pie-alt chart-simple layer-plus gears cubes cube table tachometer speedometer-kpi truck-moving
warehouse-alt clipboard-list-check filter globe-alt boxes water arrow-up-right-from-square store-alt calendar-days
comment-dots badge-check triangle-warning process balance-scale-left box-open file-chart-line network-analytic chart-connected
""".split()

css = Path(sys.argv[1])
here = Path(__file__).parent
code = dict(re.findall(r'\.fi-tr-([\w-]+):+before\s*\{\s*content:\s*"\\([0-9a-f]+)"',
                       (css / "thin/rounded.css").read_text(encoding="utf-8")))
if missing := [n for n in NAMES if n not in code]:
    raise SystemExit(f"Không có trong UIcons: {missing}")

font = TTFont(next(css.glob("uicons-thin-rounded-*.woff")))
cut = subset.Subsetter(subset.Options(notdef_outline=True))
cut.populate(unicodes=[int(code[n], 16) for n in NAMES])
cut.subset(font)
font.flavor = None
font.save(here / "flaticon-thin.ttf")
lines = [rf'\expandafter\def\csname fi@{n}\endcsname{{\char"{code[n].upper()} }}' for n in NAMES]
(here / "flaticon-thin.tex").write_text(
    "% Sinh từ tao_font_icon.py. Icon: UIcons by Flaticon, https://www.flaticon.com/uicons\n" + "\n".join(lines) + "\n",
    encoding="utf-8")
