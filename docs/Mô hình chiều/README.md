[Mục lục tài liệu](../README.md) · [Thiết kế vật lý](../Thiết%20kế%20vật%20lý/README.md)

# Mô hình chiều · bản 0.2

Tài liệu xác định mức chi tiết (grain) của từng bảng sự kiện, các chiều dùng chung và phạm vi cộng số đo. Thiết kế theo bốn bước Kimball trong nguồn 08, trang 4–5, tương ứng sheet 5 của [checklist](../Checklists/Checklists%20-%20Dashboard%20Kho%20dữ%20liệu.xlsx). Để tra lược đồ đang dùng trong kho, xem [schema.sql](../../src/warehouse/sql/schema.sql).

## Quy trình và mức chi tiết · MC-001–015

| Quy trình | Một dòng đại diện cho | Nguồn và loại bảng |
|---|---|---|
| Bán | Một ghi nhận bán một mặt hàng tại một cửa hàng trong ngày. Bộ 2024 duy nhất theo Store, Brand và SalesDate, kiểm lại từng lô | sales.csv · giao dịch |
| Nhận | Một dòng chi tiết của đơn mua, kể cả khi cùng hàng và ngày nhận | purchases.csv · giao dịch |
| Theo dõi đơn | Một đơn theo cặp VendorNumber và PONumber, cập nhật khi có thêm lần nhận hoặc thanh toán | purchases và kết quả ghép · ảnh chụp tích lũy |
| Tồn | Một cặp Store × Brand tại một mốc đầu hoặc cuối, giữ InventoryId gốc | begin_inventory.csv và end_inventory.csv · ảnh chụp định kỳ |
| Hóa đơn | Một bản ghi hóa đơn, định danh bằng tệp và số dòng vì chưa có mã hóa đơn riêng | vendor_invoice.csv · giao dịch kiểm toán |

**Kết luận phản biện.** Hai ảnh chỉ có bốn fact chính, trong khi MC-010 và MC-038 cần giữ riêng hóa đơn. Bảng hỗ trợ audit_hoa_don đảm nhiệm vai trò FactVendorInvoice, gồm cả hóa đơn chưa ghép. Tổng phí lấy ở đây. fact_don_mua chỉ chứa phần phí đã ghép duy nhất cho đơn. Hai giá trị có phạm vi chồng lấn nên không cộng chung. Dù có cùng 5.543 đơn và 5.543 hóa đơn, chỉ số dòng không chứng minh quan hệ một-một.

## Ma trận quy trình và chiều dùng chung · MC-016–035

### Sơ đồ mô hình chiều theo kiến trúc v0.2

![Bốn Fact chính, năm chiều và ba bảng hỗ trợ trong thiết kế v0.2](mo-hinh-de-xuat.svg)

[PDF thiết kế](mo-hinh-de-xuat.pdf) · [PNG 300 dpi](mo-hinh-de-xuat.png) · [Sơ đồ tham chiếu ban đầu](../assets/sao.svg) · [PDF so sánh hai phiên bản](mo-hinh-chieu.pdf)

Theo [quyết định A1 và A4](../Kiến%20trúc%20dữ%20liệu/README.md), mỗi quy trình có một mức chi tiết riêng. Các hình sao lặp lại tên chiều để tránh đường nối giao nhau. Trong mô hình chỉ có một bảng cho mỗi tên chiều. Một đường nối tới lịch đại diện cho các vai trò ngày ghi trên cùng hình sao. Các mũi tên biểu diễn quan hệ lọc logic 1 → N.

### Ma trận bus của thiết kế v0.2

![Ma trận bus](../assets/bus.svg)

