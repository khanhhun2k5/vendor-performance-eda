"""Test nạp CSV vào staging.db: chuyển kiểu, khối, tiêu đề, cấu trúc hỏng, cách ly, trùng khóa."""
from __future__ import annotations

import csv
import json
import sqlite3
from contextlib import closing
from dataclasses import replace

import pytest

from warehouse.config import SOURCES, Column, Kind, RunConfig
from warehouse.db import QualityError, SourceError, WarehouseError
from warehouse.staging import build_staging, convert, load_source, table_ddl

from .conftest import V10, V20, write_raw

ID = Column("x", "x", Kind.ID)
QTY = Column("x", "x", Kind.QTY)
MONEY = Column("x", "x", Kind.MONEY)
DATE = Column("x", "x", Kind.DATE)
REAL = Column("x", "x", Kind.REAL, nullable=True)


def rows(path, sql):
    with closing(sqlite3.connect(path)) as con:
        return con.execute(sql).fetchall()


# 1. convert tham số hóa
@pytest.mark.parametrize("col,text,want", [
    (MONEY, "0.0", 0), (MONEY, "12.5", 1250), (MONEY, "0.29", 29), (MONEY, "13999.90", 1399990),
    (MONEY, " 7 ", 700), (MONEY, "5.100", 510),
    (QTY, "0", 0), (QTY, "9.0", 9), (QTY, "142049.00", 142049),
    (ID, "46", 46), (ID, " 12546 ", 12546),
    (DATE, "2024-02-29", "2024-02-29"), (DATE, "1990-01-01", "1990-01-01"), (DATE, "2100-12-31", "2100-12-31"),
    (REAL, "-inf", None), (REAL, "NaN", None), (REAL, "1.5", 1.5),
    (Column("x", "x", Kind.TEXT), "  Đà Lạt  ", "  Đà Lạt  "),
])
def test_convert_hop_le(col, text, want):
    assert convert(text, col) == want


@pytest.mark.parametrize("col,text", [
    (MONEY, "1.234"), (MONEY, "1,000"), (MONEY, "-1"), (MONEY, "abc"), (MONEY, "NaN"), (MONEY, "1e3"),
    (MONEY, "٣٤"),                                   # chữ số Ả Rập, \d khớp nhưng [0-9] thì không
    (QTY, "-1"), (QTY, "1.5"), (QTY, "1e3"), (QTY, "NaN"),
    (ID, "0"), (ID, "-3"), (ID, "1.0"), (ID, "४२"),   # chữ số Devanagari
    (DATE, "2024-02-30"), (DATE, "1989-12-31"), (DATE, "2101-01-01"), (DATE, "0024-01-01"), (DATE, "20240101"), (DATE, "2024/01/01"), (DATE, "2023-02-29"),
    (REAL, "abc"),
])
def test_convert_loi(col, text):
    with pytest.raises(ValueError):
        convert(text, col)


# 2. rỗng
@pytest.mark.parametrize("text", ["", "   ", "\t"])
def test_rong_nullable_thanh_null_bat_buoc_thi_loi(text):
    assert convert(text, Column("x", "x", Kind.MONEY, nullable=True)) is None
    assert convert(text, Column("x", "x", Kind.TEXT, nullable=True)) is None
    for kind in Kind:
        with pytest.raises(ValueError, match="thiếu"):
            convert(text, Column("x", "x", kind))


# 3. nạp đủ 28 dòng và giữ nguyên giá trị
def test_nap_du_28_dong(cfg):
    build_staging(cfg)
    with closing(sqlite3.connect(cfg.staging_db)) as con:
        read = con.execute("SELECT SUM(rows_read) FROM load_audit").fetchone()[0]
        assert read == 28
        assert con.execute("SELECT COUNT(*) FROM rejected_row").fetchone()[0] == 0
        # chuỗi tiếng Việt và khoảng trắng cuối tên NCC còn nguyên
        assert con.execute("SELECT DISTINCT vendor_name FROM purchases WHERE vendor_number = 10").fetchall() == [(V10,)]
        assert con.execute("SELECT description FROM purchase_prices WHERE brand = 100").fetchone() == ("Rượu vang Đà Lạt",)
        # summary: "9.0" thành 9, -inf thành NULL
        assert con.execute("SELECT total_sales_quantity FROM vendor_sales_summary WHERE brand = 100").fetchone() == (9,)
        assert con.execute("SELECT profit_margin FROM vendor_sales_summary WHERE brand = 200").fetchone() == (None,)
        assert con.execute("SELECT SUM(dollars_cents) FROM purchases").fetchone() == (21750,)
        assert con.execute("SELECT city FROM end_inventory WHERE inventory_id = '46__100'").fetchone() == (None,)
        assert con.execute("SELECT typeof(snapshot_date), snapshot_date FROM begin_inventory LIMIT 1").fetchone() == ("text", "2024-01-01")


