# Hướng dẫn xác định Dimension cho kho dữ liệu bán lẻ đồ uống

**Mục tiêu** là trả lời được mỗi chỉ số có thể phân tích theo những chiều nào, một dòng của từng chiều đại diện cho đối tượng gì và dùng khóa nào để nối đúng. Kết quả của bước này là ma trận chiều, đặc tả năm chiều và bằng chứng kiểm tra khóa trước khi viết ETL nạp kho.

Hướng dẫn theo [báo cáo khảo sát Phần I](../../Data/Interim/Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf) (trang PDF 15, 17–21, 35, 37–38) và kết quả thực tế trong `vendor-performance-eda/outputs/sqlite_dq/staging.db`. Năm bảng `dim_` đã được tạo trong [dimension.db](../../vendor-performance-eda/outputs/dimension/dimension.db). Các bảng `fact_` là đích thiết kế ở bước tiếp theo.

## Mở kết quả và chạy lại

[Thư mục kết quả](../../vendor-performance-eda/outputs/dimension/) chứa cơ sở dữ liệu, năm CSV cùng tên bảng và [báo cáo kiểm tra](../../vendor-performance-eda/outputs/dimension/validation_report.csv). Các CSV dùng UTF-8 có BOM, ô trống biểu diễn NULL. Dùng SQLite khi cần giữ kiểu dữ liệu. Mở từ thư mục BTL bằng lệnh sau.

```sh
sqlite3 -readonly -header -column vendor-performance-eda/outputs/dimension/dimension.db \
  "SELECT trang_thai,count(*) AS so_po FROM dim_po_header WHERE po_key>0 GROUP BY trang_thai"
```

Để dựng lại, chạy `python3 vendor-performance-eda/sql/dimension/build.py` từ BTL. [Chương trình](../../vendor-performance-eda/sql/dimension/build.py) mở staging ở chế độ chỉ đọc với tên `stg`, chạy [năm script SQL](../../vendor-performance-eda/sql/dimension/) trong cơ sở dữ liệu tạm và thay các tệp kết quả khi mọi kiểm tra đạt. Nếu có bản trước, chương trình kiểm tra thêm năm phép so sánh khóa với bản đó. Khi kiểm tra thất bại, xem dòng FAIL trên Terminal. Báo cáo trên đĩa vẫn thuộc lần thành công trước.

Đây là bản dựng toàn bộ cho dữ liệu 2024 với mốc kiểm tra cố định. Ngoài lịch, khóa số được cấp theo thứ tự mã nghiệp vụ. Giữ lại DB cũ khi chạy lại để phát hiện thay đổi khóa. Khi mở rộng sang kỳ mới cần cơ chế cấp khóa bền vững và cập nhật mốc kiểm tra.

**Tra cứu PO khi nạp fact.** Với nhập hàng dùng `dim_po_header.po = purchases.PONumber`. Với hóa đơn, nối trái theo `ap.po_nhap` và gán −1 khi chưa ghép. Giữ mã hóa đơn gốc trên fact. Khi đếm PO thực, lọc `po_key > 0` để loại dòng kỹ thuật. Không gán −1 cho 1.139 đơn nhập đã có mã thật nhưng chưa ghép được hóa đơn.

## Bước 1. Chuẩn bị bằng chứng từ staging

Mở Terminal tại thư mục `BTL` chứa cả `src` và `vendor-performance-eda`. Chạy lần lượt hai lệnh sau với SQLite CLI.

```sh
sqlite3 -readonly -bail vendor-performance-eda/outputs/sqlite_dq/staging.db < vendor-performance-eda/sql/sqlite_dq/test.sql
sqlite3 -readonly vendor-performance-eda/outputs/sqlite_dq/staging.db < src/Dimension/Kiem_tra_dimension.sql
```

Lệnh đầu kiểm tra 18 mốc DQ. Lệnh sau chạy [năm nhóm truy vấn](Kiem_tra_dimension.sql) để kiểm tra ngày, khóa, ngoại lệ, đối soát PO và độ phủ khi nối. Nhóm cuối đọc hơn 15 triệu dòng. Nếu thiếu view, kiểm tra lại đường dẫn và kết quả DQ01–DQ08. Nếu có mốc lệch, ghi lại phiên bản dữ liệu và tìm nguyên nhân trước khi dùng số liệu bên dưới.

## Bước 2. Từ câu hỏi BI xác định một dòng fact

Với mỗi câu hỏi, gạch dưới đối tượng cần đo, cụm “theo …” và thời điểm ghi nhận. Viết câu “Một dòng biểu diễn …” trước khi chọn chiều. Đây là mức chi tiết (grain) mà các thuộc tính phải tuân theo.

