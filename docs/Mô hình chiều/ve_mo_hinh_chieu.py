"""Render the Kimball v0.2 proposal and the SQLite OLAP views. Matplotlib >= 3.6."""
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
from matplotlib.backends.backend_pdf import PdfPages

OUT = Path(__file__).resolve().parent
mpl.rcParams.update({"font.family":"DejaVu Sans", "pdf.fonttype":42,
                     "svg.fonttype":"none", "svg.hashsalt":"kimball-2024"})
INK, BLUE, TEAL, MUTED = "#102943","#17558F","#00685E","#455F76"
BORDER, PALE, MINT = "#BED3E6","#EDF5FC","#E4F4EF"
# D = calendar, P = product, S = store, V = vendor, A = inventory snapshot, O = PO
PROPOSED = dict(D=("dim_lich","lich_key"),P=("dim_san_pham","san_pham_key"),
    S=("dim_cua_hang","cua_hang_key"),V=("dim_ncc","ncc_key"),A=("dim_anh_ton","anh_ton_key"))
ACTUAL = dict(D=("dim_date","date_key"),P=("dim_brand_product","product_key"),
    S=("dim_store","store_key"),V=("dim_vendor","vendor_key"),O=("dim_po_header","po_key"))
# Heading, table, one row, measures, date roles, related dimensions
PLAN = [
 ("Bán hàng","fact_ban_hang","Một dòng bán tại quầy","Lượng bán · Doanh thu · Thuế","Ngày bán","DSPV"),
 ("Nhận hàng","fact_nhan_hang","Một dòng nhận hàng của PO","Lượng nhận · Tiền nhận","Ngày nhận, đặt, lập hóa đơn và trả tiền","DSPV"),
 ("Tồn kho","fact_ton_kho","Cửa hàng × SKU × ngày chốt","Lượng tồn · Giá trị theo giá bán","Ngày đầu kỳ hoặc cuối kỳ","DSPA"),
 ("Đơn mua","fact_don_mua","Nhà cung cấp × số PO","Tiền đơn · Cước đã ghép","Đặt, nhận đầu và cuối, lập hóa đơn, trả tiền","DV")]
LIVE = [
 ("Bán hàng","fact_sales_daily","Một dòng bán tại quầy","units_sold · sales_cent · tax_cent","Ngày bán","DSPV"),
 ("Nhận hàng","fact_purchase_receipt","Một dòng nhận hàng của PO","units_received · purchase_cent","Ngày đặt và ngày nhận","DSPVO"),
 ("Tồn kho","fact_inventory_snapshot","Cửa hàng × SKU × mốc tồn","on_hand","Ngày đầu kỳ hoặc cuối kỳ","DSPV"),
 ("Hóa đơn phải trả","fact_ap_invoice","Một hóa đơn nguồn","invoice_cent · freight_cent","Ngày đặt, lập hóa đơn và trả tiền","DVO")]

