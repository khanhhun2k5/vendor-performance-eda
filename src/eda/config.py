"""Cấu hình nguồn, kiểu cần dùng và tham số theo quy trình EDA đã chốt.

Phạm vi: chỉ đọc CSV gốc tại data/raw. Chưa xây dựng CSDL — DuckDB chạy trong bộ nhớ,
chỉ tạo VIEW trên read_csv, không tạo bảng, không ghi tệp .duckdb, không đọc inventory.db.

Mọi con số ngưỡng có ghi nguồn. Ngưỡng ghi "giả định dự án" là lựa chọn của nhóm,
đổi tại đây chứ không sửa trong hàm.

Nguồn chính:
- Hair, Black, Babin, Anderson (2019), *Multivariate Data Analysis*, 8th ed., ch. 2,
  Rules of Thumb 2-1 → 2-5 (dữ liệu thiếu, ngoại lệ, giả định, biến đổi).
- Johnson & Wichern (2007), *Applied Multivariate Statistical Analysis*, 6th ed.,
  §4.6 (Q-Q plot, chi-square plot), §4.7 (ngoại lệ), §4.8 (Box-Cox).
- Kimball & Ross (2013), *The Data Warehouse Toolkit*, 3rd ed., ch. 19,
  Subsystem 1 (data profiling), 4 (column/structure/business rule screens), 5 (error event).
- data/data_dictionary.md cho kiểu, miền giá trị và quy tắc đối chiếu.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
TABLE_DIR = ROOT / "report" / "table"
FIGURE_DIR = ROOT / "report" / "figure"
PDF_DIR = ROOT / "report" / "pdf"


class Kind(StrEnum):
    """Vai trò nghiệp vụ của cột → kiểu cần dùng (Hình 1.2)."""

    ID_TEXT = "id_text"      # mã định danh giữ chuỗi để bảo toàn số 0 đầu
    ID_INT = "id_int"        # mã số nguyên (Store, Brand, PONumber…)
    QUANTITY = "quantity"    # đại lượng đếm → số nguyên
    MONEY = "money"          # tiền, đơn giá → DECIMAL(18,2)
    MEASURE = "measure"      # đại lượng liên tục khác (Volume…) → DOUBLE
    DATE = "date"            # thời gian ở mức ngày
    CATEGORY = "category"    # mã nhóm → chuỗi
    TEXT = "text"            # văn bản mô tả


DUCKDB_TYPE: dict[Kind, str] = {
    Kind.ID_TEXT: "VARCHAR",
    Kind.ID_INT: "BIGINT",
    Kind.QUANTITY: "BIGINT",
    Kind.MONEY: "DECIMAL(18,2)",
    Kind.MEASURE: "DOUBLE",
    Kind.DATE: "DATE",
    Kind.CATEGORY: "VARCHAR",
    Kind.TEXT: "VARCHAR",
}

# Quy ước nguồn (Hình 1.3) — kiểm tra trên chuỗi thô, trước khi ép kiểu.
DATE_FORMAT = "%Y-%m-%d"
FORMAT_PATTERN: dict[Kind, str] = {
    Kind.ID_INT: r"^\d+$",
    Kind.QUANTITY: r"^-?\d+$",
    Kind.MONEY: r"^-?\d+(\.\d+)?$",          # dấu chấm thập phân, không phân cách nghìn
    Kind.MEASURE: r"^-?\d+(\.\d+)?$",
    Kind.DATE: r"^\d{4}-\d{2}-\d{2}$",       # ISO 8601, không mơ hồ ngày/tháng
    Kind.CATEGORY: r"^\S(.*\S)?$",
}
# Dạng ngày có dấu "/" để phân loại mơ hồ dd/mm với mm/dd.
SLASH_DATE_PATTERN = r"^(\d{1,2})/(\d{1,2})/(\d{2,4})$"

# Mẫu mã InventoryId: <Store>_<City>_<Brand>; City có thể rỗng (ví dụ 46__10058).
INVENTORY_ID_PATTERN = r"^(\d+)_([^_]*)_(\d+)$"
# Giả định dự án: cửa sổ ngày hợp lý quanh kỳ 2024 (đơn đặt từ cuối 2023, trả tiền sang 2025).
VALID_DATE_RANGE = ("2023-01-01", "2025-12-31")
# Tập mã nhóm đã thấy trong từ điển; nhãn từng mã chưa xác nhận.
CLASSIFICATION_CODES = ("1", "2")

# Chuỗi được coi là "thiếu ẩn" (disguised missing) khi lập hồ sơ 1.1.
MISSING_TOKENS: tuple[str, ...] = ("unknown", "n/a", "na", "null", "none", "-", "?")


@dataclass(frozen=True)
class Column:
    name: str
    kind: Kind
    nullable: bool = False          # theo từ điển: cột được phép trống?

    @property
    def duckdb_type(self) -> str:
        return DUCKDB_TYPE[self.kind]


@dataclass(frozen=True)
class Source:
    name: str
    file: str
    columns: tuple[Column, ...]
    key: tuple[str, ...] = ()        # ứng viên khóa (Hình 1.6)
    group_by: tuple[str, ...] = ()   # nhóm dùng chẩn đoán cơ chế thiếu (MAR theo nhóm)
    business: bool = True            # False: nguồn tham chiếu (vendor_sales_summary)

    def column(self, name: str) -> Column:
        for c in self.columns:
            if c.name == name:
                return c
        raise KeyError(f"{self.name} không có cột {name!r}")

    def names(self, *kinds: Kind) -> list[str]:
        return [c.name for c in self.columns if not kinds or c.kind in kinds]


K = Kind
_INV = (
    Column("InventoryId", K.ID_TEXT), Column("Store", K.ID_INT), Column("City", K.TEXT, True),
    Column("Brand", K.ID_INT), Column("Description", K.TEXT, True), Column("Size", K.CATEGORY, True),
    Column("onHand", K.QUANTITY), Column("Price", K.MONEY),
)

SOURCES: dict[str, Source] = {s.name: s for s in (
    Source("begin_inventory", "begin_inventory.csv",
           _INV + (Column("startDate", K.DATE),), key=("InventoryId",), group_by=("Store",)),
    Source("end_inventory", "end_inventory.csv",
           _INV + (Column("endDate", K.DATE),), key=("InventoryId",), group_by=("Store",)),
    Source("purchase_prices", "purchase_prices.csv", (
        Column("Brand", K.ID_INT), Column("Description", K.TEXT, True), Column("Price", K.MONEY),
        Column("Size", K.CATEGORY, True), Column("Volume", K.MEASURE, True),
        Column("Classification", K.CATEGORY), Column("PurchasePrice", K.MONEY),
        Column("VendorNumber", K.ID_INT), Column("VendorName", K.TEXT),
    ), key=("Brand",), group_by=("VendorNumber", "Classification")),
    Source("purchases", "purchases.csv", (
        Column("InventoryId", K.ID_TEXT), Column("Store", K.ID_INT), Column("Brand", K.ID_INT),
        Column("Description", K.TEXT), Column("Size", K.CATEGORY, True),
        Column("VendorNumber", K.ID_INT), Column("VendorName", K.TEXT), Column("PONumber", K.ID_INT),
        Column("PODate", K.DATE), Column("ReceivingDate", K.DATE), Column("InvoiceDate", K.DATE),
        Column("PayDate", K.DATE), Column("PurchasePrice", K.MONEY), Column("Quantity", K.QUANTITY),
        Column("Dollars", K.MONEY), Column("Classification", K.CATEGORY),
    ), group_by=("Store", "Classification")),
    Source("sales", "sales.csv", (
        Column("InventoryId", K.ID_TEXT), Column("Store", K.ID_INT), Column("Brand", K.ID_INT),
        Column("Description", K.TEXT), Column("Size", K.CATEGORY), Column("SalesQuantity", K.QUANTITY),
        Column("SalesDollars", K.MONEY), Column("SalesPrice", K.MONEY), Column("SalesDate", K.DATE),
        Column("Volume", K.MEASURE), Column("Classification", K.CATEGORY), Column("ExciseTax", K.MONEY),
        Column("VendorNo", K.ID_INT), Column("VendorName", K.TEXT),
    ), key=("InventoryId", "SalesDate"), group_by=("Store", "Classification")),
    Source("vendor_invoice", "vendor_invoice.csv", (
        Column("VendorNumber", K.ID_INT), Column("VendorName", K.TEXT), Column("InvoiceDate", K.DATE),
        Column("PONumber", K.ID_INT), Column("PODate", K.DATE), Column("PayDate", K.DATE),
        Column("Quantity", K.QUANTITY), Column("Dollars", K.MONEY), Column("Freight", K.MONEY),
        Column("Approval", K.TEXT, True),
    ), key=("PONumber",), group_by=("VendorNumber",)),
)}

# --------------------------------------------------------------------------
# Ngưỡng
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Thresholds:
    alpha: float = 0.05
    # Hair RoT 2-1: < 10 % thiếu thường bỏ qua được nếu không theo khuôn mẫu phi ngẫu nhiên.
    missing_ignorable: float = 0.10
    # Hair RoT 2-1: biến thiếu từ 15 % là ứng viên loại bỏ; 20–30 % thường vẫn xử lý được.
    missing_drop_candidate: float = 0.15
    # Hair RoT 2-2: > 20 % chỉ nên dùng hồi quy (MCAR) hoặc phương pháp mô hình (MAR).
    missing_high: float = 0.20
    # Hair RoT 2-3: điểm chuẩn ≥ 2,5 với mẫu ≤ 80; mẫu lớn nâng tới 4.
    z_small_sample: float = 2.5
    z_large_sample: float = 4.0
    small_sample_n: int = 80
    # Tukey: ngoài [Q1 − 1,5 IQR; Q3 + 1,5 IQR] (dùng trong docs/Chất lượng dữ liệu).
    iqr_k: float = 1.5
    # Iglewicz & Hoaglin (1993): |modified z| > 3,5 dựa trên MAD.
    robust_z: float = 3.5
    # Hair RoT 2-3: D²/df bảo thủ ở mức .001.
    mahalanobis_alpha: float = 0.001
    # Hair RoT 2-4: ảnh hưởng của phi chuẩn giảm rõ khi n ≥ 200.
    normality_large_n: int = 200
    # Giả định dự án: với mẫu lớn, coi sai lệch đáng kể khi |skew| > 1 hoặc |excess kurtosis| > 3
    # (Hair ch. 2, mục Normality: kiểm định quá nhạy khi n > 1000, kém hữu ích khi n < 30).
    practical_skew: float = 1.0
    practical_kurtosis: float = 3.0
    shapiro_max_n: int = 5000           # giới hạn khuyến cáo của scipy.stats.shapiro
    # Hair RoT 2-5: biến đổi có tác dụng rõ khi mean/sd < 4.
    transform_mean_sd_ratio: float = 4.0
    money_atol: float = 0.01 + 1e-9     # làm tròn tiền một xu (data_dictionary §4.1)


THRESHOLDS = Thresholds()


@dataclass(frozen=True)
class RunConfig:
    raw_dir: Path = RAW_DIR
    table_dir: Path = TABLE_DIR
    figure_dir: Path = FIGURE_DIR
    pdf_dir: Path = PDF_DIR
    sources: tuple[str, ...] = tuple(SOURCES)
    sample_rows: int = 100_000           # mẫu cho thống kê/hình; thống kê kiểm soát dùng toàn bộ nguồn
    batch_rows: int = 500_000            # lô cho pandera
    seed: int = 2024                     # hạt giống mẫu, lưu cùng kết quả
    max_rows: int | None = None          # giới hạn để chạy thử; None = toàn bộ
    period: tuple[str, str] = ("2024-01-01", "2024-12-31")
    thresholds: Thresholds = field(default_factory=Thresholds)
