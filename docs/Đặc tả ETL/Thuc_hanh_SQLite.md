# Thực hành SQLite trên macOS với DQ01–DQ08

## 1. Mở Terminal trong VS Code

Chọn **Terminal → New Terminal**. Từ thư mục BTL, chạy từng dòng sau. Nếu đã ở vendor-performance-eda thì bỏ dòng cd.

```bash
cd vendor-performance-eda
pwd
sqlite3 --version
sqlite3 :memory: "SELECT 2+3;"
```

Máy hiện có /usr/bin/sqlite3 phiên bản 3.54.0. Kết quả phép thử là 5. Nếu máy khác thiếu SQLite và có Homebrew, cài bằng các lệnh sau. Dòng export có tác dụng trong phiên Terminal hiện tại.

```bash
brew install sqlite
export PATH="$(brew --prefix sqlite)/bin:$PATH"
sqlite3 --version
```

## 2. Nạp dữ liệu một lần

Máy hiện tại đã có outputs/sqlite_dq/staging.db. **Đi thẳng đến mục 3**. Khi dựng từ đầu trên máy khác, kiểm tra đủ bảy CSV trong data/raw, gồm cả sales.csv. Các liên kết tới Data/raw phải còn hiệu lực.

```bash
ls -lhL data/raw/
bash sql/sqlite_dq/nap.sh
bash sql/sqlite_dq/chay.sh
```

[nap.sh](../../sql/sqlite_dq/nap.sh) gọi [00.sql](../../sql/sqlite_dq/00.sql) bằng SQLite CLI. Lệnh .import lấy hàng đầu làm tên cột, lưu dữ liệu dạng TEXT. [check.sql](../../sql/sqlite_dq/check.sql) so số dòng từng bảng với mốc 2024 trước khi chuyển sang staging.db. Nếu đã tồn tại, script dừng để bảo vệ bản cũ. Khi cần nạp lại, đóng phiên SQLite và đổi tên bản cũ trước. Không đưa tệp DB chứa tên người duyệt lên Git.

[chay.sh](../../sql/sqlite_dq/chay.sh) chạy lần lượt 01–08 và test. Có thể chỉ định từng số như bên dưới. Các bước tạo lại bảng dẫn xuất hoặc view trong giao dịch riêng. Sau khi sửa quy tắc, chạy lại toàn bộ để cập nhật cả bảng phụ thuộc. Nếu một bước lỗi, dừng dùng kết quả đến khi chạy lại thành công.

## 3. Xem dữ liệu đã nạp

Trong Terminal chạy lệnh sau để mở ở chế độ chỉ đọc.

```bash
sqlite3 -readonly -header -column outputs/sqlite_dq/staging.db
```

Khi thấy dấu nhắc sqlite>, chạy các lệnh sau. Lệnh bắt đầu bằng dấu chấm viết trên dòng riêng. Câu SQL kết thúc bằng dấu chấm phẩy. Nếu thấy dấu nhắc ...> thì kiểm tra dấu kết thúc.

```sql
.tables
.schema end_inventory
SELECT rowid, InventoryId, City FROM end_inventory WHERE Store='46' LIMIT 3;
```

Gõ .quit để trở lại Terminal. Nếu muốn vừa chạy từng bước vừa xem kết quả, giữ phiên SQLite và mở Terminal thứ hai tại cùng thư mục cho các lệnh bash. Các câu SELECT dưới đây chạy trong phiên SQLite.

## 4. Làm lần lượt tám bài

### DQ01 · Khôi phục City và kiểm tra khóa tồn

Chạy `bash sql/sqlite_dq/chay.sh 01` · [01.sql](../../sql/sqlite_dq/01.sql)

Tra tên thành phố duy nhất của Store trên hai ảnh tồn. View ton_sach bổ sung 1.284 dòng theo giả định Store 46 giữ nguyên địa điểm. Cờ da_bo_sung giúp kiểm tra lại giả định. Đối chiếu bằng Store và Brand để giữ 1.207 cặp đổi mã. Dùng InventoryId gốc để truy vết.

```sql
SELECT moc,InventoryId,city_goc,city_sach,da_bo_sung
FROM ton_sach WHERE Store='46' AND Brand='58';
```

### DQ02 · Phân biệt ô trống và dữ liệu thiếu

Chạy `bash sql/sqlite_dq/chay.sh 02` · [02.sql](../../sql/sqlite_dq/02.sql)

Giữ 5.169 hóa đơn không có tên người duyệt. Cờ 0 chỉ cho biết ô trống. Brand 4202 không có bản ghi mua, bán hay tồn để bổ sung nên giữ NULL ở thuộc tính thiếu và giá bán chưa xác định. Không lấy giá mua làm giá bán.

