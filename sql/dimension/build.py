"""Dựng lại bộ chiều 2024 từ staging SQLite chỉ đọc."""
import csv
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
OUTPUTS = HERE.parents[1] / "outputs"
STAGING = OUTPUTS / "sqlite_dq/staging.db"
DEST = OUTPUTS / "dimension"
TABLES = [
    ("dim_date", "full_date", 456),
    ("dim_store", "Store", 80),
    ("dim_brand_product", "Brand", 12261),
    ("dim_vendor", "ma", 132),
    ("dim_po_header", "po", 5544),
]


def validate(db):
    rows = []

    def check(name, query, expected):
        actual = db.execute(query).fetchone()[0]
        status = "PASS" if actual == expected else "FAIL"
        rows.append((name, expected, actual, status))
        print(status, name, actual, flush=True)

    check("integrity", "PRAGMA main.integrity_check", "ok")
    previous = DEST / "dimension.db"
    if previous.exists():
        db.execute("ATTACH ? AS old", (previous.as_uri() + "?mode=ro",))
    for table, bk, size in TABLES:
        check(table + ".rows", f"SELECT count(*) FROM {table}", size)
        check(table + ".business_keys", f"SELECT count(DISTINCT {bk}) FROM {table}",
              size - int(table == "dim_po_header"))
        if previous.exists():
            check(table + ".changed_keys", f"""SELECT count(*) FROM old.{table} o
                LEFT JOIN main.{table} m ON m.{bk} IS o.{bk}
                WHERE m.rowid IS NOT o.rowid""", 0)

    check("full_year_stores", "SELECT sum(so_sanh_nam) FROM dim_store", 78)
    check("store46", "SELECT city FROM dim_store WHERE Store=46", "TYWARDREATH")
    check("sku4202", """SELECT count(*) FROM dim_brand_product
        WHERE Brand=4202 AND can_xac_minh=1 AND gia_ban IS NULL AND gia_mua=11.19""", 1)
    check("vendor_aliases", "SELECT count(*) FROM dim_vendor WHERE so_ten>1", 2)
    check("catalog_vendor_missing", """SELECT count(*) FROM dim_brand_product p
        LEFT JOIN dim_vendor v ON v.ma=p.ncc_danh_muc WHERE v.ma IS NULL""", 0)
    check("po_invalid", """SELECT count(*) FROM dim_po_header h
        LEFT JOIN dim_vendor v ON v.ma=h.ncc LEFT JOIN dim_date d ON d.full_date=h.ngay
        WHERE h.po_key>0 AND (v.ma IS NULL OR d.full_date IS NULL)""", 0)
    for status, size in [('TRUC_TIEP',4207), ('BO_SUNG',197), ('CHO_XAC_MINH',1139)]:
        check(status, f"""SELECT count(*) FROM dim_po_header
            WHERE po_key>0 AND trang_thai='{status}'""", size)

    db.execute("""CREATE TEMP VIEW invoice_test AS
        SELECT a.cuoc,h.po_key FROM stg.ap a
        JOIN dim_vendor v ON v.ma=a.VendorNumber
        JOIN dim_date d ON d.full_date=a.PODate
        JOIN dim_date i ON i.full_date=a.InvoiceDate
        JOIN dim_date t ON t.full_date=a.PayDate
        LEFT JOIN dim_po_header p ON p.po=a.po_nhap
        JOIN dim_po_header h ON h.po_key=coalesce(p.po_key,-1)
        WHERE (a.po_nhap IS NULL AND h.po_key=-1)
           OR (h.po_ap=a.PONumber AND h.ncc=a.VendorNumber)""")
    check("AP.rows", "SELECT count(*) FROM invoice_test", 5543)
    check("AP.freight_cent", "SELECT sum(cuoc) FROM invoice_test", 164047469)
    check("AP.unknown_rows", "SELECT count(*) FROM invoice_test WHERE po_key=-1", 1139)
    check("AP.unknown_cent", "SELECT sum(cuoc) FROM invoice_test WHERE po_key=-1", 39010490)

    # Mỗi khóa tra cứu là duy nhất. Số dòng sau INNER JOIN phải bằng nguồn.
    for source, date, vendor, extra, expected in [
        ("ton_sach", "ngay", "p.ncc_danh_muc", "", 431018),
        ("purchases", "ReceivingDate", "s.VendorNumber",
         "JOIN dim_po_header h ON h.po=s.PONumber AND h.ncc=s.VendorNumber AND h.ngay=s.PODate", 2372474),
        ("sales", "SalesDate", "s.VendorNo", "", 12825363),
    ]:
        check(source + ".source", f"SELECT count(*) FROM stg.{source}", expected)
        check(source + ".matched", f"""SELECT count(*) FROM stg.{source} s
            JOIN dim_store c ON c.Store=s.Store
            JOIN dim_brand_product p ON p.Brand=s.Brand
            JOIN dim_vendor v ON v.ma={vendor}
            JOIN dim_date d ON d.full_date=s.{date} {extra}""", expected)
    return rows


def write_csv(path, headers, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def build():
    DEST.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=DEST) as work:
        tmp = Path(work)
        with closing(sqlite3.connect((tmp / "dimension.db").as_uri(), uri=True)) as db:
            db.execute("ATTACH ? AS stg", (STAGING.as_uri() + "?mode=ro",))
            for i, (table, _, _) in enumerate(TABLES, 1):
                db.executescript((HERE / f"{i:02}_{table}.sql").read_text(encoding="utf-8"))
            report = validate(db)
            if any(r[-1] != "PASS" for r in report):
                raise SystemExit("Kiểm tra thất bại. Chưa thay bộ kết quả.")
            for table, _, _ in TABLES:
                cur = db.execute(f"SELECT * FROM {table} ORDER BY 1")
                write_csv(tmp / f"{table}.csv", [c[0] for c in cur.description], cur)
            write_csv(tmp / "validation_report.csv", ["check", "expected", "actual", "status"], report)
        for file in tmp.iterdir():
            file.replace(DEST / file.name)


if __name__ == "__main__":
    build()
