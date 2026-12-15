"""Năm trang OLAP dùng các visual tích hợp sẵn trong Power BI Desktop."""

from build_powerbi import F, FP, M, MT, Page, color, props, ref, slicer, tag, textbox


def col(table, name):
    return F("c", table, name)


def sort_by(v, field, direction="Ascending"):
    v["visual"]["query"]["sortDefinition"] = {
        "sort": [{"field": field["field"], "direction": direction}], "isDefaultSort": False}


def measure_filter(page, name, kind, value):
    """Bộ lọc visual, có thể thay đổi trực tiếp trong ngăn Filters."""
    return {"name": tag(page.pid, name, value)[:20].replace("-", ""),
            "field": M(name)["field"], "type": "Advanced", "howCreated": "User",
            "filter": {"Version": 2, "From": [{"Name": "m", "Entity": MT, "Type": 0}],
                       "Where": [{"Condition": {"Comparison": {
                           "ComparisonKind": kind,
                           "Left": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": name}},
                           "Right": {"Literal": {"Value": value}}}}}]}}


BLUE, ORANGE, TEAL = "#267DE1", "#FA702D", "#00B79A"
INK, MUTED = "#16272F", "#4B6574"
FLAT = {"title": props(show=False), "border": props(show=False),
        "padding": props(left=1, right=1, top=0, bottom=0)}
HIDDEN_AXES = {"categoryAxis": props(show=False), "valueAxis": props(show=False), "legend": props(show=False)}
LABELS = {"labels": props(show=True, fontSize=9, color=color(INK))}


def series(names, colors):
    return [{"properties": {"fill": color(fill)}, "selector": {"metadata": M(name)["queryRef"]}}
            for name, fill in zip(names, colors)]


def conditional_font(name, measure):
    return {"properties": {"fontColor": {"solid": {"color": {"expr": M(measure)["field"]}}}},
            "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": M(name)["queryRef"]}}


def number(page, x, y, w, h, name, size, ink=INK):
    page.add("card", x, y, w, h, query={"Values": [M(name)]}, vco=FLAT,
             objects={"categoryLabels": props(show=False),
                      "labels": props(fontSize=size, color=color(ink), labelDisplayUnits=1000000 if name.endswith("Doanh thu") else 0)})


def overview_kpis(page, month):
    specs = [
        ("Doanh thu · triệu USD", "Doanh thu", "Tăng trưởng QoQ", "so với quý trước", BLUE),
        ("Biên bán – mua", "Biên bán – mua", "Δ Biên so quý trước", "so với quý trước", TEAL),
        ("Vòng quay tồn", "Vòng quay tồn (quy năm)", "Số ngày cung ứng", "ngày cung ứng", None),
        ("Lead time P90 · ngày", "Lead time P90", "Δ P90 theo quý", "so với quý trước", ORANGE),
        ("NCC cần xử lý · A và B", "Số NCC cảnh báo", "NCC Theo dõi", "theo dõi", None)]
    for i, (title, name, aux, note, spark) in enumerate(specs):
        x = 252 + 237 * i
        textbox(page, x, 54, 224, 138, [(title, 10, MUTED, False)], fill="#FFFFFF")
        number(page, x+6, 88, 212, 42, name, 19)
        if aux:
            number(page, x+7, 130, 77, 23, aux, 10, MUTED)
        textbox(page, x+85 if aux else x+10, 129, 136 if aux else 202, 27, [(note, 9, MUTED, False)])
        if spark:
            line = page.add("lineChart", x+7, 155, 210, 33, vco=FLAT,
                            query={"Category": [month], "Y": [M(name)]},
                            objects={**HIDDEN_AXES, "dataPoint": props(defaultColor=color(spark)),
                                     "lineStyles": props(strokeWidth=1.5)})
            sort_by(line, month)
        elif i == 4:
            counts = ["NCC Ổn định", "NCC Theo dõi", "Số NCC cảnh báo"]
            page.add("barChart", x+7, 156, 210, 30, vco=FLAT,
                     query={"Y": [M(n) for n in counts], "Tooltips": [M("NCC A–B")]},
                     objects={**HIDDEN_AXES, "dataPoint": series(counts, ["#0AA828", "#FFB215", "#E23E3E"])})


