"""Nạp CSV 2024 vào SQLite độc lập. Chạy python3 tao_stg.py --help."""
import argparse
import csv
import hashlib
from pathlib import Path
import sqlite3
import subprocess
import tempfile
from views import setup

HERE = Path(__file__).resolve().parent
COUNTS = dict(purchase_prices=12261, vendor_invoice=5543, vendor_sales_summary=10692,
              begin_inventory=206529, end_inventory=224489, purchases=2372474, sales=12825363)

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()

def build(folder, name, work):
    source = folder / (name+'.csv')
    target = work / (name+'.db')
    sha = digest(source)
    with source.open(encoding='utf-8-sig', newline='') as f:
        cols = next(csv.reader(f))
    if cols != HEADERS[name]:
        raise ValueError(f'{source.name} sai tiêu đề')
    fields = ','.join(f'"{c}" TEXT' for c in cols)
    script = f'''CREATE TABLE "{name}" ({fields});
.import --csv --skip 1 {name}.csv {name}
'''
    result = subprocess.run(['sqlite3','-bail',str(target)], cwd=folder,
                            input=script,text=True,capture_output=True)
    if result.returncode or result.stderr:
        raise ValueError(result.stderr)
    if digest(source) != sha:
        raise ValueError('CSV đã thay đổi trong lúc nạp')
    with sqlite3.connect(target) as db:
        n = db.execute(f'SELECT count(*) FROM {name}').fetchone()[0]
        if n != COUNTS[name]:
            raise ValueError(f'{name}: {n} dòng, cần {COUNTS[name]}')
        db.execute('CREATE TABLE nguon(tep TEXT, so_dong INTEGER, so_cot INTEGER, sha256 TEXT, nap_utc TEXT)')
        db.execute("INSERT INTO nguon VALUES(?,?,?,?,datetime('now'))",(source.name,n,len(cols),sha))
        setup(db, name, cols)
    db.close()
    print(name,n,flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path,help='Thư mục CSV 2024')
    p.add_argument('--only',choices=COUNTS,help='Chỉ nạp một nguồn')
    p.add_argument('--replace',action='store_true',help='Thay tệp đã tạo')
    args=p.parse_args()
    names=[args.only] if args.only else list(COUNTS)
    for name in names:
        if (HERE/(name+'.db')).exists() and not args.replace:
            p.error(f'{name}.db đã tồn tại')
    with tempfile.TemporaryDirectory(dir=HERE,prefix='.tmp') as tmp:
        work=Path(tmp)
        for name in names:
            build(args.folder.resolve(),name,work)
        for name in names:
            (work/(name+'.db')).replace(HERE/(name+'.db'))

HEADERS = {'begin_inventory': ['InventoryId', 'Store', 'City', 'Brand', 'Description', 'Size', 'onHand', 'Price',
                     'startDate'],
 'end_inventory': ['InventoryId', 'Store', 'City', 'Brand', 'Description', 'Size', 'onHand', 'Price',
                   'endDate'],
 'purchase_prices': ['Brand', 'Description', 'Price', 'Size', 'Volume', 'Classification', 'PurchasePrice',
                     'VendorNumber', 'VendorName'],
 'purchases': ['InventoryId', 'Store', 'Brand', 'Description', 'Size', 'VendorNumber', 'VendorName',
               'PONumber', 'PODate', 'ReceivingDate', 'InvoiceDate', 'PayDate', 'PurchasePrice', 'Quantity',
               'Dollars', 'Classification'],
 'sales': ['InventoryId', 'Store', 'Brand', 'Description', 'Size', 'SalesQuantity', 'SalesDollars',
           'SalesPrice', 'SalesDate', 'Volume', 'Classification', 'ExciseTax', 'VendorNo', 'VendorName'],
 'vendor_invoice': ['VendorNumber', 'VendorName', 'InvoiceDate', 'PONumber', 'PODate', 'PayDate', 'Quantity',
                    'Dollars', 'Freight', 'Approval'],
 'vendor_sales_summary': ['VendorNumber', 'VendorName', 'Brand', 'Description', 'PurchasePrice',
                          'ActualPrice', 'Volume', 'TotalPurchaseQuantity', 'TotalPurchaseDollars',
                          'TotalSalesQuantity', 'TotalSalesPrice', 'TotalSalesDollars', 'TotalExciseTax',
                          'FreightCost', 'GrossProfit', 'ProfitMargin', 'StockTurnover',
                          'SalestoPurchaseRatio']}
if __name__ == "__main__":
    main()
