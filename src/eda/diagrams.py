"""Sơ đồ quy trình cho notebooks/EDA.ipynb, cùng kiểu với các hình đã có ở mục 1–2.

Kiểu hình (lấy mẫu từ notebooks/figure/*.png): chữ Times New Roman; khối nền #F0F5F8,
viền và bóng #0065A4, tiêu đề khối xanh đậm; khối kết luận nền #FCF3ED, viền/bóng/tiêu
đề cam #D06128; đường nối #56636D; chú thích "Hình …" đậm, đen, căn giữa.

Chạy: ``python -m eda.diagrams`` → ghi PNG vào notebooks/figure/.
"""
from __future__ import annotations

import textwrap
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402

from .config import ROOT  # noqa: E402

OUT_DIR = ROOT / "notebooks" / "figure"
BLUE, ORANGE, INK, LINE = "#0065A4", "#D06128", "#1A1A1A", "#56636D"
FILL, FILL_ACCENT = "#F0F5F8", "#FCF3ED"
FONT = ["Times New Roman", "DejaVu Serif"]
DPI = 300
SHADOW = 0.9          # độ lệch bóng (đơn vị lưới = 10 px ở 300 dpi)


@dataclass(frozen=True)
class Node:
    title: str
    desc: str = ""


def _canvas(w: float, h: float):
    fig = plt.figure(figsize=(w / 30, h / 30), dpi=DPI)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, w)
    ax.set_ylim(h, 0)            # trục y hướng xuống như tọa độ ảnh
    ax.axis("off")
    return fig, ax


def _box(ax, x0, y0, x1, y1, node: Node, *, accent=False, rounded=False, title_size=10.5,
         desc_size=8.2, wrap=48):
    edge = ORANGE if accent else BLUE
    fill = FILL_ACCENT if accent else FILL
    style = "round,pad=0,rounding_size=1.6" if rounded else "square,pad=0"
    ax.add_patch(FancyBboxPatch((x0 + SHADOW, y0 + SHADOW), x1 - x0, y1 - y0, boxstyle=style,
                                facecolor=edge, edgecolor=edge, lw=0, zorder=1))
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle=style, facecolor=fill,
                                edgecolor=edge, lw=0.6, zorder=2))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    desc = "\n".join(textwrap.wrap(node.desc, wrap)) if node.desc else ""
    if not desc:
        ax.text(cx, cy, node.title, ha="center", va="center", fontsize=title_size, fontweight="bold",
                color=edge, family=FONT, zorder=3)
        return
    # xếp khối chữ theo cỡ font: 1 pt = DPI/72 px = 0,4167 đơn vị lưới (10 px)
    unit = DPI / 72 / 10
    th, ld, gap = title_size * unit * 1.15, desc_size * unit * 1.45, 1.8
    n = desc.count("\n") + 1
    top = cy - (th + gap + n * ld) / 2
    ax.text(cx, top + th / 2, node.title, ha="center", va="center", fontsize=title_size, fontweight="bold",
            color=edge, family=FONT, zorder=3)
    ax.text(cx, top + th + gap + n * ld / 2, desc, ha="center", va="center", fontsize=desc_size,
            color=INK, family=FONT, linespacing=1.45, zorder=3)


def _line(ax, pts, arrow=False):
    xs, ys = zip(*pts, strict=True)
    ax.plot(xs, ys, color=LINE, lw=0.8, solid_capstyle="butt", zorder=0)
    if arrow:
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0 + (y1 - y0) * 0.6),
                    arrowprops={"arrowstyle": "-|>,head_length=0.35,head_width=0.18", "color": LINE,
                                "lw": 0.8, "shrinkA": 0, "shrinkB": 0}, zorder=0)


def _caption(ax, x, y, text, size=10.5):
    ax.text(x, y, text, ha="center", va="center", fontsize=size, fontweight="bold", color=INK, family=FONT)