| Bảng | Lịch chính | Sản phẩm | Cửa hàng | NCC | Ảnh tồn | Số đo tiêu biểu |
|---|---|---|---|---|---|---|
| fact_ban_hang | SalesDate | Có | Có | VendorNo | — | Lượng, tiền bán, thuế |
| fact_nhan_hang | ReceivingDate | Có | Có | VendorNumber | — | Lượng và tiền nhận |
| fact_don_mua | PODate | — | — | VendorNumber | — | Tiền đơn, phí đã ghép, ngày đến lần nhận cuối |
| fact_ton_kho | startDate hoặc endDate | Có | Có | — | Đầu hoặc cuối | Tồn và giá trị ước tính |
| audit_hoa_don | InvoiceDate | — | — | VendorNumber | — | Tiền hàng, cước, lượng |

Dấu gạch biểu thị chiều không áp dụng. Một đơn có thể tới nhiều cửa hàng. Khi phân tích theo cửa hàng hoặc mặt hàng chỉ dùng dòng nhận. PONumber là chiều suy biến, tức số đơn giữ trực tiếp trên bảng sự kiện và luôn tra cùng NCC. InventoryId giữ nguyên để truy vết biến động địa danh, tránh suy diễn từ chuỗi. Dùng Store và Brand để nối hai mốc, tách riêng cờ thay đổi InventoryId. Trước khi áp dụng cho kỳ mới, kiểm duy nhất mỗi cặp tại mốc, chặn khi trùng hoặc có dấu hiệu tái sử dụng mã.

| Chiều | Thuộc tính, phân cấp và xử lý thay đổi |
|---|---|
| dim_lich | Năm → quý → tháng → ngày. Nhãn tháng xếp theo số tháng, nhãn tháng xuyên năm xếp theo năm-tháng. Tuần ISO đi với năm ISO. Cờ lễ để trống khi chưa xác định lịch áp dụng |
| dim_cua_hang | Thành phố → cửa hàng. Store cố định, City sửa chính tả theo SCD 1 (ghi đè sau xác minh). Nếu chuyển địa điểm thật, cần lịch hiệu lực trước khi tách phiên bản |
| dim_san_pham | Phân loại → sản phẩm → quy cách. Brand cố định. Description, Size, Volume, Classification và số đơn vị/lốc sửa theo SCD 1. Chưa giải mã thì hiển thị mã phân loại kèm nhãn chưa rõ |
| dim_ncc | Mã cố định, tên đã cắt khoảng trắng theo SCD 1. Nếu tên xung đột thì hiển thị mã chờ duyệt |
| dim_anh_ton | Hai vai trò đầu và cuối, nhãn và thứ tự cố định. Ngày thực nằm ở chiều lịch |

Mã cố định theo SCD 0 (không đổi). Cờ về thời gian nằm ở lịch, cờ đối soát ở bảng hỗ trợ. Chưa cần chiều cờ hỗn hợp hoặc chiều kiểm toán riêng. Giá thay đổi nhanh nằm trên từng giao dịch. Phân loại nằm trong sản phẩm để tránh nối thêm bảng. Với mặt hàng nhiều NCC, dùng NCC thực ghi trên từng dòng. Chỉ cần bảng cầu nối khi có yêu cầu phân bổ kèm trọng số xác nhận. Chưa có lịch hiệu lực phân phối để thiết kế bảng sự kiện không số đo cho các mặt hàng được bán tại cửa hàng nhưng chưa phát sinh bán.

## Số đo và truy nguyên · MC-036–048, 097–099

| Bảng | Cột nguồn và cách tính | Tính cộng được |
|---|---|---|
| Bán | SalesQuantity theo đơn vị hàng, SalesDollars và ExciseTax theo tiền, SalesPrice theo tiền/đơn vị | Cộng lượng, tiền và thuế. Đơn giá chung bằng tổng tiền chia tổng lượng dương |
| Nhận | Quantity, Dollars, PurchasePrice trong purchases | Cộng lượng, tiền. Không cộng đơn giá |
| Đơn | Tổng Quantity, Dollars theo NCC và PO. Freight chỉ từ hóa đơn khớp. Ngày nhận cuối trừ PODate | Cộng lượng và tiền giữa các đơn. Bình quân thời gian theo số đơn đủ mốc |
| Hóa đơn | Quantity, Dollars, Freight gốc. Tỷ lệ phí bằng tổng phí chia tổng tiền hàng dương | Cộng từng thành phần. Tính lại tỷ lệ tại mỗi cấp |
| Tồn | onHand, Price và tích của hai cột theo giá bán tại mốc | Lượng và giá trị bán cộng dồn, chỉ cộng trong cùng mốc. Giá không cộng |

