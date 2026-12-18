"""Render both ETL figures with Python and Matplotlib. Icons from PipeLine_2024.svg."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, FancyArrowPatch
from matplotlib.colors import to_rgb

ROOT = Path(__file__).parent
plt.rcParams.update({"font.family":"DejaVu Sans","svg.fonttype":"none","pdf.fonttype":42})
ink = "#132C4E"
palette = ["#7041ce","#00835f","#c52164","#bc5100","#235dc5","#cc2e36"]

# Each column contains a title, tool labels and groups of evidence or tasks.
pipeline = [
 ("Nguồn dữ liệu",["CSV"],[
 ("6 tệp nghiệp vụ","begin_inventory\nend_inventory\npurchase_prices\npurchases\nsales\nvendor_invoice"),
 ("1 tệp đối chiếu","vendor_sales_summary\nChỉ dùng để kiểm tra."),
 ("Chốt lô","Ghi mã lô, kỳ dữ liệu\nvà mã băm từng tệp.")]),
 ("Trích xuất",["Python","pandas"],[
 ("Đọc 7 tệp CSV","Đọc theo khối tối đa\n200.000 dòng để\ngiới hạn bộ nhớ."),
 ("Kiểm tra cấu trúc","So tên, thứ tự và số\ncột với cấu trúc mẫu.\nDừng nếu thiếu tệp\nhoặc sai tiêu đề."),
 ("Truy vết","Giữ tên nguồn, mã lô\nvà số dòng gốc.")]),
 ("Chuẩn hóa",["pandas","SQLite"],[
 ("Kiểu dữ liệu","Chuẩn hóa mã, ngày\nvà số tiền. Phân loại\ncác ô trống."),
 ("Dữ liệu bất thường","Gắn cờ 55 dòng có\nlượng bán dương và\ndoanh thu bằng 0."),
 ("Lưu vào staging.db","Ghi 7 bảng nguồn.\nKiểm tra số dòng\nsau mỗi tệp.")]),
 ("Đối soát",["SQLite"],[
 ("Danh mục","Tra hàng theo Brand.\nHợp nhất 132 nhà\ncung cấp theo mã."),
 ("Đơn và hóa đơn","So nhà cung cấp,\nlượng và thành tiền.\nTách 54 đơn có nhiều\nứng viên để xác minh."),
 ("Nhập – xuất – tồn","Kiểm tra số dư theo\ncửa hàng và SKU.")]),
 ("Nạp kho",["DuckDB"],[
 ("5 bảng chiều","Sản phẩm, cửa hàng,\nnhà cung cấp, lịch\nvà mốc kiểm kê."),
 ("4 bảng sự kiện","Bán hàng, nhận hàng,\ntồn kho và đơn mua.\nGiữ cước ở cấp đơn."),
 ("3 bảng kiểm tra","Đối chiếu hóa đơn,\nsố dư tồn và chất\nlượng dữ liệu.")]),
 ("Phát hành",["Power BI"],[
 ("Kiểm tra đầu ra","Đọc lại 12 tệp Parquet.\nSo khóa, số dòng,\ntiền, cước và tồn kho."),
 ("Khi đạt","Power Query đọc trọn\nbộ cùng phiên bản\ncho 4 dashboard."),
 ("Khi có lỗi","Ghi lỗi theo mã lô.\nGiữ bản đã duyệt,\nsửa và chạy lại.")])]
architecture = [
 ("Nguồn dữ liệu",["CSV"],[
 ("6 tệp nghiệp vụ","Tồn đầu và cuối kỳ\nDanh mục giá\nNhập hàng\nBán hàng\nHóa đơn nhà cung cấp"),
 ("1 tệp đối chiếu","vendor_sales_summary\nchỉ dùng để so KPI."),
 ("Quy mô nguồn","15.657.351 bản ghi")]),
 ("Vùng trung gian",["Python","pandas","SQLite"],[
 ("Trích xuất","Đọc CSV theo khối.\nKiểm tra cấu trúc và\ngiữ dữ liệu gốc."),
 ("staging.db","7 bảng nguồn kèm mã lô,\nsố dòng và cờ chất lượng."),
 ("analytics.db","Hợp nhất danh mục,\nghép đơn với hóa đơn\nvà đối soát tồn kho.")]),
 ("Kho dữ liệu",["DuckDB"],[
 ("5 bảng chiều","Sản phẩm, cửa hàng,\nnhà cung cấp, lịch và\nmốc kiểm kê."),
 ("4 bảng sự kiện","Bán hàng, nhận hàng,\ntồn kho và đơn mua."),
 ("3 bảng kiểm tra","Hóa đơn, tồn kho và\nchất lượng dữ liệu.")]),
 ("Chủ đề phân tích",["Parquet"],[
 ("01   Thu mua","Giá trị nhập, thời gian\ngiao hàng theo NCC."),
 ("02   Cước và công nợ","Cước theo đơn, thời gian\nthanh toán hóa đơn."),
 ("03   Tồn kho","Số dư hai kỳ kiểm kê\nvà vòng quay tồn kho."),
 ("04   Bán hàng","Doanh thu, sản lượng\nvà biên lợi nhuận.")]),
 ("Báo cáo BI",["Power BI"],[
 ("Power Query","Đọc 12 tệp Parquet\ncùng phiên bản đã duyệt."),
 ("Mô hình Power BI","Liên kết các bảng qua\nchiều dùng chung.\nTính KPI bằng DAX."),
 ("4 dashboard","D1   Thu mua và NCC\nD2   Cước và công nợ\nD3   Quản trị tồn kho\nD4   Sức bán và lợi nhuận")])]

def tint(c, amount):
    return tuple(1-(1-x)*amount for x in to_rgb(c))

def box(x,y,w,h,bg,stroke="none",r=16,lw=1.45,dashed=False):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",
                 facecolor=bg,edgecolor=stroke,linewidth=lw,
                 linestyle=(0,(2.5,2.5)) if dashed else "-"))

def text(x,y,s,px,color=ink,bold=False,center=False,limit=1000):
    t=ax.text(x,y,s,fontsize=px*.6,color=color,weight="bold" if bold else "normal",
              va="center",ha="center" if center else "left")
    while t.get_window_extent().width*1920/fig.bbox.width>limit:
        t.set_fontsize(t.get_fontsize()-.15)

def icon(x,y,name,c):
    if name=="DuckDB":
        ax.add_patch(Circle((x,y),24,color="#111111"))
        ax.add_patch(Circle((x-6,y),10,color="#ffef00"))
        box(x+6,y-4,12,8,"#ffef00",r=3)
    elif name=="Power BI":
        for j,color in enumerate(["#F9DC61","#EDB815","#CE9000"]):
            box(x-21+14*j,y-1-10*j,15,23+10*j,color,r=2)
    elif name=="Parquet":
        for j in range(3):
            for k in range(3):
                box(x-23+16*j,y-21+15*k,14,13,tint(c,.45+.25*j),r=2)
    else:
        ax.imshow(
            plt.imread(ROOT/"icons"/(name+".png")),extent=(x-25,x+25,y+25,y-25),aspect="auto",zorder=3)
    text(x,y+49,name,18,c,True,True)

def render(data,filename,light=False):
    global fig,ax
    fig=plt.figure(figsize=(16,9),facecolor="white")
    ax=fig.add_axes([0,0,1,1],xlim=(0,1920),ylim=(1080,0))
    ax.axis("off")
    gap=48 if light else 32
    w=(1872-gap*(len(data)-1))/len(data)
    end=1054 if light else 946
    for i,(title,tools,groups) in enumerate(data):
        x=24+(w+gap)*i
        c=palette[i]
        head=tint(c,.14) if light else c
        box(x,24,w,end-24,"white" if light else tint(c,.07),c,20)
        box(x,24,w,98,head,r=20)
        ax.add_patch(Rectangle((x,73),w,49,facecolor=head))
        if light: box(x,24,w,end-24,"none",c,20)
        ax.add_patch(Circle((x+39,73),21,fc="white",ec=c,lw=1.4))
        text(x+39,73,str(i+1),23,c,True,True)
        text(x+73,73,title,27 if light else 25,ink if light else "white",True,limit=w-85)
        y=141
        counts=[len(body.splitlines()) for _,body in groups]
        free=end-147-y-(len(groups)-1)*16
        step=(free-67*len(groups))/sum(counts)
        for (label,body),count in zip(groups,counts):
            height=67+step*count
            box(x+14,y,w-28,height,tint(c,.031) if light else "white",tint(c,.53),14,1,True)
            text(x+29,y+33,label,23 if light else 21,c,True,limit=w-58)
            for k,line in enumerate(body.splitlines()):
                spacing = min(step, 39 if light else 36)
                text(x+29,y+56+step*count/2+spacing*(k-(count-1)/2),line,22 if light else 20,limit=w-56)
            y+=height+16
        if not light: box(x+14,end-126,w-28,108,"white")
        for j,name in enumerate(tools):
            icon(x+16+(j+.5)*(w-32)/len(tools),end-88,name,c)
        if i<len(data)-1:
            ax.add_patch(FancyArrowPatch((x+w+2,end/2),(x+w+gap-2,end/2),
                         arrowstyle="-|>",mutation_scale=16,lw=2.1,color="#476281"))
    if not light:
        box(24,970,1872,86,"white",ink,18)
        for i,label in enumerate(["Chốt lô","Đọc CSV","Làm sạch","Ghép nguồn","Dựng kho","Phát hành"]):
            text(180+312*i,1013,label,25,ink,True,True)
            if i<5:text(336+312*i,1010,"→",35,palette[1],True,True)
    for ext in ("png","pdf","svg"):
        fig.savefig(ROOT/f"{filename}.{ext}",dpi=300)
    plt.close(fig)

if __name__=="__main__":
    render(pipeline,"Quy_trinh_ETL")
    render(architecture,"Kien_truc_ETL",True)