| Nhu cầu | Fact và nguồn | Một dòng biểu diễn | Số dòng nguồn |
|---|---|---|---:|
| D1 – Đã nhận bao nhiêu hàng theo NCC, cửa hàng và SKU? | `fact_purchase_receipt` từ `nhap_sach` | Một PO × cửa hàng × SKU × ngày nhận | 2.372.474 |
| D2 – Cước và thời gian thanh toán theo NCC, đơn hàng? | `fact_ap_invoice` từ `ap` | Một hóa đơn nguồn, định danh bằng `ap.PONumber` trong bộ này | 5.543 |
| D3 – Cửa hàng nào có SKU hết tồn tại kỳ chốt? | `fact_inventory_snapshot` từ `ton_sach` | Một cửa hàng × SKU × ngày chốt | 431.018 |
| D4 – Doanh thu và lượng bán theo thời gian, địa điểm, sản phẩm? | `fact_sales_daily` từ `ban_sach` | Một cửa hàng × SKU × ngày bán | 12.825.363 |

**Ví dụ thực hành với D2.** Một hóa đơn có một khoản cước nhưng PO có thể giao nhiều SKU đến nhiều cửa hàng. Trên hóa đơn xác định được NCC, các ngày chứng từ và mã PO sau đối soát. SKU và cửa hàng không xác định duy nhất. Vì vậy chỉ đưa cước vào fact hóa đơn. Nối hóa đơn xuống từng dòng nhận rồi cộng cước sẽ làm tăng tổng.

## Bước 3. Phân biệt chiều, thuộc tính và số đo

1. Tìm các tiêu chí người dùng muốn lọc, nhóm hoặc đi sâu. Ngày, cửa hàng, sản phẩm, NCC và đầu đơn mua là năm ứng viên.
2. Kiểm tra một mã có xác định được một giá trị mô tả hay không. Ví dụ, tra `city_lookup` theo `Store` để đưa thành phố vào chiều cửa hàng. Dùng `Brand` làm mã SKU dù tên trường dễ gây nhầm với thương hiệu.
3. Giữ số lượng, trị giá nhập, doanh thu, thuế, cước và tồn thực đo ở fact. Giá danh mục là thuộc tính tham chiếu của SKU. Đơn giá giao dịch lấy theo dòng nghiệp vụ.
4. Chỉ tách đầu đơn thành chiều khi cần dùng chung mã PO, trạng thái ghép và thông tin duyệt giữa nhập hàng và AP. Giữ mã hóa đơn gốc trên fact AP để truy vết ngay cả khi chưa ghép được.

**Quyết định về phạm vi.** [Slide 16–17 hiện có](Noi_dung_slide.md) mô tả lớp Power BI với chiều Ảnh tồn. Ở kho dữ liệu, hướng dẫn chọn `dim_po_header` theo khảo sát. Giữ `moc` (DAU/CUOI) trên bản ghi tồn và dùng ngày chốt để nối lịch. Khi xuất Power BI có thể tách hai giá trị này thành `dim_anh_ton`. Hai chiều có mục đích và khóa khác nhau. Xem thêm [đối chiếu kiến trúc, mục 3](../../vendor-performance-eda/docs/Data_Warehouse/dong-bo-voi-khao-sat.md).

## Bước 4. Lập ma trận fact – dimension

Điền tên trường tra cứu vào mỗi ô có quan hệ. Dấu — nghĩa là nguồn chưa đủ căn cứ gán chiều ở mức chi tiết đó. Mỗi vai trò ngày dùng một khóa ngoại riêng cùng trỏ tới một lịch.

| Fact | dim_date | dim_store | dim_brand_product | dim_vendor | dim_po_header |
|---|---|---|---|---|---|
| Nhận hàng | PODate, ReceivingDate | Store | Brand | VendorNumber trên dòng nhận | PONumber |
| Hóa đơn AP | PODate, InvoiceDate, PayDate | — | — | VendorNumber trên hóa đơn | po_nhap sau đối soát |
| Tồn kho | ngay | Store | Brand | Suy từ danh mục nếu cần | — |
| Bán hàng | SalesDate | Store | Brand | VendorNo đã đổi thành VendorNumber | — |

Khi đối chiếu nhập – bán – tồn, tổng hợp riêng từng fact theo `Store × Brand` trong cùng kỳ rồi mới nối các kết quả. Tồn đầu và cuối là hai số dư riêng. Một SKU thiếu bản ghi ở kỳ chốt chưa đủ căn cứ để kết luận hết hàng. Chỉ đánh dấu hết tồn khi có dòng với `so_du = 0`.