def tree(top: Node, children: list[Node], bottom: Node, caption: str) -> plt.Figure:
    """Khối đầu → ba nhánh → khối kết luận (kiểu Hình 1.2–1.7)."""
    if len(children) != 3:
        raise ValueError("tree cần đúng 3 nhánh")
    W, H = 180.0, 96.0
    fig, ax = _canvas(W, H)
    _box(ax, 37.5, 4.3, 142.5, 22.5, top, wrap=70)
    xs = [(3, 58), (62.5, 117.5), (122, 177)]
    centers = [(a + b) / 2 for a, b in xs]
    _line(ax, [(90, 22.5), (90, 28)])
    _line(ax, [(centers[0], 28), (centers[2], 28)])
    for (a, b), c, node in zip(xs, centers, children, strict=True):
        _line(ax, [(c, 28), (c, 34)], arrow=True)
        _box(ax, a, 34, b, 54, node, title_size=11.5, wrap=37)
        _line(ax, [(c, 54), (c, 61.3)])
    _line(ax, [(centers[0], 61.3), (centers[2], 61.3)])
    _line(ax, [(90, 61.3), (90, 69)], arrow=True)
    _box(ax, 9.7, 69, 170.5, 87.5, bottom, accent=True, title_size=11.5, wrap=95)
    _caption(ax, 90, 93, caption)
    return fig


def chain(steps: list[Node], final: Node, caption: str) -> plt.Figure:
    """Các bước nối tiếp theo chiều dọc, kết thúc ở khối kết luận bo góc (kiểu Hình 3)."""
    W = 150.0
    step_h, gap = 15.0, 6.0
    H = 3.4 + len(steps) * (step_h + gap) + 12 + 14
    fig, ax = _canvas(W, H)
    y = 3.4
    for i, node in enumerate(steps):
        x0, x1 = (27, 123) if i == 0 else (10.4, 140)
        _box(ax, x0, y, x1, y + step_h, node, title_size=9.5, desc_size=8, wrap=90)
        _line(ax, [(75, y + step_h), (75, y + step_h + gap)], arrow=True)
        y += step_h + gap
    _box(ax, 10.4, y, 140, y + 12, final, accent=True, rounded=True, title_size=9.5, wrap=90)
    _caption(ax, 75, y + 12 + 8, caption, size=9.5)
    return fig


