"""Kiểm tra độc lập từng DB và in bảng kê CSV ra stdout."""
import csv
import sqlite3
import sys
from contextlib import closing
from tao_stg import HERE, COUNTS, HEADERS

out = csv.writer(sys.stdout)
out.writerow(['tep_csv','tep_sqlite','so_dong','so_cot_csv','dung_luong_byte','nap_utc','sha256','kiem_tra'])
for name,n in COUNTS.items():
    path=HERE/(name+'.db')
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        meta=db.execute('SELECT * FROM nguon').fetchone()
        file,count,cols,sha,utc=meta
        actual=db.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
        columns=[r[1] for r in db.execute(f'PRAGMA table_info("{name}")')]
        if (file!=name+'.csv' or count!=actual or count!=n or cols!=len(columns)
                or columns!=HEADERS[name] or db.execute('PRAGMA quick_check').fetchall()!=[('ok',)]):
            raise ValueError(name)
        for idx in (1,n):
            if db.execute('SELECT dong_csv FROM stg WHERE row_no=?',(idx,)).fetchone()!=(idx+1,):
                raise ValueError(f'{name} dòng {idx}')
        out.writerow([file,path.name,n,cols,path.stat().st_size,utc,sha,'DAT'])
