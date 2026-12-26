"""Nội dung từng trang của báo cáo. Bố cục theo Guide to becoming a Data Storyteller, mục Dashboard Anatomy (tr. 10 và 11)."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from .measures import BLUE, GOLD, INK, ORANGE, SKY
from .pbir import (
    EACH,
    MUTED,
    NAVY,
    WHITE,
    Page,
    at_least_one,
    bookmark,
    button,
    card,
    categorical,
    color,
    gradient,
    group,
    icon,
    kpi,
    label,
    link,
    lit,
    panel,
    props,
    query_ref,
    ref,
    rich,
    slicer,
    top_n,
    uid,
    visual,
)

COMPANY = "Bibitor, LLC"
RAIL, HEADER, LEFT, WIDTH, GAP = 48, 44, 60, 1208, 10
LIGHT_BLUE, HEAT = "#EAF3FB", "#6DA4D0"
RAIL_COLOR = "#12263A"

# khóa, tên, biểu tượng, loại, câu hỏi, người dùng
DASHBOARDS = [
    ("d1", "Thu mua và nhà cung cấp", "shopping-cart", "Vận hành, cảnh báo", "Mua của ai, đơn nào nhận chậm?", "Thu mua"),
    ("d2", "Cước nhập hàng và công nợ AP", "receipt-dollar", "Vận hành, tài chính", "Cước nào bất thường, còn nợ bao nhiêu?", "Kế toán"),
    ("d3", "Quản trị tồn kho", "packages", "Phân tích tồn kho", "Hàng dư nằm ở cửa hàng và mặt hàng nào?", "Quản lý cửa hàng"),
    ("d4", "Sức bán và biên lợi nhuận", "chart-line", "Dòng thời gian, OLAP", "Bán được khi nào, ở đâu, mặt hàng nào?", "Ban giám đốc"),
]
PLACES = [("Thành phố", "Cửa hàng.Thành phố"), ("Cửa hàng", "Cửa hàng.Cửa hàng")]
SEGMENTS = [("Nhóm hàng", "Phân khúc.Nhóm hàng"), ("Hạng ABC", "Phân khúc.Hạng ABC")]
TIMES = [("Quý", "Lịch.Quý"), ("Tháng", "Lịch.Tháng")]
YEAR_2024 = ("Lịch.Năm", ["2024L"])
PAGES = {k: uid("page", k) for k in [*(d[0] for d in DASHBOARDS), "trang_chu", "huong_dan", "phim_tat", "ct_cua_hang", "ct_ncc", "tt_thang"]}


# ---------------------------------------------------------------- định dạng dùng chung
def axis(**kw) -> list[dict]:
    return [props(**({"show": True, "showAxisTitle": False, "labelColor": color(MUTED), "fontSize": 9.0} | kw))]


def value_axis(**kw) -> list[dict]:
    """Trục số bắt đầu từ 0; ``start=None`` để Power BI tự chọn khoảng."""
    values = {"start": 0.0, "gridlineColor": color("#E3E8ED"), "labelDisplayUnits": 1.0} | kw
    return axis(**{k: v for k, v in values.items() if v is not None})


def labels(**kw) -> list[dict]:
    return [props(**({"show": True, "color": color(INK), "fontSize": 9.0, "labelDisplayUnits": 1.0} | kw))]


LEGEND = [props(show=True, position="Top", showTitle=False, fontSize=9.0, labelColor=color(INK))]
NO_AXIS = [props(show=False, showAxisTitle=False)]      # không ép gốc 0, để cột âm còn chỗ hiện


def fill(name: str) -> list[dict]:
    """Một màu cho cả biểu đồ, hoặc màu theo measure (định dạng có điều kiện)."""
    return [props(None if name.startswith("#") else EACH, **({"defaultColor": color(name)} if name.startswith("#") else {"fill": color(name)}))]


def series(**colors: str) -> list[dict]:
    """Màu cố định cho từng measure."""
    return [props({"metadata": query_ref(name)}, fill=color(c)) for name, c in colors.items()]


def by_value(column: str, colors: dict[str, str]) -> list[dict]:
    """Màu cố định cho từng giá trị của một cột, để lọc không làm đổi màu."""
    return [props({"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": ref(column), "Right": {"Literal": {"Value": f"'{v}'"}}}}}]}, fill=color(c))
            for v, c in colors.items()]


def cell(measure: str, **kw) -> dict:
    return props(EACH | {"metadata": query_ref(measure)}, **kw)


TABLE_STYLE = {
    "grid": [props(gridHorizontal=True, gridHorizontalColor=color("#E3E8ED"), gridVertical=False, rowPadding=2.0, outlineColor=color("#C9D1D9"), textSize=9.0)],
    "columnHeaders": [props(fontColor=color(NAVY), backColor=color(WHITE), fontSize=9.0, bold=True, wordWrap=True, columnAdjustment="growToFit")],
}


def table_objects(*cells: dict, total: bool = False, wrap: bool = False, bars: dict[str, str] | None = None) -> dict:
    out = TABLE_STYLE | {"values": [props(fontColorPrimary=color(INK), fontColorSecondary=color(INK), backColorPrimary=color(WHITE), backColorSecondary=color(WHITE), wordWrap=wrap), *cells],
                         "total": [props(totals=total)]}
    if bars:
        out["columnFormatting"] = [props({"metadata": query_ref(m)}, dataBars={
            "positiveColor": color(c), "negativeColor": color(ORANGE), "axisColor": color("#C9D1D9"), "reverseDirection": lit(False),
            "hideText": lit(False)}) for m, c in bars.items()]
    return out


# ---------------------------------------------------------------- khung trang
def frame(page: Page, icon_key: str = "") -> None:
    """Đầu trang một dòng, thanh điều hướng trái và chân trang."""
    page.add("header", (0, 0, 1280, HEADER), panel(NAVY))
    page.add("logo", (10, 7, 30, 30), icon("logo", link("PageNavigation", PAGES["trang_chu"], "Về trang chủ"), f"Logo {COMPANY}"))
    page.add("company", (46, 9, 120, 28), label(COMPANY, 12, WHITE, True))
    page.add("title", (176, 9, 560, 28), label(page.title, 12, "#CFE3F5"))
    page.add("date", (880, 6, 210, 24), label("Nhãn kỳ dữ liệu", 10.0, WHITE, align="right"))
    page.add("currency", (1104, 10, 166, 24), label("Đơn vị tiền: USD", 10, WHITE, align="right"))
    page.add("rail", (0, HEADER, RAIL, 720 - HEADER), panel(RAIL_COLOR))
    page.add("footer_filter", (LEFT, 698, 420, 18), label("Nhãn bộ lọc", 8.0, MUTED))
    page.add("footer", (LEFT + 420, 698, WIDTH - 420, 18), label("Nhãn cập nhật", 8.0, MUTED, align="right"))

    spots = [("trang_chu", "home", "Trang chủ")] + [(d[0], d[2], d[1]) for d in DASHBOARDS]
    y = HEADER + 60
    for key, name, tip in spots:
        if key == page.key or key == icon_key:
            page.add(f"active_{key}", (0, y - 8, RAIL, 40), panel(BLUE))
        page.add(f"nav_{key}", (12, y, 24, 24), icon(name, link("PageNavigation", PAGES[key], tip), tip))
        y += 48
    for key, name, tip, y in (("huong_dan", "book-2", "Readme: cách đọc và định nghĩa chỉ số", 632), ("phim_tat", "keyboard", "Phím tắt", 676)):
        if key == page.key:
            page.add(f"active_{key}", (0, y - 8, RAIL, 40), panel(BLUE))
        page.add(f"nav_{key}", (12, y, 24, 24), icon(name, link("PageNavigation", PAGES[key], tip), tip))


def view_bookmarks(page: Page, views: list[tuple[str, str]]) -> dict[str, dict]:
    """Mỗi góc nhìn một bookmark: hiện nhóm của mình, ẩn các nhóm còn lại."""
    return {key: bookmark(page, f"view_{key}", f"{page.title}, {title}", {uid(page.key, f"view_{k}"): k == key for k, _ in views}) for key, title in views}


@contextmanager
def view(page: Page, views: list[tuple[str, str]], key: str, marks: dict[str, dict], box: tuple, hidden: bool = False) -> Iterator[None]:
    """Một góc nhìn trong trang: nhóm đối tượng cùng hàng nút chuyển góc nhìn."""
    name = page.add(f"view_{key}", box, group(dict(views)[key]), hidden=hidden)
    page.inside = (name, box[0], box[1])
    for i, (k, title) in enumerate(views):
        style = {"fill": BLUE, "ink": WHITE} if k == key else {"fill": LIGHT_BLUE, "ink": NAVY}
        page.add(f"tab_{key}_{k}", (LEFT + i * 158, box[1] + 2, 150, 24), button(title, link("Bookmark", marks[k]["name"], title), **style))
    yield
    page.inside = None


def filter_names(page: Page) -> tuple[str, str]:
    """Tên bookmark mở và đóng menu bộ lọc."""
    return uid(page.key, "bookmark", "menu_open"), uid(page.key, "bookmark", "menu_close")


def filter_menu(page: Page, slicers: list[tuple]) -> list[dict]:
    """Menu bộ lọc bên trái: đóng sẵn, mở bằng biểu tượng menu. Thêm sau cùng để nằm trên biểu đồ."""
    menu = uid(page.key, "menu")
    opened = bookmark(page, "menu_open", f"Mở bộ lọc, {page.title}", {menu: True})
    closed = bookmark(page, "menu_close", f"Đóng bộ lọc, {page.title}", {menu: False})
    page.add("nav_menu", (12, HEADER + 12, 24, 24), icon("menu-2", link("Bookmark", opened["name"], "Mở bộ lọc"), "Mở menu bộ lọc"))
    height = 720 - HEADER
    page.add("menu", (RAIL, HEADER, 236, height), group("Menu bộ lọc"), hidden=True)
    page.add("menu_bg", (0, 0, 236, height), panel(WHITE, shadow=True), menu)
    page.add("menu_head", (0, 0, 236, 40), panel(LIGHT_BLUE), menu)
    page.add("menu_icon", (12, 11, 18, 18), icon("filter-navy"), menu)
    page.add("menu_title", (38, 8, 130, 26), label("Bộ lọc", 11, NAVY, True), menu)
    page.add("menu_close", (204, 10, 20, 20), icon("x-navy", link("Bookmark", closed["name"], "Thu gọn bộ lọc"), "Thu gọn menu bộ lọc"), menu)
    y = 52
    for item in slicers:
        title, name, *rest = item
        page.add(f"slicer_{name}", (14, y, 208, 56), slicer(title, name, **(rest[0] if rest else {"sync": f"loc_{name}"})), menu)
        y += 64
    page.add("menu_clear", (14, y + 6, 208, 30), button("Xóa mọi bộ lọc", link("ClearAllSlicers", tip="Bỏ mọi lựa chọn trên trang này")), menu)
    page.add("menu_note", (14, y + 44, 208, 40), label("Lựa chọn giữ nguyên khi sang dashboard khác.", 8, MUTED), menu)
    return [opened, closed]


def cards(page: Page, items: list[tuple], y: float = 54, h: float = 86) -> None:
    w = (WIDTH - GAP * (len(items) - 1)) / len(items)
    for i, item in enumerate(items):
        page.add(f"kpi_{item[1]}", (LEFT + i * (w + GAP), y, w, h), kpi(*item))


# ---------------------------------------------------------------- bốn dashboard D1–D4 của docs/data-warehouse.html
STATUS_COLORS = {"Đã khớp": BLUE, "Đang tranh chấp": ORANGE}
VENDOR_PICKS = [("Nhà cung cấp", "Nhà cung cấp.Nhà cung cấp"), ("Trạng thái PO", "Hóa đơn.Trạng thái PO"), ("Cỡ đơn (USD)", "Hóa đơn.Cỡ đơn (USD)")]
NO_LEGEND = [props(show=False)]


def vendor_cta(page: Page, x: float, y: float) -> None:
    page.add("cta_vendor", (x, y, 154, 24), button(
        "Chi tiết nhà cung cấp", link("Drillthrough", PAGES["ct_ncc"], "Mở danh sách PO của nhà cung cấp đang chọn", "Chọn một nhà cung cấp trước")))


def store_cta(page: Page, x: float, y: float) -> None:
    page.add("cta_store", (x, y, 136, 24), button(
        "Chi tiết cửa hàng", link("Drillthrough", PAGES["ct_cua_hang"], "Mở trang chi tiết của cửa hàng đang chọn", "Chọn một cửa hàng trước")))


def purchasing_page() -> tuple[Page, list[dict]]:
    p = Page("d1", "D1. Thu mua và nhà cung cấp")
    frame(p)
    cards(p, [("Giá trị PO", "Tiền hàng hóa đơn", "Phụ đề giá trị PO"), ("Giá trị có thông tin phê duyệt", "Tỷ trọng có phê duyệt", "Phụ đề phê duyệt"),
              ("Nhận đủ hàng sau", "Ngày nhận đủ hàng", "Phụ đề ngày có tranh chấp"), ("Đơn nhận chậm", "Đơn nhận chậm", "Phụ đề nhận chậm", MUTED, ORANGE),
              ("PO đang tranh chấp", "Hóa đơn tranh chấp", "Phụ đề tranh chấp", MUTED, ORANGE)])
    p.add("value", (LEFT, 150, 600, 250), visual(
        "columnChart", {"categoryAxis": axis(), "valueAxis": value_axis(), "legend": LEGEND, "dataPoint": by_value("Hóa đơn.Trạng thái PO", STATUS_COLORS)},
        card("Tiêu đề giá trị PO"), {"Category": ["Lịch.Quý", "Lịch.Tháng"], "Series": ["Hóa đơn.Trạng thái PO"], "Y": ["Tiền hàng hóa đơn"],
                                     "Tooltips": ["Số hóa đơn", "Ngày nhận đủ hàng"]}, active=["Lịch.Tháng"]))
    p.add("histogram", (LEFT + 610, 150, 598, 250), visual(
        "clusteredColumnChart", {"categoryAxis": axis(axisType="Categorical", innerPadding=5.0), "valueAxis": NO_AXIS, "legend": NO_LEGEND,
                                 "dataPoint": fill("Màu theo ngưỡng"), "labels": labels()},
        card("Tiêu đề nhận hàng"), {"Category": ["Hóa đơn.Số ngày nhận"], "Y": ["Số hóa đơn"]}, sort=("Hóa đơn.Số ngày nhận", "Ascending")))
    p.add("vendors", (LEFT, 410, 790, 282), visual(
        "tableEx", table_objects(cell("Mức cảnh báo", fontColor=color("Màu cảnh báo")), bars={"Tiền hàng hóa đơn": HEAT}),
        card("Nhà cung cấp cần rà thời gian nhận (chỉ tính PO đã khớp)"),
        {"Values": ["Nhà cung cấp.Nhà cung cấp", "Tiền hàng hóa đơn", "Số hóa đơn", "Ngày nhận, PO đã khớp", "Tỷ lệ nhận chậm, PO đã khớp",
                    "Hóa đơn tranh chấp", "Mức cảnh báo"]},
        names={"Tiền hàng hóa đơn": "Giá trị PO", "Số hóa đơn": "Số PO", "Ngày nhận, PO đã khớp": "Nhận đủ sau", "Tỷ lệ nhận chậm, PO đã khớp": "Nhận chậm",
               "Hóa đơn tranh chấp": "Tranh chấp", "Mức cảnh báo": "Cảnh báo"},
        sort=("Tiền hàng hóa đơn", "Descending")))
    vendor_cta(p, LEFT + 628, 416)
    p.add("size", (LEFT + 800, 410, 408, 282), visual(
        "funnel", {"categoryAxis": axis(), "labels": labels(), "dataPoint": fill(HEAT), "percentBarLabel": [props(show=False)]},
        card("Giá trị PO theo cỡ đơn"), {"Category": ["Hóa đơn.Cỡ đơn (USD)"], "Y": ["Tiền hàng hóa đơn"], "Tooltips": ["Số hóa đơn", "Tỷ trọng có phê duyệt"]},
        sort=("Tiền hàng hóa đơn", "Descending")))
    p.add("cta", (LEFT + 1052, 416, 148, 24), button("Xem cước và công nợ", link("PageNavigation", PAGES["d2"], "Sang dashboard D2")))
    threshold = ("Ngưỡng nhận chậm (ngày)", "Ngưỡng nhận chậm.Ngưỡng (ngày)", {"single": True, "default": ("Ngưỡng nhận chậm", "Ngưỡng (ngày)", "12L")})
    return p, filter_menu(p, [threshold, *TIMES, *VENDOR_PICKS])


def payable_page() -> tuple[Page, list[dict]]:
    p = Page("d2", "D2. Cước nhập hàng và công nợ AP")
    frame(p)
    cards(p, [("Cước nhập", "Cước nhập", "Phụ đề cước"), ("PO có cước cao bất thường", "PO cước cao", "Phụ đề cước cao", MUTED, ORANGE),
              ("Công nợ cuối kỳ", "Công nợ cuối tháng", "Phụ đề công nợ"), ("Trả tiền sau", "Ngày trả tiền", "Phụ đề ngày có tranh chấp"),
              ("Hóa đơn tranh chấp", "Hóa đơn tranh chấp", "Phụ đề tranh chấp", MUTED, ORANGE)])
    p.add("payable", (LEFT, 150, 600, 250), visual(
        "areaChart", {"categoryAxis": axis(), "valueAxis": value_axis(), "legend": NO_LEGEND, "dataPoint": fill(BLUE), "labels": labels(),
                      "lineStyles": [props(strokeWidth=2, showMarker=True, markerSize=5)]},
        card("Tiêu đề công nợ"), {"Category": ["Lịch.Quý", "Lịch.Tháng"], "Y": ["Công nợ cuối tháng"], "Tooltips": ["Tiền hàng hóa đơn"]}, active=["Lịch.Tháng"]))
    p.add("days", (LEFT + 610, 150, 598, 250), visual(
        "columnChart", {"categoryAxis": axis(axisType="Categorical", innerPadding=5.0), "valueAxis": value_axis(), "legend": LEGEND,
                        "dataPoint": by_value("Hóa đơn.Trạng thái PO", STATUS_COLORS)},
        card("Số hóa đơn theo số ngày từ ngày hóa đơn đến ngày trả"),
        {"Category": ["Hóa đơn.Số ngày trả"], "Series": ["Hóa đơn.Trạng thái PO"], "Y": ["Số hóa đơn"]}, sort=("Hóa đơn.Số ngày trả", "Ascending")))
    p.add("freight", (LEFT, 410, 600, 282), visual(
        "columnChart", {"categoryAxis": axis(), "valueAxis": value_axis(), "legend": LEGEND, "dataPoint": series(**{"Cước thường": BLUE, "Cước của PO cước cao": ORANGE})},
        card("Tiêu đề cước"), {"Category": ["Lịch.Quý", "Lịch.Tháng"], "Y": ["Cước thường", "Cước của PO cước cao"],
                               "Tooltips": ["Cước trên 1,000 USD hàng", "PO cước cao"]}, active=["Lịch.Tháng"]))
    p.add("orders", (LEFT + 610, 410, 598, 282), visual(
        "tableEx", table_objects(cell("Cước trên 1,000 USD hàng", fontColor=color("Màu cước")), bars={"Cước nhập": "#E7A582"}),
        card("PO cước cao: đối chiếu báo giá vận chuyển"),
        {"Values": ["Hóa đơn.Số PO", "Nhà cung cấp.Nhà cung cấp", "Tiền hàng hóa đơn", "Cước nhập", "Cước trên 1,000 USD hàng"]},
        names={"Tiền hàng hóa đơn": "Giá trị PO", "Cước nhập": "Cước", "Cước trên 1,000 USD hàng": "Cước mỗi 1,000 USD"}, sort=("Cước nhập", "Descending"),
        filters=[at_least_one("orders", "PO cước cao")]))
    vendor_cta(p, LEFT + 1046, 416)
    return p, filter_menu(p, [*TIMES, *VENDOR_PICKS])


def stock_page() -> tuple[Page, list[dict]]:
    p = Page("d3", "D3. Quản trị tồn kho", filters=[categorical("d3", *YEAR_2024)])
    frame(p)
    cards(p, [("Cặp cửa hàng, SKU đã đối soát", "Cặp đối soát", "Phụ đề đối soát"), ("Tồn cuối kỳ", "Tồn cuối kỳ", "Phụ đề tồn cuối"),
              ("Tồn tăng", "Tồn tăng", "Phụ đề tồn tăng", MUTED, ORANGE), ("Giá trị tồn cuối kỳ", "Giá trị tồn cuối kỳ", "theo giá bán ở mốc 31/12"),
              ("Tồn vượt lượng bán cả năm", "Mặt hàng tồn vượt bán", "Phụ đề tồn vượt bán", MUTED, ORANGE)])
    p.add("waterfall", (LEFT, 150, 600, 250), visual(
        "waterfallChart", {"categoryAxis": axis(), "valueAxis": value_axis(), "legend": NO_LEGEND, "labels": labels(),
                           "sentimentColors": [props(increaseFill=color(ORANGE), decreaseFill=color(BLUE), totalFill=color(NAVY))]},
        card("Tiêu đề thác nước"), {"Category": ["Lịch.Tháng"], "Y": ["Nhập trừ bán (nghìn)"], "Tooltips": ["Lượng nhập", "Lượng bán", "Tồn cuối tháng"]}))
    p.add("stores", (LEFT + 610, 150, 598, 250), visual(
        "clusteredBarChart", {"categoryAxis": axis(), "valueAxis": NO_AXIS, "legend": NO_LEGEND, "dataPoint": fill("Màu tồn tăng"), "labels": labels()},
        card("Tiêu đề cửa hàng tồn tăng"), {"Category": ["Cửa hàng.Cửa hàng"], "Y": ["Tồn tăng"], "Tooltips": ["Tồn đầu kỳ", "Tồn cuối kỳ", "Bán cả năm"]},
        sort=("Tồn tăng", "Descending")))
    store_cta(p, LEFT + 1064, 156)
    p.add("scatter", (LEFT, 410, 470, 282), visual(
        "scatterChart", {"categoryAxis": value_axis(showAxisTitle=True, start=None), "valueAxis": value_axis(showAxisTitle=True, start=None), "legend": NO_LEGEND,
                         "dataPoint": fill("Màu tồn tăng"), "bubbles": [props(bubbleSize=-15)]},
        card("Cửa hàng: tồn cuối và lượng bán, cỡ bóng là giá trị tồn"),
        {"Category": ["Cửa hàng.Cửa hàng"], "X": ["Bán cả năm"], "Y": ["Tồn cuối kỳ"], "Size": ["Giá trị tồn cuối kỳ"], "Tooltips": ["Tồn tăng"]}))
    p.add("risk", (LEFT + 480, 410, 728, 282), visual(
        "tableEx", table_objects(cell("Cảnh báo tồn", fontColor=color("Màu cảnh báo tồn")), bars={"Giá trị tồn cuối kỳ": "#E7A582"}),
        card("Mặt hàng có tồn cuối vượt lượng bán cả năm: ưu tiên rà trước khi đặt thêm"),
        {"Values": ["Mặt hàng.Mặt hàng", "Phân khúc.Hạng ABC", "Giá trị tồn cuối kỳ", "Tồn cuối kỳ", "Bán cả năm", "Cảnh báo tồn"]},
        names={"Giá trị tồn cuối kỳ": "Giá trị tồn", "Tồn cuối kỳ": "Tồn cuối", "Cảnh báo tồn": "Cảnh báo"}, sort=("Giá trị tồn cuối kỳ", "Descending"),
        filters=[at_least_one("risk", "Mặt hàng tồn vượt bán")]))
    return p, filter_menu(p, PLACES + [("Kỳ hoạt động", "Cửa hàng.Kỳ hoạt động")] + SEGMENTS + [("Dải giá", "Mặt hàng.Dải giá")])


SALES_VIEWS = [("thoi_gian", "Theo thời gian"), ("olap", "Theo khối OLAP")]


def sales_page() -> tuple[Page, list[dict]]:
    p = Page("d4", "D4. Sức bán và biên lợi nhuận", filters=[categorical("d4", *YEAR_2024)])
    frame(p)
    cards(p, [("Doanh thu", "Doanh thu", "Phụ đề doanh thu", "Màu phụ đề doanh thu"), ("Lượng bán", "Lượng bán", "Phụ đề lượng bán"),
              ("Doanh thu mỗi ngày", "Doanh thu bình quân ngày", "Phụ đề bình quân ngày"), ("Tháng bán cao nhất", "Tháng bán cao nhất", "Phụ đề tháng cao nhất"),
              ("Biên gộp ước tính", "Trạng thái biên", "chờ xác nhận giá vốn và thuế")])
    marks = view_bookmarks(p, SALES_VIEWS)
    top, y2 = 178, 440
    with view(p, SALES_VIEWS, "thoi_gian", marks, (LEFT, 146, WIDTH, 546)):
        p.add("trend", (LEFT, top, 720, 254), visual(
            "areaChart", {"categoryAxis": axis(), "valueAxis": value_axis(), "legend": LEGEND,
                          "dataPoint": series(**{"Doanh thu": BLUE, "Doanh thu trung bình 7 ngày": ORANGE}),
                          "lineStyles": [props(strokeWidth=2, showMarker=True, markerSize=5)]},
            card("Tiêu đề xu hướng", tooltip=PAGES["tt_thang"]),
            {"Category": ["Lịch.Quý", "Lịch.Tháng", "Lịch.Ngày"], "Y": ["Doanh thu", "Doanh thu trung bình 7 ngày"]}, active=["Lịch.Tháng"],
            names={"Doanh thu trung bình 7 ngày": "Trung bình 7 ngày (khi xem theo ngày)"}))
        p.add("growth", (LEFT + 730, top, 478, 254), visual(
            "clusteredColumnChart", {"categoryAxis": axis(), "valueAxis": NO_AXIS, "legend": NO_LEGEND, "dataPoint": fill("Màu tăng trưởng"), "labels": labels()},
            card("Tiêu đề tăng trưởng"), {"Category": ["Lịch.Tháng"], "Y": ["Tăng trưởng tháng"], "Tooltips": ["Doanh thu", "Doanh thu tháng trước"]}))
        p.add("heat", (LEFT, y2, 720, 252), visual(
            "pivotTable", TABLE_STYLE | {"values": [cell("Nghìn USD mỗi ngày", backColor=gradient("Nghìn USD mỗi ngày", LIGHT_BLUE, HEAT))],
                                         "rowHeaders": [props(fontColor=color(INK), fontSize=9.0)], "subTotals": [props(rowSubtotals=False, columnSubtotals=False)]},
            card("Tiêu đề thứ"), {"Rows": ["Lịch.Thứ"], "Columns": ["Lịch.Tháng"], "Values": ["Nghìn USD mỗi ngày"]}))
        p.add("flow", (LEFT + 730, y2, 478, 252), visual(
            "lineChart", {"categoryAxis": axis(), "valueAxis": value_axis(), "legend": LEGEND, "dataPoint": series(**{"Lượng nhập": ORANGE, "Lượng bán": BLUE}),
                          "lineStyles": [props(strokeWidth=2, showMarker=True, markerSize=6)]},
            card("Tiêu đề nhập bán"), {"Category": ["Lịch.Tháng"], "Y": ["Lượng nhập", "Lượng bán"], "Tooltips": ["Nhập trừ bán"]}))
        p.add("cta", (LEFT + WIDTH - 140, 148, 140, 24), button("Xem hàng dư ở đâu", link("PageNavigation", PAGES["d3"], "Sang dashboard D3")))
    menu = filter_names(p)
    with view(p, SALES_VIEWS, "olap", marks, (LEFT, 146, WIDTH, 546), hidden=True):
        p.add("cube", (LEFT, top, 700, 254), visual(
            "pivotTable", TABLE_STYLE | {"values": [cell("Giá trị OLAP", backColor=gradient("Giá trị OLAP", WHITE, HEAT))],
                                         "rowHeaders": [props(fontColor=color(INK), fontSize=9.0, showExpandCollapseButtons=True)],
                                         "subTotals": [props(rowSubtotals=True, columnSubtotals=True)]},
            card("Tiêu đề OLAP"), {"Rows": ["Cửa hàng.Thành phố", "Cửa hàng.Cửa hàng"], "Columns": ["Lịch.Quý", "Lịch.Tháng"], "Values": ["Giá trị OLAP"]},
            active=["Cửa hàng.Thành phố", "Lịch.Quý"], sort=("Giá trị OLAP", "Descending")))
        p.add("slice", (LEFT + 710, top, 498, 254), visual(
            "clusteredBarChart", {"categoryAxis": axis(maxMarginFactor=45), "valueAxis": NO_AXIS, "legend": NO_LEGEND, "dataPoint": fill(BLUE), "labels": labels()},
            card("Tiêu đề OLAP chiều"), {"Category": ["Nhà cung cấp.Nhà cung cấp"], "Y": ["Giá trị OLAP"]}, sort=("Giá trị OLAP", "Descending"),
            parameter=("Category", "Chọn chiều.Chọn chiều")))
        p.add("tree", (LEFT, y2, 700, 252), visual(
            "decompositionTreeVisual", {"tree": [props(effectiveBarsPerLevel=5)]},
            card("Cây phân rã doanh thu: bấm dấu cộng để đi sâu"),
            {"Analyze": ["Doanh thu"], "ExplainBy": ["Phân khúc.Nhóm hàng", "Phân khúc.Hạng ABC", "Cửa hàng.Thành phố", "Cửa hàng.Cửa hàng", "Nhà cung cấp.Nhà cung cấp",
                                                     "Mặt hàng.Dải giá", "Lịch.Quý", "Lịch.Tháng"]}))
        p.add("map", (LEFT + 710, y2, 498, 252), visual(
            "treemap", {"legend": NO_LEGEND, "labels": labels(color=color(WHITE)), "categoryLabels": [props(show=True, color=color(WHITE), fontSize=9.0)],
                        "dataPoint": by_value("Mặt hàng.Dải giá", {"Dưới 10 USD": SKY, "10 đến 20 USD": BLUE, "20 đến 50 USD": NAVY, "Từ 50 USD": GOLD})},
            card("Cơ cấu doanh thu theo dải giá và nhóm hàng"), {"Group": ["Mặt hàng.Dải giá"], "Details": ["Phân khúc.Nhóm hàng"], "Values": ["Doanh thu"]}))
        p.add("cta_pick", (LEFT + WIDTH - 292, 148, 146, 24), button("Đổi chỉ số, chiều", link("Bookmark", menu[0], "Mở bộ lọc để đổi chỉ số và chiều")))
        store_cta(p, LEFT + WIDTH - 136, 148)
    pick = [("Chỉ số xem (khối OLAP)", "Chọn chỉ số.Chỉ số xem", {"single": True, "default": ("Chọn chỉ số", "Chỉ số xem", "'Doanh thu'")}),
            ("Chiều của biểu đồ thanh (OLAP)", "Chọn chiều.Chọn chiều",
             {"single": True, "default": ("Chọn chiều", "Chọn chiều (trường)", "'''Nhà cung cấp''[Nhà cung cấp]'")})]
    return p, [*marks.values(), *filter_menu(p, TIMES + PLACES + SEGMENTS + pick)]


# ---------------------------------------------------------------- trang chủ, hướng dẫn, chi tiết, tooltip
def home_page() -> Page:
    p = Page("trang_chu", "Quản trị tồn kho chuỗi bán lẻ đồ uống", "info", filters=[categorical("trang_chu", *YEAR_2024)])
    frame(p)
    p.add("hero", (LEFT, 54, WIDTH, 92), panel(WHITE, 6))
    p.add("question", (LEFT + 18, 60, 900, 38), label("Năm 2024 hàng dư nằm ở đâu và phát sinh khi nào?", 16, NAVY, True))
    p.add("answer", (LEFT + 22, 102, 1160, 38), label("Nhãn trang chủ", 11.0, INK, bold=False))
    cards(p, [("Doanh thu", "Doanh thu", "Phụ đề doanh thu", "Màu phụ đề doanh thu"), ("Tồn cuối kỳ", "Tồn cuối kỳ", "Phụ đề tồn cuối"),
              ("Tồn tăng", "Tồn tăng", "Phụ đề tồn tăng", MUTED, ORANGE), ("Số dashboard", "Số dashboard", "Phụ đề dashboard")], y=156)
    p.add("stock", (LEFT, 252, WIDTH, 246), visual(
        "stackedAreaChart", {"categoryAxis": axis(), "valueAxis": value_axis(), "legend": LEGEND, "lineStyles": [props(strokeWidth=2)],
                             "dataPoint": by_value("Phân khúc.Hạng ABC", {"A": BLUE, "B": SKY, "C": GOLD, "Chưa bán": "#8A94A0"})},
        card("Tồn cuối tháng theo hạng ABC (A: nhóm mặt hàng tạo 80% doanh thu)"),
        {"Category": ["Lịch.Tháng"], "Series": ["Phân khúc.Hạng ABC"], "Y": ["Tồn cuối tháng"]}))
    w = (WIDTH - 3 * GAP) / 4
    for i, (key, name, glyph, kind, ask, _) in enumerate(DASHBOARDS):
        x = LEFT + i * (w + GAP)
        p.add(f"tile_{key}", (x, 508, w, 184), panel(WHITE, 3))
        p.add(f"tile_bar_{key}", (x + 16, 520, 44, 44), panel(BLUE, 6))
        p.add(f"tile_icon_{key}", (x + 26, 530, 24, 24), icon(glyph, link("PageNavigation", PAGES[key], name), name))
        p.add(f"tile_text_{key}", (x + 10, 568, w - 20, 76), rich([
            [(f"{key.upper()}. {name}", {"size": 12, "ink": NAVY, "bold": True})], [(kind, {"size": 9, "ink": MUTED})], [(ask, {"size": 10, "ink": INK})]]))
        p.add(f"tile_go_{key}", (x + 16, 650, w - 32, 28), button("Mở dashboard", link("PageNavigation", PAGES[key], name)))
    return p


README_VIEWS = [("cach_doc", "Cách đọc báo cáo"), ("du_an", "Thống kê dự án")]


def readme_page() -> tuple[Page, list[dict]]:
    p = Page("huong_dan", "Readme", "info")
    frame(p)
    marks = view_bookmarks(p, README_VIEWS)
    area = (LEFT, 54, WIDTH, 638)

    def head(t: str) -> list:
        return [(t, {"size": 12, "ink": NAVY, "bold": True})]

    def line(t: str) -> list:
        return [(t, {"size": 9.5, "ink": INK})]
    gap = [(" ", {"size": 4})]
    with view(p, README_VIEWS, "cach_doc", marks, area):
        p.add("guide_bg", (LEFT, 86, 560, 606), panel(WHITE, 1))
        p.add("guide", (LEFT + 14, 92, 534, 594), rich([
            head("Thao tác"),
            line("Lọc: bấm biểu tượng menu ở góc trái trên để mở bộ lọc, bấm dấu X để thu gọn."),
            line("Drill-down và roll-up: rê chuột vào biểu đồ có nhiều cấp, dùng các mũi tên ở góc phải trên để xuống cấp dưới hoặc trở lên. "
                 "Trong bảng, bấm dấu cộng hoặc trừ."),
            line("Drill-through: chọn một cửa hàng hoặc nhà cung cấp rồi bấm nút Chi tiết, hoặc bấm chuột phải và chọn Drill through."),
            line("Tooltip: rê chuột vào từng điểm để xem thêm chỉ số."), gap,
            head("Màu"),
            line("Xanh là mức bình thường. Cam là chỗ cần chú ý: tồn tăng, nhận chậm, tranh chấp, cước cao, doanh thu giảm."), gap,
            head("Lưu ý khi đọc số"),
            line("Dữ liệu chỉ có năm 2024, nên so được với tháng trước, không so được với năm trước."),
            line("Từ tháng 10/2024 nhiều hóa đơn lệch số PO hoặc ngày giữa hai bảng nguồn và chưa chọn phía. Không dùng số ngày trả tiền để xếp hạng nhà cung cấp."),
            line("Công nợ chỉ tính hóa đơn có trong dữ liệu. Nợ từ năm 2023 không có, nên số của tháng 1 thấp hơn thực tế."),
            line("Thứ trong tuần hiệu chỉnh theo lịch năm 2016, vì hai ngày không bán trùng lễ của năm đó."),
            line("Cửa hàng 46 và 81 không bán đủ 12 tháng."),
            line("Tồn cuối tháng tính từ tồn đầu cộng nhập trừ bán, không phải kết quả kiểm đếm."),
            line("Biên lợi nhuận, vòng quay và số ngày đủ bán chưa công bố vì giá vốn và thuế còn chờ xác nhận."), gap,
            head("Nguồn"),
            line("Kho dữ liệu SQLite của dự án, dựng từ bộ dữ liệu bán lẻ Bibitor (doanh nghiệp mô phỏng dùng trong giảng dạy). Logo do nhóm tự vẽ."),
        ]))
        p.add("definitions", (LEFT + 570, 86, 638, 606), visual(
            "tableEx", table_objects(wrap=True) | {"columnWidth": [props({"metadata": f"Định nghĩa.{c}"}, value=w) for c, w in (("Chỉ số", 170.0), ("Cách tính", 350.0), ("Đơn vị", 70.0))]},
            card("Định nghĩa chỉ số"), {"Values": ["Định nghĩa.Chỉ số", "Định nghĩa.Cách tính", "Định nghĩa.Đơn vị"]}))
    with view(p, README_VIEWS, "du_an", marks, area, hidden=True):
        cards(p, [("Số dashboard", "Số dashboard", "D1 đến D4"), ("Số biểu đồ", "Số biểu đồ", "Phụ đề kiểu biểu đồ"),
                  ("Số bộ lọc", "Số bộ lọc", "nằm trong menu bên trái"), ("Quy mô kho dữ liệu", "Dòng trong kho", "Phụ đề dòng kho"),
                  ("Cảnh báo chất lượng còn mở", "Kiểm tra chưa đạt", "Phụ đề kiểm tra", MUTED, ORANGE)], y=86)
        p.add("catalog", (LEFT, 182, 790, 200), visual(
            "tableEx", table_objects(total=True), card("Danh mục dashboard"),
            {"Values": ["Danh mục dashboard.Dashboard", "Danh mục dashboard.Loại", "Danh mục dashboard.Người dùng", "Số biểu đồ", "Số thẻ chỉ số", "Số bộ lọc"]}))
        p.add("kinds", (LEFT + 800, 182, 408, 200), visual(
            "clusteredBarChart", {"categoryAxis": axis(maxMarginFactor=45), "valueAxis": NO_AXIS, "dataPoint": fill(BLUE), "labels": labels(), "legend": NO_LEGEND},
            card("Số biểu đồ theo kiểu"), {"Category": ["Loại biểu đồ.Loại biểu đồ"], "Y": ["Số lượng theo kiểu"]}, sort=("Số lượng theo kiểu", "Descending")))
        p.add("gauge", (LEFT, 392, 250, 300), visual(
            "gauge", {"axis": [props(min=0.0, max=1.0)], "dataPoint": [props(fill=color(BLUE))], "calloutValue": [props(show=True, color=color(NAVY))],
                      "labels": [props(show=True, fontSize=9.0)]},
            card("Tỷ lệ kiểm tra dữ liệu đạt"), {"Y": ["Tỷ lệ kiểm tra đạt"], "MaxValue": ["Mốc 100%"]}))
        p.add("stages", (LEFT + 260, 392, 330, 300), visual(
            "hundredPercentStackedBarChart", {"categoryAxis": axis(maxMarginFactor=45), "valueAxis": NO_AXIS, "legend": LEGEND, "labels": labels(color=color(WHITE), labelPrecision=0),
                                              "dataPoint": series(**{"Kiểm tra đạt": BLUE, "Kiểm tra chưa đạt": ORANGE})},
            card("Kết quả kiểm tra theo giai đoạn"), {"Category": ["Kiểm tra.Giai đoạn"], "Y": ["Kiểm tra đạt", "Kiểm tra chưa đạt"]}))
        p.add("warnings", (LEFT + 600, 392, 608, 300), visual(
            "tableEx", table_objects(cell("Số vi phạm", fontColor=color(ORANGE))), card("Cảnh báo còn mở, không có lỗi chặn"),
            {"Values": ["Kiểm tra.Mã kiểm tra", "Kiểm tra.Nội dung kiểm tra", "Số vi phạm"]}, names={"Số vi phạm": "Số dòng"}, sort=("Số vi phạm", "Descending"),
            filters=[at_least_one("warnings", "Kiểm tra chưa đạt")]))
    return p, list(marks.values())


SHORTCUTS = [
    ("Mở bảng phím tắt của Power BI", "?"), ("Chuyển giữa các vùng: menu, trang, biểu đồ", "Ctrl + F6"), ("Đi tới đối tượng tiếp theo", "Tab"),
    ("Đi về đối tượng trước", "Shift + Tab"), ("Bấm nút hoặc chọn đối tượng", "Enter"), ("Đi vào các điểm dữ liệu của biểu đồ", "Ctrl + →"),
    ("Thoát khỏi biểu đồ", "Esc"), ("Chọn thêm một điểm dữ liệu", "Ctrl + Enter"), ("Bỏ chọn", "Ctrl + Shift + C"), ("Hiện hoặc ẩn tooltip", "Ctrl + H"),
    ("Mở bảng số liệu của biểu đồ", "Alt + Shift + F11"), ("Mở thanh công cụ của biểu đồ", "Alt + Shift + F10"),
]


def shortcut_page() -> Page:
    p = Page("phim_tat", "Phím tắt", "info")
    frame(p)
    p.add("bg", (LEFT, 54, 700, 560), panel(WHITE, 1))
    p.add("head", (LEFT + 14, 64, 660, 34), label("Phím tắt khi xem báo cáo", 14, NAVY, True))
    p.add("what", (LEFT + 14, 108, 430, 490), rich([[(t, {"size": 12, "ink": INK})] for pair in SHORTCUTS for t in (pair[0], " ")][:-1]))
    p.add("keys", (LEFT + 450, 108, 236, 490), rich([[(t, {"size": 12, "ink": BLUE, "bold": True})] for pair in SHORTCUTS for t in (pair[1], " ")][:-1]))
    p.add("quick_bg", (LEFT + 710, 54, 498, 560), panel(WHITE, 1))
    p.add("quick", (LEFT + 724, 64, 460, 34), label("Đi nhanh", 14, NAVY, True))
    for i, (key, name, *_) in enumerate([*DASHBOARDS, ("huong_dan", "Readme"), ("trang_chu", "Trang chủ")]):
        p.add(f"go_{key}", (LEFT + 728, 112 + i * 50, 460, 38), button(name, link("PageNavigation", PAGES[key], name), size=11.0))
    return p


def store_detail() -> Page:
    p = Page("ct_cua_hang", "Chi tiết cửa hàng", "detail", drill="Cửa hàng.Cửa hàng", filters=[categorical("ct_cua_hang", *YEAR_2024)])
    frame(p, "d3")
    p.add("back", (LEFT, 54, 96, 30), button("◄ Quay lại", link("Back", tip="Về dashboard trước")))
    p.add("name", (LEFT + 110, 54, 700, 32), label("Tiêu đề cửa hàng", 15.0, NAVY, True))
    cards(p, [("Doanh thu", "Doanh thu", "Phụ đề doanh thu", "Màu phụ đề doanh thu"), ("Lượng bán", "Lượng bán", "Phụ đề lượng bán"),
              ("Tồn cuối kỳ", "Tồn cuối kỳ", "Phụ đề tồn cuối"), ("Tồn tăng", "Tồn tăng", "Phụ đề tồn tăng", MUTED, ORANGE),
              ("Tồn cuối vượt lượng bán cả năm", "Mặt hàng tồn vượt bán", "Phụ đề tồn vượt bán")], y=94)
    p.add("flow", (LEFT, 190, 760, 246), visual(
        "clusteredColumnChart", {"categoryAxis": axis(), "valueAxis": value_axis(), "legend": LEGEND, "dataPoint": series(**{"Lượng nhập": ORANGE, "Lượng bán": BLUE})},
        card("Tiêu đề nhập bán"), {"Category": ["Lịch.Quý", "Lịch.Tháng"], "Y": ["Lượng nhập", "Lượng bán"], "Tooltips": ["Nhập trừ bán", "Tồn cuối tháng"]},
        active=["Lịch.Tháng"]))
    p.add("share", (LEFT + 770, 190, 438, 246), visual(
        "donutChart", {"legend": LEGEND, "labels": [props(show=True, labelStyle="Percent of total", percentageLabelPrecision=0, fontSize=9.0, color=color(INK))],
                       "dataPoint": by_value("Phân khúc.Hạng ABC", {"A": BLUE, "B": SKY, "C": GOLD})},
        card("Cơ cấu doanh thu theo hạng ABC"), {"Category": ["Phân khúc.Hạng ABC"], "Y": ["Doanh thu"]}))
    p.add("top", (LEFT, 446, 560, 246), visual(
        "clusteredBarChart", {"categoryAxis": axis(maxMarginFactor=50), "valueAxis": NO_AXIS, "dataPoint": fill(BLUE), "labels": labels(), "legend": [props(show=False)]},
        card("10 mặt hàng bán nhiều nhất theo doanh thu"), {"Category": ["Mặt hàng.Mặt hàng"], "Y": ["Doanh thu"]}, sort=("Doanh thu", "Descending"),
        filters=[top_n("store_top", "Mặt hàng.Mặt hàng", 10, "Doanh thu")]))
    p.add("risk", (LEFT + 570, 446, 638, 246), visual(
        "tableEx", table_objects(cell("Cảnh báo tồn", fontColor=color("Màu cảnh báo tồn")), bars={"Giá trị tồn cuối kỳ": "#E7A582"}),
        card("Mặt hàng có giá trị tồn cuối cao nhất"),
        {"Values": ["Mặt hàng.Mặt hàng", "Giá trị tồn cuối kỳ", "Tồn cuối kỳ", "Bán cả năm", "Cảnh báo tồn"]},
        names={"Giá trị tồn cuối kỳ": "Giá trị tồn", "Tồn cuối kỳ": "Tồn cuối", "Cảnh báo tồn": "Cảnh báo"}, sort=("Giá trị tồn cuối kỳ", "Descending")))
    return p


def vendor_detail() -> Page:
    p = Page("ct_ncc", "Chi tiết nhà cung cấp", "detail", drill="Nhà cung cấp.Nhà cung cấp")
    frame(p, "d1")
    p.add("back", (LEFT, 54, 96, 30), button("◄ Quay lại", link("Back", tip="Về dashboard trước")))
    p.add("name", (LEFT + 110, 54, 700, 32), label("Tiêu đề nhà cung cấp", 15.0, NAVY, True))
    cards(p, [("Số hóa đơn", "Số hóa đơn", "Phụ đề hóa đơn"), ("Cước nhập", "Cước nhập", "Phụ đề cước"), ("Nhận đủ hàng sau", "Ngày nhận, PO đã khớp", "chỉ tính PO đã khớp"),
              ("Đơn nhận chậm", "Đơn nhận chậm", "Phụ đề nhận chậm", MUTED, ORANGE), ("Hóa đơn tranh chấp", "Hóa đơn tranh chấp", "Phụ đề tranh chấp", MUTED, ORANGE)], y=94)
    p.add("months", (LEFT, 190, 600, 246), visual(
        "columnChart", {"categoryAxis": axis(), "valueAxis": value_axis(), "legend": LEGEND,
                        "dataPoint": by_value("Hóa đơn.Trạng thái PO", {"Đã khớp": BLUE, "Đang tranh chấp": ORANGE})},
        card("Tiền hàng theo tháng và trạng thái PO"), {"Category": ["Lịch.Quý", "Lịch.Tháng"], "Series": ["Hóa đơn.Trạng thái PO"], "Y": ["Tiền hàng hóa đơn"]},
        active=["Lịch.Tháng"]))
    p.add("top", (LEFT, 446, 600, 246), visual(
        "clusteredBarChart", {"categoryAxis": axis(maxMarginFactor=50), "valueAxis": NO_AXIS, "dataPoint": fill(BLUE), "labels": labels(), "legend": [props(show=False)]},
        card("10 mặt hàng bán nhiều nhất của nhà cung cấp"), {"Category": ["Mặt hàng.Mặt hàng"], "Y": ["Doanh thu"]}, sort=("Doanh thu", "Descending"),
        filters=[top_n("vendor_top", "Mặt hàng.Mặt hàng", 10, "Doanh thu")]))
    p.add("orders", (LEFT + 610, 190, 598, 502), visual(
        "tableEx", table_objects(cell("Hóa đơn tranh chấp", fontColor=color(ORANGE)), bars={"Tiền hàng hóa đơn": HEAT}), card("Danh sách PO"),
        {"Values": ["Hóa đơn.Số PO", "Hóa đơn.Ngày đặt", "Hóa đơn.Ngày hóa đơn", "Tiền hàng hóa đơn", "Cước nhập", "Hóa đơn.Số ngày nhận", "Hóa đơn.Trạng thái PO"]},
        names={"Tiền hàng hóa đơn": "Tiền hàng", "Cước nhập": "Cước"}, sort=("Tiền hàng hóa đơn", "Descending")))
    return p


def month_tooltip() -> Page:
    p = Page("tt_thang", "Tooltip tháng", "tooltip", 320, 190)
    p.add("name", (12, 6, 296, 26), label("Tiêu đề tooltip", 11.0, NAVY, True))
    items = [("Doanh thu", "Doanh thu", 0, 0), ("So với tháng trước", "Tăng trưởng tháng", 1, 0), ("Lượng bán", "Lượng bán", 0, 1), ("Nhập trừ bán", "Nhập trừ bán", 1, 1)]
    for title, m, i, j in items:
        p.add(f"v_{m}", (8 + i * 154, 36 + j * 76, 150, 72), kpi(title, m))
    return p


def build() -> tuple[list[Page], list[dict]]:
    made = [purchasing_page(), payable_page(), stock_page(), sales_page(), readme_page()]
    pages, marks = [p for p, _ in made], [m for _, ms in made for m in ms]
    return [home_page(), *pages, shortcut_page(), store_detail(), vendor_detail(), month_tooltip()], marks
