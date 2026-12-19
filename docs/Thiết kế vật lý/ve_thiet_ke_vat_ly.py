"""Render the v0.2 contract and the 2024 SQLite snapshot. Requires Matplotlib >= 3.6."""
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib.backends.backend_pdf import PdfPages

OUT = Path(__file__).resolve().parent
mpl.rcParams.update({"font.family":"DejaVu Sans","pdf.fonttype":42,
                     "svg.fonttype":"none","svg.hashsalt":"physical2024"})
NAVY,BLUE,GREEN,GOLD="#102943","#18558C","#00695D","#8A490A"
MUTED,LINE,PALE="#415C73","#BBCFDE","#EEF5FA"
DIMS=[("L","dim_lich","lich_key"),("S","dim_san_pham","san_pham_key"),
      ("C","dim_cua_hang","cua_hang_key"),("N","dim_ncc","ncc_key"),
      ("A","dim_anh_ton","anh_ton_key")]
# One column per FK target, with all date roles grouped under L.
TABLES=[
 ("fact_ban_hang","sale_id","LSCN","Bán","12.825.363"),
 ("fact_nhan_hang","receipt_id","LSCN","Nhận + 4 ngày phụ","2.372.474"),
 ("fact_ton_kho","L + C + S","LSCA","Chốt tồn","431.018"),
 ("fact_don_mua","N + po_number","LN","Đặt + 4 ngày phụ","5.543"),
 ("audit_hoa_don","invoice_id","LN","Lập + 2 ngày phụ","5.543"),
 ("audit_ton","C + S","SC","—","274.649"),
 ("audit_dq","rule_id + scope_id","","—","Theo quy tắc")]
# PK, FK and business fields grouped into lines. L/S/C/N/A refer to DIMS.
FIELDS={
"dim_lich":["PK  lich_key I","UQ  ngay D?","thu I?  ·  tuan_iso I?  ·  nam_iso I?","thang I?  ·  ten_thang T  ·  nam_thang I?","quy I?  ·  nam I?","cuoi_tuan F?  ·  ngay_le F?"],
"dim_san_pham":["PK  san_pham_key I","UQ  brand T","ten_san_pham T  ·  size T?","volume T?  ·  classification T?","so_don_vi_loc I?"],
"dim_cua_hang":["PK  cua_hang_key I","UQ  store T","ten_cua_hang T  ·  city T?"],
"dim_ncc":["PK  ncc_key I","UQ  vendor_number T","ten_ncc T"],
"dim_anh_ton":["PK  anh_ton_key I","UQ  ma_anh T","ten_anh T  ·  thu_tu I","Giá trị  DAU / CUOI / UNKNOWN"],
"fact_ban_hang":["PK  sale_id B","FK  L, S, C, N","inventory_id T  ·  sales_quantity B","sales_dollars M  ·  sales_price P?","excise_tax M?"],
"fact_nhan_hang":["PK  receipt_id B","FK  L, S, C, N  ·  dat_key I  ·  tra_key I","FK  hoa_don_key I  ·  ngay_lap_khop_key I","inventory_id T  ·  po_number T","quantity B  ·  dollars M  ·  purchase_price P?"],
"fact_ton_kho":["PK  L + C + S","FK  L, S, C, A","inventory_id T  ·  row_no B","on_hand B  ·  price P?  ·  gia_tri_ban M?"],
"fact_don_mua":["PK  N + po_number T","FK  N, L","FK  nhan_dau_key I  ·  nhan_cuoi_key I","FK  hoa_don_key I  ·  tra_key I","quantity B  ·  dollars M  ·  freight_khop M?","co_thong_tin_duyet F?  ·  match_status T"],
"audit_hoa_don":["PK  invoice_id B","FK  L, N  ·  dat_key I  ·  tra_key I","po_number T?  ·  matched_po_number T?","quantity B  ·  dollars M  ·  freight M?","co_thong_tin_duyet F  ·  match_status T","match_reason T  ·  so_ung_vien I"],
"audit_ton":["PK  C + S","FK  S, C","ma_dau T?  ·  ma_cuoi T?","ton_dau B?  ·  nhan B?  ·  ban B?","ton_cuoi B?  ·  chenh_lech B?","trang_thai T"],
"audit_dq":["PK  rule_id T + scope_id T","so_kiem B  ·  so_loi B","trang_thai T  ·  ly_do T?"]}
def color(name):
    return {"dim":BLUE,"fact":GREEN,"audit":GOLD}[name.split("_")[0]]

