"""Test phát hành nguyên tử, chạy lại, đối chiếu tham chiếu và CLI."""
from __future__ import annotations

import hashlib
import sqlite3
import sys
import tempfile
from pathlib import Path
from contextlib import closing
from dataclasses import replace

import pytest

from warehouse import __main__ as cli
from warehouse import db, quality
from warehouse.build import build_warehouse
from warehouse.config import REFERENCE_2024, SOURCES
from warehouse.db import PublishError, QualityError, SourceError, WarehouseError
from warehouse.quality import METRICS, Check, load_reference
from warehouse.staging import build_staging

from .conftest import build_all, write_raw


def dump(path, skip=("etl_run",)):
    """Nội dung mọi bảng (trừ bảng bỏ qua), mỗi bảng sắp xếp để so sánh bất kể thứ tự."""
    with closing(sqlite3.connect(path)) as con:
        tables = [n for (n,) in con.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name") if n not in skip]
        return {t: sorted(map(repr, con.execute(f"SELECT * FROM {t}"))) for t in tables}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# 25. chạy lại
def test_chay_hai_lan_noi_dung_giong_het_va_khong_nhan_doi(cfg):
    build_all(cfg)
    first = (dump(cfg.staging_db), dump(cfg.warehouse_db))
    build_all(cfg)
    second = (dump(cfg.staging_db), dump(cfg.warehouse_db))
    assert first == second
    assert len(second[1]["fact_sales_daily"]) == 5
    with closing(sqlite3.connect(cfg.warehouse_db)) as con:
        assert con.execute("SELECT COUNT(*) FROM etl_run").fetchone() == (1,)
        staging_run = sqlite3.connect(cfg.staging_db).execute("SELECT run_id FROM etl_run").fetchone()[0]
        assert con.execute("SELECT staging_run_id FROM etl_run").fetchone() == (staging_run,)


# 26. lỗi không làm hỏng bản cũ
def test_csv_loi_khong_doi_ban_cu_va_chay_lai_thanh_cong(cfg, raw_frames):
    build_all(cfg)
    old = (cfg.staging_db.read_bytes(), cfg.warehouse_db.read_bytes())
    bad = {k: [dict(r) for r in v] for k, v in raw_frames.items()}
    bad["sales"].append(dict(bad["sales"][0]))                   # trùng khóa
    write_raw(cfg.raw_dir, bad)
    with pytest.raises(QualityError, match="L03_sales") as e:
        build_staging(cfg)
    assert "staging.db.tmp" in str(e.value)                       # thông báo nêu đường dẫn bản dựng dở
    assert (cfg.staging_db.read_bytes(), cfg.warehouse_db.read_bytes()) == old
    tmp = cfg.staging_db.with_name("staging.db.tmp")
    with closing(sqlite3.connect(tmp)) as con:                    # còn để điều tra
        assert con.execute("SELECT passed FROM dq_result WHERE check_code = 'L03_sales'").fetchone() == (0,)
    write_raw(cfg.raw_dir, raw_frames)
    build_all(cfg)
    assert not tmp.exists()
    assert dump(cfg.staging_db)["sales"] != []


def test_tieu_de_hong_khong_dong_den_ban_cu(cfg, raw_frames):
    build_all(cfg)
    old = (cfg.staging_db.read_bytes(), cfg.warehouse_db.read_bytes())
    (cfg.raw_dir / "sales.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(SourceError):
        build_staging(cfg)
    assert (cfg.staging_db.read_bytes(), cfg.warehouse_db.read_bytes()) == old


# 27. kiểm tra W lỗi
def test_kiem_tra_warehouse_loi_giu_nguyen_warehouse_cu(cfg, monkeypatch):
    build_all(cfg)
    old = cfg.warehouse_db.read_bytes()
    monkeypatch.setattr(quality, "CHECKS", quality.CHECKS + [Check("W99", "warehouse", "BLOCK", "giả lập lỗi", "SELECT 7")])
    with pytest.raises(QualityError, match="W99"):
        build_warehouse(cfg)
    assert cfg.warehouse_db.read_bytes() == old
    tmp = cfg.warehouse_db.with_name("warehouse.db.tmp")
    with closing(sqlite3.connect(tmp)) as con:
        assert con.execute("SELECT passed, violations FROM dq_result WHERE check_code = 'W99'").fetchone() == (0, 7)


def test_canh_bao_khong_chan_phat_hanh(cfg, monkeypatch):
    monkeypatch.setattr(quality, "CHECKS", quality.CHECKS + [Check("W98", "warehouse", "WARN", "giả lập cảnh báo", "SELECT 3")])
    build_all(cfg)
    assert dump(cfg.warehouse_db)["dq_result"] != []
    with closing(sqlite3.connect(cfg.warehouse_db)) as con:
        assert con.execute("SELECT passed, level FROM dq_result WHERE check_code = 'W98'").fetchone() == (0, "WARN")


# 28. khóa tệp khi phát hành
def test_os_replace_bi_tu_choi_thi_publish_error_va_giu_ban_cu(cfg, monkeypatch):
    build_all(cfg)
    old = cfg.warehouse_db.read_bytes()

    def deny(src, dst):
        if src == dst:                       # phép kiểm khóa trước khi dựng vẫn qua
            return
        raise PermissionError("bị khóa")

    monkeypatch.setattr(db.os, "replace", deny)
    with pytest.raises(PublishError, match="đóng Power BI"):
        build_warehouse(cfg)
    assert cfg.warehouse_db.read_bytes() == old


@pytest.mark.skipif(sys.platform != "win32", reason="khóa tệp khi đang mở chỉ có trên Windows")
def test_khoa_that_tren_windows_khi_mot_ket_noi_doc_dang_mo(cfg):
    build_all(cfg)
    old = cfg.warehouse_db.read_bytes()
    reader = sqlite3.connect(cfg.warehouse_db)
    reader.execute("SELECT COUNT(*) FROM dim_date").fetchall()
    try:
        with pytest.raises(PublishError, match="đóng Power BI"):
            build_warehouse(cfg)
        # báo ngay từ đầu: chưa dựng gì, không có .tmp
        assert not cfg.warehouse_db.with_name("warehouse.db.tmp").exists()
    finally:
        reader.close()
    assert cfg.warehouse_db.read_bytes() == old
    build_warehouse(cfg)                                            # hết khóa thì phát hành được
    assert not cfg.warehouse_db.with_name("warehouse.db.tmp").exists()


# 29. tham chiếu
GOOD_REF = """
[expected]
total_rows_read = 28
rows_begin_inventory = 3
rows_end_inventory = 3
rows_purchase_prices = 3
rows_purchases = 7
rows_sales = 5
rows_vendor_invoice = 5
rows_vendor_sales_summary = 2
rejected_rows = 0
sales_quantity = 38
sales_cents = 32550
excise_tax_cents = 268
purchase_quantity = 45
purchase_cents = 21750
freight_cents = 325
summary_quantity_mismatch = 0
match_exact = 2
match_unique_group = 1
match_date_order = 2
match_unmatched = 0
diff_po_number = 3
diff_order_date = 3
diff_invoice_date = 0
diff_pay_date = 0
diff_any = 3
products = 3
stores = 2
vendors = 2
purchase_orders = 5
balance_pairs = 4
balance_mismatch = 0
begin_on_hand = 19
end_on_hand = 26
sales_store_month_rows = 4
stock_month_rows = 48
stock_month_negative = 0
"""


def test_tham_chieu_dung_thi_dat(cfg, tmp_path):
    ref = tmp_path / "ref.toml"
    ref.write_text(GOOD_REF, encoding="utf-8")
    build_all(replace(cfg, reference=ref))
    with closing(sqlite3.connect(cfg.warehouse_db)) as con:
        rows = con.execute("SELECT passed, expected, actual FROM dq_result WHERE check_code LIKE 'REF_%'").fetchall()
    assert len(rows) == 36 and all(r[0] == 1 and r[1] == r[2] for r in rows)


def test_tham_chieu_sai_mot_so_thi_chan(cfg, tmp_path):
    ref = tmp_path / "ref.toml"
    ref.write_text(GOOD_REF.replace("sales_cents = 32550", "sales_cents = 32551"), encoding="utf-8")
    with pytest.raises(QualityError, match="REF_sales_cents") as e:
        build_staging(replace(cfg, reference=ref))
    assert "32551" in str(e.value) and "32550" in str(e.value)
    assert not cfg.staging_db.exists()


def test_tham_chieu_stage_warehouse_sai_chan_o_buoc_warehouse(cfg, tmp_path):
    ref = tmp_path / "ref.toml"
    ref.write_text(GOOD_REF.replace("balance_pairs = 4", "balance_pairs = 5"), encoding="utf-8")
    c = replace(cfg, reference=ref)
    build_staging(c)                                                # stage này đạt, staging được phát hành
    assert c.staging_db.exists()
    with pytest.raises(QualityError, match="REF_balance_pairs"):
        build_warehouse(c)
    assert not c.warehouse_db.exists()


def test_tham_chieu_ten_la_la_loi_cau_hinh(cfg, tmp_path):
    ref = tmp_path / "ref.toml"
    ref.write_text("[expected]\nso_khong_ton_tai = 1\n", encoding="utf-8")
    with pytest.raises(WarehouseError, match="so_khong_ton_tai"):
        build_staging(replace(cfg, reference=ref))


def test_tham_chieu_none_thi_bo_qua(cfg):
    build_all(cfg)
    with closing(sqlite3.connect(cfg.warehouse_db)) as con:
        assert con.execute("SELECT COUNT(*) FROM dq_result WHERE check_code LIKE 'REF_%'").fetchone() == (0,)


def test_tep_tham_chieu_2024_khop_voi_danh_muc_so_lieu():
    expected = load_reference(REFERENCE_2024)
    assert set(expected) == set(METRICS)
    assert expected["rows_sales"] == 12_825_363 and expected["total_rows_read"] == 15_657_351
    assert set(SOURCES) == {n[5:] for n in expected if n.startswith("rows_")}


# 30. CLI
ARGS = lambda c: ["--no-reference", "--raw-dir", str(c.raw_dir), "--staging-db", str(c.staging_db),
                  "--warehouse-db", str(c.warehouse_db), "--po-resolution", str(c.po_resolution)]


def test_cli_ma_0_khi_dat_va_khong_dong_den_nguon(cfg, capsys):
    before = {p.name: sha(p) for p in cfg.raw_dir.glob("*.csv")}
    assert cli.main(ARGS(cfg)) == 0
    out = capsys.readouterr().out
    assert "kiểm tra chất lượng" in out and "W01" in out and "cảnh báo" in out
    assert cfg.staging_db.exists() and cfg.warehouse_db.exists()
    assert {p.name: sha(p) for p in cfg.raw_dir.glob("*.csv")} == before


def test_cli_ma_1_khi_loi_khong_in_traceback(cfg, raw_frames, capsys):
    raw_frames["sales"].append(dict(raw_frames["sales"][0]))
    write_raw(cfg.raw_dir, raw_frames)
    assert cli.main(ARGS(cfg)) == 1
    err = capsys.readouterr().err
    assert "LỖI" in err and "L03_sales" in err and "Traceback" not in err


def test_cli_steps_warehouse_khi_chua_co_staging(cfg, capsys):
    assert cli.main(["--steps", "warehouse", *ARGS(cfg)]) == 1
    assert "chưa có" in capsys.readouterr().err


def test_cli_steps_rieng_tung_buoc(cfg):
    assert cli.main(["--steps", "staging", *ARGS(cfg)]) == 0
    assert cfg.staging_db.exists() and not cfg.warehouse_db.exists()
    assert cli.main(["--steps", "warehouse", *ARGS(cfg)]) == 0
    assert cfg.warehouse_db.exists()


def test_cli_chunk_rows_ngoai_khoang(cfg):
    with pytest.raises(SystemExit) as e:
        cli.main(["--chunk-rows", "0", *ARGS(cfg)])
    assert e.value.code == 2


def test_cli_reference_va_no_reference_loai_tru_nhau(cfg):
    with pytest.raises(SystemExit):
        cli.main(["--reference", "x.toml", "--no-reference"])


def test_publish_fsync_tep_tmp_truoc_khi_thay(cfg, monkeypatch):
    events = []
    real_fsync, real_replace = db.os.fsync, db.os.replace
    monkeypatch.setattr(db.os, "fsync", lambda fd: (events.append("fsync"), real_fsync(fd))[1])
    monkeypatch.setattr(db.os, "replace", lambda a, b: (events.append("replace" if a != b else "check"), real_replace(a, b))[1])
    build_staging(cfg)
    assert events == ["check", "fsync", "replace"] or events[-2:] == ["fsync", "replace"]
    assert events.index("fsync") < events.index("replace")


def test_tep_tam_cua_sqlite_nam_canh_tep_dich_va_bien_moi_truong_duoc_khoi_phuc(tmp_path, monkeypatch):
    import os
    monkeypatch.setenv("TMP", "giu-nguyen")
    monkeypatch.delenv("SQLITE_TMPDIR", raising=False)
    target = tmp_path / "ổ đích" / "x.db"
    target.parent.mkdir()
    seen = {}
    systmp = Path(tempfile.gettempdir())
    before = {f for f in os.listdir(systmp) if f.startswith("etilqs_")}
    with db.build_guard(target.with_name("x.db.tmp")):
        con = db.connect(target.with_name("x.db.tmp"))
        con.execute("PRAGMA cache_size = 1")
        # sắp xếp 300.000 dòng với bộ đệm 1 trang buộc SQLite ghi tệp tạm ra đĩa
        cur = con.execute("WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 300000) "
                          "SELECT i FROM n ORDER BY i * 7919 % 100003")
        cur.fetchone()
        seen["dest"] = [p.name for p in target.parent.iterdir() if p.name.startswith("etilqs_")]
        seen["sys"] = {f for f in os.listdir(systmp) if f.startswith("etilqs_")} - before
        cur.close()
        con.close()
    assert seen["dest"], "SQLite không ghi tệp tạm cạnh tệp đích"
    assert not seen["sys"], "SQLite vẫn ghi tệp tạm ra thư mục tạm của hệ thống"
    assert os.environ["TMP"] == "giu-nguyen" and "SQLITE_TMPDIR" not in os.environ


@pytest.mark.parametrize("noi_dung,thong_diep", [
    ("", "thiếu hoặc rỗng"),
    ("[expected]\n", "thiếu hoặc rỗng"),
    ("[khac]\nrows_sales = 1\n", "thiếu hoặc rỗng"),
    ("[expected]\nrows_sales = true\n", "số nguyên"),
    ("[expected]\nrows_sales = 1.5\n", "số nguyên"),
    ("[expected]\nrows_sales = \"5\"\n", "số nguyên"),
    ("[expected\nrows_sales = 5\n", "không đọc được"),
    ("[expected]\nso_la = 1\n", "không biết"),
])
def test_tham_chieu_khong_hop_le_bi_chan_truoc_khi_nap(cfg, tmp_path, noi_dung, thong_diep):
    ref = tmp_path / "ref.toml"
    ref.write_text(noi_dung, encoding="utf-8")
    c = replace(cfg, reference=ref)
    with pytest.raises(WarehouseError, match=thong_diep):
        build_staging(c)
    assert not c.staging_db.with_name("staging.db.tmp").exists()      # chưa nạp gì
    build_staging(replace(cfg, reference=None))
    with pytest.raises(WarehouseError, match=thong_diep):
        build_warehouse(c)
    assert not c.warehouse_db.with_name("warehouse.db.tmp").exists()


def test_tham_chieu_khong_co_tep(cfg, tmp_path):
    with pytest.raises(WarehouseError, match="không đọc được"):
        build_staging(replace(cfg, reference=tmp_path / "khong-co.toml"))


def test_cli_loi_sqlite_ma_1(cfg, monkeypatch, capsys):
    from warehouse import staging
    monkeypatch.setattr(staging, "run_sql", lambda con, name: (_ for _ in ()).throw(sqlite3.OperationalError("hỏng")))
    assert cli.main(ARGS(cfg)) == 1
    err = capsys.readouterr().err
    assert "hỏng" in err and "staging.db.tmp" in err and "Traceback" not in err


def test_cli_parent_is_file_reports_message(tmp_path, cfg, capsys):
    """Thư mục cha của đích là một tệp: in thông báo, mã 1, không traceback."""
    blocker = tmp_path / "không phải thư mục"
    blocker.write_text("x", encoding="utf-8")
    code = cli.main(["--steps", "staging", "--no-reference", "--raw-dir", str(cfg.raw_dir),
                 "--staging-db", str(blocker / "staging.db"), "--warehouse-db", str(tmp_path / "w.db")])
    assert code == 1
    assert "LỖI" in capsys.readouterr().err
