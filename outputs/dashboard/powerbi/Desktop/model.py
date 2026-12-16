"""Build a self-contained Power BI import model from the dashboard's local cube."""
import base64
import csv
import datetime as dt
import gzip
import io
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'Vendor.SemanticModel'
OUT.mkdir(exist_ok=True)
source = (ROOT.parent.parent / 'olap/data.js').read_text('utf8')
data = json.loads(source.split('=', 1)[1].strip().rstrip(';'))
dim = data['dim']
schema = {}
tables = []
relations = []
measures = []
types = {'i': ('int64', 'Int64.Type'), 's': ('string', 'type text'), 'd': ('double', 'type number')}


def unpack(cube, keys):
    cols = []
    for key in keys:
        kind, encoded = cube['cols'][key]
        fmt = {'u8': 'B', 'u16': 'H', 'i32': 'i'}[kind]
        cols.append(struct.unpack(f"<{cube['n']}{fmt}", base64.b64decode(encoded,validate=True)))
    return zip(*cols, strict=True)


def table(name, names, codes, rows, links=()):
    names = names.split('|')
    schema[name] = fields = {n: types[c][0] for n,c in zip(names,codes,strict=True)}
    csvbuf = io.StringIO(newline='')
    writer = csv.writer(csvbuf)
    writer.writerow(names)
    for row in rows:
        assert len(row) == len(names)
        writer.writerow(row)
    binary = csvbuf.getvalue().encode()
    compressed = gzip.compress(binary, compresslevel=4, mtime=0)
    assert gzip.decompress(compressed) == binary
    blob = base64.b64encode(compressed).decode()
    chunks = ',\n'.join('"'+blob[i:i+24000]+'"' for i in range(0,len(blob),24000))
    casts = ', '.join('{"'+n+'", '+types[c][1]+'}' for n,c in zip(names,codes))
    expr = ('let\n    Payload = Text.Combine({'+chunks+'}),\n'
            '    Source = Binary.Decompress(Binary.FromText(Payload, BinaryEncoding.Base64), Compression.GZip),\n'
            '    Rows = Csv.Document(Source, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n'
            '    Headers = Table.PromoteHeaders(Rows, [PromoteAllScalars=true])\n'
            'in Table.TransformColumnTypes(Headers, {'+casts+'}, "en-US")')
    cols = [dict(name=n,dataType=t,sourceColumn=n,summarizeBy='none',isHidden=n.endswith('Key')) for n,t in fields.items()]
    obj = dict(name=name,columns=cols,partitions=[dict(name=name,mode='import',source=dict(type='m',expression=expr.splitlines()))])
    if name == 'Sales':
        obj['measures'] = measures
    tables.append(obj)
    for target in links:
        key = target+'Key'
        relations.append(dict(name=name+'_'+target,fromTable=name,fromColumn=key,toTable=target,toColumn=key))


table('Vendor','VendorKey|Mã NCC|Nhà cung cấp|Nhóm NCC','iiss',
      [(i,v[0],v[1].title(),'ABC'[dim['vendor_abc'][i]]) for i,v in enumerate(dim['vendor'])]+[(255,-1,'Chưa rõ NCC','Chưa rõ')])