def test_sha256_va_so_byte_ghi_trong_load_audit(cfg):
    import hashlib
    build_staging(cfg)
    f = cfg.raw_dir / "sales.csv"
    got = rows(cfg.staging_db, "SELECT sha256, file_bytes FROM load_audit WHERE source = 'sales'")[0]
    assert got == (hashlib.sha256(f.read_bytes()).hexdigest(), f.stat().st_size)


# 4. khối
def _dump(path):
    with closing(sqlite3.connect(path)) as con:
        return {s: con.execute(f"SELECT * FROM {s} ORDER BY row_no").fetchall() for s in SOURCES}


def test_chunk_rows_khong_doi_noi_dung(cfg):
    ref = None
    for n in (1, 2, 200_000):
        c = replace(cfg, chunk_rows=n, staging_db=cfg.staging_db.with_name(f"s{n}.db"))
        build_staging(c)
        data = _dump(c.staging_db)
        for name, rs in data.items():
            assert [r[0] for r in rs] == list(range(1, len(rs) + 1)), f"row_no không liên tục ở {name}, chunk {n}"
        ref = ref or data
        assert data == ref


@pytest.mark.parametrize("n", [0, 200_001, -1])
def test_chunk_rows_ngoai_khoang_bi_tu_choi(n):
    with pytest.raises(ValueError):
        RunConfig(chunk_rows=n)