## Bước 5. Đặc tả và kiểm tra từng chiều

Khóa nghiệp vụ (BK) là giá trị dùng để tra từ nguồn. Khóa chính (PK) đề xuất cho kho là khóa số do ETL quản lý, riêng ngày dùng số dạng YYYYMMDD. Đặt ràng buộc duy nhất trên từng BK. Số dòng sau đây chưa tính dòng kỹ thuật.

| Chiều | Một dòng và BK | PK đề xuất | Số dòng | Tên tương ứng ở lớp BI |
|---|---|---|---:|---|
| dim_date | Một ngày lịch, ngày ISO | date_key | 456 | dim_lich |
| dim_store | Một cửa hàng, Store | store_key | 80 | dim_cua_hang |
| dim_brand_product | Một SKU, Brand | product_key | 12.261 | dim_san_pham |
| dim_vendor | Một NCC, ma | vendor_key | 132 | dim_ncc |
| dim_po_header | Một đơn nhập, don.po | po_key | 5.543 | Cần bổ sung nếu đưa đầu đơn lên BI |

### 5.1. Lịch

- Đọc nhóm 1 của SQL. Đơn sớm nhất đặt ngày 20/12/2023, khoản trả muộn nhất ngày 19/02/2025. Làm tròn ra hai tháng đầy đủ để khớp lịch hiện có.
- Sinh liên tục từ 01/12/2023 đến 28/02/2025 bằng truy vấn đệ quy ở nhóm 2. Với ngày ISO `d`, tạo khóa bằng `CAST(strftime('%Y%m%d',d) AS INTEGER)`. Bổ sung năm, quý, tháng, năm-tháng và ngày trong tháng. Phân cấp năm → quý → tháng → ngày.
- Ví dụ, lọc giá trị hàng nhận năm 2024 bằng ngày nhận. Lọc dòng tiền chi năm 2024 bằng ngày trả. Hai phép lọc có thể cho tập PO khác nhau. Khi nạp kỳ mới phải mở rộng lịch nếu biên ngày vượt phạm vi.

### 5.2. Cửa hàng

- Lấy `cua_hang` làm danh sách gốc, nối trái `city_lookup` theo Store như nhóm 3. Giữ `city`, `ban_dau`, `ban_cuoi`, `so_sanh_nam`. Phân cấp thành phố → cửa hàng.
- Kiểm tra CH 46 có thành phố TYWARDREATH sau khi DQ01 bổ sung 1.284 dòng. Dùng Store để tra chiều vì InventoryId chứa cả thành phố và SKU.
- Giữ đủ 80 cửa hàng cho tổng chuỗi. Chỉ lọc `so_sanh_nam = 1` khi cần 78 cửa hàng đủ kỳ. CH 46 bán lần cuối 28/07, CH 81 bán lần đầu 30/08. Đây là các ngày quan sát được từ giao dịch.

### 5.3. Sản phẩm

- Lấy `san_pham` và bổ sung phân loại từ bảng giá vì view hiện tại chưa đưa ra trường này.

```sql
SELECT s.Brand, s.ten, s.quy_cach, s.dung_tich, p.Classification,
       s.gia_ban, s.gia_mua, s.VendorNumber AS ncc_danh_muc, s.can_xac_minh
FROM san_pham s JOIN purchase_prices p USING (Brand)
WHERE s.Brand = 4202;
```

- Bỏ điều kiện cuối khi lập danh sách đầy đủ. Phân cấp nhóm hàng → SKU. Giữ SKU 4202 với giá mua 11,19 USD, giá bán tham chiếu NULL và cờ xác minh. Không tự điền giá bán bằng giá mua.
- Tra SKU bằng Brand. Thêm NCC vào khóa tra SKU sẽ làm mất 39.933 dòng bán và 5.880 dòng nhập có NCC khác danh mục.

### 5.4. Nhà cung cấp

- Dùng `ncc.ma` làm BK, `hien_thi` làm nhãn và `so_ten` làm cờ kiểm tra khi lớn hơn 1. DQ05 đã hợp mã từ bảng giá, hóa đơn, nhập và bán. Tra các tên gốc trong `ten_ncc` với mã 1587 và 2000. Mỗi mã chỉ tạo một thành viên.
- Bán, nhận và AP giữ NCC giao dịch. Nếu phân tích tồn theo NCC, ghi rõ “NCC theo danh mục” vì ảnh tồn không cho biết lô hàng thuộc NCC nào.
- Có 132 mã thật. Lớp BI có 133 dòng khi thêm mã −1 cho NCC chưa xác định. Không dùng số dòng chiều để đếm NCC có doanh thu. Tính hạng và nhóm ABC tại lớp phân tích theo kỳ đã chọn.

