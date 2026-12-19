"""Draw the proposed and implemented data architectures. Requires Matplotlib >= 3.6."""
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, FancyArrowPatch, Polygon

OUT = Path(__file__).resolve().parent
mpl.rcParams.update({"font.family":"DejaVu Sans", "pdf.fonttype":42,
                     "svg.fonttype":"none", "svg.hashsalt":"ktdl2024"})
NAVY, BLUE, GREEN, AMBER = "#102943", "#195795", "#00685E", "#965006"
GREY, RULE = "#415970", "#B5C9DC"
SOURCE = ("Nguồn CSV", "data/raw", [
    ("6 tệp nghiệp vụ", "Danh mục và giá mua|Nhận hàng và hóa đơn|Bán hàng tại quầy|Tồn đầu kỳ và cuối kỳ"),
    ("1 tệp đối chứng", "vendor_sales_summary|Chỉ đối chiếu cước,|loại khỏi KPI.")])
PLAN = [
    SOURCE,
    ("Vùng đệm", "Python · SQLite", [
        ("staging.db", "Giữ từng dòng gốc,|tên tệp và số thứ tự|để truy vết theo lô."),
        ("analytics.db", "Ánh xạ mã, đối sánh|hóa đơn với đơn mua|và lưu tổng kiểm.")]),
    ("Kho dữ liệu", "DuckDB · 12 tệp Parquet", [
        ("5 chiều dùng chung", "Lịch, sản phẩm,|cửa hàng, nhà cung cấp|và mốc tồn kho."),
        ("4 Fact · 3 bảng hỗ trợ", "Bán, nhận, đơn mua, tồn.|Đối soát hóa đơn, tồn|và chất lượng dữ liệu.")]),
    ("Mô hình BI", "Power Query · DAX", [
        ("4 mart logic", "Bán hàng|Mua hàng|Tồn kho|Nhà cung cấp"),
        ("Chỉ số dùng chung", "Lọc theo từng loại ngày.|Tính cước phải trả (AP)|theo hóa đơn.")]),
    ("Báo cáo", "Power BI · Import", [
        ("Phân tích nghiệp vụ", "D1   Tổng quan|D2   Khám phá OLAP|D3   Đơn mua và giao nhận|D4   Tồn kho"),
        ("Quản trị dữ liệu", "D5   Ma trận bus và|        chất lượng dữ liệu|        từ audit_dq.")])]
CURRENT = [
    SOURCE,
    ("Nạp nguồn", "Bash · SQLite CLI", [
        ("raw.db tạm", "Nạp 7 CSV bằng .import.|Kiểm tra lỗi nhập và|số dòng từng bảng."),
        ("staging.db", "Đổi tên khi kiểm tra đạt.|Giữ nguyên bản cũ nếu|tệp đích đã tồn tại.")]),
    ("Làm sạch", "SQLite · 01–08.sql", [
        ("Trong staging.db", "Chuẩn hóa dữ liệu,|đối sánh đơn mua (PO)|và hóa đơn theo lô."),
        ("5.543 hóa đơn", "4.404 đã ghép PO.|1.139 chờ xác minh.|Giữ đủ cước hóa đơn.")]),
    ("Mô hình OLAP", "Python · SQLite", [
        ("5 chiều · dimension.db", "Ngày, cửa hàng,|sản phẩm, nhà cung cấp|và đầu đơn mua."),
        ("4 view tạm · SQLite", "Tra khóa cho dòng bán,|dòng nhận, tồn kho và|hóa đơn phải trả (AP).")]),
    ("Báo cáo", "Power BI · Dự kiến", [
        ("Tùy chọn xuất 9 CSV", "5 chiều và 4 Fact từ|cùng lần dựng. Xuất|các view trong phiên|SQLite đang mở."),
        ("4 chủ đề khảo sát", "Thu mua · Cước và AP|Tồn kho|Sức bán và biên lãi")])]

