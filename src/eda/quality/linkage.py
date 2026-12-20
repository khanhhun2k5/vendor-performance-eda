"""1.6 Liên kết và đối soát — Hình 1.6 (structure screens, Kimball ch. 19).

Xác định khóa ghép và phạm vi → kiểm tra khóa (thiếu/trùng) → kiểm tra kết quả ghép
(mất liên kết/nhân bản) → đối soát số liệu → truy vết chênh lệch.
Mọi phép đếm chạy bằng DuckDB trên view CSV gốc.
"""
from __future__ import annotations

from collections.abc import Sequence

import duckdb
import pandas as pd

from ..io import lit, q


def _cols(cols: Sequence[str], alias: str | None = None) -> str:
    pre = f"{alias}." if alias else ""
    return ", ".join(pre + q(c) for c in cols)


def _on(left: Sequence[str], right: Sequence[str], la: str = "l", ra: str = "r") -> str:
    return " AND ".join(f"{la}.{q(a)} = {ra}.{q(b)}" for a, b in zip(left, right, strict=True))


def key_profile(con: duckdb.DuckDBPyConnection, table: str, key: Sequence[str]) -> dict:
    """Khóa thiếu, số khóa phân biệt, số khóa trùng và số dòng thuộc khóa trùng."""
    k = _cols(key)
    null_cond = " OR ".join(f"{q(c)} IS NULL" for c in key)
    r = con.execute(f"""
        WITH g AS (SELECT {k}, COUNT(*) AS n FROM {q(table)} WHERE NOT ({null_cond}) GROUP BY ALL)
        SELECT (SELECT COUNT(*) FROM {q(table)}) AS n_rows,
               (SELECT COUNT(*) FROM {q(table)} WHERE {null_cond}) AS n_null_key,
               COUNT(*) AS n_distinct_key,
               COUNT(*) FILTER (WHERE n > 1) AS n_duplicated_key,
               COALESCE(SUM(n) FILTER (WHERE n > 1), 0) AS n_rows_in_duplicates
        FROM g""").df().iloc[0]
    out = {"table": table, "key": "+".join(key), **{c: int(r[c]) for c in r.index}}
    out["is_unique"] = out["n_duplicated_key"] == 0 and out["n_null_key"] == 0
    return out


def duplicate_rows(con: duckdb.DuckDBPyConnection, table: str) -> dict:
    """Trùng toàn dòng (mọi cột giống nhau)."""
    r = con.execute(f"""
        SELECT (SELECT COUNT(*) FROM {q(table)}) AS n_rows,
               (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM {q(table)})) AS n_distinct_rows""").fetchone()
    return {"table": table, "n_rows": r[0], "n_distinct_rows": r[1], "n_duplicate_rows": r[0] - r[1]}


def orphan_check(con: duckdb.DuckDBPyConnection, child: str, child_key: Sequence[str],
                 parent: str, parent_key: Sequence[str]) -> dict:
    """Dòng con không tìm thấy khóa ở bảng tra (mất liên kết)."""
    null_cond = " OR ".join(f"c.{q(x)} IS NULL" for x in child_key)
    r = con.execute(f"""
        SELECT COUNT(*) AS n_child_rows,
               COUNT(*) FILTER (WHERE NOT ({null_cond}) AND NOT EXISTS (
                   SELECT 1 FROM {q(parent)} p WHERE {_on(child_key, parent_key, 'c', 'p')})) AS n_orphan_rows,
               COUNT(DISTINCT ({_cols(child_key, 'c')})) FILTER (WHERE NOT ({null_cond}) AND NOT EXISTS (
                   SELECT 1 FROM {q(parent)} p WHERE {_on(child_key, parent_key, 'c', 'p')})) AS n_orphan_keys
        FROM {q(child)} c""").df().iloc[0]
    out = {"child": child, "child_key": "+".join(child_key), "parent": parent,
           "parent_key": "+".join(parent_key), **{k: int(v) for k, v in r.items()}}
    out["orphan_rate"] = out["n_orphan_rows"] / out["n_child_rows"] if out["n_child_rows"] else float("nan")
    return out


def join_fanout(con: duckdb.DuckDBPyConnection, left: str, left_key: Sequence[str],
                right: str, right_key: Sequence[str]) -> dict:
    """Số dòng trước/sau LEFT JOIN: tăng nghĩa là khóa phía phải không duy nhất (nhân bản)."""
    r = con.execute(f"""
        SELECT (SELECT COUNT(*) FROM {q(left)}) AS n_before,
               (SELECT COUNT(*) FROM {q(left)} l LEFT JOIN {q(right)} r ON {_on(left_key, right_key)}) AS n_after
    """).fetchone()
    return {"left": left, "right": right, "key": "+".join(left_key), "n_before": r[0], "n_after": r[1],
            "n_extra_rows": r[1] - r[0], "fanout_ratio": r[1] / r[0] if r[0] else float("nan")}


def calendar_gaps(con: duckdb.DuckDBPyConnection, table: str, date_col: str,
                  start: str, end: str) -> pd.DataFrame:
    """Ngày trong kỳ không có bản ghi nào (D1–D2: ngày trống ≠ chắc chắn không bán)."""
    return con.execute(f"""
        SELECT CAST(d.day AS DATE) AS missing_date, dayname(d.day) AS weekday
        FROM generate_series({lit(start)}::DATE, {lit(end)}::DATE, INTERVAL 1 DAY) AS d(day)
        WHERE NOT EXISTS (SELECT 1 FROM {q(table)} t WHERE t.{q(date_col)} = CAST(d.day AS DATE))
        ORDER BY 1""").df()


