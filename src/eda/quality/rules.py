"""1.4 Giá trị hợp lệ (Hình 1.4) và 1.5 Tính nhất quán (Hình 1.5).

Khai báo quy tắc nghiệp vụ thành schema pandera trên dữ liệu đã ép kiểu:

- Column screens (Kimball): khoảng giá trị, tập giá trị, mẫu giá trị — mỗi cột xét riêng.
- Business rule screens: quan hệ giữa các trường hợp lệ khi xét riêng — thứ tự thời gian,
  thành tiền = số lượng × đơn giá, mã ghép khớp với các cột thành phần.
  Chỉ xét khi các trường liên quan đều có giá trị (thiếu đã xử lý ở 1.1).

Vi phạm được ghi lại (không sửa) để xác minh với nguồn trước khi hiệu chỉnh.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pandera.pandas as pa

from ..config import (CLASSIFICATION_CODES, INVENTORY_ID_PATTERN, THRESHOLDS, VALID_DATE_RANGE,
                      Kind, Source)
from ..io import q

Check = pa.Check


# --------------------------------------------------------------------------
# Quy tắc dòng (business rule screens) — trả về Series bool, True = đạt
# --------------------------------------------------------------------------
def date_order(earlier: str, later: str) -> Check:
    def _ok(df: pd.DataFrame) -> pd.Series:
        a, b = df[earlier], df[later]
        return a.isna() | b.isna() | (a <= b)
    return Check(_ok, name=f"{earlier}<={later}",
                 description=f"{later} phải từ {earlier} trở đi khi cả hai có giá trị")


def amount_matches(total: str, qty: str, price: str, atol: float = THRESHOLDS.money_atol) -> Check:
    def _ok(df: pd.DataFrame) -> pd.Series:
        t, n, p = (df[c].astype("float64") for c in (total, qty, price))
        miss = t.isna() | n.isna() | p.isna()
        return miss | pd.Series(np.isclose(t, n * p, rtol=0, atol=atol), index=df.index)
    return Check(_ok, name=f"{total}={qty}*{price}",
                 description=f"{total} lệch {qty} × {price} quá {atol:.2f}")


def inventory_id_parts(store: str = "Store", brand: str = "Brand") -> Check:
    def _ok(df: pd.DataFrame) -> pd.Series:
        parts = df["InventoryId"].astype("string").str.extract(INVENTORY_ID_PATTERN)
        s = pd.to_numeric(parts[0], errors="coerce")
        b = pd.to_numeric(parts[2], errors="coerce")
        miss = df["InventoryId"].isna() | df[store].isna() | df[brand].isna() | s.isna() | b.isna()
        return miss | ((s == df[store]) & (b == df[brand]))
    return Check(_ok, name="InventoryId~Store,Brand",
                 description="Phần cửa hàng/mặt hàng trong InventoryId khác cột Store/Brand")


# --------------------------------------------------------------------------
# Quy tắc cột (column screens)
# --------------------------------------------------------------------------
_DMIN, _DMAX = (pd.Timestamp(d) for d in VALID_DATE_RANGE)

# Ghi đè theo tên cột khi miền giá trị khác mặc định của kiểu.
_COLUMN_OVERRIDES: dict[str, list[Check]] = {
    # Hình 1.4: số lượng trên dòng bán/mua > 0 (hàng trả nếu có được lưu riêng)
    "Quantity": [Check.gt(0, name="Quantity>0")],
    "SalesQuantity": [Check.gt(0, name="SalesQuantity>0")],
    "onHand": [Check.ge(0, name="onHand>=0")],
    "Volume": [Check.gt(0, name="Volume>0")],
    "Classification": [Check.isin(list(CLASSIFICATION_CODES), name="Classification∈{1,2}")],
    "InventoryId": [Check.str_matches(INVENTORY_ID_PATTERN, name="mau_InventoryId")],
}


def _default_checks(kind: Kind) -> list[Check]:
    if kind is Kind.ID_INT:
        return [Check.ge(1, name="ma>=1")]
    if kind is Kind.MONEY:
        return [Check.ge(0, name="tien>=0")]
    if kind is Kind.QUANTITY:
        return [Check.ge(0, name="so_luong>=0")]
    if kind is Kind.DATE:
        return [Check.in_range(_DMIN, _DMAX, name=f"ngay∈[{VALID_DATE_RANGE[0]},{VALID_DATE_RANGE[1]}]")]
    return []


def _snapshot_checks(source: Source, period: tuple[str, str]) -> dict[str, list[Check]]:
    start, end = (pd.Timestamp(p) for p in period)
    if source.name == "begin_inventory":
        return {"startDate": [Check.eq(start, name=f"startDate={period[0]}")]}
    if source.name == "end_inventory":
        return {"endDate": [Check.eq(end, name=f"endDate={period[1]}")]}
    return {}


_ROW_RULES: dict[str, list[Check]] = {
    "begin_inventory": [inventory_id_parts()],
    "end_inventory": [inventory_id_parts()],
    "purchases": [
        inventory_id_parts(),
        date_order("PODate", "ReceivingDate"),
        date_order("PODate", "InvoiceDate"),
        date_order("InvoiceDate", "PayDate"),
        amount_matches("Dollars", "Quantity", "PurchasePrice"),
    ],
    "sales": [
        inventory_id_parts(),
        amount_matches("SalesDollars", "SalesQuantity", "SalesPrice"),
    ],
    "vendor_invoice": [
        date_order("PODate", "InvoiceDate"),
        date_order("InvoiceDate", "PayDate"),
    ],
}


def validity_schema(source: Source, period: tuple[str, str]) -> pa.DataFrameSchema:
    """1.4 — column screens trên dữ liệu đã ép kiểu."""
    snap = _snapshot_checks(source, period)
    cols = {}
    for c in source.columns:
        checks = _COLUMN_OVERRIDES.get(c.name, _default_checks(c.kind)) + snap.get(c.name, [])
        cols[c.name] = pa.Column(checks=checks, nullable=True)
    return pa.DataFrameSchema(cols, name=f"validity_{source.name}")


def consistency_schema(source: Source) -> pa.DataFrameSchema:
    """1.5 — business rule screens (quan hệ giữa các trường)."""
    return pa.DataFrameSchema(checks=_ROW_RULES.get(source.name, []), name=f"consistency_{source.name}")


def typed_sql(source: Source) -> str:
    """Đọc view đã ép kiểu, đổi tiền sang DOUBLE và ngày sang TIMESTAMP cho pandas."""
    cols = []
    for c in source.columns:
        if c.kind is Kind.MONEY:
            cols.append(f"CAST({q(c.name)} AS DOUBLE) AS {q(c.name)}")
        elif c.kind is Kind.DATE:
            cols.append(f"CAST({q(c.name)} AS TIMESTAMP) AS {q(c.name)}")
        else:
            cols.append(q(c.name))
    return f"SELECT {', '.join(cols)} FROM {q(source.name)}"
