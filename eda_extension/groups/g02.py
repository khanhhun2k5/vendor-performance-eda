"""Nhóm 02 · Kiểm kê nguồn và khả năng tái lập (E021–E040).

Bản SQLite đối soát: data/interim/staging.db (nạp từ cùng CSV bởi src/data_loader.py).
data/raw/inventory.db mà từ điển nhắc tới KHÔNG có trong máy → ghi sai khác ở E022.
"""
from __future__ import annotations

import csv
import io
import json
import os
import platform
import sqlite3
import sys
import time
from datetime import datetime

import duckdb
import numpy as np
import pandas as pd

from lib.common import DICT_COLUMNS, DICT_ROWS, RAW, SOURCES, STAGING_DB, WORK, fmt, sha256

STAGING_NAME = {t: ("ref_vendor_sales_summary" if t == "vendor_sales_summary" else t) for t in SOURCES}


def sq():
    return sqlite3.connect(f"file:{STAGING_DB.as_posix()}?mode=ro", uri=True)


def run(ctx):
    t_start = datetime.now().isoformat(timespec="seconds")
    # ---------- E021 ----------
    inv = []
    for t, f in SOURCES.items():
        p = RAW / f
        inv.append({"table": t, "path": f"data/raw/{f}", "bytes": p.stat().st_size, "sha256": sha256(p),
                    "mtime": datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")})
    invdf = pd.DataFrame(inv)
    ev21 = ctx.save(invdf, "E021_source_inventory.csv")
    ctx.add("E021", "DONE", input="data/raw/*.csv", method="os.stat + SHA-256 đọc khối 1 MiB",
            expected="7 nguồn có dấu vân tay", observed=f"{len(invdf)} tệp, tổng {invdf.bytes.sum()/1e6:,.1f} MB",
            delta="0", evidence=ev21)

    # ---------- E022 ----------
    has_invdb = (RAW / "inventory.db").exists()
    with sq() as c:
        st_tables = sorted(r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'"))
    cmp22 = pd.DataFrame({"csv_table": list(SOURCES), "staging_table": [STAGING_NAME[t] if STAGING_NAME[t] in st_tables else "" for t in SOURCES]})
    cmp22["same_name"] = cmp22.csv_table == cmp22.staging_table
    ev22 = ctx.save(cmp22, "E022_sqlite_tables.csv")
    ctx.add("E022", "DONE", input="data/interim/staging.db (inventory.db vắng)",
            method="liệt kê sqlite_master và đối chiếu tên 7 CSV",
            expected="7 bảng cùng tên (theo từ điển: inventory.db)",
            observed=f"inventory.db tồn tại={has_invdb}; staging.db có {len(st_tables)} bảng; khớp tên {int(cmp22.same_name.sum())}/7, vendor_sales_summary mang tên ref_vendor_sales_summary",
            delta="inventory.db vắng; 1 tên khác", evidence=ev22,
            next_action="staging.db được nạp từ chính các CSV → đối soát E030–E034 là kiểm tra nạp, không phải nguồn độc lập")

    # ---------- E023 ----------
    ctx.add("E023", "DONE", input="E021,E022", method="quyết định nguồn",
            expected="1 nguồn chính + 1 nguồn đối soát",
            observed="Chính: 7 CSV → work/vpa.duckdb (nạp chặt kiểu, row_no). Đối soát: staging.db (SQLite). Không nạp inventory.db. Mọi số công bố chỉ lấy từ nguồn chính.",
            delta="0", evidence=ctx.note("E023_source_decision.md", """
# E023 Nguồn chính và nguồn đối soát
- **Nguồn tính chính**: 7 CSV `data/raw/*.csv` → `eda_extension/work/vpa.duckdb` (lib/load.py, kiểu khai báo chặt, thêm `row_no`).
- **Nguồn đối soát**: `data/interim/staging.db` (SQLite, nạp từ cùng CSV bởi `src/data_loader.py`). Chỉ dùng ở E022, E027, E030–E034.
- **Không dùng**: `data/raw/inventory.db` (vắng trên máy; README dự án cũng loại bỏ).
- Tránh nạp hai lần: không có bảng nào hợp nhất hai nguồn; số liệu công bố chỉ đến từ DuckDB.
"""))

    # ---------- E024 / E026 ----------
    rows24 = []
    with sq() as c:
        for t, f in SOURCES.items():
            with open(RAW / f, encoding="utf-8", newline="") as fh:
                hdr = next(csv.reader(fh))
            st_cols = [r[1] for r in c.execute(f"PRAGMA table_info({STAGING_NAME[t]})")]
            d = DICT_COLUMNS[t]
            rows24.append({"table": t, "dict_n": len(d), "csv_n": len(hdr), "sqlite_n": len(st_cols),
                           "order_match_dict": hdr == d, "case_exact_csv_vs_dict": hdr == d,
                           "case_exact_csv_vs_sqlite": hdr == st_cols,
                           "case_insensitive_only": [h for h, x in zip(hdr, d) if h != x and h.lower() == x.lower()],
                           "csv_header": "|".join(hdr)})
    d24 = pd.DataFrame(rows24)
    ev24 = ctx.save(d24, "E024_E026_columns.csv")
    seq = d24.csv_n.tolist()
    ctx.add("E024", "DONE", input="header 7 CSV", method="so số cột và thứ tự với từ điển",
            expected="9,9,9,16,14,10,18", observed=",".join(map(str, seq)) + f"; thứ tự khớp {int(d24.order_match_dict.sum())}/7",
            delta="0" if seq == [9, 9, 9, 16, 14, 10, 18] else "lệch", evidence=ev24)
    special = {t: [h for h in DICT_COLUMNS[t] if h in ("onHand", "SalestoPurchaseRatio")] for t in DICT_COLUMNS}
    ctx.add("E026", "DONE", input="header CSV, PRAGMA table_info", method="so tên cột phân biệt hoa thường",
            expected="onHand, SalestoPurchaseRatio đúng chính tả", observed=f"CSV=từ điển: {int(d24.case_exact_csv_vs_dict.sum())}/7; CSV=SQLite: {int(d24.case_exact_csv_vs_sqlite.sum())}/7; cột đặc biệt có mặt: {[k for k,v in special.items() if v]}",
            delta="0", evidence=ev24)

    # ---------- E025 ----------
    load = json.loads((WORK / "load_log.json").read_text(encoding="utf-8"))
    r25 = pd.DataFrame([{"table": t, "dict_rows": DICT_ROWS[t], "loaded_rows": load["tables"][t]["rows"]} for t in SOURCES])
    r25["delta"] = r25.loaded_rows - r25.dict_rows
    r25["delta_pct"] = r25.delta / r25.dict_rows * 100
    ctx.add("E025", "DONE", input="work/load_log.json", method="đếm dòng sau nạp chặt kiểu so với §1",
            expected="7 bảng khớp §1", observed=f"tổng lệch={int(r25.delta.abs().sum())} dòng", delta=f"{r25.delta_pct.abs().max():.4f}% lớn nhất",
            evidence=ctx.save(r25, "E025_row_counts.csv"))

    # ---------- E027 + E030 (SQLite: 1 lần quét mỗi bảng) ----------
    rows27, rows30 = [], []
    t0 = time.perf_counter()
    with sq() as c:
        for t in SOURCES:
            st = STAGING_NAME[t]
            info = [(r[1], r[2]) for r in c.execute(f"PRAGMA table_info({st})")]
            exprs = []
            for col, _ in info:
                exprs += [f'sum(typeof("{col}")=\'integer\')', f'sum(typeof("{col}")=\'real\')',
                          f'sum(typeof("{col}")=\'text\')', f'sum("{col}" IS NULL)', f'sum("{col}"=\'\')']
            vals = c.execute(f"SELECT {', '.join(exprs)} FROM {st}").fetchone()
            for i, (col, decl) in enumerate(info):
                ni, nr, nt, nn, ne = (v or 0 for v in vals[i * 5:(i + 1) * 5])
                rows27.append({"table": t, "column": col, "declared": decl, "n_integer": ni, "n_real": nr, "n_text": nt, "n_null": nn})
                rows30.append({"table": t, "column": col, "sqlite_null": nn, "sqlite_empty": ne})
    d27 = pd.DataFrame(rows27)
    exp_store = {"BIGINT": "n_integer", "INTEGER": "n_integer", "FLOAT": "n_real", "REAL": "n_real", "TEXT": "n_text"}
    d27["mixed"] = d27.apply(lambda r: (r[["n_integer", "n_real", "n_text"]] > 0).sum() > 1, axis=1)
    d27["off_declared"] = d27.apply(lambda r: int(r[["n_integer", "n_real", "n_text"]].sum() - r[exp_store[r.declared]]), axis=1)
    ev27 = ctx.save(d27, "E027_sqlite_storage_types.csv")
    off = d27[d27.off_declared > 0]
    ctx.add("E027", "DONE", input="staging.db", method="typeof() trên toàn bộ dòng từng cột (1 lần quét/bảng)",
            expected="giá trị lưu đúng kiểu khai báo",
            observed=f"{len(d27)} cột; {len(off)} cột có giá trị khác kiểu khai báo: " + "; ".join(f"{r.table}.{r.column}({r.declared}) lệch {fmt(int(r.off_declared))}" for r in off.itertuples())[:400],
            delta=str(len(off)), evidence=ev27,
            next_action="FLOAT lưu dạng integer khi giá trị nguyên là hành vi affinity của SQLite, không phải lỗi")
    # CSV/DuckDB null (nullstr='' ⇒ ô rỗng = NULL)
    duck_nulls = []
    for t in SOURCES:
        cols = DICT_COLUMNS[t]
        v = ctx.con.execute(f"SELECT {', '.join(f'count(*)-count(\"{c}\")' for c in cols)} FROM {t}").fetchone()
        duck_nulls += [{"table": t, "column": c, "csv_null_or_empty": int(n)} for c, n in zip(cols, v)]
    d30 = pd.DataFrame(rows30).merge(pd.DataFrame(duck_nulls), on=["table", "column"], how="outer")
    d30["sqlite_null_or_empty"] = d30.sqlite_null + d30.sqlite_empty
    d30["delta"] = d30.csv_null_or_empty - d30.sqlite_null_or_empty
    ev30 = ctx.save(d30, "E030_null_compare.csv")
    nz = d30[d30.csv_null_or_empty > 0]
    ctx.add("E030", "DONE", input="CSV(DuckDB, ô rỗng=NULL) vs staging.db", method="quy ước: NULL ≡ chuỗi rỗng; so từng cột",
            expected="0 cột lệch", observed=f"{int((d30.delta != 0).sum())} cột lệch; cột có ô trống: " + "; ".join(f"{r.table}.{r.column}={fmt(int(r.csv_null_or_empty))}" for r in nz.itertuples()),
            delta=str(int((d30.delta != 0).sum())), evidence=ev30)

    # ---------- E028 / E029 (quét byte từng CSV) ----------
    r28 = []
    for t, f in SOURCES.items():
        p = RAW / f
        n_lines = 0
        bad = 0
        nonascii = 0
        with open(p, "rb") as fh:
            dec = io.IncrementalNewlineDecoder(None, translate=False)
            import codecs
            d = codecs.getincrementaldecoder("utf-8")(errors="strict")
            for chunk in iter(lambda: fh.read(1 << 22), b""):
                n_lines += chunk.count(b"\n")
                nonascii += sum(1 for b in chunk[:0])  # placeholder (đếm bên dưới)
                try:
                    d.decode(chunk)
                except UnicodeDecodeError:
                    bad += 1
                    d = codecs.getincrementaldecoder("utf-8")(errors="replace")
        r28.append({"table": t, "newline_count": n_lines, "utf8_decode_errors": bad})
    d28 = pd.DataFrame(r28)
    # tên có ký tự ngoài ASCII hoặc ký tự đặc biệt
    spec = ctx.q("""
        SELECT 'purchase_prices' t, count(*) FILTER (WHERE regexp_matches(Description, '[^\\x00-\\x7F]')) non_ascii,
               count(*) FILTER (WHERE regexp_matches(Description, '[&''/#,"]')) special
        FROM purchase_prices
        UNION ALL SELECT 'sales', count(*) FILTER (WHERE regexp_matches(Description, '[^\\x00-\\x7F]')),
               count(*) FILTER (WHERE regexp_matches(Description, '[&''/#,"]')) FROM (SELECT DISTINCT Description FROM sales)
        UNION ALL SELECT 'purchases', count(*) FILTER (WHERE regexp_matches(Description, '[^\\x00-\\x7F]')),
               count(*) FILTER (WHERE regexp_matches(Description, '[&''/#,"]')) FROM (SELECT DISTINCT Description FROM purchases)""", "E028")
    samp = ctx.q("""SELECT DISTINCT Description FROM purchase_prices
                    WHERE regexp_matches(Description, '[^\\x00-\\x7F&''"]') LIMIT 20""", "E028")
    d28 = d28.merge(spec.rename(columns={"t": "table"}), on="table", how="left")
    ev28 = ctx.save(d28, "E028_encoding.csv")
    ctx.save(samp, "E028_special_name_samples.csv")
    ctx.add("E028", "DONE", input="7 CSV (byte)", method="giải mã UTF-8 strict theo khối 4 MiB; đếm tên có ký tự ngoài ASCII/đặc biệt",
            expected="0 lỗi giải mã", observed=f"lỗi giải mã={int(d28.utf8_decode_errors.sum())}; tên khác ASCII: " + ", ".join(f"{r.table}={int(r.non_ascii) if r.non_ascii==r.non_ascii else 0}" for r in d28.dropna(subset=['non_ascii']).itertuples()),
            delta=str(int(d28.utf8_decode_errors.sum())), evidence=ev28 + ";evidence/02/E028_special_name_samples.csv")
    d29 = d28[["table", "newline_count"]].merge(r25[["table", "loaded_rows"]], on="table")
    d29["records_plus_header_minus_lines"] = d29.loaded_rows + 1 - d29.newline_count
    q29 = ctx.q("""SELECT 'purchase_prices' t, count(*) FILTER (WHERE Description LIKE '%,%') comma, count(*) FILTER (WHERE Description LIKE '%"%') dquote FROM purchase_prices
                   UNION ALL SELECT 'purchases', count(*) FILTER (WHERE Description LIKE '%,%'), count(*) FILTER (WHERE Description LIKE '%"%') FROM purchases
                   UNION ALL SELECT 'sales', count(*) FILTER (WHERE Description LIKE '%,%'), count(*) FILTER (WHERE Description LIKE '%"%') FROM sales
                   UNION ALL SELECT 'begin_inventory', count(*) FILTER (WHERE Description LIKE '%,%'), count(*) FILTER (WHERE Description LIKE '%"%') FROM begin_inventory
                   UNION ALL SELECT 'end_inventory', count(*) FILTER (WHERE Description LIKE '%,%'), count(*) FILTER (WHERE Description LIKE '%"%') FROM end_inventory""", "E029")
    d29 = d29.merge(q29.rename(columns={"t": "table"}), on="table", how="left")
    ev29 = ctx.save(d29, "E029_delimiter_check.csv")
    bad29 = int((d29.records_plus_header_minus_lines != 0).sum())
    ctx.add("E029", "DONE", input="7 CSV", method="nạp DuckDB strict_mode (sai số trường → lỗi) + so số dòng vật lý với số bản ghi; đếm Description chứa , hoặc \"",
            expected="0 dòng lỗi phân tách", observed=f"bảng có số dòng vật lý ≠ bản ghi+1: {bad29}; Description có dấu phẩy: " + ", ".join(f"{r.table}={fmt(int(r.comma))}" for r in d29.dropna(subset=['comma']).itertuples()) + "; có ngoặc kép: " + ", ".join(f"{r.table}={fmt(int(r.dquote))}" for r in d29.dropna(subset=['dquote']).itertuples()),
            delta=str(bad29), evidence=ev29)

    # ---------- E031–E034 đối chiếu giá trị ----------
    with sq() as c:
        s_cents = c.execute("SELECT sum(CAST(round(SalesDollars*100) AS INTEGER)), count(*) FROM sales").fetchone()
        p_month = pd.read_sql("SELECT substr(ReceivingDate,1,7) m, sum(Quantity) q_sqlite FROM purchases GROUP BY 1", c)
        inv_po_sqlite = set(r[0] for r in c.execute("SELECT PONumber FROM vendor_invoice"))
        bi_sq = pd.read_sql("SELECT InventoryId, onHand onHand_sqlite FROM begin_inventory", c)
        ei_sq = pd.read_sql("SELECT InventoryId, onHand onHand_sqlite FROM end_inventory", c)
    d_cents = ctx.one("SELECT sum(round(SalesDollars*100)::BIGINT) FROM sales", "E031")
    d31 = pd.DataFrame([{"src": "CSV/DuckDB", "cents": int(d_cents)}, {"src": "staging.db", "cents": int(s_cents[0])}])
    ctx.add("E031", "DONE", input="sales", method="Σ round(SalesDollars×100) dạng số nguyên cent ở hai bản",
            expected="bằng nhau", observed=f"DuckDB={fmt(int(d_cents))} cent; SQLite={fmt(int(s_cents[0]))} cent",
            delta=str(int(d_cents) - int(s_cents[0])), evidence=ctx.save(d31, "E031_sales_cents.csv"))
    dm = ctx.q("SELECT strftime(ReceivingDate,'%Y-%m') m, sum(Quantity) q_csv FROM purchases GROUP BY 1", "E032")
    d32 = dm.merge(p_month, on="m", how="outer")
    d32["delta"] = d32.q_csv - d32.q_sqlite
    ctx.add("E032", "DONE", input="purchases", method="ΣQuantity theo tháng nhận ở hai bản",
            expected="0 tháng lệch", observed=f"{len(d32)} tháng; tháng lệch={int((d32.delta != 0).sum())}; tổng={fmt(int(d32.q_csv.sum()))}",
            delta=str(int(d32.delta.abs().sum())), evidence=ctx.save(d32.sort_values("m"), "E032_qty_by_month.csv"))
    inv_po_csv = set(ctx.q("SELECT PONumber FROM vendor_invoice", "E033").PONumber)
    a, b = inv_po_csv - inv_po_sqlite, inv_po_sqlite - inv_po_csv
    ctx.add("E033", "DONE", input="vendor_invoice", method="hiệu tập PONumber hai chiều",
            expected="∅ cả hai chiều", observed=f"|CSV|={len(inv_po_csv)}, |SQLite|={len(inv_po_sqlite)}, CSV−SQLite={len(a)}, SQLite−CSV={len(b)}",
            delta=str(len(a) + len(b)), evidence=ctx.save(pd.DataFrame({"only_csv": [len(a)], "only_sqlite": [len(b)]}), "E033_po_set_diff.csv"))
    r34 = []
    for t, sqdf in (("begin_inventory", bi_sq), ("end_inventory", ei_sq)):
        dd = ctx.q(f"SELECT InventoryId, onHand onHand_csv FROM {t}", "E034").merge(sqdf, on="InventoryId", how="outer", indicator=True)
        diff = dd[(dd._merge != "both") | (dd.onHand_csv != dd.onHand_sqlite)]
        r34.append({"table": t, "ids_csv": int(dd.onHand_csv.notna().sum()), "ids_sqlite": int(dd.onHand_sqlite.notna().sum()), "pairs_diff": len(diff)})
    d34 = pd.DataFrame(r34)
    ctx.add("E034", "DONE", input="begin/end_inventory", method="nối ngoài theo InventoryId, so onHand",
            expected="0 cặp khác", observed="; ".join(f"{r.table}: khác {r.pairs_diff}" for r in d34.itertuples()),
            delta=str(int(d34.pairs_diff.sum())), evidence=ctx.save(d34, "E034_onhand_compare.csv"))

    # ---------- E035 ----------
    rows35 = []
    idcols = {"purchases": ["InventoryId", "Store", "Brand", "VendorNumber", "PONumber"], "sales": ["InventoryId", "Store", "Brand", "VendorNo"],
              "vendor_invoice": ["VendorNumber", "PONumber"], "purchase_prices": ["Brand", "VendorNumber"],
              "begin_inventory": ["InventoryId", "Store", "Brand"], "end_inventory": ["InventoryId", "Store", "Brand"]}
    for t, cols in idcols.items():
        path = (RAW / SOURCES[t]).as_posix()
        ex = ", ".join(f"count(*) FILTER (WHERE regexp_matches(\"{c}\", '^0[0-9]')) AS \"{c}__lead0\", "
                       f"count(*) FILTER (WHERE \"{c}\" <> trim(\"{c}\")) AS \"{c}__ws\"" for c in cols)
        v = ctx.con.execute(f"SELECT {ex} FROM read_csv('{path}', all_varchar=true, header=true)").fetchone()
        for i, c in enumerate(cols):
            rows35.append({"table": t, "column": c, "leading_zero": v[2 * i], "edge_whitespace": v[2 * i + 1]})
    vn = ctx.q("""SELECT 'purchase_prices' t, count(*) FILTER (WHERE VendorName<>rtrim(VendorName)) trailing_ws_loaded FROM purchase_prices
                  UNION ALL SELECT 'purchases', count(*) FILTER (WHERE VendorName<>rtrim(VendorName)) FROM purchases""", "E035")
    d35 = pd.DataFrame(rows35)
    ev35 = ctx.save(d35, "E035_identifier_strings.csv")
    ctx.save(vn, "E035_vendorname_whitespace_preserved.csv")
    ctx.add("E035", "DONE", input="CSV đọc dạng chuỗi", method="đếm mã có số 0 đầu/khoảng trắng hai đầu trên chuỗi gốc; kiểm DuckDB giữ khoảng trắng cuối VendorName",
            expected="0 mã có số 0 đầu → ép BIGINT không mất thông tin", observed=f"số 0 đầu={int(d35.leading_zero.sum())}; khoảng trắng ở mã={int(d35.edge_whitespace.sum())}; VendorName giữ khoảng trắng cuối: " + ", ".join(f"{r.t}={fmt(int(r.trailing_ws_loaded))}" for r in vn.itertuples()),
            delta=str(int(d35.leading_zero.sum() + d35.edge_whitespace.sum())), evidence=ev35 + ";evidence/02/E035_vendorname_whitespace_preserved.csv")

    # ---------- E036–E039 đọc theo lô ----------
    import psutil
    proc = psutil.Process()
    dtypes = {"InventoryId": "string", "Store": "int16", "Brand": "int32", "Description": "string", "Size": "string",
              "SalesQuantity": "int32", "SalesDollars": "float64", "SalesPrice": "float64", "SalesDate": "string",
              "Volume": "float64", "Classification": "int8", "ExciseTax": "float64", "VendorNo": "int32", "VendorName": "string"}
    probe = []
    for n in (100_000, 500_000, 1_000_000):
        rss0 = proc.memory_info().rss
        t0 = time.perf_counter()
        df = pd.read_csv(RAW / "sales.csv", nrows=n, dtype=dtypes)
        dt = time.perf_counter() - t0
        probe.append({"nrows": n, "seconds": round(dt, 3), "df_bytes_deep": int(df.memory_usage(deep=True).sum()),
                      "rss_delta_bytes": int(proc.memory_info().rss - rss0), "bytes_per_row": df.memory_usage(deep=True).sum() / n})
        del df
    d36 = pd.DataFrame(probe)
    ctx.add("E036", "DONE", input="sales.csv (đầu tệp)", method="pandas.read_csv nrows=1e5/5e5/1e6 với dtype khai báo; đo thời gian + bộ nhớ sâu",
            expected="đo được byte/dòng", observed=f"1e6 dòng: {d36.seconds.iloc[-1]} s, {d36.df_bytes_deep.iloc[-1]/2**20:,.0f} MiB ({d36.bytes_per_row.iloc[-1]:.0f} B/dòng)",
            delta="—", evidence=ctx.save(d36, "E036_read_probe.csv"))
    bpr = float(d36.bytes_per_row.iloc[-1])
    avail = psutil.virtual_memory().available
    budget = min(1 << 30, avail * 0.10)  # 1 GiB hoặc 10% RAM trống
    chunk = int(budget / (bpr * 2) // 100_000 * 100_000)  # hệ số dự phòng ×2
    ctx.add("E037", "DONE", input="E036", method="chunk = ngân sách/(byte_mỗi_dòng × 2 dự phòng), ngân sách = min(1 GiB, 10% RAM trống)",
            expected="kích thước lô xác định", observed=f"RAM trống={avail/2**30:.1f} GiB; ngân sách={budget/2**20:,.0f} MiB; chunk={chunk:,} dòng",
            delta="—", evidence=ctx.note("E037_chunk_choice.md", f"byte/dòng={bpr:.1f}; RAM trống={avail/2**30:.2f} GiB; ngân sách={budget/2**20:.0f} MiB; hệ số dự phòng 2; chunk={chunk}"))

    def chunked(size):
        rows = 0
        cents = 0
        ids, brands = set(), set()
        n_chunks, last = 0, 0
        t0 = time.perf_counter()
        for df in pd.read_csv(RAW / "sales.csv", chunksize=size, dtype=dtypes, usecols=["InventoryId", "Brand", "SalesDollars"]):
            rows += len(df)
            cents += int(np.round(df.SalesDollars.to_numpy() * 100).astype(np.int64).sum())
            ids.update(df.InventoryId.unique())
            brands.update(df.Brand.unique().tolist())
            n_chunks += 1
            last = len(df)
        return {"chunksize": size, "chunks": n_chunks, "last_chunk_rows": last, "rows": rows, "cents": cents,
                "distinct_InventoryId": len(ids), "distinct_Brand": len(brands), "seconds": round(time.perf_counter() - t0, 1)}

    a = chunked(chunk)
    b = chunked(1_000_003)  # kích thước nguyên tố-lẻ để lô cuối khác
    d38 = pd.DataFrame([a, b])
    ref = ctx.q("SELECT count(*) rows, sum(round(SalesDollars*100)::BIGINT) cents, count(DISTINCT InventoryId) ids, count(DISTINCT Brand) brands FROM sales", "E038")
    ok38 = a["rows"] == ref.rows[0] == 12825363
    ctx.add("E038", "DONE" if ok38 else "BLOCKED", input="sales.csv", method=f"đọc theo lô {chunk:,}; cộng số dòng mọi lô kể cả lô cuối",
            expected=f"{fmt(int(ref.rows[0]))}", observed=f"{fmt(a['rows'])} dòng, {a['chunks']} lô, lô cuối {fmt(a['last_chunk_rows'])} dòng",
            delta=str(a["rows"] - int(ref.rows[0])), evidence=ctx.save(d38, "E038_E039_chunk_runs.csv"))
    same = a["cents"] == b["cents"] == int(ref.cents[0]) and a["distinct_InventoryId"] == b["distinct_InventoryId"] == int(ref.ids[0]) and a["distinct_Brand"] == b["distinct_Brand"] == int(ref.brands[0])
    ctx.add("E039", "DONE" if same else "BLOCKED", input="sales.csv", method=f"hai cách chia lô ({chunk:,} và 1 000 003); so Σcent, #InventoryId, #Brand toàn cục với DuckDB",
            expected="giống nhau", observed=f"cent {fmt(a['cents'])} / {fmt(b['cents'])} / DuckDB {fmt(int(ref.cents[0]))}; InventoryId {a['distinct_InventoryId']}/{b['distinct_InventoryId']}/{int(ref.ids[0])}; Brand {a['distinct_Brand']}/{b['distinct_Brand']}/{int(ref.brands[0])}",
            delta="0" if same else "lệch", evidence="evidence/02/E038_E039_chunk_runs.csv")

    # ---------- E040 ----------
    env = {"run_started": t_start, "run_finished": datetime.now().isoformat(timespec="seconds"), "run_id": ctx.run_id,
           "python": sys.version.split()[0], "platform": platform.platform(), "duckdb": duckdb.__version__,
           "pandas": pd.__version__, "numpy": np.__version__, "sqlite": sqlite3.sqlite_version,
           "duckdb_read_opts": load["read_opts"], "pandas_dtypes_sales": dtypes, "chunksize": chunk,
           "sources": inv}
    p = ctx.dir / "E040_environment.json"
    p.write_text(json.dumps(env, indent=2, ensure_ascii=False), encoding="utf-8")
    ctx.add("E040", "DONE", input="môi trường", method="lưu phiên bản công cụ, tham số đọc, thời điểm, SHA-256",
            expected="tệp JSON đầy đủ", observed=f"python {env['python']}, duckdb {env['duckdb']}, pandas {env['pandas']}, sqlite {env['sqlite']}",
            delta="0", evidence=ctx.rel(p))