# --------------------------------------------------------------------------
# Nội dung sơ đồ mục 3–5 (khớp với eda.features, eda.correlation, eda.trend)
# --------------------------------------------------------------------------
N = Node
DIAGRAMS: dict[str, tuple] = {
    # 3. Đặc trưng
    "quy-trinh-phan-tich-dac-trung": ("chain", [
        N("Chọn đối tượng và thước đo", "Nhà cung cấp, mặt hàng, cửa hàng; doanh thu hoặc tiền nhập"),
        N("Xếp hạng và tính tỷ trọng tích lũy", "Tổng hợp trên toàn bộ CSV raw đã tiền xử lý tối thiểu"),
        N("Đo mức độ tập trung và tần suất", "Pareto, HHI, Gini; tần suất các biến phân loại"),
    ], N("Tóm tắt đặc trưng của dữ liệu"), "Hình 6. Quy trình phân tích đặc trưng"),
    "muc-do-tap-trung": ("tree",
        N("Xác định đối tượng và thước đo", "Xếp hạng theo tổng doanh thu hoặc tiền nhập trong cùng kỳ"),
        [N("Đường Pareto", "Tỷ trọng tích lũy theo khóa đã xếp hạng giảm dần."),
         N("Chỉ số HHI", "Tổng bình phương tỷ trọng. Càng lớn càng tập trung."),
         N("Hệ số Gini", "Diện tích giữa đường Lorenz và đường phân bổ đều.")],
        N("So sánh và diễn giải", "Báo số khóa tạo 80 % tổng. Chỉ so các kỳ có cùng độ phủ ngày."),
        "Hình 6.1. Đo mức độ tập trung"),
    "tan-suat-bien-phan-loai": ("tree",
        N("Chọn biến phân loại", "Cửa hàng, quy cách, mã nhóm Classification"),
        [N("Đếm tần suất", "Số dòng và tỷ trọng của từng giá trị."),
         N("Nhóm hiếm", "Giá trị xuất hiện rất ít, dễ là lỗi ghi."),
         N("Mã chưa có nhãn", "Mã 1, 2 của Classification chưa có bảng mã.")],
        N("Ghi nhận phân bố", "Chỉ gộp nhóm hiếm hoặc gán nhãn sau khi xác minh với nghiệp vụ."),
        "Hình 6.2. Khảo sát tần suất biến phân loại"),
    # 4. Tương quan
    "quy-trinh-phan-tich-tuong-quan": ("chain", [
        N("Tổng hợp về cùng mức chi tiết", "Cửa hàng × mặt hàng × tháng trước khi so sánh"),
        N("Đo nhiều loại hệ số tương quan", "Pearson, Spearman, Kendall và distance correlation"),
        N("Kiểm soát biến nhiễu và cấu trúc nhóm", "Tương quan riêng phần, tương quan trong cửa hàng"),
        N("Xét quan hệ dẫn – trễ theo thời gian", "Tương quan chéo và kiểm định Granger trên chuỗi ngày"),
    ], N("Diễn giải có điều kiện, không suy nhân quả"), "Hình 7. Quy trình phân tích tương quan"),
    "chuan-bi-muc-tong-hop": ("tree",
        N("Thống nhất mức chi tiết", "Cửa hàng × mặt hàng × tháng, tổng hợp một lần trên toàn bộ CSV"),
        [N("Bán hàng", "Lượng, doanh thu, giá bình quân, thuế, dung tích."),
         N("Nhập hàng", "Lượng và tiền nhập theo ngày nhận hàng."),
         N("Độ phủ", "Số ngày có bán trong tháng.")],
        N("Bảng phân tích", "Ghép theo cửa hàng, mặt hàng và tháng. Không cộng lẫn các kỳ."),
        "Hình 7.1. Chuẩn bị mức tổng hợp"),
    "chon-he-so-tuong-quan": ("tree",
        N("Xác định dạng quan hệ cần đo", "Dựa vào phân phối và ngoại lệ đã xem ở mục 2"),
        [N("Tuyến tính", "Pearson khi gần chuẩn và ít ngoại lệ."),
         N("Đơn điệu", "Spearman, Kendall cho dữ liệu lệch."),
         N("Phi tuyến", "Distance correlation bằng 0 khi độc lập.")],
        N("Kiểm soát nhiều phép thử", "Khoảng tin cậy 95 % và p hiệu chỉnh Benjamini–Hochberg."),
        "Hình 7.2. Chọn hệ số tương quan"),
    "kiem-soat-nhieu-va-nhom": ("tree",
        N("Tách quan hệ thật khỏi quan hệ do biến khác", "Biến nhiễu và cấu trúc cửa hàng"),
        [N("Riêng phần", "Loại ảnh hưởng của lượng, dung tích, số ngày bán."),
         N("Trong cửa hàng", "Repeated-measures correlation theo cửa hàng."),
         N("Giữa cửa hàng", "Tương quan giữa trung bình của các cửa hàng.")],
        N("Phát hiện nghịch lý Simpson", "Quan hệ đổi dấu giữa gộp và trong nhóm thì báo theo nhóm."),
        "Hình 7.3. Kiểm soát biến nhiễu và cấu trúc nhóm"),
    "quan-he-dan-tre": ("tree",
        N("Đưa chuỗi ngày về dạng dừng", "Kiểm định ADF; sai phân bậc 1 khi có nghiệm đơn vị"),
        [N("Tương quan chéo", "Tìm độ trễ có tương quan lớn nhất."),
         N("Kiểm định Granger", "Chuỗi trước có giúp dự báo chuỗi sau?"),
         N("Hai chiều", "Xét cả nhận → bán và bán → nhận.")],
        N("Diễn giải thận trọng", "Đi trước có ích cho dự báo, chưa phải quan hệ nhân quả."),
        "Hình 7.4. Quan hệ dẫn – trễ theo thời gian"),
    # 5. Khuynh hướng và mùa vụ
    "quy-trinh-khuynh-huong-mua-vu": ("chain", [
        N("Dựng chuỗi thời gian theo ngày", "Chọn mốc ngày nghiệp vụ, lịch đủ ngày, giữ ngày trống"),
        N("Tách xu hướng và mùa vụ", "MSTL với chu kỳ tuần và tháng"),
        N("Kiểm định xu hướng và điểm gãy", "Mann–Kendall hiệu chỉnh, PELT, ADF và KPSS"),
        N("Nhận diện chu kỳ", "Phổ Lomb–Scargle, hiệu ứng thứ trong tuần theo cửa hàng"),
    ], N("Tóm tắt khuynh hướng và mùa vụ"), "Hình 8. Quy trình phân tích khuynh hướng và mùa vụ"),
    "dung-chuoi-thoi-gian": ("tree",
        N("Chọn mốc ngày nghiệp vụ", "SalesDate cho bán hàng, ReceivingDate cho nhập hàng"),
        [N("Lịch đủ ngày", "Tạo đủ 366 ngày của kỳ 2024."),
         N("Ngày trống", "Giữ giá trị thiếu, không quy về 0."),
         N("Tổng hợp một lần", "Cửa hàng × ngày cho mọi thước đo.")],
        N("Chuỗi sẵn sàng phân tích", "Chỉ nội suy tạm khi thuật toán cần chuỗi liền và đánh dấu ngày đó."),
        "Hình 8.1. Dựng chuỗi thời gian"),
    "tach-xu-huong-mua-vu": ("tree",
        N("Phân rã MSTL", "Chu kỳ 7 và 30 ngày, STL bền vững với ngoại lệ"),
        [N("Xu hướng", "Mức nền thay đổi chậm qua năm."),
         N("Mùa vụ", "Dao động lặp lại theo tuần và tháng."),
         N("Phần dư", "Phần còn lại sau khi tách hai thành phần.")],
        N("Đo độ mạnh thành phần", "F_T và F_S theo Wang, Smith và Hyndman (2006)."),
        "Hình 8.2. Tách xu hướng và mùa vụ"),
    "kiem-dinh-xu-huong": ("tree",
        N("Kiểm định trên chuỗi ngày có dữ liệu", "Không dùng ngày trống làm giá trị 0"),
        [N("Mann–Kendall", "Hiệu chỉnh tự tương quan Hamed–Rao, độ dốc Sen."),
         N("Điểm gãy", "PELT với mức phạt BIC."),
         N("Tính dừng", "ADF và KPSS đọc cùng nhau.")],
        N("Kết luận theo đoạn", "Báo mức trung bình từng đoạn giữa các điểm gãy và hướng xu hướng."),
        "Hình 8.3. Kiểm định xu hướng và điểm gãy"),
    "nhan-dien-chu-ky": ("tree",
        N("Tìm chu kỳ lặp lại", "Trên chuỗi ngày và theo từng cửa hàng"),
        [N("Phổ Lomb–Scargle", "Dùng được khi có ngày trống."),
         N("Thứ trong tuần", "Friedman theo khối tuần, Kendall W."),
         N("Theo cửa hàng", "Chỉ số thứ của từng cửa hàng.")],
        N("Giới hạn diễn giải", "Một năm dữ liệu chưa đủ xác nhận mùa vụ năm."),
        "Hình 8.4. Nhận diện chu kỳ"),
}


def render(name: str, out_dir: Path = OUT_DIR) -> Path:
    spec = DIAGRAMS[name]
    fig = chain(*spec[1:]) if spec[0] == "chain" else tree(*spec[1:])
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.png"
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
    return path


def render_all(out_dir: Path = OUT_DIR) -> list[Path]:
    return [render(n, out_dir) for n in DIAGRAMS]


if __name__ == "__main__":
    for p in render_all():
        print(p.name)
