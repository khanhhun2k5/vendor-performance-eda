"""Render the proposed deployment and operations workflow. Requires Matplotlib >= 3.6."""
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Polygon
from matplotlib.backends.backend_pdf import PdfPages

OUT = Path(__file__).resolve().parent
mpl.rcParams.update({"font.family":"DejaVu Sans","pdf.fonttype":42,
                     "svg.fonttype":"none","svg.hashsalt":"ops2024"})
NAVY,BLUE,GREEN,GOLD="#102943","#18558C","#00695D","#8A490A"
MUTED,LINE,PALE="#415C73","#BBCFDE","#EEF5FA"
class Page:
    def __init__(self,n,title,subtitle):
        self.fig=plt.figure(figsize=(16,9),dpi=120)
        self.ax=self.fig.add_axes([0,0,1,1],xlim=(0,1920),ylim=(1080,0))
        self.ax.axis("off")
        self.text(48,43,"TRIỂN KHAI VÀ VẬN HÀNH    /    KHO DỮ LIỆU BÁN LẺ    /    2024",20,BLUE,True)
        self.text(1872,43,"ĐỀ XUẤT v0.2"+f"     /     0{n}",20,
                  GOLD,True,"right")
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

RED,ROSE,MINT="#9A343A","#FCEEEF","#E6F5EF"

def arrow(p,x,y,X,Y,c=MUTED):
    p.ax.add_patch(FancyArrowPatch((x,y),(X,Y),arrowstyle="-|>",mutation_scale=17,
                   color=c,lw=1.7,shrinkA=0,shrinkB=1,zorder=3))

def block(p,x,y,w,h,title,body,c=BLUE):
    p.rect(x,y,w,h,{RED:ROSE,GREEN:MINT}.get(c,PALE))
    p.rect(x,y,w,5,c)
    p.text(x+18,y+37,title,24,c,True,limit=w-36)
    for j,s in enumerate(body.split("|")):
        p.text(x+18,y+82+33*j,s,21,limit=w-36)

def gate(p,x,y,w,h,lines):
    p.ax.add_patch(Polygon([(x-w/2,y),(x,y-h/2),(x+w/2,y),(x,y+h/2)],
                           facecolor="#FFF3DA",edgecolor=GOLD,lw=1.7))
    for j,s in enumerate(lines):
        p.text(x,y+31*(j-(len(lines)-1)/2),s,22,GOLD,True,"center",w*.70)

def release():
    p=Page(1,"Từ bản dựng thử đến phát hành nội bộ",
           "TKVH-001–033    /    Chỉ thay bản đang phục vụ sau khi nghiệm thu, kiểm quyền và mở lại thành công trên máy khác.")
    for x,w,label,c in [(48,1032,"CHUẨN BỊ BẢN DỰNG",BLUE),(1130,305,"KIỂM ĐỊNH",GOLD),(1500,372,"PHÁT HÀNH",GREEN)]:
        p.rect(x,215,w,56,c)
        p.text(x+17,244,label,21,"white",True)
    for i,(title,body) in enumerate([
        ("01   Khóa bản","Phụ trách dữ liệu|Ghi phiên bản mã nguồn.|Ghi mã băm SHA-256|của 7 CSV. Kiểm tra chỗ|trống và bản sao lưu."),
        ("02   Dựng thử","Kỹ thuật tạo môi trường|Python riêng, khóa phiên|bản thư viện. Kiểm tra|SQLite, DuckDB và|Power BI Desktop."),
        ("03   Đóng gói","Mã, tài liệu, đường dẫn|tương đối, bảng kê đủ|12 Parquet, PBIX mẫu|và bằng chứng thử.|Loại thông tin đăng nhập.")]):
        x=48+359*i
        block(p,x,319,314,252,title,body)
        arrow(p,x+314,445,x+357,445)
    gate(p,1282,445,310,260,["04   T01–T11","và UAT đạt?"])
    arrow(p,1437,445,1498,445,GREEN)
    p.text(1467,418,"Đạt",18,GREEN,True,"center")
    block(p,1500,319,372,252,"05   Đổi bản","Mở lại trên máy khác.|Xác minh kỳ, tổng và quyền.|Ghi phiên bản ở tài liệu|và chân trang báo cáo.|Giữ bản tốt liền trước.",GREEN)
    arrow(p,1282,575,1282,648,RED)
    p.text(1299,611,"Chưa đạt",19,RED,True)
    arrow(p,1686,571,1686,648,GREEN)
    block(p,48,650,650,231,"Phương án Power BI Service","Chỉ dùng khi đã được duyệt. Tách không gian thử|và phát hành, cấp quyền theo vai trò. Kiểm tra|kết nối đến nguồn nội bộ trước khi lập lịch.")
    block(p,742,650,694,231,"Chặn phát hành khi còn lỗi S1 hoặc S2","S1 · Dừng và cô lập nếu lộ dữ liệu, mất dòng hoặc sai tổng.|S2 · Sửa lỗi lọc, sai kỳ hoặc mất truy vết trước nghiệm thu.|Khắc phục, kiểm tra lại và xin xác nhận người dùng.",RED)
    block(p,1500,650,372,231,"Nội bộ · Mặc định","Mở PBIX cục bộ với bộ dữ liệu|đã duyệt. Người xem chỉ dùng|bản đã xác nhận quyền.",GREEN)
    p.footer([("CÔNG KHAI","Publish to web cần mô hình riêng đã lược dữ liệu và được phê duyệt. Bản nội bộ chưa được phép xuất bản."),
              ("BẰNG CHỨNG","Lưu bảng kê, phiên bản, kết quả kiểm thử, xác nhận của người dùng (UAT) và biên bản thử khôi phục.")])
    return p

