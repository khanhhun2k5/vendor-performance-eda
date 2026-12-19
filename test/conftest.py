"""Fixture: CSV raw giả lập cùng cấu trúc data/raw, có cài sẵn các lỗi đã biết."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eda.config import SOURCES
from eda.io import connect, register_frame, register_source

STORES = {1: "HARDERSFIELD", 2: "ĐÀ LẠT", 3: "MOUNTMEND"}   # có tên tiếng Việt có dấu


def make_raw(rng: np.random.Generator, days: int = 200) -> dict[str, pd.DataFrame]:
    dates = pd.date_range("2024-01-01", periods=days, freq="D")
    dates = dates[~dates.isin([pd.Timestamp("2024-03-27")])]          # một ngày trống như dữ liệu thật
    brands = [58, 60, 62, 64, 66]
    rows = []
    for d in dates:
        for st, city in STORES.items():
            for b in rng.choice(brands, size=3, replace=False):
                qty = int(rng.poisson(3 + 2 * (d.dayofweek >= 4)) + 1)  # cuối tuần bán nhiều hơn
                price = {58: 12.99, 60: 10.99, 62: 36.99, 64: 8.49, 66: 21.99}[int(b)]
                rows.append({"InventoryId": f"{st}_{city}_{b}", "Store": st, "Brand": b,
                             "Description": f"Item {b}", "Size": "750mL", "SalesQuantity": qty,
                             "SalesDollars": round(qty * price, 2), "SalesPrice": price,
                             "SalesDate": d.strftime("%Y-%m-%d"), "Volume": "750.0", "Classification": "1",
                             "ExciseTax": round(qty * 0.79, 2), "VendorNo": 12546,
                             "VendorName": "JIM BEAM BRANDS COMPANY    "})
    sales = pd.DataFrame(rows)
    sales.loc[5, "SalesDollars"] = 999.99            # vi phạm thành tiền
    sales.loc[7, "SalesQuantity"] = 0                # vi phạm Quantity > 0
    sales.loc[9, "InventoryId"] = "2_ĐÀ LẠT_99999"   # phần Brand khác cột Brand
    purch = []
    po = 8100
    for d in dates[::3]:
        po += 1
        for st, city in STORES.items():
            b = int(rng.choice(brands))
            q = int(rng.integers(5, 30))
            purch.append({"InventoryId": f"{st}_{city}_{b}", "Store": st, "Brand": b, "Description": f"Item {b}",
                          "Size": "750mL", "VendorNumber": 105, "VendorName": "ALTAMAR BRANDS LLC  ",
                          "PONumber": po, "PODate": (d - pd.Timedelta(days=7)).strftime("%Y-%m-%d"),
                          "ReceivingDate": d.strftime("%Y-%m-%d"),
                          "InvoiceDate": (d + pd.Timedelta(days=3)).strftime("%Y-%m-%d"),
                          "PayDate": (d + pd.Timedelta(days=40)).strftime("%Y-%m-%d"),
                          "PurchasePrice": 9.28, "Quantity": q, "Dollars": round(9.28 * q, 2),
                          "Classification": "1"})
    purchases = pd.DataFrame(purch)
    purchases.loc[0, "PayDate"] = "2023-12-01"        # trả tiền trước hóa đơn
    purchases.loc[1, "Size"] = None                   # thiếu Size
    inv = purchases.groupby(["VendorNumber", "PONumber"], as_index=False).agg(
        Quantity=("Quantity", "sum"), Dollars=("Dollars", "sum"), PODate=("PODate", "first"),
        InvoiceDate=("InvoiceDate", "first"), PayDate=("PayDate", "max"))
    inv["VendorName"] = "ALTAMAR BRANDS LLC  "
    inv["Freight"] = (inv["Dollars"] * 0.01).round(2)
    inv["Approval"] = np.where(inv["Dollars"] > 600, "Frank Delahunt", None)
    inv.loc[0, "Dollars"] = inv.loc[0, "Dollars"] + 50   # lệch với chi tiết mua
    inv = inv[["VendorNumber", "VendorName", "InvoiceDate", "PONumber", "PODate", "PayDate",
               "Quantity", "Dollars", "Freight", "Approval"]]
    items = [(st, city, b) for st, city in STORES.items() for b in brands]
    begin = pd.DataFrame([{"InventoryId": f"{s}_{c}_{b}", "Store": s, "City": c, "Brand": b,
                           "Description": f"Item {b}", "Size": "750mL", "onHand": int(rng.integers(0, 50)),
                           "Price": 12.99, "startDate": "2024-01-01"} for s, c, b in items])
    end = begin.rename(columns={"startDate": "endDate"}).assign(endDate="2024-12-31")
    end.loc[end["Store"] == 3, "City"] = None                            # thiếu City tập trung ở cửa hàng 3
    end.loc[end["Store"] == 3, "InventoryId"] = [f"3__{b}" for b in brands]
    prices = pd.DataFrame([{"Brand": b, "Description": f"Item {b}", "Price": 12.99, "Size": "750mL",
                            "Volume": "750", "Classification": "1", "PurchasePrice": 9.28,
                            "VendorNumber": 105, "VendorName": "ALTAMAR BRANDS LLC"} for b in brands[:-1]])
    prices.loc[0, "Volume"] = "Unknown"                                  # thiếu ẩn
    return {"sales": sales, "purchases": purchases, "vendor_invoice": inv, "begin_inventory": begin,
            "end_inventory": end, "purchase_prices": prices}


@pytest.fixture(scope="session")
def raw_frames() -> dict[str, pd.DataFrame]:
    return make_raw(np.random.default_rng(7))


@pytest.fixture(scope="session")
def raw_dir(tmp_path_factory, raw_frames) -> Path:
    d = tmp_path_factory.mktemp("raw")
    for name, df in raw_frames.items():
        df.to_csv(d / SOURCES[name].file, index=False)
    return d


@pytest.fixture()
def con(raw_dir):
    c = connect()
    for s in SOURCES.values():
        register_source(c, s, raw_dir)
    yield c
    c.close()


@pytest.fixture()
def frame_con():
    """Kết nối rỗng để đăng ký DataFrame tự tạo trong từng test."""
    c = connect()
    yield c
    c.close()


def reg(con, name: str, df: pd.DataFrame) -> None:
    register_frame(con, SOURCES[name], df)