def build_pages() -> list[Page]:
    from olap_frame import frame
    overview = Page("tong-quan", "Tổng quan", "Thống kê")
    trend = Page("xu-huong", "Xu hướng", "Dòng thời gian")
    olap = Page("olap", "Khám phá OLAP", "OLAP")
    ops = Page("van-hanh", "Vận hành", "Vận hành")
    stores = Page("cua-hang", "Bản đồ cửa hàng", "Địa lý")
    pages = [overview, trend, olap, ops, stores]
    vendor = col("Nhà cung cấp", "Nhà cung cấp")
    abc = col("Nhà cung cấp", "Nhóm NCC")
    product = col("Sản phẩm", "Nhóm hàng")
    city, store = col("Cửa hàng", "Thành phố"), col("Cửa hàng", "Cửa hàng")
    quarter, month = col("Lịch", "Quý"), col("Lịch", "Tháng")
    for page in pages:
        frame(page, pages)

    overview_kpis(overview, month)
    overview.add("scatterChart", 252, 205, 687, 679, title="Ma trận nhà cung cấp   ·   Doanh thu × biên, cỡ = tồn",
                 objects={"categoryAxis": props(axisScale="log", showAxisTitle=False),
                          "valueAxis": props(showAxisTitle=False), "legend": props(show=True, position="Top", showTitle=False)},
                 query={"Category": [vendor], "Series": [abc], "X": [M("Doanh thu")],
                        "Y": [M("Biên bán – mua")], "Size": [M("Tồn cuối kỳ")], "Tooltips": [M("Trạng thái NCC")]},
                 extra={"filterConfig": {"filters": [
                     measure_filter(overview, "Doanh thu", 2, "50000L"),
                     measure_filter(overview, "Biên bán – mua", 1, "-0.5D"),
                     measure_filter(overview, "Biên bán – mua", 3, "0.9D")]}})
    overview.add("donutChart", 951, 205, 473, 283, title="Cơ cấu ABC",
                 objects={"legend": props(position="RightCenter", showTitle=False), "labels": props(show=True, labelStyle="Percent of total")},
                 query={"Category": [abc], "Y": [M("Doanh thu")]})
    bars = {**LABELS, "dataPoint": props(defaultColor=color(BLUE)), "valueAxis": props(show=False),
            "categoryAxis": props(showAxisTitle=False, fontSize=9)}
    top = overview.add("clusteredBarChart", 951, 500, 473, 384, title="Top 10 NCC   ·   Doanh thu, trạng thái",
                       objects=bars, query={"Category": [vendor], "Y": [M("Doanh thu Top 10")],
                                            "Tooltips": [M("Trạng thái Top 10")]})
    sort_by(top, M("Doanh thu Top 10"), "Descending")

    names = ["Doanh thu", "Tiền mua"]
    for kind, x, y, w, h, title, measures, fmt in [
            ("lineChart", 252, 54, 777, 446, "Doanh thu và tiền mua theo tháng", names,
             {"dataPoint": series(names, [BLUE, ORANGE]), "legend": props(position="RightCenter")}),
            ("clusteredColumnChart", 252, 512, 777, 372, "Tăng trưởng doanh thu MoM", ["Tăng trưởng MoM"],
             {**LABELS, "dataPoint": props(defaultColor=color(BLUE))}),
            ("lineChart", 1041, 512, 383, 372, "Biên theo tháng", ["Biên bán – mua"],
             {"dataPoint": props(defaultColor=color(TEAL)), "lineStyles": props(showMarker=True)})]:
        v = trend.add(kind, x, y, w, h, title=title, query={"Category": [month], "Y": [M(m) for m in measures]},
                      objects={"categoryAxis": props(showAxisTitle=False), "valueAxis": props(showAxisTitle=False), **fmt})
        sort_by(v, month)
    comparison = trend.add("tableEx", 1041, 54, 383, 446, title="So sánh quý",
                           objects={"values": [conditional_font("Biên bán – mua", "Màu biên")],
                                    "grid": props(rowPadding=7), "total": props(show=False)},
                           query={"Values": [quarter, M("Doanh thu"), M("Tăng trưởng QoQ"),
                                             M("Biên bán – mua"), M("Δ Biên so quý trước")]})
    sort_by(comparison, quarter)

    margin = "Biên bán – mua"
    for i, (param, default) in enumerate([
            ("Chọn chỉ số", ref(MT, margin)), ("Chiều hàng", ref("Nhà cung cấp", "Nhóm NCC")),
            ("Chiều cột", ref("Lịch", "Quý"))]):
        slicer(olap, 644 + i * 263, 54, 254, 71, col(param, param), param, single=param != "Chiều hàng", default=[default])
    olap.add("pivotTable", 644, 132, 780, 185, title="Pivot",
             query={"Rows": FP("Chiều hàng", ["Nhóm NCC"]), "Columns": FP("Chiều cột", ["Quý"]),
                    "Values": FP("Chọn chỉ số", [margin])})
    olap.add("pivotTable", 252, 54, 380, 830, title="Khối dữ liệu   ·   Nhóm NCC × nhóm hàng × quý",
             query={"Rows": [abc, product, vendor], "Columns": [quarter], "Values": FP("Chọn chỉ số", [margin])},
             objects={"rowHeaders": props(showExpandCollapseButtons=True), "grid": props(rowPadding=7)})
    olap.add("clusteredColumnChart", 644, 324, 780, 560,
             objects={"legend": props(show=True, position="Top", showTitle=False),
                      "categoryAxis": props(showAxisTitle=False), "valueAxis": props(showAxisTitle=False)},
             query={"Category": FP("Chiều hàng", ["Nhóm NCC"]), "Series": FP("Chiều cột", ["Quý"]),
                    "Y": FP("Chọn chỉ số", [margin])})

    stages = ["Đặt → lô đầu TB", "Lô đầu → nhận đủ TB", "Nhận đủ → hóa đơn TB", "Hóa đơn → thanh toán TB"]
    ops.add("barChart", 252, 54, 777, 173, title="Chu trình đơn mua   ·   Số ngày TB mỗi chặng",
            query={"Y": [M(m) for m in stages], "Tooltips": [M("Số PO")]},
            objects={**LABELS, "valueAxis": props(show=False), "legend": props(position="Top"),
                     "dataPoint": series(stages, ["#81B9FA", "#529DF5", "#236FD7", "#104993"])})
    lead = col("Đơn mua", "Lead (ngày)")
    hist = ops.add("clusteredColumnChart", 1041, 54, 383, 473, title="Phân phối lead time   ·   Đặt → nhận đủ",
                   objects={"dataPoint": props(defaultColor=color(ORANGE)), "categoryAxis": props(showAxisTitle=False)},
                   query={"Category": [lead], "Y": [M("Số PO")]})
    sort_by(hist, lead)
    step = col("Bước cân đối tồn", "Bước")
    flow = ops.add("waterfallChart", 252, 239, 777, 288, title="Cân đối tồn kho   ·   Đầu + nhận − bán = cuối",
                   query={"Category": [step], "Y": [M("Giá trị bước cân đối")]},
                   objects={**LABELS, "legend": props(show=False),
                            "sentimentColors": props(increaseFill=color(BLUE), decreaseFill=color("#DE3D3D"), totalFill=color(TEAL))})
    sort_by(flow, step)
    textbox(ops, 252, 539, 912, 51, [("Cảnh báo nhà cung cấp", 11, INK, True)], fill="#FFFFFF")
    alert_choice = slicer(ops, 1164, 539, 260, 51, col("Lọc cảnh báo", "Lọc cảnh báo"), "Lọc cảnh báo", single=True)
    alert_choice["visual"]["objects"]["header"] = props(show=False)
    alerts = ops.add("tableEx", 252, 590, 1172, 294,
                     objects={"values": [conditional_font("Trạng thái NCC", "Màu cảnh báo"),
                                         conditional_font("Biên bán – mua", "Màu biên")],
                              "grid": props(rowPadding=5), "total": props(show=False)},
                     query={"Values": [M("Trạng thái NCC"), vendor, abc, M("Doanh thu"), M("Biên bán – mua"),
                                       M("Vòng quay tồn (quy năm)"), M("Số ngày cung ứng"), M("Lead time P90"), M("Số PO")]},
                     extra={"filterConfig": {"filters": [measure_filter(ops, "Hiện NCC", 0, "1L")]}})
    sort_by(alerts, M("Trạng thái NCC"))
    alerts["visual"]["query"]["sortDefinition"]["sort"].append({"field": M("Doanh thu")["field"], "direction": "Descending"})

    stores.add("treemap", 960, 54, 464, 431, title="Doanh thu theo thành phố",
               objects={"dataPoint": props(defaultColor=color(BLUE)), "legend": props(show=False)},
               query={"Group": [city], "Values": [M("Doanh thu")]})
    slicer(stores, 960, 497, 204, 63, store, "Chọn cửa hàng", single=True)
    number(stores, 1168, 497, 256, 63, "Tên cửa hàng", 11)
    for i, name in enumerate(["Doanh thu", margin, "Vòng quay tồn (quy năm)", "SL bán"]):
        x, y = 960 + i % 2 * 236, 563 + i // 2 * 63
        textbox(stores, x, y, 228, 55, [(name, 9, MUTED, False)], fill="#FFFFFF")
        number(stores, x+4, y+24, 220, 30, "CH · " + name, 13)
    best = stores.add("clusteredBarChart", 960, 689, 464, 195, title="Top 5 nhà cung cấp",
                      objects=bars, query={"Category": [vendor], "Y": [M("CH · Doanh thu Top 5")]})
    sort_by(best, M("CH · Doanh thu Top 5"), "Descending")
    return pages