Giữ dấu gốc, tách số âm để xác minh trả hàng. Chỉ đảo dấu bán trong phương trình cân đối. Tiền giả định USD và số lượng theo đơn vị hàng. Thiếu quy cách thì không đổi chai. Thiếu số đo trả trống và đếm ngoại lệ, không mặc định số 0. Khóa nghiệp vụ có mặt nhưng chiều đến muộn thì tạo thành viên tạm mang mã thật, bổ sung nhãn khi có dữ liệu. Thiếu hẳn mã thì dùng khóa 0 và ghi lỗi, chặn phát hành nếu thuộc khóa bắt buộc.

## Quan hệ và câu hỏi nghiệm thu · MC-049–056, 087–096, 104

Mỗi chiều lọc một chiều sang phía nhiều. Không nối hai fact. Trong Power BI, đánh dấu lịch ngày liên tục bằng cột ngày thực. Sao chép logic lịch theo vai trò ngày đặt, nhận đầu/cuối, lập hóa đơn và thanh toán khi lọc đồng thời. Ẩn khóa kỹ thuật. Để so bán với nhận, cộng từng bảng riêng theo tháng, cửa hàng và Brand, sau đó so theo chiều chung. Bảng tổng hợp không thay dữ liệu chi tiết.

| Bảng | Câu hỏi thứ nhất | Câu hỏi thứ hai |
|---|---|---|
| Bán | Cửa hàng nào có doanh thu lớn nhất trong tháng? | Thuế ghi nhận theo sản phẩm là bao nhiêu? |
| Nhận | Cửa hàng nhận bao nhiêu hàng từ từng NCC? | Mặt hàng nào có đơn giá nhận cao nhất? |
| Đơn | Bao lâu tới lần nhận cuối quan sát được? | Đơn nào chưa ghép được cước? |
| Hóa đơn | Tổng cước theo NCC là bao nhiêu? | Hóa đơn nào có nhiều ứng viên? |
| Tồn | Tồn cuối của từng cửa hàng là bao nhiêu? | Mã nào thiếu một mốc? |

**Đối chiếu Kimball.** Retail Sales dùng giao dịch chi tiết, ở đây chưa suy ra giỏ hàng vì thiếu mã hóa đơn bán. Inventory phân biệt giao dịch và ảnh chụp, ở đây chỉ có hai mốc. Procurement theo dõi đơn qua nhiều mốc, ở đây lần nhận cuối quan sát chưa chứng minh hoàn tất. Chọn sao để dùng lại chiều phẳng, tránh chuỗi lọc của mô hình bông tuyết. Khi bổ sung trả hàng, thêm dòng vào ma trận theo chứng từ trả, tái dùng lịch, sản phẩm và cửa hàng, xác định dấu trước khi tích hợp. Phản biện kỹ thuật chưa thay cho buổi duyệt với người dùng.

## Phản biện ánh xạ của báo cáo khảo sát

[Báo cáo phần I](../Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf), trang PDF 33–37, trình bày từ chất lượng nguồn đến ánh xạ. Bài 4 của giảng viên, slide 20 và 88, phân tách dữ liệu chi tiết, tổng hợp và lớp khai thác. Vì vậy số cột được giữ ở kho chi tiết và số cột hiển thị cho người dùng có thể khác nhau.

