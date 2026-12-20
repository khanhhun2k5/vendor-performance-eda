"""Kết nối SQLite, chạy tệp SQL, phát hành nguyên tử và các lớp lỗi."""
from __future__ import annotations

import logging
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

SQL_DIR = Path(__file__).with_name("sql")
log = logging.getLogger("warehouse")

# Chỉ áp dụng lên tệp .tmp dựng lại được, nên bỏ nhật ký để nạp nhanh.
PRAGMAS = (
    "journal_mode=OFF", "synchronous=OFF", "locking_mode=EXCLUSIVE",
    "cache_size=-262144", "temp_store=FILE", "foreign_keys=OFF",
)


class WarehouseError(Exception):
    """Lỗi gốc của gói; CLI in thông báo và thoát mã 1."""


class SourceError(WarehouseError):
    """Tệp nguồn thiếu, sai tiêu đề hoặc cấu trúc hỏng; hoặc thiếu staging.db."""


class QualityError(WarehouseError):
    """Có kiểm tra mức BLOCK không đạt."""


class PublishError(WarehouseError):
    """Không thay được tệp đích (thường do chương trình khác đang mở tệp)."""


def connect(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(path.resolve().as_uri(), isolation_level=None, uri=True)
    for p in PRAGMAS:
        con.execute(f"PRAGMA {p}")
    return con


def attach_readonly(con: sqlite3.Connection, path: Path, alias: str) -> None:
    con.execute(f"ATTACH DATABASE ? AS {alias}", (path.resolve().as_uri() + "?mode=ro",))


def run_sql(con: sqlite3.Connection, name: str) -> None:
    con.executescript((SQL_DIR / f"{name}.sql").read_text(encoding="utf-8"))


def temp_path(target: Path) -> Path:
    return target.with_name(target.name + ".tmp")


def remove_stale(tmp: Path) -> None:
    """Xóa .tmp của lần chạy trước (nếu còn)."""
    try:
        tmp.unlink(missing_ok=True)
    except PermissionError as e:
        raise PublishError(f"không xóa được {tmp}: đóng Power BI hoặc chương trình đang mở tệp rồi chạy lại") from e


def check_target_writable(target: Path) -> None:
    """Báo sớm nếu tệp đích đang bị khóa, để không dựng 10 phút rồi mới thất bại.

    os.replace(target, target) là thao tác rỗng khi tệp rảnh, nhưng trên Windows nó ném
    PermissionError khi một chương trình khác đang mở tệp (đã kiểm chứng với kết nối sqlite3).
    """
    if not target.exists():
        return
    try:
        os.replace(target, target)
    except PermissionError as e:
        raise PublishError(f"{target} đang bị khóa: đóng Power BI hoặc chương trình đang mở tệp rồi chạy lại") from e


def publish(tmp: Path, target: Path) -> None:
    with open(tmp, "rb+") as f:
        os.fsync(f.fileno())                   # dữ liệu xuống đĩa trước khi thay bản chính
    try:
        os.replace(tmp, target)
    except PermissionError as e:
        raise PublishError(f"không thay được {target}: đóng Power BI hoặc chương trình đang mở tệp rồi chạy lại. "
                           f"Bản dựng còn ở {tmp}") from e


@contextmanager
def step(name: str):
    """Ghi thời gian một bước vào log."""
    t0 = time.perf_counter()
    log.info("[bắt đầu] %s", name)
    yield
    log.info("[xong] %s: %.1f giây", name, time.perf_counter() - t0)


_TEMP_VARS = ("TMP", "TEMP", "TMPDIR", "SQLITE_TMPDIR")


@contextmanager
def build_guard(tmp: Path):
    """Bao một lần dựng: SQLite ghi tệp tạm cạnh bản dựng, và mọi lỗi đều thành WarehouseError.

    Tệp tạm của SQLite (sắp xếp lớn, bảng TEMP) nằm cùng ổ với tệp đích thay vì ổ hệ thống vốn có
    thể thiếu chỗ. Biến môi trường chỉ đổi trong phạm vi khối này rồi khôi phục.
    """
    saved = {k: os.environ.get(k) for k in _TEMP_VARS}
    for k in _TEMP_VARS:
        os.environ[k] = str(tmp.parent)
    try:
        yield
    except WarehouseError as e:
        raise type(e)(f"{e}\nBản dựng dở giữ tại: {tmp}") from e
    except (sqlite3.Error, OSError) as e:
        raise WarehouseError(f"{type(e).__name__}: {e}\nBản dựng dở giữ tại: {tmp}") from e
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
