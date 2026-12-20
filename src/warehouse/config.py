"""Cấu hình nguồn CSV, kiểu cột và tham số một lần chạy.

Mỗi cột khai báo header trong CSV (so đúng từng ký tự và thứ tự), tên trong staging, kiểu
chuyển đổi và khả năng rỗng. DDL bảng staging được sinh từ đây để không lệch với bộ nạp.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PO_RESOLUTION_CSV = ROOT / "data" / "reference" / "po_resolution.csv"
REFERENCE_2024 = Path(__file__).with_name("reference_2024.toml")

MAX_CHUNK_ROWS = 200_000
MIN_YEAR, MAX_YEAR = 1990, 2100   # ngày ngoài khoảng này bị cách ly (chặn lỗi gõ như 0024-01-01)


class Kind(StrEnum):
    """Kiểu chuyển đổi của cột (xem bảng chuyển kiểu trong staging.convert)."""

    ID = "id"        # mã số nguyên dương
    QTY = "qty"      # số lượng không âm
    MONEY = "money"  # tiền, lưu số nguyên cent
    DATE = "date"    # ngày ISO yyyy-mm-dd
    TEXT = "text"    # chuỗi giữ nguyên bản gốc
    REAL = "real"    # số thực (chỉ cho vendor_sales_summary, nguồn đối chiếu)


SQLITE_TYPE: dict[Kind, str] = {
    Kind.ID: "INTEGER", Kind.QTY: "INTEGER", Kind.MONEY: "INTEGER",
    Kind.DATE: "DATE", Kind.TEXT: "TEXT", Kind.REAL: "REAL",
}


@dataclass(frozen=True)
class Column:
    header: str            # tên trong CSV
    name: str              # tên trong staging
    kind: Kind
    nullable: bool = False


@dataclass(frozen=True)
class Source:
    name: str                       # tên bảng staging
    columns: tuple[Column, ...]
    key: tuple[str, ...]            # khóa duy nhất bắt buộc (tên staging)
    reference_only: bool = False

    @property
    def file(self) -> str:
        return f"{self.name}.csv"


def _cols(spec: str) -> tuple[Column, ...]:
    """Đọc khai báo gọn "Header:name:kind[?]" cách nhau bằng dấu phẩy."""
    out = []
    for item in spec.split(","):
        header, name, kind = item.strip().split(":")
        nullable = kind.endswith("?")
        out.append(Column(header, name, Kind(kind.rstrip("?")), nullable))
    return tuple(out)


_INVENTORY = ("InventoryId:inventory_id:text, Store:store:id, City:city:text?, Brand:brand:id, "
              "Description:description:text?, Size:size:text?, onHand:on_hand:qty, "
              "Price:price_cents:money, ")

SOURCES: dict[str, Source] = {s.name: s for s in (
    Source("begin_inventory", _cols(_INVENTORY + "startDate:snapshot_date:date"), ("store", "brand")),
    Source("end_inventory", _cols(_INVENTORY + "endDate:snapshot_date:date"), ("store", "brand")),
    Source("purchase_prices", _cols(
        "Brand:brand:id, Description:description:text?, Price:price_cents:money, Size:size:text?, "
        "Volume:volume:text?, Classification:classification:text?, "
        "PurchasePrice:purchase_price_cents:money, VendorNumber:vendor_number:id, "
        "VendorName:vendor_name:text?"), ("brand",)),
    Source("purchases", _cols(
        "InventoryId:inventory_id:text, Store:store:id, Brand:brand:id, "
        "Description:description:text?, Size:size:text?, VendorNumber:vendor_number:id, "
        "VendorName:vendor_name:text?, PONumber:po_number:id, PODate:po_date:date, "
        "ReceivingDate:receiving_date:date, InvoiceDate:invoice_date:date, PayDate:pay_date:date, "
        "PurchasePrice:purchase_price_cents:money, Quantity:quantity:qty, Dollars:dollars_cents:money, "
        "Classification:classification:text?"), ("po_number", "store", "brand", "receiving_date")),
    Source("sales", _cols(
        "InventoryId:inventory_id:text, Store:store:id, Brand:brand:id, Description:description:text?, "
        "Size:size:text?, SalesQuantity:sales_quantity:qty, SalesDollars:sales_dollars_cents:money, "
        "SalesPrice:sales_price_cents:money, SalesDate:sales_date:date, Volume:volume:text?, "
        "Classification:classification:text?, ExciseTax:excise_tax_cents:money, "
        "VendorNo:vendor_number:id, VendorName:vendor_name:text?"), ("store", "brand", "sales_date")),
    Source("vendor_invoice", _cols(
        "VendorNumber:vendor_number:id, VendorName:vendor_name:text?, InvoiceDate:invoice_date:date, "
        "PONumber:po_number:id, PODate:po_date:date, PayDate:pay_date:date, Quantity:quantity:qty, "
        "Dollars:dollars_cents:money, Freight:freight_cents:money, Approval:approval:text?"),
        ("po_number",)),
    Source("vendor_sales_summary", _cols(
        "VendorNumber:vendor_number:id, VendorName:vendor_name:text?, Brand:brand:id, "
        "Description:description:text?, PurchasePrice:purchase_price:real?, ActualPrice:actual_price:real?, "
        "Volume:volume:text?, TotalPurchaseQuantity:total_purchase_quantity:qty, "
        "TotalPurchaseDollars:total_purchase_dollars:real?, TotalSalesQuantity:total_sales_quantity:qty, "
        "TotalSalesPrice:total_sales_price:real?, TotalSalesDollars:total_sales_dollars:real?, "
        "TotalExciseTax:total_excise_tax:real?, FreightCost:freight_cost:real?, "
        "GrossProfit:gross_profit:real?, ProfitMargin:profit_margin:real?, "
        "StockTurnover:stock_turnover:real?, SalestoPurchaseRatio:sales_to_purchase_ratio:real?"),
        ("vendor_number", "brand"), reference_only=True),
)}


PO_RESOLUTION = Source("po_resolution", _cols(
    "receipt_po_number:receipt_po_number:id, invoice_po_number:invoice_po_number:id, status:status:text, "
    "chosen_side:chosen_side:text, evidence_ref:evidence_ref:text, approver_role:approver_role:text, "
    "decided_on:decided_on:date"), ("receipt_po_number", "invoice_po_number"))

# Tuần đặt hàng chạy từ thứ Tư đến thứ Ba (không phải tuần ISO), chỉ dùng cho kiểm tra M05 và M06.
ORDER_WEEK_ANCHOR = "2023-12-20"


@dataclass(frozen=True)
class RunConfig:
    raw_dir: Path = RAW_DIR
    staging_db: Path = ROOT / "data" / "interim" / "staging.db"
    warehouse_db: Path = ROOT / "data" / "processed" / "warehouse.db"
    chunk_rows: int = MAX_CHUNK_ROWS
    max_day_gap: int = 7              # trần lệch ngày đặt khi ghép tầng 2, 3 (đo được tối đa 5)
    reference: Path | None = REFERENCE_2024
    po_resolution: Path = PO_RESOLUTION_CSV

    def __post_init__(self) -> None:
        if not 1 <= self.chunk_rows <= MAX_CHUNK_ROWS:
            raise ValueError(f"chunk_rows phải trong khoảng 1..{MAX_CHUNK_ROWS}, nhận {self.chunk_rows}")
        staging, warehouse, raw = (p.resolve() for p in (self.staging_db, self.warehouse_db, self.raw_dir))
        if staging == warehouse:
            raise ValueError("staging_db và warehouse_db phải là hai tệp khác nhau")
        for p in (staging, warehouse):
            if p.is_relative_to(raw):
                raise ValueError(f"{p} nằm trong raw_dir: data/raw chỉ đọc")