```sql
SELECT co_ten_duyet,count(*) FROM hoa_don GROUP BY 1;
SELECT * FROM san_pham WHERE Brand='4202';
```

### DQ03 · Ghép PO với hóa đơn

Chạy `bash sql/sqlite_dq/chay.sh 03` sau 02 · [03.sql](../../sql/sqlite_dq/03.sql)

Gom dòng nhập thành đơn rồi tìm ứng viên cùng NCC, lượng và tiền cent. Khóa cặp cùng ngày đặt và cùng mã trước. Với phần còn lại chỉ ghép khi cùng ngày đặt và duy nhất hai phía. Xem trường hợp 12311 và 12342 lệch hai ngày. Giữ 1.139 hóa đơn chờ kiểm chứng, kể cả cước 390.104,90 USD. Muốn xác nhận cần chứng từ hoặc bảng ánh xạ từ nguồn.

```sql
SELECT * FROM ung_vien WHERE po='12311';
SELECT trang_thai,count(*),sum(cuoc) AS cent FROM ap GROUP BY 1;
```

### DQ04 · Giữ đúng NCC trên giao dịch

Chạy `bash sql/sqlite_dq/chay.sh 04` · [04.sql](../../sql/sqlite_dq/04.sql)

LEFT JOIN theo Brand. Đối chiếu mã giao dịch với mã danh mục ở hai cột riêng. Kiểm 39.933 dòng bán và 5.880 dòng nhập lệch NCC. Cột ma_loi đếm InventoryId có hai dấu gạch dưới liên tiếp.

```sql
SELECT * FROM kq04;
SELECT Brand,VendorNumber,ncc_danh_muc FROM nhap_sach WHERE lech_ncc LIMIT 5;
```

### DQ05 · Hợp nhất nhà cung cấp

Chạy `bash sql/sqlite_dq/chay.sh 05` · [05.sql](../../sql/sqlite_dq/05.sql)

Hợp mã từ bốn nguồn, cắt khoảng trắng, dùng mã hiển thị tạm cho 1587 và 2000 đến khi xác nhận tên chính thức. Kiểm mã 201359 có mặt trong 132 NCC.

```sql
SELECT * FROM ten_ncc WHERE ma IN ('1587','2000','201359');
```

### DQ06 · Tách phạm vi so sánh

Chạy `bash sql/sqlite_dq/chay.sh 06` · [06.sql](../../sql/sqlite_dq/06.sql)

Xem ngày bán đầu và cuối quan sát được. Giữ 80 cửa hàng khi tính tổng, dùng so_sanh_nam=1 cho nhóm 78 cửa hàng so vòng quay theo quy ước 2024.

```sql
SELECT * FROM cua_hang WHERE so_sanh_nam=0;
```

### DQ07 · Kiểm tra giao dịch 0 USD

Chạy `bash sql/sqlite_dq/chay.sh 07` sau 04 · [07.sql](../../sql/sqlite_dq/07.sql)

Bảng dq07 trích 55 dòng cần điều tra, tổng 123 đơn vị. Các dòng này vẫn nằm trong ban_sach. Không cộng lại dq07 vào doanh số. row_no cộng 1 là dòng CSV khi mỗi bản ghi nằm trên một dòng.

```sql
SELECT * FROM dq07 WHERE Store='66' LIMIT 5;
```

### DQ08 · Tính đúng cước

Chạy `bash sql/sqlite_dq/chay.sh 08` sau 03 · [08.sql](../../sql/sqlite_dq/08.sql)

Cộng một lần mỗi hóa đơn, kể cả chưa ghép. NCC 1128 có 6.860.168 cent. Tổng toàn chuỗi là 164.047.469 cent. Chỉ dùng vendor_sales_summary làm đối chứng lỗi nhân cước 400,40 lần.

```sql
SELECT * FROM cuoc_ncc WHERE VendorNumber='1128';
SELECT sum(cuoc_cent)/100.0 AS usd FROM cuoc_ncc;
```

## 5. Nghiệm thu

Gõ .quit rồi chạy `bash sql/sqlite_dq/chay.sh test` trong Terminal. [18 phép kiểm](../../sql/sqlite_dq/test.sql) in thuc_te, moc và ket_luan. Nếu có LECH, xem mã DQ tương ứng và sửa quy tắc trước khi dùng kết quả. Tổng tồn cuối phải bằng 4.885.776 đơn vị.

Bài thực hành dùng một DB cục bộ để dễ xem nguồn và kết quả cạnh nhau. Giả định tiền nhập và cước của bộ 2024 không âm, tối đa hai chữ số thập phân. Kiểm thử cân đối ở cấp chuỗi. Bản này chưa triển khai phân lô sản xuất, lịch sử thay đổi hoặc xuất kho Parquet.
