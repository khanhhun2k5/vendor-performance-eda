"""Tạo báo cáo tĩnh từ kết quả SQLite của bộ 2024."""
from html import escape
from pathlib import Path
import sqlite3

here = Path(__file__).resolve().parent
root = here.parents[2]
db = sqlite3.connect((root/'outputs/sqlite_dq/staging.db').as_uri()+'?mode=ro', uri=True)
db.execute('BEGIN')
tests = (root/'sql/sqlite_dq/test.sql').read_text()
# Chạy phần tính kết quả, chỉ dùng bảng TEMP. Từ chối xuất bản khi sai mốc.
db.execute(tests.split(';')[0])
db.execute(tests.split(';')[1])
def rows(sql):
    return db.execute(sql).fetchall()
def one(sql):
    return rows(sql)[0][0]
def num(n):
    return f'{int(n):,}'.replace(',', '.')
def usd(c):
    return f'{num(c//100)},{c%100:02}'
checks = rows('SELECT * FROM ket_qua')
if len(checks)!=18 or any(a!=b for _,a,b in checks):
    raise SystemExit('Mốc 2024 thay đổi. Kiểm tra test.sql và diễn giải trước khi xuất.')
out = []
add = out.append
add('''<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Minh chứng sau ETL · DQ01–DQ08</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eff4f6;color:#183246;font:16px/1.55 system-ui,sans-serif}
main{width:min(1080px,94%);margin:32px auto}header,section{border-radius:16px;padding:clamp(16px,3vw,32px)}
header{background:#103247;color:white}h1,h2,h3{line-height:1.25;margin:10px 0}h1{font-size:clamp(26px,4vw,38px)}
h2{font-size:23px}header p{color:#d6e6ed;max-width:800px}p{margin:10px 0}
.stats{display:flex;gap:16px;flex-wrap:wrap;border-top:1px solid #527082;padding-top:16px;margin-top:22px}
.stats div{flex:1;min-width:160px;font-size:14px}strong{display:block;font-size:24px;color:#8eead8}
nav,.line,footer{display:flex;align-items:center;flex-wrap:wrap;gap:8px 16px}
nav{margin:20px 0}a,b{color:#006b68;font-weight:650}nav a{text-decoration:none;background:white;padding:6px 10px;border-radius:6px}
a:hover{text-decoration:underline}section{background:white;margin:16px 0;border:1px solid #dbe6ea;scroll-margin:12px}
.line{font-size:14px}.line b{margin-right:auto;letter-spacing:.05em}.warn{color:#934900;background:#fff0d1;padding:3px 10px;border-radius:5px}
.wrap{overflow:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;margin:6px 0 12px}
td,th{padding:9px 12px;border-bottom:1px solid #dfebef;text-align:left;white-space:nowrap}th{background:#edf4f7;color:#405969;font-size:14px}
td.hit{background:#e3f7f1;color:#005e55;font-weight:650}td.empty{color:#94521f;background:#fff6e5}
small,footer{color:#526978;font-size:14px}summary{cursor:pointer;color:#006b68}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f6f8;padding:12px}
footer{margin:12px 0}section:target{border-color:#007d74}
@media print{body{background:white;font-size:10pt}main{width:100%;margin:0}header,section{padding:12px;break-inside:avoid}
header,header p,strong{color:#103247;background:white}nav,details,.line a,footer{display:none}td,th{padding:4px;white-space:normal;font-size:9pt}.wrap{overflow:visible}}
</style></head><body><main id="top"><header>QUẢN TRỊ TỒN KHO　 /　 2024
<h1>Minh chứng dữ liệu sau ETL</h1>
<p>Kết quả làm sạch và đối soát trong SQLite. Mỗi mục dẫn về mẫu CSV trước xử lý và câu lệnh SQL tương ứng. Phạm vi kết thúc ở staging.db, trước khi nạp kho dữ liệu.</p>''')
add(f'''<div class="stats"><div><strong>{len(checks)}/18</strong>Phép kiểm đạt</div>
<div><strong>{num(one("SELECT count(*) FROM ghep"))}</strong>Đơn ghép thành công</div>
<div><strong>{num(one("SELECT count(*) FROM ap WHERE po_nhap IS NULL"))}</strong>Hóa đơn chờ xác minh</div>
<div><strong>{num(one("SELECT sum(so_du) FROM ton_sach WHERE moc='CUOI'"))}</strong>Đơn vị tồn cuối kỳ</div></div></header>''')
ids='01 02a 02b 03 04 05a 05b 06 07 08'.split()
add('<nav>'+''.join(f'<a href="#DQ{i}">DQ{i}</a>' for i in ids)+'<a href="#test">Kiểm thử</a></nav>')
add('<small>∅ là giá trị trống hoặc NULL. Số dòng CSV tính cả dòng tiêu đề. Các cột tiền hiển thị bằng USD trừ khi ghi cent. NCC là nhà cung cấp.</small>')
def start(i,title,note,flag=''):
    add(f'<section id="DQ{i}"><div class="line"><b>DQ{i}</b>')
    if flag: add(f'<span class="warn">{flag}</span>')
    add(f'<a href="../Before_Img/Minh_chung.html#DQ{i}">Xem trước ETL</a><a href="../../../sql/sqlite_dq/{i[:2]}.sql">SQL {i[:2]}</a></div><h2>{title}</h2><p>{note}</p>')
