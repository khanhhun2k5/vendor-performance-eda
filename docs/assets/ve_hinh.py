"""Dựng toàn bộ sơ đồ và biểu đồ thiết kế trong docs/assets.

Chạy:  python docs/assets/ve_hinh.py
Đầu ra: các tệp .svg cùng thư mục với script (ghi đè bản cũ).

Nguyên tắc trình bày theo Guide to becoming a Data Storyteller (InfoCepts):
- Một màu chính, một màu nhấn cho phần quan trọng nhất, màu cảnh báo chỉ cho
  trạng thái chặn/cần xác minh (tr.12-14, 20 "use of colors").
- Tiêu đề là câu thông điệp, không viết HOA toàn bộ, không nền tối (tr.10).
- Thông tin tóm tắt ở góc trên trái, nhóm phần liên quan (tr.16 "information hierarchy").
- Bỏ mực không mang dữ liệu: không khung chú giải, không lưới thừa (tr.19).
- Không phối đỏ - xanh lá trong cùng hình (tr.14 "color blind").
Hình không chứa số liệu kinh doanh: chỉ mô tả cấu trúc, luồng và quy tắc.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle  # noqa: E402

OUT = Path(__file__).resolve().parent

# ---- Bảng màu (đồng bộ dashboard/assets/theme.json trong tài liệu 07) ----
NAVY = "#0D2E52"    # chữ, khối được nhấn mạnh
BLUE = "#27517C"    # màu chính: đường nối, khối thường
LIGHT = "#679FCD"   # viền nhẹ
PALE = "#EEF4FA"    # nền khối thường
GRAY = "#7A8794"    # chú thích phụ
LGRAY = "#E4E8EC"   # nền trung tính
ALERT = "#82143D"   # chỉ dùng cho chặn / cần xác minh
ALERT_PALE = "#F8EAF0"

plt.rcParams.update({
    "font.family": ["Arial", "Segoe UI", "DejaVu Sans"],
    "font.size": 11,
    "svg.fonttype": "none",       # giữ chữ dạng văn bản để chỉnh sửa được
    "axes.spines.top": False,
    "axes.spines.right": False,
    "legend.frameon": False,
})


# --------------------------------------------------------------------------
# Tiện ích vẽ
# --------------------------------------------------------------------------
def canvas(w: float, h: float, xmax: float = 100, ymax: float = 60):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    return fig, ax


def headline(ax, title: str, sub: str = "", y: float | None = None, x: float = 2):
    ymax = ax.get_ylim()[1]
    y = ymax - 3 if y is None else y
    ax.text(x, y, title, fontsize=16, fontweight="bold", color=NAVY, va="top")
    if sub:
        ax.text(x, y - 3.4, sub, fontsize=10.5, color=GRAY, va="top")


def box(ax, x, y, w, h, title, lines=(), *, fc=PALE, ec=LIGHT, tc=NAVY,
        lc=None, ls="-", lw=1.2, title_size=11.5, line_size=9.5, align="left",
        radius=0.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
                                fc=fc, ec=ec, lw=lw, ls=ls))
    lc = lc or (tc if fc not in (PALE, "white", LGRAY, ALERT_PALE) else NAVY)
    if align == "center":
        tx, ha = x + w / 2, "center"
    else:
        tx, ha = x + 1.2, "left"
    ty = y + h - 1.4
    ax.text(tx, ty, title, fontsize=title_size, fontweight="bold", color=tc, va="top", ha=ha)
    for i, ln in enumerate(lines):
        ax.text(tx, ty - 2.6 - i * 2.25, ln, fontsize=line_size, color=lc, va="top", ha=ha)


def arrow(ax, p, q, *, color=BLUE, ls="-", lw=1.4, text=None, tsize=9, tcolor=None,
          rad=0.0, toff=(0, 1.0), head=True):
    style = "-|>" if head else "-"
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=12, color=color,
                                 lw=lw, ls=ls, connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=0, shrinkB=0))
    if text:
        mx, my = (p[0] + q[0]) / 2 + toff[0], (p[1] + q[1]) / 2 + toff[1]
        ax.text(mx, my, text, fontsize=tsize, color=tcolor or color, ha="center", va="bottom")


def diamond(ax, cx, cy, w, h, *, fc="white", ec=BLUE, lw=1.2):
    ax.add_patch(Polygon([(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)],
                         closed=True, fc=fc, ec=ec, lw=lw))


import os
PREVIEW = os.environ.get("PREVIEW_DIR")


def save(fig, name: str):
    if PREVIEW:
        fig.savefig(Path(PREVIEW) / f"{name}.png", dpi=80, bbox_inches="tight", facecolor="white")
    path = OUT / f"{name}.svg"
    fig.savefig(path, format="svg", bbox_inches="tight", pad_inches=0.15, facecolor="white")
    plt.close(fig)
    print("đã ghi", path.name)


# --------------------------------------------------------------------------
# 1. Kiến trúc năm lớp và mặt phẳng kiểm soát
# --------------------------------------------------------------------------
def ve_luong():
    fig, ax = canvas(15, 6.6, 100, 46)
    headline(ax, "Một đường phát hành: báo cáo chỉ đọc bộ Parquet đã kiểm định cùng lô",
             "Năm lớp xử lý theo Bài 4, slide 24–25. Mọi lớp ghi run_id và kết quả kiểm vào cùng mặt phẳng kiểm soát.")

    cols = [
        (2, "Nguồn · raw", ["6 CSV nghiệp vụ", "1 CSV đối chứng", "Chỉ đọc, khóa SHA-256"], PALE, LIGHT, NAVY),
        (21.5, "Vùng đệm · stg", ["staging.db: giữ từng dòng", "analytics.db: ghép đơn,", "tổng kiểm, đối soát"], PALE, LIGHT, NAVY),
        (41, "Kho · dw", ["DuckDB dựng kiểu chặt", "5 chiều · 4 sự kiện", "3 bảng hỗ trợ → Parquet"], NAVY, NAVY, "white"),
        (60.5, "Mô hình ngữ nghĩa", ["4 nhóm measure = mart logic", "quan hệ, vai trò ngày", "RLS / OLS nếu dùng Service"], "white", LIGHT, NAVY),
        (80, "Trang báo cáo", ["D1–D5", "đọc measure dùng chung", "không tự định nghĩa KPI"], PALE, LIGHT, NAVY),
    ]
    W, Y, H = 17.5, 17, 14
    for x, t, lines, fc, ec, tc in cols:
        box(ax, x, Y, W, H, t, lines, fc=fc, ec=ec, tc=tc, lc=tc,
            ls="--" if t.startswith("Mô hình") else "-")
    gates = ["Đủ tệp,\nđúng băm", "Số dòng\nkhớp", "Khóa và\ntổng khớp", "Cùng lô,\nđủ quyền"]
    for i, g in enumerate(gates):
        x0 = cols[i][0] + W
        x1 = cols[i + 1][0]
        arrow(ax, (x0 + 0.2, Y + H / 2), (x1 - 0.2, Y + H / 2))
        ax.text((x0 + x1) / 2, Y - 0.8, g, fontsize=8, color=BLUE, ha="center", va="top")

    # Đường cấm: báo cáo không đọc raw
    ax.add_patch(FancyArrowPatch((cols[0][0] + W / 2, Y + H), (cols[4][0] + W / 2, Y + H),
                                 arrowstyle="-|>", mutation_scale=12, color=ALERT, lw=1.2, ls=(0, (4, 3)),
                                 connectionstyle="arc3,rad=-0.12"))
    ax.text(50.5, 36.6, "✕  Không cho báo cáo đọc trực tiếp raw hoặc staging", fontsize=9.5,
            color=ALERT, ha="center", va="center", fontweight="bold",
            bbox=dict(fc="white", ec="none", pad=1.5))

    # Mặt phẳng kiểm soát
    ax.add_patch(Rectangle((2, 3.5), 95.5, 7.5, fc=LGRAY, ec="none"))
    ax.text(3.2, 9.6, "Mặt phẳng kiểm soát", fontsize=11, fontweight="bold", color=NAVY, va="top")
    ax.text(3.2, 6.9, "run_id · bảng kê SHA-256 · phiên bản quy tắc · audit_dq · nhật ký từng bước · bản tốt liền trước",
            fontsize=9.5, color=NAVY, va="top")
    for x, *_ in cols:
        arrow(ax, (x + W / 2, Y - 0.2), (x + W / 2, 11.2), color=GRAY, lw=1.0, head=True)
    save(fig, "luong")


# --------------------------------------------------------------------------
# 2. Pipeline sáu bước với cổng kiểm và đường lỗi
# --------------------------------------------------------------------------
def ve_pipeline():
    fig, ax = canvas(15.5, 6.4, 100, 44)
    headline(ax, "Mỗi bước chỉ mở khi cổng kiểm phía trước đạt; lỗi thì giữ bản đã duyệt",
             "Sáu bước của Đặc tả ETL. Hình thoi là điều kiện chuyển bước. Nhánh dưới là đường xử lý khi không đạt.")
    steps = [
        ("01 Chốt lô", ["run_id, kỳ, cấu hình", "bảng kê SHA-256"]),
        ("02 Trích xuất", ["so tên, thứ tự, số cột", "gán row_no, giữ thô"]),
        ("03 Chuẩn hóa", ["luật R01–R06", "ghi theo giao dịch tệp"]),
        ("04 Hợp nhất", ["SQL toàn lô", "ghép đơn, tổng kiểm"]),
        ("05 Dựng kho", ["chiều trước, sự kiện sau", "xuất 12 Parquet"]),
        ("06 Phát hành", ["Import vào bản sao PBIX", "đổi con trỏ run_id"]),
    ]
    gates = ["Đủ 7 tệp\nđúng băm", "Lược đồ\nkhớp", "Đọc = nạp\n+ cách ly", "Tổng kiểm\nkhớp", "Khóa, tổng\nkhông đổi"]
    W, H, Y, gap = 12.2, 11, 18, 4.3
    xs = [2 + i * (W + gap) for i in range(6)]
    for i, (t, lines) in enumerate(steps):
        last = i == 5
        box(ax, xs[i], Y, W, H, t, lines, fc=NAVY if last else PALE, ec=NAVY if last else LIGHT,
            tc="white" if last else NAVY, lc="white" if last else NAVY, line_size=8.8)
    for i, g in enumerate(gates):
        cx = xs[i] + W + gap / 2
        diamond(ax, cx, Y + H / 2, 3.6, 4.6)
        arrow(ax, (xs[i] + W, Y + H / 2), (cx - 1.8, Y + H / 2), head=False)
        arrow(ax, (cx + 1.8, Y + H / 2), (xs[i + 1], Y + H / 2))
        ax.text(cx, Y + H + 1.0, g, fontsize=8, color=BLUE, ha="center", va="bottom")
        arrow(ax, (cx, Y + H / 2 - 2.3), (cx, 11.3), color=ALERT, lw=1.0, ls=(0, (3, 2)))
    ax.add_patch(Rectangle((2, 5.5), xs[5] + W - 2, 5.6, fc=ALERT_PALE, ec="none"))
    ax.text(3.2, 9.9, "Không đạt", fontsize=10.5, fontweight="bold", color=ALERT, va="top")
    ax.text(3.2, 7.4, "Cách ly dòng hoặc cả lô kèm lý do · không ghi đè processed · giữ bản tốt liền trước · chạy lại từ giao dịch đã xác nhận khi băm và quy tắc còn trùng",
            fontsize=9, color=ALERT, va="top")
    save(fig, "pipeline")


# --------------------------------------------------------------------------
# 3. Mô hình sao: chiều dùng chung, sự kiện và bảng kiểm toán
# --------------------------------------------------------------------------
def ve_sao():
    fig, ax = canvas(15, 7.6, 100, 54)
    headline(ax, "Năm chiều dùng chung lọc từng bảng sự kiện; không có đường nối giữa hai sự kiện",
             "Quan hệ một → nhiều, lọc một chiều. dim_lich nhập vai nhiều ngày (bán, nhận, đặt, lập, trả); audit_dq đứng ngoài mô hình sao.")
    facts = [("fact_ban_hang", "giao dịch bán"), ("fact_nhan_hang", "dòng nhận"),
             ("fact_don_mua", "ảnh chụp tích lũy"), ("fact_ton_kho", "ảnh chụp mốc"),
             ("audit_hoa_don", "sự kiện hóa đơn *"), ("audit_ton", "cầu đối soát tồn")]
    FW, FH, FY = 14, 7, 22
    fx = {}
    for i, (n, d) in enumerate(facts):
        x = 2.5 + i * 16
        audit = n == "audit_ton"
        box(ax, x, FY, FW, FH, n, [d], fc="white" if audit else NAVY, ec=GRAY if audit else NAVY,
            tc=NAVY if audit else "white", lc=GRAY if audit else "white", ls="--" if audit else "-",
            align="center", title_size=10.5, line_size=9)
        fx[n] = x + FW / 2

    dims_top = [("dim_lich", "năm → quý → tháng → ngày", 30), ("dim_ncc", "mã cố định, SCD 1", 62)]
    dims_bot = [("dim_san_pham", "phân loại → sản phẩm", 18), ("dim_cua_hang", "thành phố → cửa hàng", 46),
                ("dim_anh_ton", "vai trò đầu / cuối", 74)]
    DW, DH = 17, 6.5
    links = {
        "dim_lich": ["fact_ban_hang", "fact_nhan_hang", "fact_don_mua", "fact_ton_kho", "audit_hoa_don"],
        "dim_ncc": ["fact_ban_hang", "fact_nhan_hang", "fact_don_mua", "audit_hoa_don"],
        "dim_san_pham": ["fact_ban_hang", "fact_nhan_hang", "fact_ton_kho", "audit_ton"],
        "dim_cua_hang": ["fact_ban_hang", "fact_nhan_hang", "fact_ton_kho", "audit_ton"],
        "dim_anh_ton": ["fact_ton_kho"],
    }
    for n, d, x in dims_top:
        box(ax, x, 36, DW, DH, n, [d], align="center", title_size=10.5, line_size=9)
        for f in links[n]:
            c = GRAY if f == "audit_ton" else BLUE
            arrow(ax, (x + DW / 2, 36), (fx[f], FY + FH), color=c, lw=0.9,
                  ls=(0, (3, 2)) if f == "audit_ton" else "-")
    for n, d, x in dims_bot:
        box(ax, x, 6, DW, DH, n, [d], align="center", title_size=10.5, line_size=9)
        for f in links[n]:
            c = GRAY if f == "audit_ton" else BLUE
            arrow(ax, (x + DW / 2, 6 + DH), (fx[f], FY), color=c, lw=0.9,
                  ls=(0, (3, 2)) if f == "audit_ton" else "-")
    ax.text(97.5, 2.0, "Mũi tên: hướng lọc, phía nhiều ở đầu mũi tên.  Nét đứt: bảng đối soát.  * Là sự kiện nghiệp vụ của K07, K14, K15: đề xuất đổi tên fact_hoa_don.",
            fontsize=8.5, color=GRAY, ha="right")
    save(fig, "sao")


# --------------------------------------------------------------------------
# 4. Cây quyết định ghép hóa đơn với đơn mua
# --------------------------------------------------------------------------
def ve_ghep():
    fig, ax = canvas(11.5, 8.2, 80, 58)
    headline(ax, "Chỉ nhận cặp tốt nhất, duy nhất cả hai chiều; còn tranh chấp thì để cần xác minh",
             "Không sửa số đơn nguồn. Thứ tự PO chỉ là bằng chứng phụ khi điều tra.")
    box(ax, 18, 43, 44, 5.5, "Gom dòng mua theo NCC × số đơn", align="center", title_size=10.5)
    diamond(ax, 40, 35, 40, 8.5)
    ax.text(40, 35, "Trùng NCC, số đơn, ngày, lượng, tiền\nvà duy nhất cả hai chiều?", fontsize=9.5,
            color=NAVY, ha="center", va="center")
    arrow(ax, (40, 43), (40, 39.25))
    box(ax, 18, 21, 44, 6.5, "Loại hai phía đã khóa, tìm theo NCC, lượng, tiền", ["xếp ứng viên theo lệch ngày đặt"],
        align="center", title_size=10.5, line_size=9)
    arrow(ax, (40, 30.75), (40, 27.5), text="Không", toff=(3, -1.6))
    diamond(ax, 40, 14.5, 34, 7)
    ax.text(40, 14.5, "Có ứng viên, ngày trùng,\ncặp tốt nhất duy nhất?", fontsize=9.5, color=NAVY,
            ha="center", va="center")
    arrow(ax, (40, 21), (40, 18))

    box(ax, 66, 32.5, 12, 5, "Khớp", fc=NAVY, ec=NAVY, tc="white", align="center")
    box(ax, 63, 2, 15, 6.5, "Cần xác minh", ["tranh chấp, thiếu ngày"], fc=ALERT_PALE, ec=ALERT,
        tc=ALERT, lc=ALERT, align="center", line_size=8.5)
    box(ax, 2, 2, 15, 6.5, "Chưa tìm thấy", ["không có ứng viên"], fc=LGRAY, ec=GRAY, align="center",
        line_size=8.5)
    arrow(ax, (60, 35), (66, 35), text="Có · khóa cặp", toff=(0, 0.6))
    arrow(ax, (57, 14.5), (72, 32.5), text="Có", rad=0.25, toff=(4, 0))
    arrow(ax, (40, 11), (63, 5.25), color=ALERT, text="Không / đồng hạng", tcolor=ALERT, toff=(-2, 0.4))
    arrow(ax, (18, 24), (9.5, 8.5), color=GRAY, text="Không có ở tập gốc,\nđủ thông tin tìm", tcolor=GRAY, rad=0.15,
          toff=(-7.5, 1))
    save(fig, "ghep")


# --------------------------------------------------------------------------
# 5. Ma trận bus: quy trình × chiều (heat grid)
# --------------------------------------------------------------------------
def ve_bus():
    rows = [
        ("fact_ban_hang", "Bán · giao dịch", ["SalesDate", "●", "●", "VendorNo", ""]),
        ("fact_nhan_hang", "Nhận · giao dịch", ["ReceivingDate\n+ đặt, lập, trả", "●", "●", "VendorNumber", ""]),
        ("fact_don_mua", "Đơn · tích lũy", ["PODate\n+ nhận đầu/cuối", "", "", "VendorNumber", ""]),
        ("fact_ton_kho", "Tồn · ảnh chụp", ["start / endDate", "●", "●", "", "đầu · cuối"]),
        ("audit_hoa_don *", "Hóa đơn · giao dịch", ["InvoiceDate\n+ đặt, trả", "", "", "VendorNumber", ""]),
        ("audit_ton", "Cân đối · kỳ", ["", "●", "●", "", ""]),
    ]
    cols = ["Lịch", "Sản phẩm", "Cửa hàng", "NCC", "Ảnh tồn"]
    fig, ax = canvas(13, 6.4, 100, 50)
    headline(ax, "Lịch và NCC phủ nhiều quy trình nhất; đơn và hóa đơn không đi xuống cửa hàng, mặt hàng",
             "Ô tô màu: chiều áp dụng, ghi vai trò ngày hoặc khóa nguồn. Ô trắng: không truyền bộ lọc.")
    x0, y0, cw, rh = 30, 37, 13.4, 5.2
    for j, c in enumerate(cols):
        ax.text(x0 + j * cw + cw / 2, y0 + 1.2, c, fontsize=10.5, fontweight="bold", color=NAVY,
                ha="center", va="bottom")
    for i, (t, d, cells) in enumerate(rows):
        y = y0 - (i + 1) * rh
        audit = t == "audit_ton"
        ax.text(2, y + rh / 2 + 0.9, t, fontsize=10.5, fontweight="bold", color=GRAY if audit else NAVY, va="center")
        ax.text(2, y + rh / 2 - 1.3, d, fontsize=9, color=GRAY, va="center")
        for j, v in enumerate(cells):
            on = v != ""
            fc = (LGRAY if audit else "#C9DDF0") if on else "white"
            ax.add_patch(Rectangle((x0 + j * cw, y), cw, rh, fc=fc, ec="white", lw=2))
            ax.text(x0 + j * cw + cw / 2, y + rh / 2, v if v != "●" else "khóa",
                    fontsize=8.6, color=NAVY if on else GRAY, ha="center", va="center")
        ax.plot([2, x0 + 5 * cw], [y, y], color=LGRAY, lw=0.8)
    ax.text(2, 2.5, "* Sự kiện nghiệp vụ của K07, K14, K15, đề xuất đổi tên fact_hoa_don. Hàng xám: bảng đối soát.",
            fontsize=8.8, color=GRAY)
    save(fig, "bus")


# --------------------------------------------------------------------------
# 6. KPI × mức chi tiết × tính cộng được
# --------------------------------------------------------------------------
def ve_kpi():
    # (mã, tên ngắn, {cấp: vai trò}, cách tổng hợp, trang)
    # vai trò: "c" cấp chính, "p" dùng kèm
    K = [
        ("K01", "Doanh thu", {"B": "c"}, "cộng", "D1 D2"),
        ("K02", "Lượng bán, độ rộng danh mục", {"B": "c"}, "một phần", "D1 D2"),
        ("K03", "Giá bình quân, thuế", {"B": "c"}, "một phần", "D2"),
        ("K04", "Giá trị và lượng nhận", {"N": "c"}, "cộng", "D1 D3"),
        ("K05", "Số đơn mua", {"Đ": "c"}, "tính lại", "D3"),
        ("K06", "Thời gian tới lần nhận cuối", {"Đ": "c"}, "tính lại", "D3"),
        ("K07", "Phí, tỷ lệ phí, PayLag", {"H": "c"}, "một phần", "D3"),
        ("K08", "Chất lượng ghép, phê duyệt", {"H": "c"}, "tính lại", "D3 D5"),
        ("K09", "Số dư và biến động tồn", {"T": "c"}, "bán cộng dồn", "D4"),
        ("K10", "Tăng trưởng, đóng góp", {"B": "c"}, "tính lại", "D1 D2"),
        ("K11", "Tập trung nguồn cung", {"N": "c"}, "tính lại", "D3"),
        ("K12", "Tỷ trọng có thông tin duyệt", {"Đ": "c", "H": "p"}, "tính lại", "D3"),
        ("K13", "Lead time", {"N": "c", "Đ": "p"}, "tính lại", "D3"),
        ("K14", "Tỷ lệ cước theo cỡ đơn", {"Đ": "c", "H": "p"}, "tính lại", "D3"),
        ("K15", "InvoiceLag", {"N": "c", "H": "p"}, "tính lại", "D3"),
        ("K16", "Hết tồn, tỷ lệ tiêu thụ", {"T": "c", "B": "p", "N": "p"}, "tính lại", "D4"),
        ("K17", "Vòng quay lượng", {"B": "c", "T": "p"}, "tính lại", "D4"),
        ("K18", "Biên trước cước", {"B": "c", "H": "p"}, "tính lại", "D1"),
    ]
    grains = ["B", "N", "Đ", "H", "T"]
    gname = {"B": "bán", "N": "nhận", "Đ": "đơn", "H": "hóa đơn", "T": "tồn"}
    fill = {"cộng": BLUE, "một phần": LIGHT, "tính lại": "#C9DDF0", "bán cộng dồn": ALERT}
    fig, ax = canvas(13, 10.2, 100, 82)
    headline(ax, "Bảy KPI (K12–K18) cần từ hai mức chi tiết: tính riêng từng sự kiện rồi ghép ở chiều chung",
             "Ô đặc: mức chi tiết chính. Chấm: mức dùng kèm. Màu ô chính: cách tổng hợp khi lên cấp cha.")
    x0, y0, cw, rh = 38, 67.5, 7.5, 3.3
    for j, g in enumerate(grains):
        ax.text(x0 + j * cw + cw / 2, y0 + 0.6, f"{g}\n{gname[g]}", fontsize=9.5, fontweight="bold",
                color=NAVY, ha="center", va="bottom")
    ax.text(x0 + 5 * cw + 2, y0 + 0.6, "Tổng hợp", fontsize=9.5, fontweight="bold", color=NAVY, va="bottom")
    ax.text(x0 + 5 * cw + 17, y0 + 0.6, "Trang", fontsize=9.5, fontweight="bold", color=NAVY, va="bottom")
    for i, (k, name, g, agg, page) in enumerate(K):
        y = y0 - (i + 1) * rh
        multi = len(g) > 1
        ax.text(2, y + rh / 2, k, fontsize=9.5, fontweight="bold", color=ALERT if multi else NAVY, va="center")
        ax.text(7.5, y + rh / 2, name, fontsize=9.2, color=NAVY, va="center")
        for j, gg in enumerate(grains):
            role = g.get(gg)
            fc = fill[agg] if role == "c" else "white"
            ax.add_patch(Rectangle((x0 + j * cw, y), cw, rh, fc=fc, ec="white", lw=2))
            if role == "p":
                ax.plot(x0 + j * cw + cw / 2, y + rh / 2, "o", ms=5.5, color=BLUE)
        ax.plot([2, x0 + 5 * cw + 26], [y, y], color=LGRAY, lw=0.7)
        ax.text(x0 + 5 * cw + 2, y + rh / 2, agg, fontsize=9, color=ALERT if agg == "bán cộng dồn" else NAVY,
                va="center")
        ax.text(x0 + 5 * cw + 17, y + rh / 2, page, fontsize=9, color=GRAY, va="center")
    # chú giải màu
    ly = 2.5
    lx = 2
    for lab, c in fill.items():
        ax.add_patch(Rectangle((lx, ly), 2.6, 1.8, fc=c, ec="none"))
        ax.text(lx + 3.3, ly + 0.9, lab, fontsize=9, color=NAVY, va="center")
        lx += 17
    ax.plot(lx + 1.3, ly + 0.9, "o", ms=5.5, color=BLUE)
    ax.text(lx + 3.0, ly + 0.9, "mức dùng kèm", fontsize=9, color=NAVY, va="center")
    save(fig, "kpi")


# --------------------------------------------------------------------------
# 7. Điều hướng năm trang theo loại ứng dụng phân tích
# --------------------------------------------------------------------------
def ve_dieu_huong():
    fig, ax = canvas(14, 7.6, 100, 55)
    headline(ax, "D1 là điểm vào duy nhất; mỗi trang sau phục vụ một vai trò và một kiểu đọc",
             "Phân loại Chiến lược / Phân tích / Vận hành theo Guide tr.6–9. Nhãn mũi tên là thao tác chuyển trang có giữ ngữ cảnh lọc.")
    pages = {
        "D1": (3, 22, "D1 Tổng quan", ["Chiến lược · giám đốc", "Q1 · Q4", "thanh, sparkline, bullet"], True),
        "D2": (30, 32, "D2 Khám phá OLAP", ["Phân tích · quản lý vùng", "Q4", "ma trận xoay, xu hướng"], False),
        "D3": (30, 8, "D3 Đơn mua và giao nhận", ["Phân tích · thu mua, kế toán", "Q1 · Q2", "phân phối thời gian, Top N"], False),
        "D4": (58, 32, "D4 Tồn kho", ["Phân tích · quản lý cửa hàng", "Q3", "so hai mốc, độ lệch"], False),
        "D5": (79, 18, "D5 Ma trận bus, chất lượng", ["Vận hành · quản trị dữ liệu", "Ngoại lệ Q1–Q4", "lưới ngưỡng, danh sách"], False),
    }
    W, H = 19, 10.5
    for k, (x, y, t, lines, hi) in pages.items():
        box(ax, x, y, W, H, t, lines, fc=NAVY if hi else PALE, ec=NAVY if hi else LIGHT,
            tc="white" if hi else NAVY, lc="white" if hi else NAVY, title_size=10.5, line_size=8.8)
    P = pages
    def mid(k, side):
        x, y = P[k][0], P[k][1]
        return {"r": (x + W, y + H / 2), "l": (x, y + H / 2), "t": (x + W / 2, y + H), "b": (x + W / 2, y)}[side]
    arrow(ax, mid("D1", "r"), mid("D2", "l"), text="chọn tháng", rad=-0.15, toff=(-2, 1.8))
    arrow(ax, mid("D1", "r"), mid("D3", "l"), text="chọn NCC", rad=0.15, toff=(-2, -4.2))
    arrow(ax, mid("D2", "r"), mid("D4", "l"), text="so lượng bán với tồn", toff=(0, 0.6))
    arrow(ax, mid("D3", "r"), mid("D5", "l"), text="hóa đơn chưa ghép", rad=0.1, toff=(2, -3.6), color=ALERT,
          tcolor=ALERT)
    arrow(ax, mid("D4", "r"), mid("D5", "t"), text="mã thiếu mốc", rad=-0.3, toff=(3, 0.5), color=ALERT,
          tcolor=ALERT)
    ax.text(3, 2.0, "Không có đường D3 → D4: bộ lọc NCC không được truyền sang tồn kho (bus matrix).  "
                    "Màu nhấn: đường đi tới ngoại lệ.",
            fontsize=8.8, color=GRAY)
    save(fig, "dieu-huong")


# --------------------------------------------------------------------------
# 8. Khung trang theo giải phẫu dashboard của Guide
# --------------------------------------------------------------------------
def ve_khung_trang():
    fig, ax = canvas(14, 8.6, 100, 62)
    headline(ax, "Khung trang D1: tóm tắt ở góc trên trái, chi tiết đi xuống, nguồn ở chân trang",
             "Giải phẫu dashboard theo Guide tr.10–11, lưới 12 cột của tài liệu 07. Hình dạng biểu đồ là minh họa, không có số liệu.")
    L, R, T, B = 2, 72, 52, 3
    ax.add_patch(Rectangle((L, B), R - L, T - B, fc="white", ec=GRAY, lw=1))
    # header
    ax.add_patch(Rectangle((L, T - 5), R - L, 5, fc=PALE, ec="none"))
    ax.add_patch(Rectangle((L + 1, T - 4), 3.5, 3, fc=BLUE, ec="none"))
    ax.text(L + 5.5, T - 2.5, "Tổng quan bán hàng và nhập hàng", fontsize=11, fontweight="bold", color=NAVY, va="center")
    ax.text(R - 1, T - 2.5, "Dữ liệu đến dd/mm/yyyy · USD", fontsize=8.5, color=NAVY, va="center", ha="right")
    # nav
    for i, d in enumerate(["D1", "D2", "D3", "D4", "D5"]):
        ax.add_patch(Rectangle((L + 1 + i * 6, T - 9), 5.4, 3, fc=NAVY if i == 0 else "white", ec=LIGHT, lw=0.8))
        ax.text(L + 3.7 + i * 6, T - 7.5, d, fontsize=8.5, color="white" if i == 0 else NAVY, ha="center", va="center")
    ax.text(R - 1, T - 7.5, "Đặt lại   ? Trợ giúp", fontsize=8.5, color=BLUE, ha="right", va="center")
    # filters
    for i, f in enumerate(["Kỳ", "Thành phố / cửa hàng", "NCC"]):
        ax.add_patch(Rectangle((L + 1 + i * 16, T - 13.5), 15, 3, fc="white", ec=LGRAY))
        ax.text(L + 2 + i * 16, T - 12, f + "  ▾", fontsize=8.5, color=GRAY, va="center")
    # KPI cards
    for i, k in enumerate(["Doanh thu", "Lượng bán", "Giá trị nhận"]):
        x = L + 1 + i * 17.3
        ax.add_patch(Rectangle((x, T - 22), 16.5, 7.5, fc=PALE if i else "#C9DDF0", ec="none"))
        ax.text(x + 1, T - 15.6, k, fontsize=8.5, color=NAVY, va="top")
        ax.add_patch(Rectangle((x + 1, T - 19.8), 7, 2, fc=NAVY if i == 0 else BLUE, ec="none"))
        xs = [x + 10 + t * 0.9 for t in range(7)]
        ys = [T - 20 + v for v in (0.4, 1.0, 0.7, 1.5, 1.2, 2.0, 1.8)]
        ax.plot(xs, ys, color=BLUE, lw=1.2)
        ax.plot(xs[-1], ys[-1], "o", ms=3, color=NAVY)
    ax.add_patch(Rectangle((L + 53, T - 22), 16, 7.5, fc=ALERT_PALE, ec="none"))
    ax.text(L + 54, T - 15.6, "Cảnh báo độ phủ", fontsize=8.5, color=ALERT, va="top")
    ax.text(L + 54, T - 18.5, "▲ ngày thiếu dữ liệu\n▲ mã thiếu mốc", fontsize=8, color=ALERT, va="top")
    # main trend
    ax.text(L + 1, T - 24, "Doanh thu theo tháng", fontsize=9, fontweight="bold", color=NAVY, va="top")
    mx = [L + 3 + i * 3.6 for i in range(12)]
    my = [B + 9 + v for v in (3, 4, 3.5, 5, 6, 5.5, 7, 8, 7, 6.5, 8, 10)]
    ax.plot([L + 2, L + 2], [B + 7, T - 27], color=GRAY, lw=0.8)
    ax.plot([L + 2, L + 46], [B + 7, B + 7], color=GRAY, lw=0.8)
    ax.plot(mx, my, color=BLUE, lw=1.8)
    ax.plot(mx[-1], my[-1], "o", ms=5, color=NAVY)
    # ranking bars
    ax.text(L + 49, T - 24, "Đóng góp theo cửa hàng", fontsize=9, fontweight="bold", color=NAVY, va="top")
    for i, w in enumerate([16, 13.5, 11, 9, 7, 5.5]):
        ax.add_patch(Rectangle((L + 52, T - 29 - i * 3.0), w, 2.0, fc=NAVY if i == 0 else BLUE, ec="none"))
        ax.add_patch(Rectangle((L + 49, T - 29 - i * 3.0), 2.5, 2.0, fc=LGRAY, ec="none"))
    # footer
    ax.add_patch(Rectangle((L, B), R - L, 3.6, fc=LGRAY, ec="none"))
    ax.text(L + 1, B + 1.8, "Nguồn · Đơn vị USD giả định · Kỳ áp dụng · run_id · Lần làm mới", fontsize=8.3,
            color=NAVY, va="center")

    notes = [
        (T - 2.5, "Logo và tiêu đề ở trên trái; ghi mốc dữ liệu và tiền tệ trên thanh đầu"),
        (T - 7.5, "Tối đa 3–4 màn hình; thanh nút cho điều hướng chính"),
        (T - 12, "Nhóm bộ lọc; chỉ đồng bộ khi cùng vai trò ngày"),
        (T - 18, "KPI chính ở trên trái, làm tròn K/M, xem được số đầy đủ"),
        (T - 32, "Đường liền, không làm mượt, có điểm nhấn ở cuối"),
        (T - 40, "Một màu cho thanh, nhấn một thanh; trục bắt đầu từ 0"),
        (B + 1.8, "Chân trang: nguồn, thời điểm làm mới, giả định"),
    ]
    for y, t in notes:
        ax.plot([R + 0.6, R + 2.2], [y, y], color=LIGHT, lw=1)
        ax.text(R + 2.8, y, t, fontsize=8.6, color=NAVY, va="center", wrap=True)
    save(fig, "khung-trang")


# --------------------------------------------------------------------------
# 9. Phụ thuộc giữa các tài liệu thiết kế
# --------------------------------------------------------------------------
def ve_phu_thuoc():
    fig, ax = canvas(15, 7.2, 100, 51)
    headline(ax, "Thứ tự đánh số 01–09 khác thứ tự phụ thuộc: kết quả chất lượng (06) quyết định mô hình (03) và luật ETL (05)",
             "Mũi tên liền: đầu ra được dùng làm căn cứ. Nét đứt: vòng phản hồi cần ghi phiên bản khi tài liệu sau làm đổi tài liệu trước.")
    W, H = 10.5, 7.5
    nodes = {
        "01": (2, 20, "01 Khảo sát", "KPI, vai trò"),
        "06": (15, 20, "06 Chất lượng", "EDA, khóa ghép"),
        "02": (28, 31, "02 Kiến trúc", "lớp, ADR"),
        "03": (41, 20, "03 Mô hình", "grain, bus"),
        "04": (54, 31, "04 Vật lý", "kiểu, khóa"),
        "05": (54, 9, "05 ETL", "luật, ghép"),
        "07": (67, 20, "07 BI", "measure, trang"),
        "08": (80, 20, "08 Kiểm thử", "T01–T11, UAT"),
        "09": (80, 5, "09 Vận hành", "phát hành, khôi phục"),
    }
    for k, (x, y, t, d) in nodes.items():
        hi = k == "06"
        box(ax, x, y, W, H, t, [d], fc=NAVY if hi else PALE, ec=NAVY if hi else LIGHT,
            tc="white" if hi else NAVY, lc="white" if hi else NAVY, title_size=10, line_size=8.6)

    def c(k, s):
        x, y = nodes[k][0], nodes[k][1]
        return {"r": (x + W, y + H / 2), "l": (x, y + H / 2), "t": (x + W / 2, y + H), "b": (x + W / 2, y)}[s]
    for a, sa, b, sb in [("01", "r", "06", "l"), ("06", "r", "03", "l"), ("02", "b", "03", "t"),
                         ("03", "t", "04", "l"), ("03", "b", "05", "l"), ("04", "b", "05", "t"),
                         ("03", "r", "07", "l"), ("07", "r", "08", "l"), ("05", "r", "08", "b"),
                         ("08", "b", "09", "t")]:
        arrow(ax, c(a, sa), c(b, sb), lw=1.2)
    arrow(ax, c("06", "b"), c("05", "l"), color=NAVY, lw=1.6, rad=0.25)
    arrow(ax, c("02", "r"), c("04", "l"), lw=1.2)
    arrow(ax, c("06", "t"), c("01", "t"), color=ALERT, ls=(0, (3, 2)), lw=1.0, rad=0.5,
          text="phạm vi", tcolor=ALERT, toff=(0, 2.2))
    arrow(ax, (nodes["08"][0] + 2, nodes["08"][1]), (nodes["05"][0] + W, nodes["05"][1] + 1.5), color=ALERT,
          ls=(0, (3, 2)), lw=1.0, rad=-0.35, text="lỗi hồi quy", tcolor=ALERT, toff=(1, -5))
    save(fig, "phu-thuoc")


if __name__ == "__main__":
    for f in (ve_luong, ve_pipeline, ve_sao, ve_ghep, ve_bus, ve_kpi, ve_dieu_huong, ve_khung_trang,
              ve_phu_thuoc):
        f()
