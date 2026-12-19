"""Chạy Data Analysis ToolPak của Excel qua COM trên một phiên Excel riêng; biểu đồ là biểu đồ gốc của Excel."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

FIELDS = {"daily_sold": "Bán bình quân ngày", "end_qty": "Tồn cuối", "received": "Nhập", "begin_qty": "Tồn đầu", "sku_count": "Số mặt hàng"}
ATP = "ATPVBAEN.XLAM!"
NAVY, ACCENT = 0x522F0D, 0x0248CC   # BGR của #0D2F52 và #CC4802


def run_toolpak(stores: pd.DataFrame, xlsx: Path, png: Path, pdf: Path, focus: tuple[int, ...]) -> dict[str, float]:
    """Ghi dữ liệu cửa hàng, chạy Descriptive Statistics, Correlation, Regression; xuất biểu đồ phân tán."""
    import win32com.client as com

    d = stores.assign(hot=stores["store"].isin(focus)).sort_values("hot", kind="stable")
    n, k = len(d), int((~d["hot"]).sum())
    data = [("Cửa hàng", *FIELDS.values())] + [tuple(float(v) for v in r) for r in d[["store", *FIELDS]].to_numpy()]
    app = com.DispatchEx("Excel.Application")
    try:
        app.Visible = False
        app.DisplayAlerts = False
        lib = app.LibraryPath + "\\Analysis\\"
        app.RegisterXLL(lib + "ANALYS32.XLL")
        app.Workbooks.Open(lib + "ATPVBAEN.XLAM").RunAutoMacros(1)
        wb = app.Workbooks.Add()
        ws = wb.Worksheets(1)
        ws.Name = "Data"
        ws.Range(ws.Cells(1, 1), ws.Cells(n + 1, len(FIELDS) + 1)).Value = data
        out = {}
        for name in ("Descriptive", "Correlation", "Regression"):
            out[name] = wb.Worksheets.Add(After=wb.Worksheets(wb.Worksheets.Count))
            out[name].Name = name
        ws.Activate()
        rng = ws.Range(f"B1:F{n + 1}")
        app.Run(ATP + "Descr", rng, out["Descriptive"].Range("A1"), "C", True, True)
        app.Run(ATP + "Mcorrel", rng, out["Correlation"].Range("A1"), "C", True)
        app.Run(ATP + "Regress", ws.Range(f"C1:C{n + 1}"), ws.Range(f"B1:B{n + 1}"), False, True, 95,
                out["Regression"].Range("A1"), False, False, False, False)
        for s in wb.Worksheets:
            s.Columns.AutoFit()
        reg = out["Regression"]
        res = {"r2": reg.Range("B5").Value, "intercept": reg.Range("B17").Value, "slope": reg.Range("B18").Value}
        _scatter(wb, ws, n, k, d["store"].astype(int).tolist(), res["r2"], pdf)
        ws.Activate()
        wb.SaveAs(str(xlsx), 51)
        wb.Close(False)
    finally:
        app.Quit()
    _crop(pdf, png)
    return res


def _crop(pdf: Path, png: Path) -> None:
    """Cắt lề trắng của trang in Excel rồi lưu lại PDF và PNG 300 dpi."""
    import pymupdf
    from PIL import Image, ImageChops

    doc = pymupdf.open(stream=pdf.read_bytes(), filetype="pdf")
    page = doc[0]
    pix = page.get_pixmap(dpi=72)
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    x0, y0, x1, y1 = ImageChops.difference(img, Image.new("RGB", img.size, "white")).getbbox()
    box = pymupdf.Rect(x0 - 8, y0 - 8, x1 + 8, y1 + 8) & page.rect
    page.set_cropbox(box)
    page.get_pixmap(dpi=300).save(png)
    doc.save(pdf)
    doc.close()


def _scatter(wb, ws, n: int, k: int, stores: list[int], r2: float, pdf: Path) -> None:
    ch = wb.Charts.Add(After=wb.Worksheets(wb.Worksheets.Count))
    ch.Name = "Scatter"
    ch.ChartType = -4169                                   # xlXYScatter
    while ch.SeriesCollection().Count:
        ch.SeriesCollection(1).Delete()
    for title, a, b, color, size in (("Tất cả", 2, n + 1, NAVY, 8), ("Vượt mức", k + 2, n + 1, ACCENT, 12)):
        s = ch.SeriesCollection().NewSeries()
        s.Name, s.XValues, s.Values = title, ws.Range(f"B{a}:B{b}"), ws.Range(f"C{a}:C{b}")
        s.MarkerStyle, s.MarkerSize = 8, size              # xlMarkerStyleCircle
        s.MarkerBackgroundColor = color
        s.MarkerForegroundColor = color
    line = ch.SeriesCollection(1).Trendlines().Add(-4132).Format.Line
    line.ForeColor.RGB, line.Weight, line.DashStyle = 0x404040, 2, 1
    ch.ChartArea.Font.Name = "Arial"
    for i, store in enumerate(stores[k:], 1):
        p = ch.SeriesCollection(2).Points(i)
        p.HasDataLabel = True
        p.DataLabel.Text = f"Cửa hàng {store}"
        p.DataLabel.Position = 0                           # xlLabelPositionAbove
        p.DataLabel.Font.Size, p.DataLabel.Font.Bold, p.DataLabel.Font.Color = 16, True, ACCENT
    ch.HasLegend = False
    ch.HasTitle = True
    ch.ChartTitle.Text = f"Ba cửa hàng giữ tồn vượt xa mức dự báo từ lượng bán (R²\u00a0=\u00a0{r2:.2f})".replace("0.", "0,")
    ch.ChartTitle.Font.Size, ch.ChartTitle.Font.Bold, ch.ChartTitle.Font.Color = 16, True, NAVY
    for axis, text, fmt in ((1, "Lượng bán bình quân ngày hoạt động (đơn vị)", "0"), (2, "Tồn cuối kỳ (nghìn đơn vị)", "0,")):
        ax = ch.Axes(axis)
        ax.HasTitle = True
        ax.HasMajorGridlines = False
        ax.MinimumScale = 0
        ax.AxisTitle.Text = text
        ax.AxisTitle.Font.Size, ax.TickLabels.Font.Size = 16, 14
        ax.TickLabels.NumberFormat = fmt
    ch.ChartArea.Border.LineStyle = -4142                  # xlNone
    page = ch.PageSetup
    page.Orientation = 2                                   # xlLandscape
    for side in ("LeftMargin", "RightMargin", "TopMargin", "BottomMargin"):
        setattr(page, side, 12)
    ch.ExportAsFixedFormat(0, str(pdf))
