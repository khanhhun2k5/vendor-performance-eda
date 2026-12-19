"""Chạy toàn bộ kho trên data/raw thật với số tham chiếu 2024. Chậm: chỉ chạy bằng ``pytest -m real_data``."""
from __future__ import annotations

import shutil
import sqlite3
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path

import pytest

from warehouse.build import build_warehouse
from warehouse.config import RAW_DIR, REFERENCE_2024, ROOT, RunConfig
from warehouse.staging import build_staging

pytestmark = pytest.mark.real_data


@pytest.mark.skipif(not (RAW_DIR / "sales.csv").exists(), reason="không có data/raw")
def test_chay_toan_bo_tren_du_lieu_that():
    # Thư mục tạm trên cùng ổ với dự án (ổ D); tệp tạm của SQLite tự đi theo (db.build_guard).
    base = Path(tempfile.mkdtemp(prefix="real_data_", dir=ROOT / "data" / "interim"))
    try:
        cfg = RunConfig(staging_db=base / "staging.db", warehouse_db=base / "warehouse.db", reference=REFERENCE_2024)
        t0 = time.perf_counter()
        build_staging(cfg)
        t1 = time.perf_counter()
        build_warehouse(cfg)
        t2 = time.perf_counter()
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")     # console Windows cp1252 không in được tiếng Việt
        print(f"\nstaging {t1 - t0:.0f} giây, {cfg.staging_db.stat().st_size / 1e9:.2f} GB; "
              f"warehouse {t2 - t1:.0f} giây, {cfg.warehouse_db.stat().st_size / 1e9:.2f} GB; tổng {t2 - t0:.0f} giây")
        assert t2 - t0 <= 30 * 60

        with closing(sqlite3.connect(cfg.warehouse_db)) as con:
            one = lambda sql: con.execute(sql).fetchone()
            assert one("SELECT COUNT(*) FROM dq_result WHERE level = 'BLOCK' AND passed = 0") == (0,)
            assert one("SELECT COUNT(*) FROM dq_result WHERE check_code LIKE 'REF_%' AND passed = 1")[0] >= 27
            assert one("SELECT COUNT(*) FROM audit_po_match") == (5543,)
            assert one("SELECT COUNT(*) FROM mart_01_procurement") == (5543,)
            assert one("SELECT COUNT(*), ROUND(SUM(freight_amount), 2) FROM mart_02_freight_ap") == (5543, 1640474.69)
            assert one("SELECT COUNT(*), SUM(NOT is_balanced) FROM mart_03_inventory_balance") == (274649, 0)
            assert one("SELECT ROUND(SUM(sales_amount), 2) FROM mart_04_sales_margin") == (452062952.02,)
            # NCC 4466, hóa đơn ghi PO 8137: 15 đơn vị, 140,55, cước 8,57, đúng một dòng
            assert con.execute("SELECT quantity, invoice_amount, freight_amount FROM mart_02_freight_ap "
                               "WHERE vendor_number = 4466 AND invoice_po_number = 8137").fetchall() == [(15, 140.55, 8.57)]
    finally:
        shutil.rmtree(base, ignore_errors=True)