### 5.5. Đầu đơn mua

Lấy danh sách từ `don` để giữ đủ PO nhập. Kiểm tra kết quả nối bằng truy vấn sau. Cột `po_ap` chỉ có giá trị khi có bằng chứng ghép.

```sql
SELECT d.po, d.ncc, d.ngay, a.PONumber AS po_ap,
       coalesce(a.trang_thai, 'CHO_XAC_MINH') AS trang_thai,
       a.co_ten_duyet
FROM don d LEFT JOIN ap a ON a.po_nhap = d.po
WHERE d.po = 12311;
```

- Bỏ điều kiện cuối để lấy toàn bộ đầu đơn. Giữ ngày đặt, mã NCC nguồn, trạng thái ghép và cờ có tên duyệt. Cờ bằng 0 chỉ cho biết thiếu tên. NULL sau nối nghĩa là chưa có hóa đơn được ghép. Nếu cần phân nhóm quy mô đơn, xác nhận ngưỡng nghiệp vụ trước khi tạo thuộc tính.
- Nhóm 4 cho 4.207 ghép trực tiếp và 197 ghép bổ sung. Với 1.139 hóa đơn chờ xác minh, giữ mã gốc, trạng thái và cước trên fact AP. Đề xuất dùng `po_key = -1` cho các dòng này, tương ứng một dòng kỹ thuật trong chiều, tổng cộng 5.544 dòng nếu áp dụng. Khi đối soát xong chỉ cập nhật liên kết và trạng thái, tránh nạp lặp hóa đơn.
- **Ví dụ kiểm tra**. Hóa đơn 12342 đang có `po_nhap` NULL và PO nhập 12311 chưa có hóa đơn khớp trong staging. Không ép ghép theo ví dụ thuyết trình hoặc theo hai mã gốc trùng số. Quy tắc hiện hành nằm trong [DQ03](../../vendor-performance-eda/sql/sqlite_dq/03.sql).

## Bước 6. Chốt quy tắc cập nhật và nghiệm thu

Với bộ dữ liệu hiện tại, đề xuất giữ lịch cố định và chỉ nối thêm ngày mới. Cửa hàng, sản phẩm, NCC dùng SCD loại 1, cập nhật thuộc tính trên cùng một mã và giữ nguyên khóa kho. Đầu đơn cập nhật trạng thái khi có kết quả đối soát. Cách này không tái hiện được tên cũ tại ngày giao dịch. Nếu cần lịch sử, phải có nguồn thời điểm thay đổi và thiết kế phiên bản có ngày hiệu lực trước khi nạp.

| Phép kiểm | Điều kiện đạt | Nếu lệch |
|---|---|---|
| Khóa ứng viên, nhóm 2 | Số dòng bằng số mã phân biệt, thiếu 0 ở cả năm chiều | Tách mã rỗng hoặc trùng để rà soát trước khi sinh khóa |
| Độ phủ, nhóm 5 | Số dòng sau nối bằng bước 2, mọi cột mất khóa bằng 0 | Kiểm tra chuẩn hóa mã, khóa trùng và cách chọn NCC |
| Đối soát, nhóm 4 | 5.543 PO sau nối, 4.404 đã ghép và 1.139 chờ ở mỗi phía | Kiểm tra quan hệ một-một trong ghep và điều kiện nối |
| Bảo toàn cước | 5.543 hóa đơn, 164.047.469 cent, gồm 39.010.490 cent đang chờ | Kiểm tra hóa đơn bị loại hoặc bị nhân dòng. Cô lập vendor_sales_summary |
| Sau khi nạp kho | Mỗi khóa ngoại tra được đúng một dòng chiều, kể cả dòng kỹ thuật. Số dòng và tổng cước vẫn đúng | So sánh theo mã nguồn trước và sau tra khóa, kiểm tra từng vai trò ngày |

**Bàn giao sang bước thiết kế OLAP.** Dùng ma trận ở bước 4 để vẽ quan hệ từ chiều tới fact, bảng ở bước 5 để lập DDL và các mốc trên để nghiệm thu ETL. Các phép kiểm staging xác nhận nguồn và khóa ứng viên. Kiểm tra khóa ngoại trong kho chỉ thực hiện được sau khi tạo và nạp bảng đích.