# 5. tiêu đề
def _read_csv(cfg, name):
    with open(cfg.raw_dir / f"{name}.csv", encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def _write_csv(cfg, name, table):
    with open(cfg.raw_dir / f"{name}.csv", "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(table)


def test_thieu_tep(cfg):
    (cfg.raw_dir / "sales.csv").unlink()
    with pytest.raises(SourceError, match="sales.csv"):
        build_staging(cfg)


@pytest.mark.parametrize("sua,thong_diep", [
    (lambda t: [[t[0][1], t[0][0], *t[0][2:]], *t[1:]], "Sai thứ tự"),
    (lambda t: [t[0][:-1], *[r[:-1] for r in t[1:]]], "Thiếu cột"),
    (lambda t: [[*t[0], "Thua"], *[[*r, "x"] for r in t[1:]]], "Thừa cột"),
    (lambda t: [[t[0][0].lower(), *t[0][1:]], *t[1:]], "Thiếu cột"),
])
def test_tieu_de_sai_chan_va_khong_nap_dong_nao(cfg, sua, thong_diep):
    # lỗi ở tệp cuối thứ tự nạp: các tệp trước đó hợp lệ nhưng cũng chưa được nạp
    last = list(SOURCES)[-1]
    _write_csv(cfg, last, sua(_read_csv(cfg, last)))
    with pytest.raises(SourceError, match=thong_diep):
        build_staging(cfg)
    assert not cfg.staging_db.exists()
    assert not cfg.staging_db.with_name("staging.db.tmp").exists()


# 6. cấu trúc hỏng
def _sales_lines(cfg):
    return (cfg.raw_dir / "sales.csv").read_text(encoding="utf-8").splitlines()


def test_dong_thieu_cot(cfg):
    lines = _sales_lines(cfg)
    lines[2] = ",".join(lines[2].split(",")[:-1])
    (cfg.raw_dir / "sales.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(SourceError, match=r"sales\.csv dòng 3"):
        build_staging(cfg)


def test_dong_thua_cot(cfg):
    lines = _sales_lines(cfg)
    lines[1] += ",thua"
    (cfg.raw_dir / "sales.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with pytest.raises(SourceError, match=r"sales\.csv dòng 2"):
        build_staging(cfg)


def test_tep_khong_phai_utf8(cfg):
    p = cfg.raw_dir / "sales.csv"
    p.write_bytes(p.read_bytes().replace("Rượu".encode(), b"Ru\xf5u"))
    with pytest.raises(SourceError, match="sales.csv"):
        build_staging(cfg)


def test_nhay_kep_chua_dong(cfg):
    p = cfg.raw_dir / "sales.csv"
    p.write_text(p.read_text(encoding="utf-8") + '1_X_1,1,1,"mo ta chua dong,1,1.00,1.00,2024-02-02,750,1,0.01,10,A\n',
                 encoding="utf-8")
    with pytest.raises(SourceError, match="sales.csv"):
        build_staging(cfg)


def test_bom_dau_phay_va_xuong_dong_trong_nhay_nap_duoc(cfg):
    p = cfg.raw_dir / "purchase_prices.csv"
    table = _read_csv(cfg, "purchase_prices")
    table[1][1] = 'Rượu "đặc biệt", loại 1\nxuống dòng'
    with open(p, "w", encoding="utf-8-sig", newline="") as f:      # có BOM
        csv.writer(f).writerows(table)
    build_staging(cfg)
    got = rows(cfg.staging_db, "SELECT description FROM purchase_prices WHERE brand = 100")
    assert got == [('Rượu "đặc biệt", loại 1\nxuống dòng',)]


def test_dong_trong_bi_bo_qua_khong_tinh_la_ban_ghi(cfg):
    p = cfg.raw_dir / "vendor_invoice.csv"
    lines = p.read_text(encoding="utf-8").splitlines()
    p.write_text("\n".join([lines[0], "", *lines[1:], "", ""]) + "\n", encoding="utf-8")
    build_staging(cfg)
    assert rows(cfg.staging_db, "SELECT rows_read, rows_loaded FROM load_audit WHERE source = 'vendor_invoice'") == [(5, 5)]
    assert rows(cfg.staging_db, "SELECT MAX(row_no) FROM vendor_invoice") == [(5,)]


# 7. cách ly
def test_dong_hai_loi_la_mot_ban_ghi_cach_ly(cfg, raw_frames):
    raw_frames["sales"][1]["SalesDate"] = "2024-02-30"
    raw_frames["sales"][1]["SalesDollars"] = "1.234"
    write_raw(cfg.raw_dir, raw_frames)
    # cách ly chỉ là cảnh báo, chưa chặn (REF ở test khác); L01 phải vẫn đạt
    build_staging(cfg)
    with closing(sqlite3.connect(cfg.staging_db)) as con:
        rej = con.execute("SELECT source, row_no, reasons, raw_row FROM rejected_row").fetchall()
        assert len(rej) == 1
        source, row_no, reasons, raw = rej[0]
        assert (source, row_no) == ("sales", 2)
        assert json.loads(reasons).keys() == {"SalesDate", "SalesDollars"}
        assert json.loads(raw)[8] == "2024-02-30" and json.loads(raw)[0].endswith("_100")
        read, loaded, rejected = con.execute(
            "SELECT rows_read, rows_loaded, rows_rejected FROM load_audit WHERE source = 'sales'").fetchone()
        assert (read, loaded, rejected) == (5, 4, 1)
        assert con.execute("SELECT COUNT(*) FROM sales WHERE row_no = 2").fetchone() == (0,)
        assert con.execute("SELECT passed FROM dq_result WHERE check_code = 'L06'").fetchone() == (0,)
        assert con.execute("SELECT passed FROM dq_result WHERE check_code = 'L01'").fetchone() == (1,)


def test_chunk_nho_cach_ly_dung_so_dong_goc(cfg, raw_frames):
    raw_frames["sales"][3]["Store"] = "abc"
    write_raw(cfg.raw_dir, raw_frames)
    build_staging(replace(cfg, chunk_rows=2))
    assert rows(cfg.staging_db, "SELECT row_no FROM rejected_row") == [(4,)]
    assert rows(cfg.staging_db, "SELECT row_no FROM sales ORDER BY row_no") == [(1,), (2,), (3,), (5,)]


# 8. trùng khóa
@pytest.mark.parametrize("source,index", [
    ("begin_inventory", 0), ("end_inventory", 0), ("purchase_prices", 0), ("purchases", 3),
    ("sales", 0), ("vendor_invoice", 0), ("vendor_sales_summary", 0)])
def test_trung_khoa_bi_chan(cfg, raw_frames, source, index):
    raw_frames[source].append(dict(raw_frames[source][index]))
    write_raw(cfg.raw_dir, raw_frames)
    with pytest.raises(QualityError, match=f"L03_{source}"):
        build_staging(cfg)
    assert not cfg.staging_db.exists()
    tmp = cfg.staging_db.with_name("staging.db.tmp")
    assert tmp.exists()                                    # giữ lại để tra dq_result
    assert rows(tmp, f"SELECT passed FROM dq_result WHERE check_code = 'L03_{source}'") == [(0,)]


def test_ddl_sinh_tu_config_co_row_no_va_not_null():
    ddl = table_ddl(SOURCES["sales"])
    assert ddl.startswith("CREATE TABLE sales (row_no INTEGER PRIMARY KEY, inventory_id TEXT NOT NULL")
    assert "sales_date DATE NOT NULL" in ddl and "description TEXT," in ddl


def test_ngay_ngoai_khoang_nam_bi_cach_ly_co_ly_do(cfg, raw_frames):
    raw_frames["sales"][2]["SalesDate"] = "0024-03-10"
    write_raw(cfg.raw_dir, raw_frames)
    build_staging(cfg)
    assert "1990" in rows(cfg.staging_db, "SELECT reasons FROM rejected_row")[0][0]


def test_tep_hong_bao_kem_so_dong(cfg):
    p = cfg.raw_dir / "sales.csv"
    p.write_bytes(p.read_bytes().replace("Rượu".encode(), b"Ru\xf5u"))
    with pytest.raises(SourceError, match=r"sales\.csv dòng \d+"):
        build_staging(cfg)
    header = ",".join(c.header for c in SOURCES["sales"].columns)
    body = "".join(f"x,{i},1,d,750mL,1,1.00,1.00,2024-01-01,750,1,0.01,10,V\n" for i in range(1, 600))
    p.write_bytes((header + "\n" + body).encode() + b"x,1,1,R\xf5u,750mL,1,1.00,1.00,2024-01-01,750,1,0.01,10,V\n")
    with pytest.raises(SourceError, match=r"sales\.csv dòng [1-9]\d+:"):             # lỗi nằm sau tiêu đề, ngoài khối đầu
        build_staging(cfg)
    p.write_text(header + '\n1,1,1,"mo ta chua dong\n', encoding="utf-8")
    with pytest.raises(SourceError, match=r"sales\.csv dòng \d+"):
        build_staging(cfg)


def test_loi_sqlite_thanh_warehouse_error_co_duong_dan_tmp(cfg, monkeypatch):
    import sqlite3
    from warehouse import staging

    def boom(con, name):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(staging, "run_sql", boom)
    with pytest.raises(WarehouseError, match=r"disk I/O error[\s\S]*staging\.db\.tmp"):
        build_staging(cfg)


def test_runconfig_chan_duong_dan_nguy_hiem(tmp_path):
    a, b = tmp_path / "a.db", tmp_path / "b.db"
    with pytest.raises(ValueError, match="khác nhau"):
        RunConfig(staging_db=a, warehouse_db=a)
    with pytest.raises(ValueError, match="khác nhau"):
        RunConfig(staging_db=a, warehouse_db=tmp_path / "x" / ".." / "a.db")
    raw = tmp_path / "raw"
    with pytest.raises(ValueError, match="raw_dir"):
        RunConfig(raw_dir=raw, staging_db=raw / "staging.db", warehouse_db=b)
    with pytest.raises(ValueError, match="raw_dir"):
        RunConfig(raw_dir=raw, staging_db=a, warehouse_db=raw / "sub" / "w.db")
    RunConfig(raw_dir=raw, staging_db=a, warehouse_db=b)
