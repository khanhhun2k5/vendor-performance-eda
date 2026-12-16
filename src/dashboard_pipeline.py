"""Dựng bản dữ liệu biệt lập cho dashboard OLAP năm 2024."""
from __future__ import annotations

import csv
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from . import config

ROOT = Path(__file__).resolve().parents[1]
_TABLES = (*config.SOURCE_TABLES, *config.REFERENCE_CSV)
SOURCES = tuple(config.RAW_DIR / config.REFERENCE_CSV.get(t, f"{t}.csv") for t in _TABLES)


def _prepare(target: Path) -> None:
    if any(target.iterdir()):
        raise ValueError("Thư mục tạo snapshot phải trống")
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript((config.SQL_STAGING_DIR / "00_schema.sql").read_text("utf-8"))
        for table, path in zip(_TABLES, SOURCES, strict=True):
            expected = [r[1] for r in db.execute(f'PRAGMA table_info("{table}")')]
            with path.open(encoding="utf-8-sig", newline="") as f:
                rows = csv.reader(f)
                if next(rows, None) != expected or not next(rows, None):
                    raise ValueError(f"{path.name} sai thứ tự cột hoặc thiếu dữ liệu")


def _validate(target: Path) -> None:
    js = (target / "data.js").read_text("utf-8").strip()
    data = json.loads(js.removeprefix("window.VPA_DATA = ").removesuffix(";"))
    with closing(sqlite3.connect((target / "analytics.db").as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError("Kho SQLite không toàn vẹn")
        expected = {}
        for key, table, date in (("sales_d", "mart_sales_daily", "SalesDate"),
                                 ("recv_d", "mart_purchases_daily", "ReceivingDate")):
            total, invalid = db.execute(f"""
                SELECT round(sum(dollars)*100),
                       count(*) - count(*) FILTER (WHERE strftime('%Y', {date}) = '2024')
                FROM {table}
            """).fetchone()
            if total is None or invalid:
                raise ValueError(f"{table} trống hoặc có ngày ngoài năm 2024")
            expected[key] = total
        expected["inv0_q"], expected["inv1_q"] = db.execute(
            "SELECT sum(begin_units), sum(end_units) FROM mart_inventory_store"
        ).fetchone()
        expected["po_n"] = db.execute("SELECT count(*) FROM mart_po").fetchone()[0]
        expected["sday_v"] = expected["sday_s"] = expected["sales_d"]
        if not expected["po_n"] or any(data["check"][k] != v for k, v in expected.items()):
            raise ValueError(f"Tổng kiểm soát cube lệch kho SQLite, kỳ vọng {expected}")


def _run(target: Path, mode: str) -> None:
    # Cô lập cấu hình đường dẫn và giải phóng mọi kết nối trước khi công bố.
    target = target.resolve()
    _prepare(target)
    result = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "src.dashboard_pipeline",
         mode, str(target), str(SOURCES[0].parent)], cwd=ROOT,
        capture_output=True, encoding="utf8", errors="replace",
    )
    if result.returncode:
        raise RuntimeError(f"Lỗi dựng kho ({result.returncode}) {result.stderr[-4000:]}")
    _validate(target)


def build_snapshot(target: Path) -> None:
    """Nạp lại toàn bộ CSV vào staging tạm rồi dựng kho và cube."""
    _run(target, "build")


def seed_snapshot(target: Path) -> None:
    """Khởi tạo lần đầu từ kho hiện có, chỉ khi các CSV không mới hơn staging."""
    if not (max(p.stat().st_mtime_ns for p in SOURCES) <= config.STAGING_DB.stat().st_mtime_ns
            <= config.MART_DB.stat().st_mtime_ns):
        raise ValueError("Kho cũ hơn nguồn, cần nạp lại toàn bộ")
    _run(target, "seed")


def _worker(mode: str, target: Path, raw: Path) -> None:
    from . import data_loader
    from outputs.dashboard.olap import build_cube

    data_loader.RAW_DIR = build_cube.RAW = raw
    mart = target / "analytics.db"
    if mode == "seed":
        with closing(sqlite3.connect(config.MART_DB.as_uri() + "?mode=ro", uri=True)) as src:
            with closing(sqlite3.connect(mart)) as dest:
                src.backup(dest)
    elif mode == "build":
        with TemporaryDirectory(dir=target) as staging:
            data_loader.STAGING_DB = Path(staging) / "staging.db"
            data_loader.MART_DB = mart
            data_loader.build_marts()
    else:
        raise ValueError(mode)
    build_cube.DB = mart
    build_cube.OUT = target / "data.js"
    build_cube.ROOT = target  # đường dẫn tương đối trong log
    build_cube.main()


if __name__ == "__main__":
    _worker(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