def refresh():
    p=Page(2,"Làm mới theo lô và giám sát",
           "TKVH-034–046    /    Bộ 2024 chạy khi nhận nguồn mới. Mỗi lô chỉ có một tác vụ ghi. T+1 cần nguồn bàn giao hằng ngày.")
    steps=[
        (48,276,"01   Nhận nguồn","Kiểm 7 CSV, cấu trúc|và mã băm. Ghi mã lô|và phiên bản."),
        (381,321,"02   SQLite","staging.db giữ dòng gốc.|analytics.db lưu ghép đơn|và tổng kiểm."),
        (759,296,"03   DuckDB","Dựng 12 tệp Parquet|cùng run_id. Đối chiếu|khóa và số dòng.")]
    for x,w,title,body in steps:
        block(p,x,262,w,189,title,body)
        arrow(p,x+w,357,x+w+55,357)
    gate(p,1254,357,284,238,["Đủ tệp và","đúng tổng?"])
    arrow(p,1396,357,1463,357,GREEN)
    p.text(1430,330,"Đạt",19,GREEN,True,"center")
    block(p,1465,262,407,189,"04   Power BI Import","Nạp vào bản sao PBIX.|Đối chiếu kỳ, chỉ số và|thời gian làm mới.",GREEN)
    arrow(p,1668,451,1668,500)
    gate(p,1668,613,365,222,["Đúng quyền","và đạt kiểm thử?"])
    arrow(p,1668,724,1668,767,GREEN)
    p.text(1684,747,"Đạt",18,GREEN,True)
    block(p,1465,769,407,136,"05   Đổi bản","Hiển thị thời điểm dữ liệu tốt|gần nhất cho người xem.",GREEN)
    arrow(p,1254,476,1254,548,RED)
    p.text(1270,511,"Lỗi",19,RED,True)
    arrow(p,1485,613,1398,613,RED)
    p.text(1441,585,"Lỗi",19,RED,True,"center")
    block(p,951,550,445,178,"Dừng phát hành","Giữ bản tốt khi lỗi dữ liệu. Nếu lộ|trường hạn chế, ngừng chia sẻ và|thu hồi liên kết ngay.",RED)
    block(p,951,769,445,136,"Cảnh báo BI","Báo phụ trách BI khi thời gian|làm mới vượt mục tiêu.")
    p.rect(48,550,842,355,PALE)
    p.text(70,589,"Nhật ký theo run_id",27,BLUE,True)
    for i,(k,v) in enumerate([("Thời gian","Bắt đầu, kết thúc và phiên bản từng lần chạy."),
                             ("Chất lượng","Số dòng, lỗi, mã lệch, tổng phí và ngày thiếu dữ liệu."),
                             ("Tài nguyên","RAM đỉnh và dung lượng sử dụng."),
                             ("So sánh","Lần chạy tốt trước trên cùng phạm vi.")]):
        y=650+i*56
        p.rule(70,y-29,866,y-29)
        p.text(70,y,k,21,NAVY,True)
        p.text(269,y,v,21,limit=590)
    p.footer([("CẢNH BÁO ETL","Báo phụ trách ETL khi thiếu tệp hoặc sai tổng. Lưu bằng chứng theo mã lô để điều tra trước khi chạy lại."),
              ("NẠP GIA TĂNG","Chỉ bật sau khi có cơ chế phát hiện sửa, xóa và chứng từ đến muộn. Lịch chạy đêm vẫn là phương án mở rộng.")])
    return p