def table(labels,sql,hit=(),cash=()):
    data = rows(sql)
    if not data: raise ValueError(sql)
    add('<div class="wrap"><table><thead><tr>'+''.join(f'<th>{x}</th>' for x in labels.split('|'))+'</tr></thead><tbody>')
    for row in data:
        add('<tr>')
        for k,v in enumerate(row):
            empty = v in (None,'')
            value = '∅' if empty else usd(v) if k in cash else num(v) if isinstance(v,int) else str(v)
            if not empty and labels.split('|')[k] in ('PO','Brand','PO nhập','PO hóa đơn','NCC giao dịch','NCC danh mục','Mã','Mã bổ sung','NCC','Dòng CSV'):
                value = str(v)
            cls = 'empty' if empty else 'hit' if k in hit else ''
            add(f'<td class="{cls}">{escape(value)}</td>')
        add('</tr>')
    add('</tbody></table></div><details><summary>Xem truy vấn minh chứng</summary><pre>'+escape(sql)+';</pre></details>')
def end(text):
    add(f'<footer>{text} <a href="#top">↑ Đầu trang</a></footer></section>')

start('01','Bổ sung thành phố cho cửa hàng 46','Giữ InventoryId gốc và dùng Store, Brand để đối chiếu hai kỳ. City được bổ sung từ tên duy nhất quan sát được, với giả định cửa hàng giữ nguyên địa điểm.')
table('Kỳ|InventoryId|City gốc|City sau xử lý|Đã bổ sung|Tồn',"""SELECT moc,InventoryId,city_goc,city_sach,da_bo_sung,so_du
FROM ton_sach WHERE Store='46' AND Brand IN ('58','62')
ORDER BY Brand,ngay""",[3,4])
table('Dòng bổ sung|Cặp khớp theo Store, Brand|Cặp đổi InventoryId',"""SELECT (SELECT count(*) FROM ton_sach WHERE da_bo_sung),count(*),sum(b.InventoryId<>e.InventoryId)
FROM begin_inventory b JOIN end_inventory e USING(Store,Brand)""",[0,2])
end('Nguồn · ton_sach, begin_inventory, end_inventory')
start('02a','Giữ hóa đơn có ô Approval trống','Cờ 0 cho biết ô tên người duyệt trống. Cờ 1 cho biết có tên. Cả hai nhóm đều được giữ để tính công nợ.')
table('PO|Giá trị USD|Có tên duyệt|Số hóa đơn cùng nhóm',"""WITH x AS (SELECT *,count(*) OVER (PARTITION BY co_ten_duyet) n FROM hoa_don)
SELECT PONumber,tien,co_ten_duyet,n FROM x WHERE PONumber IN ('8124','8288') ORDER BY 1""",[2,3],[1])
end('Nguồn · hoa_don')
start('02b','Giữ riêng giá mua của Brand 4202','Giá bán gốc bằng 0 được chuyển thành NULL ở view. Chưa có dữ liệu để bổ sung tên, quy cách, dung tích và giá bán.','Chờ xác minh')
table('Brand|Tên|Quy cách|Dung tích|Giá bán gốc|Giá bán sau|Giá mua USD|Cờ xác minh',"""SELECT Brand,ten,quy_cach,dung_tich,Price,gia_ban,replace(gia_mua,'.',','),can_xac_minh
FROM san_pham JOIN purchase_prices USING(Brand) WHERE Brand='4202'""",[6,7])
end('Nguồn · san_pham, purchase_prices')
start('03','Đối soát đơn nhập và hóa đơn','Chỉ ghép khi cùng NCC, lượng, tiền và ngày đặt. Ưu tiên trùng mã PO, sau đó ghép ứng viên duy nhất hai chiều. Cước chưa ghép vẫn nằm trong tổng hóa đơn.','Còn đơn chờ xác minh')
table('Trạng thái|Số hóa đơn|Cước USD',"""SELECT trang_thai,count(*),sum(cuoc) FROM ap GROUP BY trang_thai ORDER BY count(*) DESC""",[1],[2])
add('<p>PO nhập 12311 và hóa đơn 12342 cùng NCC 60, khớp lượng và tiền nhưng lệch ngày đặt hai ngày.</p>')
table('PO nhập|PO hóa đơn|Ngày đặt bên nhập|Ngày đặt bên AP|Trạng thái',"""SELECT u.po,u.hd,u.ngay_dat,u.ngay_ap,a.trang_thai
FROM ung_vien u JOIN ap a ON a.PONumber=u.hd WHERE u.po='12311'""",[2,3])
end('Nguồn · ap, ung_vien')
start('04','Giữ nhà cung cấp thực tế trên dòng giao dịch','Tra sản phẩm bằng Brand. Hai dòng dưới đây giữ mã 10754 của giao dịch và ghi cờ lệch so với mã 9744 trong danh mục.')
table('Nguồn|Dòng CSV|Brand|NCC giao dịch|NCC danh mục|Cờ lệch',"""SELECT 'Nhập',row_no+1,Brand,VendorNumber,ncc_danh_muc,lech_ncc FROM nhap_sach WHERE row_no=1081683
UNION ALL
SELECT 'Bán',row_no+1,Brand,VendorNumber,ncc_danh_muc,lech_ncc FROM ban_sach WHERE row_no=5817927""",[3,5])
table('Nguồn|Dòng sau nối|Khác NCC|Thiếu mã danh mục',"""SELECT CASE nguon WHEN 'ban' THEN 'Bán' ELSE 'Nhập' END,dong,lech,thieu FROM kq04""",[2])
end('Nguồn · nhap_sach, ban_sach, kq04')
start('05a','Gom biến thể tên theo mã NCC','Mỗi mã có một dòng trong danh mục hợp nhất. Tạm hiển thị theo mã và giữ các tên gốc để kiểm tra.','Chờ xác nhận tên')
table('Mã|Tên quan sát|Hiển thị sau xử lý',"""SELECT ma,ten,hien_thi FROM ten_ncc JOIN ncc USING(ma) WHERE so_ten>1 ORDER BY ma,ten""",[2])
end('Nguồn · ten_ncc, ncc')
start('05b','Bổ sung nhà cung cấp 201359','Hợp nhất mã từ danh mục, hóa đơn, giao dịch nhập và bán.')
table('Mã bổ sung|Tên hiển thị|Số NCC gốc|Số NCC hợp nhất',"""SELECT ma,hien_thi,(SELECT count(DISTINCT VendorNumber) FROM purchase_prices),
(SELECT count(*) FROM ncc) FROM ncc WHERE ma='201359'""",[1,3])
end('Nguồn · ncc, purchase_prices')
start('06','Tách phạm vi so sánh vòng quay năm','Giữ 80 cửa hàng trong tổng toàn chuỗi. Cờ 0 tách hai cửa hàng khỏi nhóm 78 cửa hàng dùng để so vòng quay. Các ngày dưới đây là ngày quan sát giao dịch.')
table('Cửa hàng|Bán đầu|Bán cuối|Lượng bán|So sánh năm',"""SELECT Store,ban_dau,ban_cuoi,luong_ban,so_sanh_nam FROM cua_hang WHERE so_sanh_nam=0 ORDER BY Store""",[4])
end('Nguồn · cua_hang')
start('07','Bảo toàn lượng bán khi doanh thu bằng 0','Giữ nguyên giao dịch và gắn cờ ban_0. Bảng dq07 dùng để tra cứu nguyên nhân.','Chưa rõ nguyên nhân')
table('Dòng CSV|Store|Brand|Ngày|Lượng|USD|Cờ ban_0',"""SELECT row_no+1,Store,Brand,SalesDate,SalesQuantity,SalesDollars,ban_0
FROM ban_sach WHERE row_no IN (1572293,1572294)""",[4,6])
table('Số dòng gắn cờ|Sản lượng được giữ',"""SELECT count(*),sum(cast(SalesQuantity AS INTEGER)) FROM dq07""",[1])
end('Nguồn · ban_sach, dq07')
start('08','Tính cước một lần trên mỗi hóa đơn','Bảng tổng hợp cũ lặp toàn bộ cước NCC 1128 ở cả Brand 1233 và 1232. Sau xử lý, cước được cộng theo hóa đơn và tổng hợp theo NCC.')
table('NCC|Số hóa đơn|Cước USD',"""SELECT VendorNumber,so_hd,cuoc_cent FROM cuoc_ncc WHERE VendorNumber='1128'""",[2],[2])
table('Cước bảng cũ USD|Cước hóa đơn USD|Hệ số cộng lặp',"""WITH x AS (SELECT sum(cuoc_cent) goc FROM cuoc_ncc),
y AS (SELECT sum(cast(round(FreightCost*100) AS INTEGER)) lap FROM vendor_sales_summary)
SELECT lap,goc,replace(printf('%.2f',lap*1.0/goc),'.',',')||' ×' FROM x,y""",[1],[0,1])
end('Nguồn · cuoc_ncc, vendor_sales_summary')
add('<section id="test"><b>NGHIỆM THU　 /　 18 PHÉP KIỂM</b><h2>Cân đối nhập, bán và tồn toàn chuỗi</h2>')
table('Tồn đầu|Nhập|Bán|Tồn cuối tính được|Tồn cuối ghi nhận',"""WITH t AS (SELECT sum(so_du) FILTER(WHERE moc='DAU') d,sum(so_du) FILTER(WHERE moc='CUOI') c FROM ton_sach),
n AS (SELECT sum(sl) nhap FROM don), b AS (SELECT sum(luong_ban) ban FROM cua_hang)
SELECT d,nhap,ban,d+nhap-ban,c FROM t,n,b""",[3,4])
add('<p>Các phép kiểm đạt mốc 2024. Những trường hợp chờ xác minh ở trên vẫn được giữ trong dữ liệu.</p>')
add('<div class="wrap"><table><thead><tr><th>Phép kiểm trong test.sql</th><th>Thực tế</th><th>Mốc</th><th>Kết quả</th></tr></thead><tbody>')
for name,a,b in checks:
    add(f'<tr><td>{escape(name)}</td><td>{num(a)}</td><td>{num(b)}</td><td class="hit">Đạt</td></tr>')
add('</tbody></table></div>')
end('<a href="../../../sql/sqlite_dq/test.sql">Mở test.sql</a> · Hai phép kiểm tiền DQ03 và cước DQ08 dùng cent.')
add('<footer>Bản tĩnh từ outputs/sqlite_dq/staging.db · <a href="tao_minh_chung.py">Mã tạo báo cáo</a></footer></main></body></html>')
db.close()
(here/'Minh_chung.html').write_text('\n'.join(out),encoding='utf-8')