| Nguồn | Đích và xử lý khác biệt |
|---|---|
| purchase_prices · 9 trường | Tra sản phẩm bằng Brand. Giá tham chiếu và NCC theo danh mục nằm ở lớp đối chiếu. Ghép bắt buộc cả Brand và NCC sẽ loại giao dịch đổi NCC |
| sales · 14 và purchases · 16 | Giữ NCC thực tế trên dòng, ẩn tên và quy cách lặp khỏi fact. Khóa ứng viên của nhận là PO, Store, Brand và ReceivingDate theo báo cáo, lưu thêm mã dòng để kiểm tra lô mới |
| begin và end · mỗi tệp 9 | Ghép theo Store × Brand thu được 176.183 cặp đủ mốc, hơn 1.207 cặp so với dùng InventoryId. Giữ mã gốc trong truy vết và Price tại mốc để tính giá trị theo giá bán theo MC-039. Không lấy giá danh mục hiện tại thay cho giá lịch sử |
| vendor_invoice · 10 | Không dùng dim_po_header như chiều mô tả. Theo dõi các mốc đơn trên fact_don_mua và giữ chứng từ gốc ở audit_hoa_don. Cần xác nhận chính sách trước khi gán ý nghĩa cho Approval trống |
| vendor_sales_summary · 18 | Đối chứng độc lập. FreightCost có thể bị lặp khi phân rã theo sản phẩm, loại khỏi phép cộng phí |

Tổng 67 trường tác nghiệp và 18 trường đối chứng khớp tiêu đề tệp. Tỷ lệ 47/67 trong báo cáo phản ánh phương án loại cột gốc của nhóm khảo sát. Không dùng con số đó làm tiêu chí đạt của bản thiết kế có lưu giá tại mốc và dấu vết mã nguồn.

## Phụ lục · Mô hình đã dựng trên SQLite

![Bốn view bán, nhận, tồn và hóa đơn cùng năm chiều trong SQLite](mo-hinh-hien-trang.svg)

[PDF hiện trạng](mo-hinh-hien-trang.pdf) · [PNG 300 dpi](mo-hinh-hien-trang.png) · [Mã vẽ hai sơ đồ](ve_mo_hinh_chieu.py)

[SQL dựng mô hình](../Data%20model%20OLAP/Mo_hinh.sql) tạo bốn view tạm từ dữ liệu đã xử lý và [năm chiều](../../sql/dimension/build.py). Sơ đồ thể hiện khóa tra cứu trong bài thực hành SQLite. Các cột tiền có hậu tố `_cent` lưu số cent nguyên. Báo cáo bàn giao dùng mô hình riêng theo [hướng dẫn Power BI](../../dashboard/README.md).

| Fact trong SQLite | Vai trò của dim_date | dim_brand_product | dim_store | dim_vendor | dim_po_header |
|---|---|---|---|---|---|
| fact_sales_daily | sales_date_key | product_key | store_key | vendor_key | — |
| fact_purchase_receipt | order_date_key, receipt_date_key | product_key | store_key | vendor_key | po_key |
| fact_inventory_snapshot | snapshot_date_key | product_key | store_key | catalog_vendor_key | — |
| fact_ap_invoice | order_date_key, invoice_date_key, pay_date_key | — | — | vendor_key | po_key |

**Đơn mua và cước.** SQLite đưa đầu đơn vào chiều dùng chung cho nhận hàng và hóa đơn. Mỗi dòng hóa đơn giữ mã PO gốc. Thành viên kỹ thuật `po_key = -1` giữ đủ cước của 1.139 hóa đơn chờ xác minh. Loại thành viên này khi đếm đơn mua thực. Tính tổng cước từ Fact hóa đơn để tránh nhân bản theo số dòng nhận. Xem [kết quả đối soát](../Data%20model%20OLAP/Ket_qua_kiem_tra.txt).

**Tồn kho.** Mốc đầu và cuối nằm trên Fact tồn. Nhà cung cấp suy từ danh mục sản phẩm chỉ phục vụ phân tích theo danh mục. Khi so sánh bán, nhận và tồn, tổng hợp riêng theo cửa hàng, sản phẩm và kỳ phù hợp. Chỉ cộng tồn trong một mốc.

**Xuất lại hình.** Chạy `python3 ve_mo_hinh_chieu.py` với Matplotlib trong thư mục này. Nhãn và số liệu trong mã vẽ dùng bộ 2024. Khi thay đổi lược đồ, đối chiếu lại ma trận bus trước khi xuất.
