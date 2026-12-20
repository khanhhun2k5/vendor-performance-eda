"""Fixture bộ dữ liệu nhỏ tính tay cho kho dữ liệu (28 dòng, thư mục tạm có dấu cách và chữ có dấu)."""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

from warehouse.build import build_warehouse
from warehouse.config import PO_RESOLUTION, SOURCES, RunConfig
from warehouse.staging import build_staging

V10 = "NHÀ CUNG CẤP A   "      # khoảng trắng cuối tên phải được giữ nguyên trong staging
V20 = "BEER CO"


def _inv(store, city, brand, desc, size, on_hand, price, date, inv_id=None):
    return {"InventoryId": inv_id or f"{store}_{city}_{brand}", "Store": str(store), "City": city,
            "Brand": str(brand), "Description": desc, "Size": size, "onHand": str(on_hand),
            "Price": price, "startDate" if date.endswith("01-01") else "endDate": date}


def _purchase(po, vendor, name, order, store, city, brand, desc, recv, inv_date, pay, price, qty, dollars, cls):
    return {"InventoryId": f"{store}_{city}_{brand}", "Store": str(store), "Brand": str(brand),
            "Description": desc, "Size": "750mL", "VendorNumber": str(vendor), "VendorName": name,
            "PONumber": str(po), "PODate": order, "ReceivingDate": recv, "InvoiceDate": inv_date,
            "PayDate": pay, "PurchasePrice": price, "Quantity": str(qty), "Dollars": dollars,
            "Classification": cls}


def _sale(store, city, brand, desc, qty, dollars, price, date, vol, cls, tax, vendor, name):
    return {"InventoryId": f"{store}_{city}_{brand}", "Store": str(store), "Brand": str(brand),
            "Description": desc, "Size": "750mL", "SalesQuantity": str(qty), "SalesDollars": dollars,
            "SalesPrice": price, "SalesDate": date, "Volume": vol, "Classification": cls,
            "ExciseTax": tax, "VendorNo": str(vendor), "VendorName": name}


def _invoice(vendor, name, inv_date, po, order, pay, qty, dollars, freight, approval):
    return {"VendorNumber": str(vendor), "VendorName": name, "InvoiceDate": inv_date, "PONumber": str(po),
            "PODate": order, "PayDate": pay, "Quantity": str(qty), "Dollars": dollars, "Freight": freight,
            "Approval": approval}