def draw(plan):
    fig=plt.figure(figsize=(16,9),dpi=100)
    ax=fig.add_axes([0,0,1,1],xlim=(0,1600),ylim=(900,0))
    ax.axis("off")
    def rect(x,y,w,h,c):
        ax.add_patch(Rectangle((x,y),w,h,fc=c,ec="none",zorder=0))
    def line(xs,ys,c=RULE,lw=1,ls="-"):
        ax.plot(xs,ys,color=c,lw=lw,ls=ls,solid_capstyle="round")
    def txt(x,y,s,size=19,c=NAVY,b=False,align="left",limit=None):
        t=ax.text(x,y,s,fontsize=size*.72,weight="bold" if b else "normal",
                  ha=align,va="center",color=c,parse_math=False)
        if limit:
            width=t.get_window_extent(fig.canvas.get_renderer()).width
            if width>limit:
                t.set_fontsize(size*.72*limit/width)
                assert t.get_fontsize()>11, s
    def icon(x,y,kind,c):
        def stroke(pts):
            line([x+a for a,b in pts],[y+b for a,b in pts],c,2)
        if kind==0:
            stroke([(-15,-20),(5,-20),(16,-9),(16,20),(-15,20),(-15,-20)])
            stroke([(5,-20),(5,-9),(16,-9)])
            for dy in [-2,5,12]: stroke([(-8,dy),(9,dy)])
        elif kind==1:
            for dy in [-12,0,12]:
                stroke([(-22,dy),(0,dy+10),(22,dy)])
            stroke([(-22,-12),(0,-22),(22,-12)])
        elif kind==2:
            for dy in [-14,0,14]:
                ax.add_patch(Ellipse((x,y+dy),38,13,fc="white",ec=c,lw=2,zorder=2))
            for dx in [-19,19]: stroke([(dx,-14),(dx,14)])
        elif kind==3:
            for dx,dy in [(-17,-15),(17,-15),(-17,15),(17,15)]:
                stroke([(0,0),(dx,dy)])
                ax.add_patch(Rectangle((x+dx-5,y+dy-5),10,10,ec=c,fc="white",lw=2,zorder=3))
            ax.add_patch(Ellipse((x,y),14,14,ec=c,fc="white",lw=2,zorder=3))
        else:
            stroke([(-22,-18),(22,-18),(22,12),(-22,12),(-22,-18)])
            stroke([(0,12),(0,20)]);stroke([(-10,20),(10,20)])
            for dx,h in [(-11,6),(0,13),(11,19)]:
                rect(x+dx-3,y+6-h,6,h,c)
    txt(44,42,"KHO DỮ LIỆU    /    BÁN LẺ ĐỒ UỐNG    /    2024",17,BLUE,True)
    txt(1556,42,"01    THIẾT KẾ v0.2   ·   CHỜ DUYỆT" if plan else "02    HIỆN TRẠNG   ·   SQLITE",17,AMBER if plan else GREEN,True,"right")
    txt(42,100,"Kiến trúc dữ liệu quản trị tồn kho",43,NAVY,True)
    txt(44,151,"Mỗi lô có một mã run_id. Power BI chỉ nhập bộ Parquet cùng phiên bản đã qua kiểm định." if plan else
        "Mô hình OLAP đọc staging.db và dimension.db trong cùng phiên SQLite. Phần báo cáo đang ở bước thiết kế.",22,GREY)
    groups=([(0,3,BLUE,"TẦNG 1    LƯU TRỮ VÀ XỬ LÝ"),(3,1,GREEN,"TẦNG 2    NGỮ NGHĨA"),(4,1,NAVY,"TẦNG 3    GIAO DIỆN")] if plan else
            [(0,4,BLUE,"ĐÃ TRIỂN KHAI    /    TỪ CSV ĐẾN KIỂM TRA OLAP"),(4,1,AMBER,"DỰ KIẾN    /    BI")])
    for start,n,c,title in groups:
        x=44+306*start
        rect(x,193,306*n-18,47,c)
        txt(x+15,216,title,17,"white",True)
    for i,(name,tech,sections) in enumerate(PLAN if plan else CURRENT):
        x=44+306*i
        c=BLUE if i<3 else (GREEN if i==3 else NAVY if plan else AMBER)
        if i: line([x-9]*2,[344,610],RULE,1,"--" if i==4 and not plan else "-")
        icon(x+30,291,i,c)
        if i<4:
            transfers = (["CSV chỉ đọc","2 tệp SQLite cùng lô","Parquet đã duyệt","Chỉ số dùng chung"] if plan else
                         ["7 CSV","staging.db","Dữ liệu đã kiểm","9 CSV tùy chọn"])
            txt(x+178,271,transfers[i],16,GREY,False,"center",207)
            dashed=not plan and i==3
            ax.add_patch(FancyArrowPatch((x+72,291),(x+287,291),arrowstyle="-|>",mutation_scale=16,
                                         color=AMBER if dashed else GREY,lw=1.4,ls="--" if dashed else "-"))
        txt(x+10,350,name,26,NAVY,True,limit=272)
        txt(x+10,385,tech,20,c,True,limit=267)
        for y,(title,body) in zip([437,579],sections):
            txt(x+10,y,title,19,c,True,limit=268)
            for j,s in enumerate(body.split("|")):
                txt(x+10,y+31+25*j,s,18.6,limit=268)
    checks=(["7 tệp · SHA-256","Số dòng và tổng","Khóa và phiên bản","Quyền truy cập","Duyệt phát hành"] if plan else
            ["15.657.351 dòng","7 bảng khớp số dòng","18 kiểm tra ETL","4 Fact đủ dòng","Chưa phát hành"])
    for i,label in enumerate(checks):
        x=44+306*i
        c=GREEN if plan or i<4 else AMBER
        rect(x,691,288,46,"#E5F4F0" if c==GREEN else "#FCF1DE")
        ax.add_patch(Polygon([(x+14,714),(x+21,707),(x+28,714),(x+21,721)],color=c))
        txt(x+39,714,label,17.8,c,True,limit=243)
    rect(0,766,1600,134,NAVY)
    rows=([("KIỂM SOÁT LÔ","Theo dõi run_id, mã băm, phiên bản quy tắc và nhật ký. Sai khóa, thiếu tệp hoặc trộn lô thì giữ bản đã duyệt."),
           ("PHÂN QUYỀN","Báo cáo chỉ đọc dữ liệu đã duyệt. Bản công khai chỉ chứa số tổng hợp được phép công bố, loại trường Approval.")] if plan else
          [("ĐỐI SOÁT TỒN","4.219.275 chai đầu kỳ   +   33.584.377 nhập   −   32.917.876 bán   =   4.885.776 chai cuối kỳ"),
           ("ĐỐI SOÁT CƯỚC","Tổng cước AP là 1.640.474,69 USD. Mỗi hóa đơn tính một lần, kể cả hóa đơn chờ xác minh có khóa PO kỹ thuật −1.")])
    for y,(a,b) in zip([808,858],rows):
        txt(45,y,a,17.5,"#91E3D3",True)
        txt(260,y,b,19.5,"white",limit=1295)
    name="kien-truc-de-xuat" if plan else "kien-truc-hien-trang"
    for ext in ("svg","pdf","png"):
        fig.savefig(OUT/f"{name}.{ext}",dpi=300)
    plt.close(fig)

if __name__=="__main__":
    draw(True)
    draw(False)
