"""Đọc CSV raw bằng DuckDB (trong bộ nhớ, chỉ VIEW): view raw, view tiền xử lý, lô và mẫu.

- ``raw_<nguồn>``: đọc mọi cột dạng chuỗi (``all_varchar``) để kiểm định dạng và kiểu
  mà không để trình đọc tự đoán kiểu che mất lỗi.
- ``<nguồn>``: view tiền xử lý tối thiểu theo :mod:`eda.preprocess` (bỏ khoảng trắng, token
  thiếu ẩn → NULL, ép kiểu an toàn). Giá trị ép thất bại thành NULL và được đếm ở bước 1.2.
"""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import duckdb
import pandas as pd

from .config import Kind, Source
from .preprocess import clean_expr


def q(identifier: str) -> str:
    """Trích dẫn định danh SQL (tên bảng/cột) an toàn."""
    return '"' + identifier.replace('"', '""') + '"'


def lit(value: str) -> str:
    """Chuỗi hằng SQL an toàn."""
    return "'" + str(value).replace("'", "''") + "'"


def connect(threads: int | None = None) -> duckdb.DuckDBPyConnection:
    """DuckDB trong bộ nhớ: chỉ là bộ máy truy vấn CSV, không lưu CSDL."""
    con = duckdb.connect(":memory:")
    con.execute("SET enable_progress_bar = false")
    if threads:
        con.execute(f"SET threads = {int(threads)}")
    return con


def raw_view(source: Source) -> str:
    return f"raw_{source.name}"


def cast_expr(col_sql: str, kind: Kind) -> str:
    """Biểu thức tiền xử lý + ép kiểu một cột chuỗi raw (Hình 1.2, :mod:`eda.preprocess`)."""
    return clean_expr(col_sql, kind)


def register_source(con: duckdb.DuckDBPyConnection, source: Source, raw_dir: Path,
                    *, max_rows: int | None = None) -> None:
    """Tạo view raw và view tiền xử lý trên CSV gốc (không tạo bảng, không sửa tệp)."""
    path = Path(raw_dir) / source.file
    if not path.exists():
        raise FileNotFoundError(path)
    limit = f" LIMIT {int(max_rows)}" if max_rows else ""
    con.execute(
        f"CREATE OR REPLACE VIEW {q(raw_view(source))} AS "
        f"SELECT * FROM read_csv({lit(path.as_posix())}, header = true, all_varchar = true)"
        f"{limit}"
    )
    select = ", ".join(f"{cast_expr(q(c.name), c.kind)} AS {q(c.name)}" for c in source.columns)
    body = f"SELECT {select} FROM {q(raw_view(source))}"
    con.execute(f"CREATE OR REPLACE VIEW {q(source.name)} AS {body}")


def register_frame(con: duckdb.DuckDBPyConnection, source: Source, frame: pd.DataFrame) -> None:
    """Đăng ký DataFrame chuỗi làm nguồn thô (dùng cho test và notebook)."""
    raw = frame.astype("string")
    con.register(f"_df_{source.name}", raw)
    con.execute(f"CREATE OR REPLACE VIEW {q(raw_view(source))} AS SELECT * FROM {q('_df_' + source.name)}")
    select = ", ".join(f"{cast_expr(q(c.name), c.kind)} AS {q(c.name)}" for c in source.columns)
    con.execute(f"CREATE OR REPLACE VIEW {q(source.name)} AS SELECT {select} FROM {q(raw_view(source))}")


def iter_batches(con: duckdb.DuckDBPyConnection, sql: str, rows: int) -> Iterator[pd.DataFrame]:
    """Duyệt kết quả theo lô; chỉ số dòng liên tục qua các lô (= số thứ tự dòng dữ liệu)."""
    # DuckDB ≥ 2.0: con.sql(...).to_arrow_reader() không sao chép thêm; bản cũ dùng fetch_record_batch
    rel = con.sql(sql)
    reader = rel.to_arrow_reader(rows) if hasattr(rel, "to_arrow_reader") else rel.fetch_arrow_reader(rows)
    offset = 0
    for batch in reader:
        frame = batch.to_pandas()
        frame.index = pd.RangeIndex(offset, offset + len(frame))
        offset += len(frame)
        yield frame


def sample(con: duckdb.DuckDBPyConnection, table: str, n: int, seed: int,
           columns: list[str] | None = None, where: str | None = None) -> pd.DataFrame:
    """Mẫu ngẫu nhiên lặp lại được (reservoir, hạt giống cố định)."""
    cols = ", ".join(q(c) for c in columns) if columns else "*"
    cond = f" WHERE {where}" if where else ""
    return con.execute(
        f"SELECT {cols} FROM (SELECT * FROM {q(table)}{cond}) "
        f"USING SAMPLE reservoir({int(n)} ROWS) REPEATABLE ({int(seed)})"
    ).df()
