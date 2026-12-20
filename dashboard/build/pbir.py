"""Các khối dựng trang báo cáo theo định dạng PBIR: trường dữ liệu, visual, nút, bộ lọc, bookmark."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

from .measures import BLUE, INK, MEASURES
from .model import MEASURE_TABLE, SCHEMA

MEASURE_NAMES = {m[1] for m in MEASURES}
VISUAL_SCHEMA = f"{SCHEMA}/item/report/definition/visualContainer/2.13.0/schema.json"
PAGE_SCHEMA = f"{SCHEMA}/item/report/definition/page/2.1.0/schema.json"
NAVY, WHITE, PAPER, MUTED = "#0D2F52", "#FFFFFF", "#F3F5F8", "#5A6672"
FONT = "'''Segoe UI'', wf_segoe-ui_normal, helvetica, arial, sans-serif'"
FONT_BOLD = "'''Segoe UI Semibold'', wf_segoe-ui_semibold, helvetica, arial, sans-serif'"


def uid(*parts: str) -> str:
    return hashlib.sha1("/".join(parts).encode()).hexdigest()[:20]


# ---------------------------------------------------------------- biểu thức
def lit(value) -> dict:
    """Hằng số PBIR: bool, int (L), float (D) hoặc chữ."""
    if isinstance(value, bool):
        text = str(value).lower()
    elif isinstance(value, int):
        text = f"{value}L"
    elif isinstance(value, float):
        text = f"{value:g}D"
    else:
        text = "'" + value.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": text}}}


def raw(text: str) -> dict:
    return {"expr": {"Literal": {"Value": text}}}


def ref(name: str) -> dict:
    """``"Doanh thu"`` là measure; ``"Lịch.Tháng"`` là cột."""
    if name in MEASURE_NAMES:
        return {"Measure": {"Expression": {"SourceRef": {"Entity": MEASURE_TABLE}}, "Property": name}}
    table, col = name.split(".", 1)
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}}


def query_ref(name: str) -> str:
    return f"{MEASURE_TABLE}.{name}" if name in MEASURE_NAMES else name


def color(value: str) -> dict:
    """Màu cố định (#...) hoặc màu do measure trả về (định dạng có điều kiện)."""
    return {"solid": {"color": {"expr": ref(value)} if value in MEASURE_NAMES else lit(value)}}


def props(selector: dict | None = None, **values) -> dict:
    out = {"properties": {k: v if isinstance(v, dict) else lit(v) for k, v in values.items()}}
    return out | ({"selector": selector} if selector else {})


DEFAULT = {"id": "default"}
EACH = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}


def gradient(measure: str, low: str, high: str) -> dict:
    def stop(c: str) -> dict:
        return {"color": {"Literal": {"Value": f"'{c}'"}}}
    rule = {"linearGradient2": {"min": stop(low), "max": stop(high), "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'noColor'"}}}}}
    return {"solid": {"color": {"expr": {"FillRule": {"Input": ref(measure), "FillRule": rule}}}}}