class Page:
    def __init__(self,n,title,subtitle):
        self.fig=plt.figure(figsize=(16,9),dpi=120)
        self.ax=self.fig.add_axes([0,0,1,1],xlim=(0,1920),ylim=(1080,0))
        self.ax.axis("off")
        self.text(48,43,"THIẾT KẾ VẬT LÝ    /    KHO DỮ LIỆU BÁN LẺ    /    2024",20,BLUE,True)
        self.text(1872,43,("ĐỀ XUẤT v0.2" if n<3 else "HIỆN TRẠNG SQLITE")+f"     /     0{n}",20,
                  GOLD if n<3 else GREEN,True,"right")
        self.text(46,104,title,47,NAVY,True)
        self.text(48,157,subtitle,23,MUTED,limit=1820)
    def text(self,x,y,s,size=21,c=NAVY,b=False,align="left",limit=None):
        t=self.ax.text(x,y,s,fontsize=size*.6,color=c,weight="bold" if b else "normal",
                       ha=align,va="center",parse_math=False,zorder=5)
        if limit:
            width=t.get_window_extent(self.fig.canvas.get_renderer()).width
            if width>limit:
                t.set_fontsize(size*.6*limit/width)
                assert t.get_fontsize()>9.2,s
    def rect(self,x,y,w,h,c):
        self.ax.add_patch(Rectangle((x,y),w,h,fc=c,ec="none",zorder=0))
    def rule(self,x,y,X,Y,c=LINE,w=1):
        self.ax.plot([x,X],[y,Y],color=c,lw=w,zorder=1)
    def footer(self,rows):
        self.rect(0,939,1920,141,NAVY)
        for i,(a,b) in enumerate(rows):
            self.text(48,981+55*i,a,20,"#96E6D6",True)
            self.text(338,981+55*i,b,21,"white",limit=1520)

def keys():
    p=Page(1,"Quan hệ khóa của 12 bảng trong kho",
           "Mỗi cột xanh lam là một bảng chiều. Chấm tròn đánh dấu quan hệ 1 → N từ khóa chính của chiều đến khóa ngoại trên từng hàng.")
    for x,t in [(48,"BẢNG NHẬN KHÓA"),(324,"KHÓA CHÍNH"),(1440,"VAI TRÒ LỊCH"),(1710,"DÒNG DỰ KIẾN")]:
        p.text(x,259,t,18,MUTED,True,limit=166)
    for j,(name,pk,links,role,count) in enumerate(TABLES):
        y=357+77*j
        if j%2==0:p.rect(46,y-35,1828,70,PALE)
        c=color(name)
        p.rect(46,y-35,7,70,c)
        p.text(65,y,name,23,c,True,limit=249)
        p.text(324,y,pk,21,limit=222)
        if links:
            last=max(i for i,(k,*_) in enumerate(DIMS) if k in links)
            p.rule(558,y,645+174*last,y,c,1.2)
        p.text(1440,y,role,21,limit=236)
        p.text(1860,y,count,21,NAVY,True,"right")
    for i,(key,name,pk) in enumerate(DIMS):
        x=645+174*i
        p.rect(x-84,202,168,103,BLUE)
        for j,s in enumerate((key,name,pk)):
            p.text(x,224+j*30,s,20 if j==0 else 18,"white",j!=2,"center",160)
        last=max(j for j,row in enumerate(TABLES) if key in row[2])
        p.rule(x,305,x,357+last*77,BLUE)
        for j,row in enumerate(TABLES):
            if key in row[2]:
                p.ax.add_patch(Circle((x,357+77*j),11,fc=color(row[0]),ec="white",lw=1.4,zorder=3))
    p.text(48,899,"QUY ƯỚC",20,BLUE,True)
    p.text(324,899,"Dấu + ghép các cột của khóa chính. Cột L gộp các vai trò ngày. audit_dq độc lập với năm chiều.",20,MUTED)
    p.footer([("LƯU TRỮ","DuckDB xuất 12 tệp Parquet cùng run_id, mỗi bảng một tệp. Kiểm tra khóa trùng và khóa mồ côi trước và sau khi ghi."),
              ("PHẠM VI KHÓA","Khóa chính áp dụng trong một lô. Khi lưu nhiều lô trong cùng bảng, thêm run_id vào khóa để phân biệt các lần dựng.")])
    return p

