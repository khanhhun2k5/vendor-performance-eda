# Cơ sở dữ liệu staging độc lập cho từng CSV năm 2024

Dùng bộ công cụ này để xem một nguồn CSV trong SQLite và truy về dòng gốc. Mỗi tệp `.db` sau khi tạo có thể mở độc lập, kể cả trên máy khác. [Bảng kê](bang_ke.csv) lưu số dòng, số cột, thời điểm nạp và kết quả kiểm tra của bộ 2024. Để dựng kho từ tất cả nguồn, xem [hướng dẫn pipeline chính](../../README.md#dựng-và-kiểm-tra-kho-dữ-liệu).

## Chọn nguồn

| CSV | Tệp mở bằng SQLite | Bản ghi | Cột gốc | Nội dung và cờ trong stg |
|---|---|---:|---:|---|
| begin_inventory.csv | begin_inventory.db | 206.529 | 9 | Tồn 01/01, thieu_city và loi_ma |
| end_inventory.csv | end_inventory.db | 224.489 | 9 | Tồn 31/12, thieu_city và loi_ma |
| purchase_prices.csv | purchase_prices.db | 12.261 | 9 | Danh mục hàng, thieu_thuoc_tinh và gia_0 |
| purchases.csv | purchases.db | 2.372.474 | 16 | Dòng nhận hàng, loi_ma và ky_can_doi_soat |
| sales.csv | sales.db | 12.825.363 | 14 | Bán theo ngày, loi_ma và ban_0 |
| vendor_invoice.csv | vendor_invoice.db | 5.543 | 10 | Hóa đơn và cước, co_ten_duyet |
| vendor_sales_summary.csv | vendor_sales_summary.db | 10.692 | 18 | Tổng hợp cũ, chi_doi_chieu luôn bằng 1 |
| **Tổng** | **7 tệp độc lập** | **15.657.351** | **85** | Số dòng gồm cả bảng tổng hợp |

## Xem nhanh

Từ thư mục gốc, chạy `cd outputs/etl_stg`. Nếu còn thiếu tệp `.db`, tạo từ CSV theo mục **Tạo lại hoặc kiểm tra** bên dưới. Ví dụ này xem các dòng thiếu thành phố của cửa hàng 46.

```bash
sqlite3 -readonly -header -column end_inventory.db
```

Trong phiên SQLite, nhập từng lệnh sau.

```sql
.tables
SELECT * FROM nguon;
SELECT dong_csv, InventoryId, Store, Brand, City, thieu_city
FROM stg WHERE thieu_city=1 LIMIT 5;
SELECT Store, COUNT(*) AS thieu_tp FROM stg WHERE thieu_city=1 GROUP BY Store;
SELECT rowid+1 AS dong_csv, * FROM end_inventory WHERE rowid=113896;
.quit
```

Kết quả dự kiến có 1.284 dòng thiếu City tại Store 46. Muốn xem giao dịch bán có lượng dương và doanh thu bằng 0, mở sales.db. Dùng truy vấn theo row_no để xem nhanh, còn phép đếm theo cờ sẽ quét toàn bảng.

```bash
sqlite3 -readonly -header -column sales.db "SELECT dong_csv, Brand, VendorNumber, SalesQuantity, SalesDollars, ban_0 FROM stg WHERE row_no IN (1572293,1572294);"
sqlite3 -readonly sales.db "SELECT count(*),sum(CAST(SalesQuantity AS INTEGER)) FROM stg WHERE ban_0=1;"
```

Kết quả phép đếm là 55 dòng và 123 đơn vị hàng.

## Cách hoạt động

1. [tao_stg.py](tao_stg.py) kiểm tra tiêu đề theo bộ 2024 và băm CSV trước khi đọc. SQLite CLI nhập từng tệp bằng .import trong thư mục tạm. Các cột gốc dùng TEXT để giữ mã, khoảng trắng và cách viết số. Dữ liệu lưu trong bảng trùng tên CSV bỏ đuôi.
2. Bảng **nguon** lưu thông tin CSV sau khi kiểm tra số dòng và băm lại để phát hiện thay đổi trong lúc nạp. Bảng chứa một dòng cho mỗi DB.
3. [views.py](views.py) tạo **stg** bên trong mỗi DB. View tính khi truy vấn, không lưu thêm bản sao dữ liệu lớn. View cắt khoảng trắng hai đầu, chuyển chuỗi trống và Volume bằng Unknown thành NULL, đổi VendorNo thành VendorNumber. Các cột nguồn vẫn là văn bản. Cần chuyển kiểu khi tính toán. Cờ 1 nghĩa là điều kiện đúng. loi_ma đánh dấu InventoryId chứa hai dấu gạch dưới liên tiếp. ky_can_doi_soat đánh dấu PODate từ 25/09/2024, chưa khẳng định đơn sai. co_ten_duyet chỉ phản ánh có tên người duyệt.
4. row_no là số thứ tự bản ghi từ 1, tương ứng rowid của bảng gốc vừa nhập. dong_csv bằng row_no cộng 1 để tính tiêu đề, đúng với bản ghi một dòng của bộ này. Mở ở chế độ chỉ đọc để giữ thứ tự gốc. Tránh chỉnh sửa hoặc VACUUM trên bản dùng để truy nguyên.
5. Việc ghép PO, bù City từ kỳ khác và so NCC giữa các nguồn thuộc bước tích hợp tiếp theo. Bộ độc lập giữ nguyên các bất thường trong nguồn để quan sát. Cước chỉ tính từ vendor_invoice, tránh cộng lặp FreightCost trong vendor_sales_summary.

## Tạo lại hoặc kiểm tra

Cần Python 3 và SQLite CLI hỗ trợ `.import --skip`. Chạy trong thư mục này. Đối số của `tao_stg.py` là thư mục chứa [bảy CSV nguồn](../../data/readme.md). Theo cấu trúc repository, đường dẫn là `../../data/raw`. Các lệnh bên dưới dùng Bash.

```bash
# Kiểm tra các tệp đã có
python3 kiem_tra.py
# Nạp lần đầu trong một bản sao chưa có DB
python3 tao_stg.py ../../data/raw
# Nạp lại riêng một nguồn sau khi đóng tệp đang xem
python3 tao_stg.py ../../data/raw --only sales --replace
# Cập nhật bảng kê khi cả bảy nguồn đã có
python3 kiem_tra.py > bang_ke_moi.csv && mv bang_ke_moi.csv bang_ke.csv
```

Mặc định từ chối ghi đè. --replace thay tệp được chọn sau khi nạp và kiểm tra thành công. Nếu không có --only, chương trình chuẩn bị cả bảy DB rồi thay lần lượt từng tệp. Cần đủ dung lượng cho bản tạm. [kiem_tra.py](kiem_tra.py) kiểm tra cấu trúc, số dòng, bản ghi đầu và cuối của view và PRAGMA quick_check. SHA-256 trong bảng kê lấy từ lúc nạp, không yêu cầu CSV khi kiểm tra. Các tệp DB chứa dữ liệu nguồn, gồm tên người duyệt. Giữ nội bộ và sao chép trực tiếp khi cần vì .gitignore cục bộ loại DB khỏi Git.