def make_frames() -> dict[str, list[dict[str, str]]]:
    vang, bia, manh = "Rượu vang Đà Lạt", "Bia", "Rượu mạnh"
    begin = [_inv(1, "ĐÀ LẠT", 100, vang, "750mL", 10, "12.00", "2024-01-01"),
             _inv(46, "TYWARDREATH", 100, vang, "750mL", 5, "12.00", "2024-01-01"),
             _inv(1, "ĐÀ LẠT", 300, manh, "750mL", 4, "20.00", "2024-01-01")]
    end = [_inv(1, "ĐÀ LẠT", 100, vang, "750mL", 15, "12.00", "2024-12-31"),
           _inv(1, "ĐÀ LẠT", 200, bia, "Unknown", 5, "5.50", "2024-12-31"),
           _inv(46, "", 100, vang, "750mL", 6, "12.00", "2024-12-31", inv_id="46__100")]
    prices = [
        {"Brand": "100", "Description": vang, "Price": "12.00", "Size": "750mL", "Volume": "750",
         "Classification": "1", "PurchasePrice": "8.00", "VendorNumber": "10", "VendorName": V10},
        {"Brand": "200", "Description": bia, "Price": "5.50", "Size": "Unknown", "Volume": "Unknown",
         "Classification": "2", "PurchasePrice": "3.25", "VendorNumber": "20", "VendorName": V20},
        {"Brand": "300", "Description": manh, "Price": "20.00", "Size": "750mL", "Volume": "750",
         "Classification": "1", "PurchasePrice": "15.00", "VendorNumber": "10", "VendorName": V10}]
    purchases = [
        _purchase(8001, 10, V10, "2024-01-02", 1, "ĐÀ LẠT", 100, vang, "2024-01-08", "2024-01-12", "2024-02-11", "8.00", 6, "48.00", "1"),
        _purchase(8001, 10, V10, "2024-01-02", 1, "ĐÀ LẠT", 100, vang, "2024-01-10", "2024-01-12", "2024-02-11", "8.00", 4, "32.00", "1"),
        _purchase(8001, 10, V10, "2024-01-02", 46, "TYWARDREATH", 100, vang, "2024-01-09", "2024-01-12", "2024-02-11", "8.00", 2, "16.00", "1"),
        _purchase(8002, 20, V20, "2024-02-01", 1, "ĐÀ LẠT", 200, bia, "2024-02-05", "2024-02-08", "2024-03-09", "3.25", 10, "32.50", "2"),
        _purchase(8003, 20, V20, "2024-03-01", 1, "ĐÀ LẠT", 200, bia, "2024-03-06", "2024-03-10", "2024-04-09", "3.25", 10, "32.50", "2"),
        _purchase(8004, 20, V20, "2024-03-04", 1, "ĐÀ LẠT", 200, bia, "2024-03-08", "2024-03-12", "2024-04-21", "3.25", 10, "32.50", "2"),
        _purchase(8005, 10, V10, "2024-04-01", 46, "TYWARDREATH", 100, vang, "2024-04-05", "2024-04-08", "2024-05-08", "8.00", 3, "24.00", "1")]
    invoices = [
        _invoice(10, V10, "2024-01-12", 8001, "2024-01-02", "2024-02-11", 12, "96.00", "1.50", ""),
        _invoice(20, V20, "2024-02-08", 8002, "2024-02-01", "2024-03-09", 10, "32.50", "0.50", "Nguyễn Văn Ánh"),
        _invoice(20, V20, "2024-03-10", 8103, "2024-03-02", "2024-04-09", 10, "32.50", "0.40", ""),
        _invoice(20, V20, "2024-03-12", 8104, "2024-03-05", "2024-04-21", 10, "32.50", "0.60", ""),
        _invoice(10, V10, "2024-04-08", 8999, "2024-04-02", "2024-05-08", 3, "24.00", "0.25", "")]
    sales = [
        _sale(1, "ĐÀ LẠT", 100, vang, 3, "36.00", "12.00", "2024-01-15", "750.0", "1", "0.33", 10, V10),
        _sale(1, "ĐÀ LẠT", 100, vang, 2, "24.00", "12.00", "2024-01-16", "750.0", "1", "0.22", 10, V10),
        _sale(1, "ĐÀ LẠT", 200, bia, 25, "137.50", "5.50", "2024-03-10", "Unknown", "2", "1.25", 20, V20),
        _sale(46, "TYWARDREATH", 100, vang, 4, "48.00", "12.00", "2024-04-10", "750.0", "1", "0.44", 10, V10),
        _sale(1, "ĐÀ LẠT", 300, manh, 4, "80.00", "20.00", "2024-05-01", "750.0", "1", "0.44", 10, V10)]
    zero = {"PurchasePrice": "0", "ActualPrice": "0", "TotalPurchaseDollars": "0", "TotalSalesDollars": "0",
            "TotalSalesPrice": "0", "TotalExciseTax": "0", "FreightCost": "0", "GrossProfit": "0",
            "StockTurnover": "0", "SalestoPurchaseRatio": "0"}
    summary = [
        {"VendorNumber": "10", "VendorName": V10, "Brand": "100", "Description": vang, "Volume": "750",
         **zero, "TotalPurchaseQuantity": "15", "TotalSalesQuantity": "9.0",
         "TotalPurchaseDollars": "120.00", "TotalSalesDollars": "108.00", "ProfitMargin": "0"},
        {"VendorNumber": "20", "VendorName": V20, "Brand": "200", "Description": bia, "Volume": "Unknown",
         **zero, "TotalPurchaseQuantity": "30", "TotalSalesQuantity": "25",
         "TotalPurchaseDollars": "97.50", "TotalSalesDollars": "137.50", "ProfitMargin": "-inf"}]
    return {"begin_inventory": begin, "end_inventory": end, "purchase_prices": prices, "purchases": purchases,
            "sales": sales, "vendor_invoice": invoices, "vendor_sales_summary": summary}


def write_resolution(path: Path, *lines: str) -> Path:
    header = ",".join(c.header for c in PO_RESOLUTION.columns)
    path.write_text("\n".join((header, *lines)) + "\n", encoding="utf-8")
    return path


def write_raw(directory: Path, frames: dict[str, list[dict[str, str]]]) -> None:
    """Ghi CSV theo header của config; cột nào frame thiếu thì để rỗng."""
    directory.mkdir(parents=True, exist_ok=True)
    for name, rows in frames.items():
        headers = [c.header for c in SOURCES[name].columns]
        with open(directory / f"{name}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=headers, restval="")
            w.writeheader()
            w.writerows(rows)


@pytest.fixture
def raw_frames() -> dict[str, list[dict[str, str]]]:
    return make_frames()


@pytest.fixture
def cfg(tmp_path: Path, raw_frames) -> RunConfig:
    """RunConfig trỏ vào thư mục tạm "kho dữ liệu" đã ghi sẵn CSV; không dùng tham chiếu 2024."""
    base = tmp_path / "kho dữ liệu"
    write_raw(base / "raw", raw_frames)
    return RunConfig(raw_dir=base / "raw", staging_db=base / "interim" / "staging.db",
                     warehouse_db=base / "processed" / "warehouse.db", reference=None,
                     po_resolution=write_resolution(base / "po_resolution.csv"))


@pytest.fixture(scope="session")
def built(tmp_path_factory) -> RunConfig:
    """Đã chạy cả hai bước trên bộ dữ liệu chuẩn; chỉ đọc, đừng sửa trong test."""
    base = tmp_path_factory.mktemp("kho dữ liệu")
    write_raw(base / "raw", make_frames())
    c = RunConfig(raw_dir=base / "raw", staging_db=base / "interim" / "staging.db",
                  warehouse_db=base / "processed" / "warehouse.db", reference=None,
                     po_resolution=write_resolution(base / "po_resolution.csv"))
    build_staging(c)
    build_warehouse(c)
    return c


def build_all(c: RunConfig) -> None:
    build_staging(c)
    build_warehouse(c)
