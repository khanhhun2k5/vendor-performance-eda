"""Dựng báo cáo PDF từ các bảng và hình đã sinh (reportlab).

Bố cục theo Guide to becoming a Data Storyteller: mỗi mục mở bằng câu thông điệp,
bảng chỉ giữ cột cần đọc, hình đi kèm chú thích nguồn/phương pháp.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import matplotlib
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

NAVY, BLUE, GRAY, PALE = "#0D2E52", "#0065A4", "#7A8794", "#F0F5F8"

SECTIONS = {
    "1": "1. Chất lượng dữ liệu",
    "2": "2. Phân phối",
    "3": "3. Phân tích đặc trưng",
    "4": "4. Phân tích tương quan",
    "5": "5. Khuynh hướng và mùa vụ",
}


@dataclass
class FigureItem:
    section: str
    title: str
    path: Path


@dataclass
class TableItem:
    section: str
    title: str
    frame: pd.DataFrame
    note: str = ""


@dataclass
class ReportContent:
    title: str
    subtitle: str
    figures: list[FigureItem] = field(default_factory=list)
    tables: list[TableItem] = field(default_factory=list)
    findings: dict[str, list[str]] = field(default_factory=dict)
    run_info: pd.DataFrame | None = None


def _register_fonts() -> tuple[str, str]:
    """Times New Roman (Windows) nếu có, không thì DejaVu Sans đi kèm matplotlib."""
    win = Path("C:/Windows/Fonts")
    pairs = [("TNR", win / "times.ttf", "TNR-B", win / "timesbd.ttf")]
    mpl = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    pairs.append(("DJV", mpl / "DejaVuSans.ttf", "DJV-B", mpl / "DejaVuSans-Bold.ttf"))
    for reg, rp, bold, bp in pairs:
        if rp.exists() and bp.exists():
            if reg not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(reg, str(rp)))
                pdfmetrics.registerFont(TTFont(bold, str(bp)))
            return reg, bold
    return "Helvetica", "Helvetica-Bold"


def _styles(reg: str, bold: str) -> dict[str, ParagraphStyle]:
    return {
        "title": ParagraphStyle("t", fontName=bold, fontSize=20, leading=24, textColor=colors.HexColor(NAVY)),
        "sub": ParagraphStyle("s", fontName=reg, fontSize=11, leading=14, textColor=colors.HexColor(GRAY)),
        "h1": ParagraphStyle("h1", fontName=bold, fontSize=15, leading=19, spaceBefore=6, spaceAfter=6,
                             textColor=colors.HexColor(BLUE)),
        "h2": ParagraphStyle("h2", fontName=bold, fontSize=11, leading=14, spaceBefore=6, spaceAfter=3,
                             textColor=colors.HexColor(NAVY)),
        "body": ParagraphStyle("b", fontName=reg, fontSize=10, leading=13, alignment=TA_LEFT),
        "note": ParagraphStyle("n", fontName=reg, fontSize=8, leading=10, textColor=colors.HexColor(GRAY)),
        "cell": ParagraphStyle("c", fontName=reg, fontSize=7, leading=8.5),
        "cellb": ParagraphStyle("cb", fontName=bold, fontSize=7, leading=8.5, textColor=colors.white),
    }


def _fmt(v) -> str:
    if isinstance(v, float):
        if pd.isna(v):
            return ""
        return f"{v:,.4g}" if abs(v) < 1e6 else f"{v:,.0f}"
    if isinstance(v, int):
        return f"{v:,}"
    s = str(v)
    return s if len(s) <= 80 else s[:77] + "…"


def _table(df: pd.DataFrame, st: dict, width: float, max_rows: int = 25) -> Table:
    d = df.head(max_rows)
    head = [Paragraph(str(c), st["cellb"]) for c in d.columns]
    body = [[Paragraph(_fmt(v).replace("&", "&amp;").replace("<", "&lt;"), st["cell"]) for v in row]
            for row in d.itertuples(index=False)]
    t = Table([head, *body], colWidths=[width / max(len(d.columns), 1)] * len(d.columns), repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(BLUE)),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(PALE)]),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.HexColor(NAVY)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ]))
    return t


def _image(path: Path, max_w: float, max_h: float) -> Image:
    from reportlab.lib.utils import ImageReader
    w, h = ImageReader(str(path)).getSize()
    scale = min(max_w / w, max_h / h)
    return Image(str(path), width=w * scale, height=h * scale)


def build_pdf(content: ReportContent, path: Path) -> Path:
    reg, bold = _register_fonts()
    st = _styles(reg, bold)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm, title=content.title,
                            author="EDA pipeline")
    w, h = doc.width, doc.height

    def footer(canvas, d):
        canvas.saveState()
        canvas.setFont(reg, 8)
        canvas.setFillColor(colors.HexColor(GRAY))
        canvas.drawString(d.leftMargin, 0.8 * cm, content.title)
        canvas.drawRightString(d.leftMargin + d.width, 0.8 * cm, f"Trang {d.page}")
        canvas.restoreState()

    story = [Paragraph(content.title, st["title"]), Spacer(1, 4),
             Paragraph(content.subtitle, st["sub"]), Spacer(1, 4),
             Paragraph(f"Sinh lúc {datetime.now():%Y-%m-%d %H:%M}", st["note"]), Spacer(1, 12)]
    if content.findings:
        story.append(Paragraph("Điểm chính", st["h1"]))
        for sec, items in content.findings.items():
            for it in items:
                story.append(Paragraph(f"• <b>{SECTIONS.get(sec, sec)}</b> — {it}", st["body"]))
    if content.run_info is not None:
        story += [Spacer(1, 10), Paragraph("Thông tin lần chạy", st["h2"]),
                  _table(content.run_info, st, w, max_rows=60)]
    for sec, name in SECTIONS.items():
        tabs = [t for t in content.tables if t.section == sec]
        figs = [f for f in content.figures if f.section == sec and f.path.exists()]
        if not tabs and not figs:
            continue
        story += [PageBreak(), Paragraph(name, st["h1"])]
        for it in content.findings.get(sec, []):
            story.append(Paragraph("• " + it, st["body"]))
        for t in tabs:
            block = [Paragraph(t.title, st["h2"]), _table(t.frame, st, w)]
            if t.note:
                block.append(Paragraph(t.note, st["note"]))
            story += [KeepTogether(block[:2]), *block[2:], Spacer(1, 6)]
        for f in figs:
            story += [KeepTogether([Paragraph(f.title, st["h2"]), _image(f.path, w, h * 0.42)]), Spacer(1, 8)]
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return path
