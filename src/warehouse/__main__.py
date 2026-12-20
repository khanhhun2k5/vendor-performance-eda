"""CLI: ``python -m warehouse [--steps staging warehouse] [--raw-dir P] [--staging-db P] [--warehouse-db P]
[--po-resolution P] [--chunk-rows N]
[--reference P | --no-reference]``.

Từ thư mục gốc cần ``PYTHONPATH=src``. Mã thoát: 0 đạt, 1 lỗi WarehouseError (in thông báo, không in traceback).
Chạy với CSV thử nghiệm thì dùng ``--no-reference`` (số tham chiếu chỉ đúng cho bộ 2024).
"""
from __future__ import annotations

import argparse
import logging
import sqlite3
import sys
import time
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .build import build_warehouse
from .config import RunConfig
from .db import WarehouseError, log
from .staging import build_staging

STEPS = ("staging", "warehouse")


def _print_dq(path: Path) -> None:
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as con:
        rows = con.execute("SELECT stage, check_code, level, passed, violations, expected, actual, description "
                           "FROM dq_result ORDER BY CASE stage WHEN 'load' THEN 1 WHEN 'match' THEN 2 ELSE 3 END, "
                           "check_code").fetchall()
    print(f"\nKết quả kiểm tra chất lượng ({path.name}):")
    for stage, code, level, passed, viol, exp, act, desc in rows:
        status = "đạt" if passed else ("LỖI" if level == "BLOCK" else "CẢNH BÁO")
        extra = "" if passed else f" (vi phạm {viol:,})"
        if exp is not None:
            extra += f" [mong đợi {exp:,}, thực tế {act:,}]"
        print(f"  {stage:<10}{code:<28}{level:<6}{status:<9}{desc}{extra}")
    warn = sum(1 for r in rows if not r[3] and r[2] == "WARN")
    print(f"Tổng: {len(rows)} kiểm tra, {sum(1 for r in rows if r[3])} đạt, {warn} cảnh báo (WARN không đạt).")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")   # console Windows cp1252 không in được tiếng Việt
    ap = argparse.ArgumentParser(prog="warehouse", description="Dựng kho dữ liệu: CSV -> staging.db -> warehouse.db")
    ap.add_argument("--steps", nargs="+", choices=STEPS, default=list(STEPS))
    ap.add_argument("--raw-dir", type=Path)
    ap.add_argument("--staging-db", type=Path)
    ap.add_argument("--warehouse-db", type=Path)
    ap.add_argument("--po-resolution", type=Path, help="CSV quyết định chọn phía của PO")
    ap.add_argument("--chunk-rows", type=int)
    ref = ap.add_mutually_exclusive_group()
    ref.add_argument("--reference", type=Path, help="TOML số tham chiếu (mặc định: reference_2024.toml)")
    ref.add_argument("--no-reference", action="store_true", help="bỏ qua đối chiếu số tham chiếu")
    a = ap.parse_args(argv)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    log.handlers[:] = [handler]
    log.setLevel(logging.INFO)
    log.propagate = False

    over = {"raw_dir": a.raw_dir, "staging_db": a.staging_db, "warehouse_db": a.warehouse_db,
            "po_resolution": a.po_resolution, "chunk_rows": a.chunk_rows, "reference": a.reference}
    try:
        cfg = replace(RunConfig(), **{k: v for k, v in over.items() if v is not None})
        if a.no_reference:
            cfg = replace(cfg, reference=None)
    except ValueError as e:
        ap.error(str(e))
    t0 = time.perf_counter()
    last = None
    try:
        if "staging" in a.steps:
            last = build_staging(cfg)
            print(f"staging.db: {last} ({last.stat().st_size / 1e6:,.1f} MB)")
        if "warehouse" in a.steps:
            last = build_warehouse(cfg)
            print(f"warehouse.db: {last} ({last.stat().st_size / 1e6:,.1f} MB)")
    except (WarehouseError, OSError) as e:   # OSError: ổ đĩa không có, đĩa đầy lúc phát hành
        print(f"LỖI: {e}", file=sys.stderr)
        return 1
    _print_dq(last)
    print(f"Tổng thời gian: {time.perf_counter() - t0:.1f} giây")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