def columns():
    p=Page(2,"Cột, kiểu dữ liệu và ràng buộc",
           "PK = khóa chính     ·     FK = khóa ngoại     ·     UQ = duy nhất     ·     + = khóa ghép     ·     ? = cho phép NULL     ·     Mặc định NOT NULL")
    for i,(name,rows) in enumerate(FIELDS.items()):
        x=48+460*(i%4)
        y=197+245*(i//4)
        p.rect(x,y,444,230,PALE)
        p.rect(x,y,444,44,color(name))
        p.text(x+15,y+22,name,23,"white",True)
        for j,s in enumerate(rows):
            p.text(x+14,y+65+29*j,s,19.4,color(name) if s.startswith(("PK","FK","UQ")) else NAVY,limit=417)
    p.footer([("KIỂU DỮ LIỆU","I  INTEGER     B  BIGINT     T  VARCHAR UTF-8     D  DATE     F  BOOLEAN     M  DECIMAL(18,2)     P  DECIMAL(18,4)"),
              ("CỘT CHUNG","Mỗi bảng có run_id VARCHAR và loaded_at TIMESTAMP (UTC). L, S, C, N, A là khóa INTEGER của năm chiều ở trang 1.")])
    return p

def sqlite():
    p=Page(3,"Hai tệp SQLite và bốn view tạm",
           "Phiên OLAP mở staging.db và dimension.db ở chế độ chỉ đọc. Mỗi view tra khóa bằng LEFT JOIN và giữ nguyên số dòng nghiệp vụ.")
    for x,w,title,size,c in [(48,628,"staging.db","2.083,91 MiB",BLUE),(704,626,"dimension.db","1,36 MiB",BLUE),(1358,514,"TEMP VIEW","Trong phiên",GREEN)]:
        p.rect(x,201,w,68,c)
        p.text(x+18,235,title,27,"white",True)
        p.text(x+w-17,235,size,21,"white",False,"right")
    for x,s in [(48,"Nguồn sạch và chỉ mục"),(704,"Khóa chính và mã duy nhất"),(1358,"Kết quả tra khóa")]:
        p.text(x,312,s,24,NAVY,True)
    for i,(a,b,d,e) in enumerate([
        ("ban_sach","sales · giao dịch bán","fact_sales_daily","12.825.363 dòng"),
        ("nhap_sach","purchases · nhận theo đơn","fact_purchase_receipt","2.372.474 dòng"),
        ("ton_sach","begin_inventory và end_inventory","fact_inventory_snapshot","431.018 dòng"),
        ("ap","Hóa đơn và kết quả ghép đơn","fact_ap_invoice","5.543 dòng")]):
        y=379+i*94
        for x,w,head,sub,c in [(48,628,a,b,BLUE),(1358,514,d,e,GREEN)]:
            p.rect(x,y-33,w,83,PALE)
            p.text(x+16,y-6,head,23,c,True)
            p.text(x+16,y+27,sub,20,MUTED)
    for i,(table,pk,uq,ct) in enumerate([
        ("dim_date","date_key","full_date","456"),
        ("dim_store","store_key","Store","80"),
        ("dim_brand_product","product_key","Brand","12.261"),
        ("dim_vendor","vendor_key","ma","132"),
        ("dim_po_header","po_key","po, po_ap","5.544")]):
        y=373+75*i
        p.text(718,y,table,22,BLUE,True)
        p.text(1313,y,ct+" dòng",19,MUTED,False,"right")
        p.text(718,y+30,"PK  "+pk+"     ·     UQ  "+uq,19)
        p.rule(705,y+46,1330,y+46)
    for x,w,title,rows in [
        (48,628,"Một số chỉ mục trên staging.db",["UNIQUE  brand_id → purchase_prices(Brand)","UNIQUE  po_id → don(po)","INDEX  sig → don(ncc, sl, tien)"]),
        (704,626,"Kiểu dữ liệu của chiều",["Khóa chính INTEGER. Ngày lưu dạng TEXT.","po và po_ap có ràng buộc UNIQUE riêng.","po_key = −1 cho hóa đơn chưa ghép PO."]),
        (1358,514,"Số đo trong view",["Tiền theo cent nguyên, tồn theo chai.","Cước tính một lần trên mỗi hóa đơn.","View hết hiệu lực khi đóng phiên."])]:
        p.rect(x,745,w,166,PALE)
        p.text(x+16,775,title,22,NAVY,True)
        for i,s in enumerate(rows):p.text(x+16,818+33*i,s,20,limit=w-32)
    p.footer([("TRA KHÓA","Các view không khai báo ràng buộc PK hoặc FK. Kiểm tra số dòng, khóa thiếu và tổng số đo sau khi nối."),
              ("BÀN GIAO","Có thể xuất 4 view trong cùng phiên và ghép bộ tệp với 5 CSV chiều. Dung lượng trên là kích thước tệp SQLite đã đo.")])
    return p

if __name__=="__main__":
    with PdfPages(OUT/"thiet-ke-vat-ly.pdf") as pdf:
        for name,draw in [("erd-vat-ly",keys),("luoc-do-cot",columns),("luu-tru-sqlite",sqlite)]:
            page=draw()
            pdf.savefig(page.fig)
            for fmt in ("png","svg","pdf"):
                page.fig.savefig(OUT/f"{name}.{fmt}",dpi=300)
            plt.close(page.fig)
