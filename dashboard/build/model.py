"""Ghi mô hình ngữ nghĩa ra TMDL từ khai báo ở ``tables.py`` và ``measures.py``."""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from .export_data import OUT
from .measures import MEASURES, Dynamic
from .tables import CALCULATED, FIELD_PARAM, HIERARCHIES, RELATIONSHIPS, TABLES

NS = uuid.UUID("5b0c7f0e-5d0c-4a52-9a57-2f0f3c6f6c12")
MEASURE_TABLE = "Chỉ số"
TYPES = {"i": ("int64", "Int64.Type"), "f": ("double", "type number"), "s": ("string", "type text"), "d": ("dateTime", "type date")}
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"


def tag(*parts: str) -> str:
    """Mã định danh cố định theo tên, để dựng lại không làm đổi tệp."""
    return str(uuid.uuid5(NS, "/".join(parts)))


def quoted(name: str) -> str:
    return "'" + name.replace("'", "''") + "'"


def put(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8", newline="\n")


def platform(kind: str, name: str) -> str:
    return json.dumps({"$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json", "metadata": {"type": kind, "displayName": name},
                       "config": {"version": "2.0", "logicalId": tag(kind, name)}}, ensure_ascii=False, indent=2)


def _column(table: str, name: str, source: str, kind: str, opt: dict) -> list[str]:
    out = [f"\tcolumn {quoted(name)}", f"\t\tdataType: {TYPES[kind][0]}"]
    if opt.get("key"):
        out.append("\t\tisKey")
    if opt.get("hide") or opt.get("sum"):
        out.append("\t\tisHidden")
    if kind in "id":
        out.append(f"\t\tformatString: {'0' if kind == 'i' else 'dd/mm/yyyy'}")
    out += [f"\t\tlineageTag: {tag(table, name)}", f"\t\tsummarizeBy: {'sum' if opt.get('sum') else 'none'}", f"\t\tsourceColumn: {source}"]
    if opt.get("sort"):
        out.append(f"\t\tsortByColumn: {quoted(opt['sort'])}")
    out += ["", "\t\tannotation SummarizationSetBy = User", ""]
    if kind == "d":  # thiếu hai dòng này Desktop hiện ngày dạng dài "31 Tháng Mười 2024"
        out += ["\t\tannotation UnderlyingDateTimeDataType = Date", "", '\t\tannotation PBI_FormatHint = {"isDateTimeCustom":true}', ""]
    return out


def _measure(folder: str, name: str, dax: str, fmt: str | Dynamic | None, note: str) -> list[str]:
    out = [f"\t/// {note}", f"\tmeasure {quoted(name)} = {dax}"]
    if isinstance(fmt, str):
        out.append(f"\t\tformatString: {fmt}")
    out += [f"\t\tdisplayFolder: {folder}", f"\t\tlineageTag: {tag('measure', name)}", ""]
    if isinstance(fmt, Dynamic):
        out += [f"\t\tformatStringDefinition = {fmt.dax}", ""]
    return out


def _import_table(name: str) -> str:
    file, cols = TABLES[name]
    out = [f"table {quoted(name)}", f"\tlineageTag: {tag(name)}", *(["\tdataCategory: Time"] if name == "Lịch" else []), ""]
    for col in cols:
        out += _column(name, *col)
    if name in HIERARCHIES:
        title, levels = HIERARCHIES[name]
        out += [f"\thierarchy {quoted(title)}", f"\t\tlineageTag: {tag(name, 'hierarchy', title)}", ""]
        for level in levels:
            out += [f"\t\tlevel {quoted(level)}", f"\t\t\tlineageTag: {tag(name, title, level)}", f"\t\t\tcolumn: {quoted(level)}", ""]
    types = ", ".join(f'{{"{source}", {TYPES[kind][1]}}}' for _, source, kind, _ in cols)
    pad = "\t" * 4
    return "\n".join([*out, f"\tpartition {quoted(name)} = m", "\t\tmode: import", "\t\tsource =", f"{pad}let",
                      f'{pad}    Nguon = Parquet.Document(File.Contents(ThuMucDuLieu & "{file}.parquet")),',
                      f"{pad}    KieuCot = Table.TransformColumnTypes(Nguon, {{{types}}})", f"{pad}in", f"{pad}    KieuCot", "",
                      "\tannotation PBI_ResultType = Table"])


def _calculated_table(name: str) -> str:
    dax, cols = CALCULATED[name]
    out = [f"table {quoted(name)}", f"\tlineageTag: {tag(name)}", ""]
    for col, _, kind, opt in cols:
        out += _column(name, col, f"[{col}]", kind, opt)
    return "\n".join([*out, f"\tpartition {quoted(name)} = calculated", "\t\tmode: import", f"\t\tsource = {dax}"])


def _field_parameter() -> str:
    name, rows = FIELD_PARAM
    field, order = f"{name} (trường)", f"{name} (thứ tự)"
    body = ", ".join(f'("{label}", NAMEOF({quoted(t)}[{c}]), {i})' for i, (label, t, c) in enumerate(rows))

    def col(title: str, dtype: str, source: str, *extra: str) -> list[str]:
        return [f"\tcolumn {quoted(title)}", f"\t\tdataType: {dtype}", *extra, f"\t\tlineageTag: {tag(name, title)}", "\t\tsummarizeBy: none",
                f"\t\tsourceColumn: [{source}]"]

    return "\n".join([
        f"table {quoted(name)}", f"\tlineageTag: {tag(name)}", "",
        *col(name, "string", "Value1"), f"\t\tsortByColumn: {quoted(order)}", "", "\t\trelatedColumnDetails", f"\t\t\tgroupByColumn: {quoted(field)}", "",
        *col(field, "string", "Value2", "\t\tisHidden"), f"\t\tsortByColumn: {quoted(order)}", "",
        "\t\textendedProperty ParameterMetadata =", "\t\t\t\t{", '\t\t\t\t  "version": 3,', '\t\t\t\t  "kind": 2', "\t\t\t\t}", "",
        *col(order, "int64", "Value3", "\t\tisHidden", "\t\tformatString: 0"), "",
        f"\tpartition {quoted(name)} = calculated", "\t\tmode: import", f"\t\tsource = {{{body}}}"])


def _measure_table() -> str:
    out = [f"table {quoted(MEASURE_TABLE)}", f"\tlineageTag: {tag(MEASURE_TABLE)}", ""]
    for m in MEASURES:
        out += _measure(*m)
    out += _column(MEASURE_TABLE, "Trống", "[Trống]", "s", {"hide": True})
    return "\n".join([*out, f"\tpartition {quoted(MEASURE_TABLE)} = calculated", "\t\tmode: import", '\t\tsource = ROW("Trống", BLANK())'])


def write(folder: Path, name: str) -> None:
    """Ghi lại thư mục ``definition``; phần đệm ``.pbi`` của Power BI Desktop được giữ."""
    definition = folder / "definition"
    if definition.exists():
        shutil.rmtree(definition)
    put(folder / "definition.pbism", json.dumps({"$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2",
                                                 "settings": {}}, indent=2))
    put(folder / ".platform", platform("SemanticModel", name))
    tables = {n: _import_table(n) for n in TABLES} | {n: _calculated_table(n) for n in CALCULATED}
    tables |= {FIELD_PARAM[0]: _field_parameter(), MEASURE_TABLE: _measure_table()}
    for title, content in tables.items():
        put(definition / "tables" / f"{title}.tmdl", content)
    put(definition / "database.tmdl", "database\n\tcompatibilityLevel: 1606")
    put(definition / "model.tmdl", "\n".join([
        "model Model", "\tculture: vi-VN", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tdiscourageImplicitMeasures", "\tsourceQueryCulture: vi-VN",
        "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "", "annotation __PBI_TimeIntelligenceEnabled = 0", "",
        'annotation PBI_ProTooling = ["DevMode"]', "", *[f"ref table {quoted(n)}" for n in tables]]))
    put(definition / "expressions.tmdl", f'expression ThuMucDuLieu = "{OUT}\\" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {tag('ThuMucDuLieu')}\n\n\tannotation PBI_ResultType = Text")
    put(definition / "relationships.tmdl", "\n".join(
        f"relationship {tag(*r)}\n\tfromColumn: {quoted(r[0])}.{quoted(r[1])}\n\ttoColumn: {quoted(r[2])}.{quoted(r[3])}\n" for r in RELATIONSHIPS))