# ---------------------------------------------------------------- bộ lọc
def in_filter(table: str, col: str, values: list[str]) -> dict:
    """``values`` là hằng số PBIR sẵn dạng, ví dụ ``"'A'"`` hoặc ``"2024L"``."""
    column = {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": col}}
    return {"Version": 2, "From": [{"Name": "t", "Entity": table, "Type": 0}],
            "Where": [{"Condition": {"In": {"Expressions": [column], "Values": [[{"Literal": {"Value": v}}] for v in values]}}}]}


def categorical(owner: str, name: str, values: list[str]) -> dict:
    table, col = name.split(".", 1)
    return {"name": uid(owner, "filter", name), "field": ref(name), "type": "Categorical", "filter": in_filter(table, col, values), "howCreated": "User",
            "isHiddenInViewMode": True}


def at_least_one(owner: str, measure: str) -> dict:
    """Chỉ giữ dòng có measure từ 1 trở lên."""
    cond = {"Comparison": {"ComparisonKind": 2, "Left": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": measure}},
                           "Right": {"Literal": {"Value": "1L"}}}}
    return {"name": uid(owner, "filter", measure), "field": ref(measure), "type": "Advanced", "howCreated": "User",
            "filter": {"Version": 2, "From": [{"Name": "m", "Entity": MEASURE_TABLE, "Type": 0}], "Where": [{"Condition": cond}]}}


def top_n(owner: str, name: str, n: int, by: str) -> dict:
    table, col = name.split(".", 1)
    column = {"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": col}}
    value = {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": by}}
    sources = [{"Name": "t", "Entity": table, "Type": 0}, {"Name": "m", "Entity": MEASURE_TABLE, "Type": 0}]
    query = {"Version": 2, "From": sources, "Select": [column | {"Name": "field"}], "OrderBy": [{"Direction": 2, "Expression": value}], "Top": n}
    return {"name": uid(owner, "top", name), "field": ref(name), "type": "TopN", "howCreated": "User", "filter": {
        "Version": 2, "From": [{"Name": "subquery", "Expression": {"Subquery": {"Query": query}}, "Type": 2}, sources[0]],
        "Where": [{"Condition": {"In": {"Expressions": [column], "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}


# ---------------------------------------------------------------- trang
@dataclass
class Page:
    """Một trang báo cáo. ``kind``: dashboard, info, detail hoặc tooltip."""
    key: str
    title: str
    kind: str = "dashboard"
    width: int = 1280
    height: int = 720
    visuals: list[dict] = field(default_factory=list)
    filters: list[dict] = field(default_factory=list)
    drill: str | None = None                     # trường nhận drill-through
    inside: tuple[str, float, float] | None = None   # nhóm đang chứa: (tên, x, y)

    @property
    def name(self) -> str:
        return uid("page", self.key)

    def add(self, key: str, box: tuple[float, float, float, float], body: dict, parent: str | None = None, hidden: bool = False) -> str:
        x, y, w, h = box
        if self.inside and parent is None:
            parent, x, y = self.inside[0], x - self.inside[1], y - self.inside[2]
        z = 1000 * (len(self.visuals) + 1)
        name = uid(self.key, key)
        self.visuals.append({"$schema": VISUAL_SCHEMA, "name": name, "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}, **body}
                            | ({"parentGroupName": parent} if parent else {}) | ({"isHidden": True} if hidden else {}))
        return name

    def definition(self) -> dict:
        out = {"$schema": PAGE_SCHEMA, "name": self.name, "displayName": self.title, "displayOption": "FitToPage", "height": self.height, "width": self.width,
               "objects": {"background": [props(color=color(WHITE if self.kind == "tooltip" else PAPER), transparency=0.0)],
                           "outspace": [props(color=color(PAPER), transparency=0.0)]}}
        filters = list(self.filters)
        if self.kind in ("detail", "tooltip"):
            out |= {"visibility": "HiddenInViewMode", "type": "Drillthrough" if self.kind == "detail" else "Tooltip"}
            binding = {"name": uid(self.key, "binding"), "type": out["type"]}
            if self.drill:
                bound = uid(self.key, "drill")
                filters.append({"name": bound, "field": ref(self.drill), "type": "Categorical", "howCreated": "Drillthrough"})
                binding["parameters"] = [{"name": uid(self.key, "parameter"), "boundFilter": bound, "fieldExpr": ref(self.drill)}]
            out["pageBinding"] = binding
        if filters:
            out["filterConfig"] = {"filters": filters}
        return out


# ---------------------------------------------------------------- khung visual
def _title(text: str, size: float, ink: str, bold: bool = True, fixed: bool = False) -> dict:
    value = {"expr": ref(text)} if text in MEASURE_NAMES and not fixed else lit(text)
    return props(show=True, text=value, fontSize=size, fontColor=color(ink), fontFamily=raw(FONT_BOLD if bold else FONT), titleWrap=True)


HIDDEN = [props(show=False)]
BARE = {"title": HIDDEN, "background": HIDDEN, "border": HIDDEN, "dropShadow": HIDDEN, "visualHeader": HIDDEN, "visualTooltip": HIDDEN,
        "padding": [props(top=0.0, bottom=0.0, left=0.0, right=0.0)]}


def link(kind: str, target: str = "", tip: str = "", disabled: str = "") -> list[dict]:
    """Hành động của nút. ``kind``: PageNavigation, Bookmark, Drillthrough, Back hoặc ClearAllSlicers."""
    slot = {"PageNavigation": "navigationSection", "Bookmark": "bookmark", "Drillthrough": "drillthroughSection"}.get(kind)
    values = {"show": True, "type": kind} | ({slot: target} if slot else {})
    if kind == "Drillthrough":
        values |= {"enabledTooltip": tip, "disabledTooltip": disabled}
    elif tip:
        values["tooltip"] = tip
    return [props(**values)]


def visual(kind: str, objects: dict | None = None, container: dict | None = None, roles: dict[str, list[str]] | None = None,
           names: dict[str, str] | None = None, active: list[str] | None = None, sort: tuple[str, str] | None = None,
           filters: list[dict] | None = None, parameter: tuple[str, str] | None = None, sync: str | None = None) -> dict:
    """Thân ``visual.json``. ``active``: cấp đang mở của trục có drill; ``parameter``: (vai trò, cột field parameter)."""
    body: dict = {"visualType": kind}
    if roles:
        state = {}
        for role, fields in roles.items():
            items = []
            for f in fields:
                item = {"field": ref(f), "queryRef": query_ref(f), "nativeQueryRef": f.split(".", 1)[-1] if f not in MEASURE_NAMES else f}
                if names and f in names:
                    item["displayName"] = names[f]
                if active is not None and f not in MEASURE_NAMES:
                    item["active"] = f in active
                items.append(item)
            state[role] = {"projections": items}
            if parameter and parameter[0] == role:
                state[role]["fieldParameters"] = [{"parameterExpr": ref(parameter[1]), "index": 0, "length": 1}]
        body["query"] = {"queryState": state}
        if sort:
            body["query"]["sortDefinition"] = {"sort": [{"field": ref(sort[0]), "direction": sort[1]}]}
    if objects:
        body["objects"] = objects
    body["visualContainerObjects"] = container or {}
    if sync:
        body["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
    body["drillFilterOtherVisuals"] = True
    return {"visual": body} | ({"filterConfig": {"filters": filters}} if filters else {})


def card(title: str, alt: str = "", tooltip: str | None = None) -> dict:
    """Khung trắng có tiêu đề cho biểu đồ."""
    out = {"title": [_title(title, 11.0, NAVY)], "general": [props(altText=alt or ("Biểu đồ " + title if title not in MEASURE_NAMES else {"expr": ref(title)}))]}
    if tooltip:
        out["visualTooltip"] = [props(show=True, type="Canvas", section=tooltip)]
    return out


def kpi(label: str, measure: str, sub: str | None = None, sub_color: str = MUTED, ink: str = NAVY) -> dict:
    """Thẻ chỉ số: nhãn, giá trị lớn, dòng giải thích."""
    box = {"title": [_title(label, 10.0, MUTED, fixed=True)], "general": [props(altText=f"Chỉ số {label}")],
           "padding": [props(top=6.0, bottom=2.0, left=12.0, right=6.0)]}
    if sub:
        value = {"expr": ref(sub)} if sub in MEASURE_NAMES else lit(sub)
        box["subTitle"] = [props(show=True, text=value, fontSize=9.0, fontColor=color(sub_color), fontFamily=raw(FONT), titleWrap=True)]
    flat = {"paddingUniform": 0, "paddingIndividual": False}
    objects = {
        "value": [props(DEFAULT, fontSize=18.0, fontFamily=raw(FONT_BOLD), fontColor=color(ink), horizontalAlignment="left", labelDisplayUnits=1.0)],
        "label": [props(DEFAULT, show=False)], "outline": [props(DEFAULT, show=False)], "divider": [props(DEFAULT, show=False)],
        "layout": [props(DEFAULT, backgroundShow=False, **flat)], "padding": [props(DEFAULT, **flat)], "cardCalloutArea": [props(DEFAULT, **flat)],
        "fillCustom": [props(show=False)]}
    return visual("cardVisual", objects, box, {"Data": [measure]})


def label(text: str, size: float = 10.0, ink: str = INK, bold: bool = False, align: str = "left") -> dict:
    """Một dòng chữ. Measure thì chữ đổi theo bộ lọc (dùng nút không có hành động, vì ô chữ không nhận measure)."""
    if text in MEASURE_NAMES:
        style = props(DEFAULT, text={"expr": ref(text)}, fontColor=color(ink), fontSize=float(size), horizontalAlignment=align, verticalAlignment="middle",
                      fontFamily=raw(FONT_BOLD if bold else FONT), leftMargin=4, rightMargin=4)
        return visual("actionButton", {"icon": HIDDEN, "outline": HIDDEN, "fill": HIDDEN, "text": [props(show=True), style]}, BARE)
    return rich([[(text, {"size": size, "ink": ink, "bold": bold})]], align)


def rich(lines: list[list[tuple[str, dict]]], align: str = "left") -> dict:
    """Nhiều đoạn chữ; mỗi đoạn là danh sách (chữ, {size, ink, bold})."""
    def run(text: str, style: dict) -> dict:
        css = {"fontFamily": "Segoe UI", "fontSize": f"{style.get('size', 10)}pt", "color": style.get("ink", INK)}
        return {"value": text, "textStyle": css | ({"fontWeight": "bold"} if style.get("bold") else {})}
    paragraphs = [{"textRuns": [run(t, s) for t, s in line], "horizontalTextAlignment": align} for line in lines]
    return visual("textbox", {"general": [{"properties": {"paragraphs": paragraphs}}]}, BARE)


def panel(fill: str, radius: int = 0, shadow: bool = False) -> dict:
    """Nền trang trí, không nhận thao tác."""
    objects = {"shape": [props(tileShape="rectangleRounded" if radius else "rectangle", **({"rectangleRoundedCurve": radius} if radius else {}))],
               "outline": [props(show=False)], "fill": [props(show=True), props(DEFAULT, fillColor=color(fill), transparency=0.0)]}
    return visual("shape", objects, BARE | ({"dropShadow": [props(show=True, preset="BottomRight")]} if shadow else {}))


def icon(name: str, action: list[dict] | None = None, alt: str = "") -> dict:
    """Biểu tượng SVG trong ``RegisteredResources``; có thể kèm hành động."""
    image = {"image": {"name": lit(f"{name}.svg"), "url": {"expr": {"ResourcePackageItem": {
        "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": f"{name}.svg"}}}, "scaling": lit("Normal")}}
    extra = ({"visualLink": action} if action else {}) | ({"general": [props(altText=alt)]} if alt else {})
    return visual("image", {"image": [{"properties": {"sourceFile": image, "fit": lit("Fit")}}]}, BARE | extra)


def button(text: str, action: list[dict], fill: str = BLUE, ink: str = WHITE, size: float = 9.0, align: str = "center", radius: int = 4) -> dict:
    """Nút chữ (Call to Action). Trạng thái ``disabled`` dùng cho drill-through khi chưa chọn dữ liệu."""
    def state(i: str, bg: str, fg: str) -> tuple[dict, dict]:
        return props({"id": i}, fillColor=color(bg), transparency=0.0), props({"id": i}, text=text, fontColor=color(fg), fontSize=size, horizontalAlignment=align,
                                                                           fontFamily=raw(FONT_BOLD), leftMargin=8, rightMargin=8)
    states = [state("default", fill, ink), state("hover", NAVY, WHITE), state("disabled", "#E3E8ED", MUTED)]
    objects = {"icon": [props(show=False)], "outline": [props(show=False)], "fill": [props(show=True), *[s[0] for s in states]],
               "text": [props(show=True), *[s[1] for s in states]],
               "shape": [props(tileShape="rectangleRounded", rectangleRoundedCurve=radius)]}
    return visual("actionButton", objects, BARE | {"visualLink": action, "general": [props(altText=text)]})


def slicer(title: str, name: str, sync: str | None = None, default: tuple[str, str, str] | None = None, single: bool = False) -> dict:
    """Bộ lọc thả xuống. ``default``: (bảng, cột, hằng số) chọn sẵn."""
    objects = {"data": [props(mode="Dropdown")], "header": [props(show=True, text=title, fontColor=color(NAVY), textSize=9.0, fontFamily=raw(FONT_BOLD))],
               "items": [props(textSize=9.0, fontColor=color(INK), fontFamily=raw(FONT))],
               "selection": [props(singleSelect=single, strictSingleSelect=single, selectAllCheckboxEnabled=not single)]}
    if default:
        objects["general"] = [{"properties": {"filter": {"filter": in_filter(default[0], default[1], [default[2]])}}}]
    box = {"title": HIDDEN, "background": HIDDEN, "dropShadow": HIDDEN, "border": HIDDEN, "visualHeader": HIDDEN, "general": [props(altText=f"Bộ lọc {title}")],
           "padding": [props(top=0.0, bottom=0.0, left=0.0, right=0.0)]}
    return visual("slicer", objects, box, {"Values": [name]}, sync=sync)


def group(title: str) -> dict:
    return {"visualGroup": {"displayName": title, "groupMode": "ScaleMode", "objects": {"background": [props(show=False)]}}}


def bookmark(page: Page, key: str, title: str, groups: dict[str, bool]) -> dict:
    """Bookmark hiện (True) hoặc ẩn (False) các nhóm; không đụng tới dữ liệu đang lọc."""
    return {"$schema": f"{SCHEMA}/item/report/definition/bookmark/2.1.0/schema.json", "displayName": title, "name": uid(page.key, "bookmark", key),
            "options": {"applyOnlyToTargetVisuals": True, "targetVisualNames": list(groups), "suppressData": True, "suppressActiveSection": True},
            "explorationState": {"version": "1.3", "activeSection": page.name, "sections": {page.name: {
                "visualContainers": {}, "visualContainerGroups": {g: {"isHidden": not show} for g, show in groups.items()}}}}}