table('Store','StoreKey|Cửa hàng|Thành phố','iss',((i,f'CH {s} · {c.title()}',c.title()) for i,(s,c) in enumerate(dim['store'])))
table('Month','MonthKey|Tháng|Quý','iis',((m,m,'Q'+str((m+2)//3)) for m in range(1,13)))
table('Product','ProductKey|Nhóm hàng','is',[(1,'Rượu mạnh'),(2,'Rượu vang')])
table('Band','BandKey|Phân khúc giá','is',enumerate(dim['band']))
links = ['Store','Vendor','Product','Band']
keys = 'StoreKey|VendorKey|ProductKey|BandKey|Số chai|Cents'
for fact,name,extra in [('sales','Sales','x'),('recv','Receipts',''),('inv','Inventory','')]:
    inv = fact == 'inv'
    rows = list(unpack(data['facts'][fact]['atomic'],('t' if inv else 'm')+'svcbqd'+extra))
    if inv:
        for k in (0,1):
            assert sum(r[5] for r in rows if r[0]==k)==data['check'][f'inv{k}_q']
    else:
        assert sum(r[6] for r in rows)==data['check'][fact+'_d']
    table(name,('Ảnh|' if inv else 'MonthKey|')+keys+('|Thuế' if extra else ''),'i'*(7+len(extra)),rows,
          links if inv else links+['Month'])
table('PO','Mã PO|VendorKey|Đặt|Nhận đầu|Nhận đủ|Hóa đơn|Thanh toán|Lead time|Lô đầu|Trả tiền|Lập HĐ|SL|USD|Vận chuyển|Số CH|Số nhãn|Ghép lại|Duyệt|MonthKey',
      'iisssssddddiddiiiii', (r+[int(r[2][5:7]) if r[2][:4]=='2024' else 0] for r in data['po']),['Vendor','Month'])
table('Daily','DailyKey|Ngày|Thứ|MonthKey','issi',
      ((i,d,['2','3','4','5','6','7','CN'][dt.date.fromisoformat(d).weekday()],int(d[5:7])) for i,(d,*_) in enumerate(data['calendar'])),['Month'])
for agg,by in zip(data['facts']['sday']['aggs'],['Vendor','Store']):
    rows = list(unpack(agg,'d'+('v' if by=='Vendor' else 's')+'cqy'))
    assert sum(r[-1] for r in rows)==data['check']['sales_d']
    table('Day'+by,'DailyKey|'+by+'Key|ProductKey|SL|Cents','iiiii',rows,['Daily',by,'Product'])


def measure(name, expr, fmt='#,0'):
    measures.append(dict(name=name,expression=expr,formatString=fmt))


pct = '0.0%'
dec = '#,0.0'
measure('Doanh thu','SUM(Sales[Cents])/100')
measure('Top 10',"""IF([Doanh thu]>0 && RANKX(ALLSELECTED('Vendor'[Nhà cung cấp]),[Doanh thu],,DESC)<=10,[Doanh thu])""")
measure('SL bán','SUM(Sales[Số chai])')
measure('SL nhận','SUM(Receipts[Số chai])')
measure('Tiền mua','SUM(Receipts[Cents])/100')
measure('Chênh lệch','[Doanh thu]-[Tiền mua]')
measure('Biên lợi nhuận','DIVIDE([Chênh lệch],[Doanh thu])',pct)
measure('Tồn đầu','CALCULATE(SUM(Inventory[Số chai]),Inventory[Ảnh]=0)')
measure('Tồn cuối','CALCULATE(SUM(Inventory[Số chai]),Inventory[Ảnh]=1)')
measure('Vòng quay','DIVIDE([SL bán]*366,COUNTROWS(Daily)*([Tồn đầu]+[Tồn cuối])/2)',dec)
measure('Số ngày cung ứng','DIVIDE([Tồn cuối]*COUNTROWS(Daily),[SL bán])',dec)
measure('Doanh thu ngày',"""IF(ISCROSSFILTERED('Store'),SUM(DayStore[Cents]),SUM(DayVendor[Cents]))/100""")
measure('Số đơn mua','COUNTROWS(PO)')
measure('Lead time P90','PERCENTILE.INC(PO[Lead time],0.9)',dec)
measure('Lead time TB','AVERAGE(PO[Lead time])',dec)
measure('Giá trị PO','SUM(PO[USD])')
measure('Phí vận chuyển','SUM(PO[Vận chuyển])')
measure('Mức cảnh báo','IF([Doanh thu]>0,SWITCH(TRUE(),[Biên lợi nhuận]<0.2 || [Số ngày cung ứng]>100 || [Lead time P90]>=16,2,[Biên lợi nhuận]<0.25 || [Số ngày cung ứng]>75 || [Lead time P90]>14,1,0))')
for level,label in enumerate(['Ổn','Theo dõi','Cần xử lý']):
    measure(label,'''COUNTROWS(FILTER('Vendor','Vendor'[Nhóm NCC] IN {"A","B"} && [Mức cảnh báo] == '''+str(level)+'))+0')
measure('Giá mua TB','DIVIDE([Tiền mua],[SL nhận])','#,0.00')
measure('EOQ','IF([Giá mua TB]>0 && [SL bán]>0 && [Số đơn mua]>0,SQRT(DIVIDE(2*100*[SL bán],0.25*[Giá mua TB])))')
measure('Điểm đặt hàng','IF([EOQ]>0,MOD([SL bán]*[Lead time TB]/366,[EOQ]))')
measure('Tồn an toàn',"""IF([EOQ]>0,1.6449*STDEVX.S(ALL('Month'),[SL bán]+0)*SQRT([Lead time TB]/30.5))""")
measure('Số lần đặt','DIVIDE([SL bán],[EOQ])',dec)
measure('Lô hiện tại','DIVIDE(SUM(PO[SL]),[Số đơn mua])')
measure('Chi phí tối ưu','100*[Số lần đặt]+0.125*[Giá mua TB]*[EOQ]')
measure('Tiết kiệm','IF([EOQ]>0,100*DIVIDE([SL bán],[Lô hiện tại])+0.125*[Giá mua TB]*[Lô hiện tại]-[Chi phí tối ưu])')
model = dict(culture='en-US',sourceQueryCulture='en-US',defaultPowerBIDataSourceVersion='powerBI_V3',
             tables=tables,relationships=relations,annotations=[dict(name='__PBI_TimeIntelligenceEnabled',value='0')])
for path,content in [(ROOT/'fields.json',dict(tables=schema,measures=[m['name'] for m in measures])),
                     (OUT/'definition.pbism',dict(version='1.0',settings={})),
                     (OUT/'model.bim',dict(name='Vendor',compatibilityLevel=1600,model=model))]:
    path.write_text(json.dumps(content,ensure_ascii=False,indent=2),'utf8')
    print(path.name,path.stat().st_size)