def reconcile(con: duckdb.DuckDBPyConnection, left_sql: str, right_sql: str,
              key: Sequence[str], measures: Sequence[str], atol: float = 0.01) -> pd.DataFrame:
    """Đối soát hai tập đã tổng hợp cùng mức chi tiết theo ``key``.

    Trạng thái mỗi khóa: ``khớp``, ``lệch`` (có cả hai phía nhưng số liệu khác quá ``atol``),
    ``chỉ bên trái``, ``chỉ bên phải``. Phía được xác định bằng cờ ``_side`` chứ không bằng
    giá trị khóa, nên khóa NULL (ép kiểu hỏng) vẫn được gán đúng phía. Kết quả giữ chênh lệch
    để khoanh vùng truy vết.
    """
    diffs = ", ".join(f"r.{q(m)} - l.{q(m)} AS {q('diff_' + m)}" for m in measures)
    lv = ", ".join(f"l.{q(m)} AS {q('left_' + m)}" for m in measures)
    rv = ", ".join(f"r.{q(m)} AS {q('right_' + m)}" for m in measures)
    match = " AND ".join(f"ABS(COALESCE(r.{q(m)}, 0) - COALESCE(l.{q(m)}, 0)) <= {float(atol)}"
                         for m in measures)
    keys = ", ".join(f"COALESCE(l.{q(k)}, r.{q(k)}) AS {q(k)}" for k in key)
    return con.execute(f"""
        SELECT {keys}, {lv}, {rv}, {diffs},
               CASE WHEN l._side IS NULL THEN 'chỉ bên phải'
                    WHEN r._side IS NULL THEN 'chỉ bên trái'
                    WHEN {match} THEN 'khớp' ELSE 'lệch' END AS status
        FROM (SELECT *, TRUE AS _side FROM ({left_sql})) l
        FULL OUTER JOIN (SELECT *, TRUE AS _side FROM ({right_sql})) r ON {_on(key, key)}""").df()


def reconcile_summary(rec: pd.DataFrame, measures: Sequence[str]) -> pd.DataFrame:
    """Đếm theo trạng thái và tổng chênh lệch tuyệt đối từng thước đo."""
    agg = {"n_keys": ("status", "size")}
    for m in measures:
        agg[f"abs_diff_{m}"] = (f"diff_{m}", lambda s: s.abs().sum())
    return rec.groupby("status").agg(**agg).reset_index()


# --------------------------------------------------------------------------
# Các phép đối soát của dự án (từ điển §4.1–4.2, docs/Chất lượng dữ liệu)
# --------------------------------------------------------------------------
INVOICE_VS_PURCHASES_LEFT = """
    SELECT VendorNumber, PONumber, SUM(Quantity) AS Quantity, CAST(SUM(Dollars) AS DOUBLE) AS Dollars
    FROM purchases GROUP BY ALL"""
INVOICE_VS_PURCHASES_RIGHT = """
    SELECT VendorNumber, PONumber, SUM(Quantity) AS Quantity, CAST(SUM(Dollars) AS DOUBLE) AS Dollars
    FROM vendor_invoice GROUP BY ALL"""

INVENTORY_BALANCE_SQL = """
    WITH b AS (SELECT InventoryId, SUM(onHand) AS begin_qty FROM begin_inventory GROUP BY 1),
         e AS (SELECT InventoryId, SUM(onHand) AS end_qty FROM end_inventory GROUP BY 1),
         p AS (SELECT InventoryId, SUM(Quantity) AS purchased_qty FROM purchases
               WHERE ReceivingDate BETWEEN {start} AND {end} GROUP BY 1),
         s AS (SELECT InventoryId, SUM(SalesQuantity) AS sold_qty FROM sales
               WHERE SalesDate BETWEEN {start} AND {end} GROUP BY 1),
         k AS (SELECT InventoryId FROM b UNION SELECT InventoryId FROM e
               UNION SELECT InventoryId FROM p UNION SELECT InventoryId FROM s)
    SELECT k.InventoryId, b.begin_qty, p.purchased_qty, s.sold_qty, e.end_qty,
           (b.begin_qty IS NOT NULL) AS has_begin, (e.end_qty IS NOT NULL) AS has_end,
           COALESCE(b.begin_qty, 0) + COALESCE(p.purchased_qty, 0) - COALESCE(s.sold_qty, 0)
               - COALESCE(e.end_qty, 0) AS unexplained_qty
    FROM k LEFT JOIN b USING (InventoryId) LEFT JOIN e USING (InventoryId)
           LEFT JOIN p USING (InventoryId) LEFT JOIN s USING (InventoryId)"""


def inventory_balance(con: duckdb.DuckDBPyConnection, start: str, end: str) -> pd.DataFrame:
    """Tồn đầu + nhận − bán − tồn cuối theo InventoryId.

    Phần vắng ở một phía tạm coi bằng 0 → kết quả có điều kiện, chỉ dùng để khoanh vùng;
    ``has_begin``/``has_end`` giữ lại để không lẫn "vắng" với "bằng 0".
    """
    return con.execute(INVENTORY_BALANCE_SQL.format(start=f"{lit(start)}::DATE",
                                                    end=f"{lit(end)}::DATE")).df()


def locate_differences(frame: pd.DataFrame, value: str, by: Sequence[str], top: int = 15) -> pd.DataFrame:
    """Khoanh vùng chênh lệch theo chiều (cửa hàng, ngày, mã đơn…): đếm và tổng |lệch|."""
    f = frame.assign(_abs=frame[value].abs(), _nonzero=frame[value].abs() > 0)
    out = (f.groupby(list(by), dropna=False)
             .agg(n=("_nonzero", "size"), n_nonzero=("_nonzero", "sum"), abs_diff=("_abs", "sum"))
             .sort_values("abs_diff", ascending=False).head(top).reset_index())
    return out