def recovery():
    p=Page(3,"Xử lý sự cố, khôi phục và bàn giao",
           "TKVH-047–105    /    Chọn nhánh theo dấu hiệu. Ghi phạm vi ảnh hưởng, cách xử lý và kết quả kiểm tra trước khi mở lại.")
    for x,w,t,c in [(48,382,"DẤU HIỆU",RED),(506,675,"HÀNH ĐỘNG",BLUE),(1257,615,"ĐIỀU KIỆN MỞ LẠI",GREEN)]:
        p.rect(x,212,w,55,c)
        p.text(x+18,240,t,20,"white",True)
    cases=[
        ("Thiếu CSV hoặc sai cột","Cô lập lô và yêu cầu cấp lại nguồn.|Kiểm tra cấu trúc và mã băm theo bảng kê.","Đủ 7 tệp nguyên vẹn. Chạy lại từ nguồn|đã kiểm và đối chiếu số dòng."),
        ("Cước tăng sau ghép","Kiểm tra khóa chứng từ, đơn dùng lại và tổng|phải trả (AP). Giữ nguyên dữ liệu nguồn.","Cước khớp tổng AP. Mỗi hóa đơn chỉ đóng|góp một lần vào tổng cước."),
        ("Thiếu Parquet hoặc|lỗi Import","Giữ bản đang phục vụ. Khôi phục đồng thời|PBIX, bảng kê và thư mục dữ liệu trước đó.","Cùng run_id. Chạy lại T11 để xác nhận kết quả|lặp lại được và bản cũ mở được."),
        ("Lộ trường hạn chế","Ngừng chia sẻ, thu hồi liên kết, xác định phạm vi|và báo chủ dữ liệu. Dựng lại bộ đã lược.","Thử lại T10 trên vai trò, trường ẩn và dữ liệu|xuất. Chỉ mở lại trong phạm vi đã duyệt.")]
    for j,row in enumerate(cases):
        y=289+124*j
        for k,(x,w,s) in enumerate(zip([48,506,1257],[382,675,615],row)):
            p.rect(x,y,w,105,[ROSE,PALE,MINT][k])
            lines=s.split("|")
            for n,txt in enumerate(lines):
                p.text(x+17,y+52+(n-(len(lines)-1)/2)*34,txt,22 if k==0 else 21,RED if k==0 else NAVY,k==0,limit=w-34)
            if k<2:arrow(p,x+w+12,y+52,x+w+63,y+52)
    p.text(48,813,"BÀN GIAO BẢN NGOẠI TUYẾN ĐÃ DUYỆT",20,BLUE,True)
    for j,s in enumerate(["Chọn kỳ","Phân rã số liệu","Kiểm đơn và phí","Tách hai mốc tồn","Đọc ngoại lệ"]):
        x=48+368*j
        p.rect(x,843,352,61,PALE)
        p.text(x+15,874,f"D{j+1}",22,BLUE,True)
        p.text(x+76,874,s,21)
    p.footer([("SAO LƯU","Lưu riêng nguồn, mã và bảng kê có kiểm soát quyền. Giữ bản tốt hiện tại và liền trước. Thử khôi phục trước mỗi lần phát hành."),
              ("QUẢN LÝ THAY ĐỔI","Ghi phiên bản, tác động và ca hồi quy khi đổi lược đồ hoặc KPI. Thời hạn lưu, RTO và RPO còn chờ phê duyệt.")])
    return p

if __name__=="__main__":
    with PdfPages(OUT/"trien-khai-va-van-hanh.pdf") as pdf:
        for name,draw in [("trien-khai",release),("lam-moi-giam-sat",refresh),("khoi-phuc-ban-giao",recovery)]:
            page=draw()
            pdf.savefig(page.fig)
            for fmt in ("png","svg","pdf"):
                page.fig.savefig(OUT/f"{name}.{fmt}",dpi=300)
            plt.close(page.fig)
