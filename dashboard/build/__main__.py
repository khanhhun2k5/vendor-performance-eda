"""Dựng dự án Power BI.

    python -m build              # xuất dữ liệu, rồi ghi mô hình và báo cáo
    python -m build --no-data    # chỉ ghi lại mô hình và báo cáo
"""
from __future__ import annotations

import argparse
import json
import shutil
from collections import Counter
from pathlib import Path

import duckdb

from . import export_data, model, pages
from .pbir import Page

HOME = Path(__file__).resolve().parents[1]
ASSETS = HOME / "assets"
NAME = "KhoDuLieu"
BASE_THEME = "CY26SU05"
DEFINITION = f"{model.SCHEMA}/item/report/definition"

KINDS = {"areaChart": "Miền", "stackedAreaChart": "Miền chồng", "columnChart": "Cột", "clusteredColumnChart": "Cột nhóm", "barChart": "Thanh ngang",
         "clusteredBarChart": "Thanh ngang", "hundredPercentStackedBarChart": "Thanh chồng 100%", "lineChart": "Đường", "pivotTable": "Ma trận nhiệt",
         "tableEx": "Bảng cảnh báo", "treemap": "Treemap", "decompositionTreeVisual": "Cây phân rã", "waterfallChart": "Thác nước",
         "scatterChart": "Bong bóng", "gauge": "Đồng hồ đo", "funnel": "Phễu", "donutChart": "Vành khuyên"}


def catalog(all_pages: list[Page]) -> None:
    """Đếm dashboard, biểu đồ, thẻ và bộ lọc từ chính các trang vừa dựng, rồi xuất cho trang Thống kê dự án."""
    by_key = {p.key: p for p in all_pages}
    rows, kinds = [], []
    for i, (key, name, _, kind, ask, who) in enumerate(pages.DASHBOARDS, 1):
        n = Counter(v["visual"]["visualType"] for v in by_key[key].visuals if "visual" in v)
        charts = {k: c for k, c in n.items() if k in KINDS}
        rows.append((i, name, kind, ask, who, sum(charts.values()), n["cardVisual"], n["slicer"]))
        kinds += [(KINDS[k], name, c) for k, c in charts.items()]
    con = duckdb.connect()
    for file, cols, data in (("danh_muc", ["Thứ tự", "Dashboard", "Loại", "Câu hỏi", "Người dùng", "Số biểu đồ", "Số thẻ chỉ số", "Số bộ lọc"], rows),
                             ("loai_bieu_do", ["Loại biểu đồ", "Dashboard", "Số lượng"], kinds)):
        types = ", ".join(f'"{c}" {"BIGINT" if isinstance(v, int) else "VARCHAR"}' for c, v in zip(cols, data[0]))
        con.execute(f"CREATE TABLE {file} ({types})")
        con.executemany(f"INSERT INTO {file} VALUES ({', '.join('?' * len(cols))})", data)
        con.execute(f"COPY {file} TO '{(export_data.OUT / file).as_posix()}.parquet' (FORMAT parquet, COMPRESSION snappy)")


def write_report(folder: Path, all_pages: list[Page], bookmarks: list[dict]) -> None:
    def dump(path: Path, data: dict) -> None:
        model.put(path, json.dumps(data, ensure_ascii=False, indent=2))

    for old in (folder / "definition", folder / "StaticResources"):
        if old.exists():
            shutil.rmtree(old)
    registered, base = folder / "StaticResources/RegisteredResources", folder / "StaticResources/SharedResources/BaseThemes"
    registered.mkdir(parents=True)
    base.mkdir(parents=True)
    shutil.copy(ASSETS / f"{BASE_THEME}.json", base)
    shutil.copy(ASSETS / "theme.json", registered / "theme.json")
    images = sorted([*(ASSETS / "icons").glob("*.svg"), ASSETS / "logo.svg"])
    for image in images:
        shutil.copy(image, registered)

    definition = folder / "definition"
    dump(folder / "definition.pbir", {"$schema": f"{model.SCHEMA}/item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
                                      "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    model.put(folder / ".platform", model.platform("Report", NAME))
    dump(definition / "version.json", {"$schema": f"{DEFINITION}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    at = {"visual": "2.9.0", "report": "3.3.0", "page": "2.3.1"}
    dump(definition / "report.json", {
        "$schema": f"{DEFINITION}/report/3.3.0/schema.json",
        "themeCollection": {"baseTheme": {"name": BASE_THEME, "reportVersionAtImport": at, "type": "SharedResources"},
                            "customTheme": {"name": "theme.json", "reportVersionAtImport": at, "type": "RegisteredResources"}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources", "items": [{"name": BASE_THEME, "path": f"BaseThemes/{BASE_THEME}.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources", "items": [
                {"name": "theme.json", "path": "theme.json", "type": "CustomTheme"}, *[{"name": i.name, "path": i.name, "type": "Image"} for i in images]]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized", "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": False, "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True, "locale": "vi-VN"}})
    dump(definition / "pages/pages.json", {"$schema": f"{DEFINITION}/pagesMetadata/1.1.0/schema.json", "pageOrder": [p.name for p in all_pages],
                                           "activePageName": all_pages[0].name, "landingPageName": all_pages[0].name})
    for page in all_pages:
        dump(definition / "pages" / page.name / "page.json", page.definition())
        for v in page.visuals:
            dump(definition / "pages" / page.name / "visuals" / v["name"] / "visual.json", v)
    dump(definition / "bookmarks/bookmarks.json", {"$schema": f"{DEFINITION}/bookmarksMetadata/1.0.0/schema.json", "items": [{"name": b["name"]} for b in bookmarks]})
    for b in bookmarks:
        dump(definition / "bookmarks" / f"{b['name']}.bookmark.json", b)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--no-data", action="store_true", help="không xuất lại dữ liệu từ kho")
    if not parser.parse_args().no_data:
        export_data.export()
    all_pages, bookmarks = pages.build()
    catalog(all_pages)
    model.write(HOME / f"{NAME}.SemanticModel", NAME)
    write_report(HOME / f"{NAME}.Report", all_pages, bookmarks)
    model.put(HOME / f"{NAME}.pbip", json.dumps({
        "$schema": f"{model.SCHEMA}/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
        "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}}, indent=2))
    print(f"Đã ghi {len(all_pages)} trang, {sum(len(p.visuals) for p in all_pages)} đối tượng, {len(bookmarks)} bookmark vào {HOME}")


if __name__ == "__main__":
    main()
