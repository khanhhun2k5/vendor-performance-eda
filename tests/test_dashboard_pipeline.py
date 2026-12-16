"""Kiểm tra hợp đồng CSV và kiểm soát trước khi chuyển phiên bản."""
import json
import sqlite3
from contextlib import closing

import pytest

from src import dashboard_pipeline as pipeline


def test_reject_nonempty_target(tmp_path):
    original = tmp_path / "analytics.db"
    original.write_bytes(b"old")
    with pytest.raises(ValueError, match="trống"):
        pipeline.build_snapshot(tmp_path)
    assert original.read_bytes() == b"old"


@pytest.mark.parametrize("content", ["", "a,b\n", "b,a\n1,2\n"])
def test_bad_source(tmp_path, monkeypatch, content):
    source = tmp_path / "sales.csv"
    source.write_text(content, encoding="utf-8")
    target = tmp_path / "đích"
    target.mkdir()
    monkeypatch.setattr(pipeline, "SOURCES", (source,))
    monkeypatch.setattr(pipeline, "_TABLES", ("sales",))
    with pytest.raises(ValueError, match="sales.csv"):
        pipeline.build_snapshot(target)
    assert not list(target.iterdir())


def test_controls(tmp_path):
    with closing(sqlite3.connect(tmp_path / "analytics.db")) as db:
        db.executescript("""
            CREATE TABLE mart_sales_daily AS SELECT 1.05 dollars, '2024-02-29' SalesDate;
            CREATE TABLE mart_purchases_daily AS SELECT 2 dollars, '2024-01-01' ReceivingDate;
            CREATE TABLE mart_inventory_store AS SELECT 0 begin_units, 3 end_units;
            CREATE TABLE mart_po AS SELECT 1 id;
        """)
    totals = dict(sales_d=105, sday_s=105, sday_v=105, recv_d=200,
                  inv0_q=0, inv1_q=3, po_n=1)
    def write_js():
        data = json.dumps({"check": totals})
        (tmp_path / "data.js").write_text(f"window.VPA_DATA = {data};\n", encoding="utf-8")

    write_js()
    pipeline._validate(tmp_path)
    totals["sday_v"] += 1
    write_js()
    with pytest.raises(ValueError, match="lệch"):
        pipeline._validate(tmp_path)
    with closing(sqlite3.connect(tmp_path / "analytics.db")) as db:
        db.execute("UPDATE mart_sales_daily SET SalesDate='2025-01-01'")
        db.commit()
    with pytest.raises(ValueError, match="2024"):
        pipeline._validate(tmp_path)


def test_csv_to_dashboard(tmp_path, monkeypatch):
    import csv
    from test_pipeline import H, ROWS
    raw = tmp_path / "raw"
    raw.mkdir()
    for table, header in H.items():
        with (raw / f"{table}.csv").open("w", newline="", encoding="utf8") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(ROWS[table])
    monkeypatch.setattr(pipeline, "SOURCES", tuple(raw / p.name for p in pipeline.SOURCES))
    target = tmp_path / "snapshot"
    target.mkdir()
    pipeline.build_snapshot(target)
    js = (target / "data.js").read_text("utf8").strip()
    result = json.loads(js.removeprefix("window.VPA_DATA = ").removesuffix(";"))
    assert result["check"]["sales_d"] == 18000
    assert result["check"]["po_n"] == 2