def render(plan):
    dims, facts = (PROPOSED, PLAN) if plan else (ACTUAL, LIVE)
    fig=plt.figure(figsize=(16,9),dpi=112.5)
    ax=fig.add_axes([0,0,1,1],xlim=(0,1800),ylim=(1012.5,0))
    ax.axis("off")
    def text(x,y,s,size=20,c=INK,bold=False,center=False,limit=None):
        t=ax.text(x,y,s,fontsize=size*.64,color=c,weight="bold" if bold else "normal",
                  ha="center" if center else "left",va="center",parse_math=False)
        if limit:
            width=t.get_window_extent(fig.canvas.get_renderer()).width
            if width>limit:
                t.set_fontsize(size*.64*limit/width)
                assert t.get_fontsize()>10, s
    def box(x,y,w,h,fc,ec="none",r=8):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",
                     facecolor=fc,edgecolor=ec,lw=1,zorder=0))
    def line(x,y,xe,ye):
        ax.plot([x,xe],[y,ye],color=BORDER,lw=1)
    text(46,40,"KHO DỮ LIỆU    /    QUẢN TRỊ TỒN KHO    /    2024",19,BLUE,True)
    text(1355,40,"THIẾT KẾ v0.2   ·   CHỜ DUYỆT" if plan else "HIỆN TRẠNG   ·   SQLITE",20,
         "#924B08" if plan else TEAL,True)
    text(44,101,"Mô hình chiều dùng chung",48,INK,True)
    text(874,96,"5 bảng chiều",22,BLUE,True)
    text(1058,96,"1  ───→  N",22,MUTED,True)
    text(1220,96,"4 bảng sự kiện" if plan else "4 Fact dạng view tạm",22,TEAL,True)
    text(46,154,"Các ô cùng tên biểu diễn một chiều dùng chung. Mũi tên chỉ chiều lọc từ khóa chính của chiều đến khóa ngoại của Fact.",22,MUTED)
    line(46,191,1754,191)
    line(900,210,900,800)
    line(46,496,1754,496)
    for idx,(label,name,grain,measures,dates,keys) in enumerate(facts):
        x=46+idx%2*878
        y=212+idx//2*308
        text(x,y+15,f"0{idx+1}    {label}",26,INK,True)
        text(x+351,y+15,"Lịch   /   "+dates,19,MUTED,limit=476)
        cy=y+149
        box(x+251,cy-81,328,162,MINT,"#7CB4A9")
        box(x+251,cy-81,328,53,TEAL)
        ax.add_patch(Rectangle((x+251,cy-38),328,10,color=TEAL,zorder=1))
        text(x+415,cy-54,name,22,"white",True,True,308)
        text(x+415,cy+5,grain,19,INK,True,True,306)
        line(x+267,cy+29,x+563,cy+29)
        text(x+415,cy+54,measures,18,TEAL,False,True,310)
        left=keys[:2] if len(keys)>=4 else keys[:1]
        right=keys[len(left):]
        for side,group in enumerate((left,right)):
            offset={1:[0],2:[-52,52],3:[-70,0,70]}[len(group)]
            for k,dy in zip(group,offset):
                title,pk=dims[k]
                dx=x+(629 if side else 0)
                h=64 if len(group)==3 else 76
                box(dx,cy+dy-h/2,201,h,PALE,BORDER)
                text(dx+100.5,cy+dy-13,title,19,BLUE,True,True,186)
                text(dx+100.5,cy+dy+14,pk,18,MUTED,False,True,186)
                inp=x+(629 if side else 201)
                end=x+(579 if side else 251)
                ax.add_patch(FancyArrowPatch((inp,cy+dy),(end,cy+dy),arrowstyle="-|>",
                    mutation_scale=14,color=MUTED,lw=1.4,shrinkA=1,shrinkB=1))
        if idx==2:
            note="Chỉ cộng tồn trong cùng một mốc. Không có chiều nhà cung cấp." if plan else "catalog_vendor_key lấy nhà cung cấp từ danh mục sản phẩm."
        elif idx==3:
            note="Số PO nằm trên Fact. Cước chỉ gồm phần ghép được với hóa đơn." if plan else "po_key = −1 giữ 1.139 hóa đơn chờ xác minh trong tổng cước."
        elif idx==1:
            note="Giữ số PO trên từng dòng nhận. Không phân bổ cước hóa đơn cho SKU." if plan else "Hai khóa ngày cùng tra dim_date theo vai trò đặt và nhận."
        else:
            note="Nhà cung cấp lấy từ giao dịch bán. Giữ nguyên từng dòng nguồn."
        text(x,y+266,note,18,MUTED,limit=825)
    box(0,824,1800,189,INK,r=0)
    if plan:
        rows=[("audit_hoa_don","Một dòng hóa đơn","Lịch và nhà cung cấp. Tính tổng cước tại đây, kể cả hóa đơn chưa ghép."),
              ("audit_ton","Cửa hàng × sản phẩm","Đối chiếu tồn đầu, nhận, bán và tồn cuối theo từng cặp."),
              ("audit_dq","Quy tắc × phạm vi","Theo dõi lỗi và trạng thái kiểm tra. Bảng độc lập với các chiều.")]
    else:
        rows=[("Vai trò ngày","Khóa ngoại → date_key","Bán dùng sales_date_key, tồn dùng snapshot_date_key, nhận dùng order_date_key và receipt_date_key."),
              ("Hóa đơn","5.543 dòng","Ngày đặt, lập và trả dùng order_date_key, invoice_date_key và pay_date_key. Cước tính một lần."),
              ("Đối soát tồn","Toàn chuỗi năm 2024","4.219.275 chai đầu kỳ   +   33.584.377 nhập   −   32.917.876 bán   =   4.885.776 chai cuối kỳ.")]
    for j,(a,b,c) in enumerate(rows):
        y=864+54*j
        text(46,y,a,21,"#92E6D5",True)
        text(300,y,b,20,"white",True,limit=284)
        text(620,y,c,20,"white",limit=1124)
    return fig

if __name__=="__main__":
    with PdfPages(OUT/"mo-hinh-chieu.pdf") as pdf:
        for plan in (True,False):
            fig=render(plan)
            pdf.savefig(fig)
            path="mo-hinh-de-xuat" if plan else "mo-hinh-hien-trang"
            for ext in ("svg","png","pdf"):
                fig.savefig(OUT/f"{path}.{ext}",dpi=300)
            plt.close(fig)
