"""Native frame and store coordinates from the 1440 × 900 OLAP reference."""
from build_powerbi import F, FP, M, MT, color, props, ref, slicer, textbox

NAV, PANEL, GOLD, INK = "#102F2D", "#173E3B", "#E9A729", "#15232B"
PALETTE = ["#267DE1", "#FA702D", "#00B79A", "#F5A500", "#E23E3E", "#103F7F"]
ROWS = [
    [3, 26, 29, 81], [62, 12, 4, 31, 39, 37], [78, 64, 56, 14, 11, 44, 46],
    [42, 71, 23, 10, 74, 7, 58, 18], [47, 48, 68, 50, 66, 49, 25, 8, 5],
    [35, 72, 33, 67, 76, 38, 41, 79, 20, 36], [13, 21, 1, 73, 34, 55, 61, 77, 45],
    [40, 27, 69, 60, 15, 9, 19, 65], [57, 6, 2, 32, 59, 75, 28],
    [63, 53, 51, 54, 22, 24], [43, 17, 70, 30, 16, 52]
]


def map_measures():
    points = {n: (2 * x + 11 - len(row), 11 - y)
              for y, row in enumerate(ROWS) for x, n in enumerate(row)}
    assert len(points) == 80
    for axis, title in enumerate(["Vị trí ngang", "Vị trí dọc"]):
        pairs = ", ".join(f"{n}, {pos[axis]}" for n, pos in points.items())
        yield ("Bản đồ", title, f"SWITCH(SELECTEDVALUE('Cửa hàng'[Mã cửa hàng]), {pairs})", "0")


def store_map(p):
    textbox(p, 252, 54, 470, 50, [("Bản đồ 80 cửa hàng   ·   Vị trí minh họa", 11, INK, True)], "#FFFFFF")
    slicer(p, 722, 54, 226, 50, F("c", "Chọn chỉ số", "Chọn chỉ số"), "Chỉ số",
           single=True, default=[ref(MT, "Doanh thu")])["visual"]["objects"]["header"] = props(show=False)
    p.add("scatterChart", 252, 104, 696, 780, query={
        "Category": [F("c", "Cửa hàng", "Cửa hàng")],
        "X": [M("Vị trí ngang")], "Y": [M("Vị trí dọc")],
        "Size": FP("Chọn chỉ số", ["Doanh thu"]),
        "Tooltips": [F("c", "Cửa hàng", "Thành phố"), M("SL bán")]},
        objects={"categoryAxis": props(show=False, start=0, end=20),
                 "valueAxis": props(show=False, start=0, end=12),
                 "categoryLabels": props(show=True, fontSize=9, color=color(INK)),
                 "dataPoint": props(defaultColor=color(PALETTE[0])),
                 "legend": props(show=False)}, vco={"title": props(show=False)})


def frame(page, pages):
    i = pages.index(page)
    if i == 4:
        page.title = "Bản đồ cửa hàng"
    textbox(page, 0, 0, 236, 900, [(" ", 8, NAV, False)], NAV)
    textbox(page, 16, 12, 208, 52, [("Vendor Performance", 13, "#FFFFFF", True),
                                   ("Chuỗi bán lẻ rượu · 2024", 10, "#9BC9C5", False)], NAV)
    textbox(page, 12, 69, 212, 52, [("Ưu tiên NCC nào, xử lý NCC nào?", 10, "#FFFFFF", True)], PANEL)
    def style(key, **values):
        return dict(props(**values)[0], selector={"id": key})
    page.add("pageNavigator", 12, 132, 212, 257, objects={
        "layout": props(orientation=1),
        "text": [style("default", fontSize=11, fontColor=color("#EDF7F6"), bold=True),
                 style("selected", fontSize=11, fontColor=color(NAV), bold=True)],
        "fill": [style("default", show=True, fillColor=color(NAV)),
                 style("selected", show=True, fillColor=color(GOLD))],
        "outline": [style(k, show=False) for k in ("default", "selected")],
        "pages": props(showHiddenPages=False, showTooltipPages=True)},
        vco={k: props(show=False) for k in ("background", "border", "title")})
    detail = [("Bộ dashboard                     5", 11, GOLD, True),
              (" ", 6, PANEL, False)]
    labels = ["Thống kê", "Dòng thời gian", "OLAP", "Vận hành", "Địa lý"]
    for j, label in enumerate(labels):
        detail.append((f"{j+1:02}    {label}", 10, GOLD if i == j else "#B6DAD7", i == j))
    detail += [(" ", 6, PANEL, False), ("5 trang   ·   4 bộ lọc chung", 10, "#FFFFFF", True)]
    textbox(page, 12, 402, 212, 187, detail, PANEL)
    textbox(page, 16, 788, 205, 90, [("Giao diện    View › Themes", 9, "#A4CAC7", False),
                                    ("Xuất dữ liệu    ⋯ › Export data", 9, "#A4CAC7", False),
                                    ("Đi tới trang    Ctrl + nhấp", 9, "#A4CAC7", False)], NAV)
    textbox(page, 252, 6, 272, 46, [(page.title, 16, INK, True)])
    for x, w, table, name in [(531, 222, "Lịch", "Quý"), (766, 181, "Sản phẩm", "Nhóm hàng"),
                              (960, 169, "Nhà cung cấp", "Nhóm NCC"), (1142, 282, "Nhà cung cấp", "Nhà cung cấp")]:
        v = slicer(page, x, 5, w, 44, F("c", table, name), name)["visual"]
        v["syncGroup"] = {"groupName": name, "fieldChanges": True, "filterChanges": True}
        v["objects"]["header"] = props(show=True, text=name, textSize=8, fontColor=color(INK))
        v["visualContainerObjects"]["padding"] = props(top=0, bottom=0, left=4, right=4)
    if i == 4:
        store_map(page)
