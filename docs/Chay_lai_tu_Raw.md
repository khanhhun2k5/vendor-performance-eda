# Chạy lại dự án trên máy khác từ 7 CSV năm 2024

**Thứ tự chạy** là ETL và kiểm tra chất lượng dữ liệu → Dimension → mô hình OLAP. Máy mới chỉ cần dữ liệu raw và mã nguồn liệt kê ở mục 1. Không cần sao chép các DB, thư mục `outputs` hoặc thư mục `src` bên ngoài dự án.

**Điểm kết thúc giống lần chạy gốc** là có `staging.db`, `dimension.db`, 5 CSV chiều, báo cáo kiểm tra chiều và kết quả truy vấn 4 Fact tạm. Mục 5 hướng dẫn xuất thêm bộ 9 CSV nếu cần chuyển sang Power BI. Báo cáo Power BI mới chưa nằm trong kết quả chạy gốc.

## 1. Chuẩn bị máy mới

Dùng Terminal trên macOS, Linux hoặc Ubuntu trong WSL nếu dùng Windows. Các khối lệnh dưới đây dùng Bash. Trên Windows, mở Terminal WSL và giữ các tệp shell ở định dạng xuống dòng LF. Nếu dùng Power BI Desktop, thực hiện phần nhập CSV bên Windows.

### Sao chép đúng tệp

Nếu máy đã có 7 CSV, chỉ cần chuyển các thư mục `sql` và `docs` của cùng phiên bản dự án. Kiểm tra bản sao có đủ các mục sau, kể cả khi vừa tải từ Git.

```text
vendor-performance-eda/
├── data/raw/                  7 CSV gốc, có dòng tiêu đề
├── sql/
│   ├── sqlite_dq/             nap.sh, chay.sh, 00.sql … 08.sql, check.sql, test.sql
│   └── dimension/             build.py và 5 tệp SQL từ 01 đến 05
└── docs/
    ├── Đặc tả ETL/            tài liệu và kiểm tra nguồn tùy chọn
    ├── Dimension/             Kiem_tra_dimension.sql và tài liệu
    └── Data model OLAP/       Mo_hinh.sql, Kiem_tra.sql, Ket_qua_kiem_tra.txt và tài liệu
```

Trên máy gốc, 6 tệp trong `data/raw` là liên kết tới `../../../Data/raw`, còn `sales.csv` nằm riêng trong dự án. Nếu copy sang máy khác, hãy dùng **nội dung CSV thực** hoặc liên kết có đích đọc được trên máy mới. Đừng chỉ chép 6 tệp từ thư mục `Data/raw` bên ngoài. Giữ tên tệp, tiêu đề và dữ liệu gốc. Bảy CSV chiếm khoảng 1,86 GiB, staging khoảng 2,04 GiB. Nên dành thêm vài GiB cho tệp tạm và phần xuất CSV.

### Công cụ và thư mục làm việc

Cần Bash, SQLite CLI, Python 3 có mô-đun sqlite3 và sed. Nếu thiếu công cụ, có thể dùng `brew install sqlite python` trên macOS có Homebrew hoặc `sudo apt update && sudo apt install -y sqlite3 python3` trên Ubuntu/WSL. Với Homebrew, dùng `export PATH="$(brew --prefix sqlite)/bin:$PATH"` nếu vẫn gọi nhầm SQLite cũ. Luồng chính dùng thư viện chuẩn của Python.

Mở Terminal **tại thư mục vendor-performance-eda** rồi chạy các khối theo thứ tự. Nếu đang ở thư mục cha, chạy `cd vendor-performance-eda` một lần. Các lệnh trong tài liệu này đã thống nhất thư mục chạy, kể cả phần OLAP.

```bash
pwd
bash --version | head -1
sqlite3 --version
python3 -c 'import sys,sqlite3; print(sys.version, sqlite3.sqlite_version)'
sqlite3 :memory: "SELECT iif(row_number() OVER ()=1, 'OK', 'LOI');"
```

Câu cuối phải in OK. Hai phiên bản SQLite của CLI và Python có thể khác nhau. Máy tham chiếu dùng SQLite CLI 3.54.0 và Python 3.15.2 với SQLite 3.54.1.

### Kiểm tra nhanh trước khi chạy

Khối sau kiểm tra tệp thiếu, liên kết hỏng, số cột và mã SHA-256 của bộ CSV đã dùng trên máy gốc. Việc đọc toàn bộ `sales.csv` có thể mất thời gian. Nếu mã khác, kiểm tra phiên bản dữ liệu và ký tự xuống dòng trước khi so kết quả. Khác mã có thể do khác định dạng tệp.

```bash
python3 - <<'PY'
import csv, hashlib
from pathlib import Path
files = [
    'sql/sqlite_dq/nap.sh', 'sql/sqlite_dq/chay.sh', 'sql/sqlite_dq/check.sql',
    'sql/sqlite_dq/test.sql', 'sql/dimension/build.py',
    'docs/Dimension/Kiem_tra_dimension.sql',
    'docs/Data model OLAP/Mo_hinh.sql', 'docs/Data model OLAP/Kiem_tra.sql'
]
files += [f'sql/sqlite_dq/{i:02}.sql' for i in range(9)]
files += [f'sql/dimension/{i:02}_dim_{name}.sql' for i, name in
          enumerate(['date','store','brand_product','vendor','po_header'], 1)]
for name in files:
    if not Path(name).is_file():
        raise SystemExit(f'Thiếu mã nguồn hoặc sai thư mục chạy: {name}')
raw = {
    'begin_inventory': (9, '4491c859b1e5f23bc8cd976a9a4b00f7f844de8ac222a662174814d728b7a67f'),
    'end_inventory': (9, '28c842e5b7a89b2d5a853a7f35a659ff01867913f159035ff7982ed6eedd383d'),
    'purchase_prices': (9, '15abfc6d80320b3a002da611a3fad7d44fffda50598a60268799a47cb4d7d0d6'),
    'purchases': (16, 'd5be47b59eaaa577a64d5fb7f848c333ecf27f13cffe16c1244bc8c731345145'),
    'sales': (14, 'bff8a8d22fa322463c7fca9ec5fde1bc976f17a936e12d9a629cbb80909b5808'),
    'vendor_invoice': (10, '82aa656f87270a9902e64529a19e8c90664ffc2d260053751602ddcbab734caa'),
    'vendor_sales_summary': (18, 'af16e8ff6a4914e9f618f65f6d1b2485e9b886fcd1d1bed63469a2fdb8502906')
}
for name, (cols, expected) in raw.items():
    path = Path('data/raw') / (name + '.csv')
    if not path.is_file():
        raise SystemExit(f'Thiếu CSV hoặc liên kết hỏng: {path}')
    with path.open(encoding='utf-8-sig', newline='') as f:
        if len(next(csv.reader(f))) != cols:
            raise SystemExit(f'Sai số cột: {path}')
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    if h.hexdigest() != expected:
        raise SystemExit(f'Khác bản tham chiếu: {path}')
    print('OK', path)
PY
```

## 2. ETL và kiểm tra chất lượng dữ liệu

**Lần đầu**, chạy hai lệnh sau. Nếu đã có staging từ đúng bộ raw, bỏ qua lệnh nạp và chạy riêng `bash sql/sqlite_dq/chay.sh` để tạo lại các bảng dẫn xuất, view và kiểm thử.

```bash
bash sql/sqlite_dq/nap.sh && bash sql/sqlite_dq/chay.sh
```

- [nap.sh](../sql/sqlite_dq/nap.sh) nhập bảy CSV qua `00.sql`. [check.sql](../sql/sqlite_dq/check.sql) so số dòng của từng bảng trước khi lưu `outputs/sqlite_dq/staging.db`. Cần đủ 7 bảng, tổng 15.657.351 dòng.
- [chay.sh](../sql/sqlite_dq/chay.sh) chạy các tệp 01–08 và test.sql. Kiểm tra 18 dòng kết quả cuối đều là DAT. Các view cần cho OLAP là `ban_sach`, `nhap_sach`, `ton_sach` và `ap`.
- Nếu cần xem lại kiểm thử mà không tạo lại dữ liệu, dùng `sqlite3 -readonly -bail -header -column outputs/sqlite_dq/staging.db < sql/sqlite_dq/test.sql`.

Xem [thực hành ETL](Đặc%20tả%20ETL/Thuc_hanh_SQLite.md) để tìm hiểu DQ01–DQ08. Phần đối soát riêng bằng DuckDB trong [Đặc tả ETL](Đặc%20tả%20ETL/README.md) là tùy chọn. Bước Dimension đọc DB staging chung.

## 3. Dựng năm Dimension

Chạy lần lượt để xem khóa ứng viên, dựng bảng, xuất CSV và đọc báo cáo. Nếu có lỗi ở lệnh nào, dừng tại lệnh đó.

```bash
sqlite3 -readonly -bail outputs/sqlite_dq/staging.db < docs/Dimension/Kiem_tra_dimension.sql
python3 sql/dimension/build.py
cat outputs/dimension/validation_report.csv
```

[build.py](../sql/dimension/build.py) tự gọi năm script SQL trong cùng thư mục. Kết quả ở `outputs/dimension/` gồm `dimension.db`, 5 tệp `dim_*.csv` và `validation_report.csv`. Lần đầu phải có 30 PASS. Lần chạy lại khi đã có DB cũ có thêm 5 phép so khóa.

| Bảng | Số dòng cần có |
|---|---:|
| dim_date | 456 |
| dim_store | 80 |
| dim_brand_product | 12.261 |
| dim_vendor | 132 |
| dim_po_header | 5.544, gồm 5.543 PO thật và một dòng khóa −1 |

Xem [tổng kết Dimension](Dimension/Tong_hop_Dimension.md) để tra quy tắc khóa. Nếu build báo FAIL, kiểm tra thông báo Terminal vì tệp báo cáo trên đĩa có thể vẫn thuộc lần thành công trước.

## 4. Dựng thử bốn Fact OLAP và lưu kết quả kiểm tra

[Mo_hinh.sql](Data%20model%20OLAP/Mo_hinh.sql) ban đầu mở DB từ thư mục cha của dự án. Lệnh `sed` dưới đây điều chỉnh đường dẫn trong **bản sao** tại `outputs` để tiếp tục chạy từ gốc dự án, kể cả khi thư mục dự án đã đổi tên. Hai tệp SQL phải chạy trong cùng một phiên vì Fact là view tạm.

```bash
(
set -e
sed 's|file:vendor-performance-eda/outputs/|file:outputs/|g' "docs/Data model OLAP/Mo_hinh.sql" > outputs/mo_hinh_local.sql
sqlite3 -bail :memory: <<'SQL' > outputs/ket_qua_olap.txt
.read outputs/mo_hinh_local.sql
.read "docs/Data model OLAP/Kiem_tra.sql"
SQL
cat outputs/ket_qua_olap.txt
)
```

So sánh các con số với [kết quả gốc](Data%20model%20OLAP/Ket_qua_kiem_tra.txt). SQL in tiền theo cent, bảng dưới đã đổi sang USD. Các phiên bản SQLite có thể căn cột khác nhau.

| Fact | Số dòng | Kết quả toàn chuỗi |
|---|---:|---|
| Bán hàng | 12.825.363 | 32.917.876 chai, doanh thu 452.062.952,02 USD |
| Nhận hàng | 2.372.474 | 33.584.377 chai, trị giá 321.900.765,53 USD |
| Tồn đầu | 206.529 | 4.219.275 chai |
| Tồn cuối | 224.489 | 4.885.776 chai |
| Hóa đơn | 5.543 | 1.640.474,69 USD cước |

- Tất cả cột `loi_khoa` bằng 0. Có 1.139 hóa đơn chờ xác minh, dùng khóa PO −1 và giữ 39.010.490 cent cước. Không loại các hóa đơn này khi tính tổng.
- Cân đối toàn chuỗi phải khớp 4.219.275 + 33.584.377 − 32.917.876 = 4.885.776 chai.
- Đến đây đã tái tạo kết quả SQL của máy gốc. Sau khi thoát SQLite, `outputs/ket_qua_olap.txt` vẫn còn, bốn view tạm kết thúc cùng phiên. Để xem lại, chạy lại mục 4.

## 5. Tùy chọn xuất 9 CSV cho Power BI

Chỉ chạy sau khi mục 4 đạt. Khối này tạo thư mục mới trong `outputs`, mở lại các view rồi xuất dữ liệu đầy đủ. Giữ lại đường dẫn in ở dòng cuối.

```bash
(
set -e
out=$(mktemp -d outputs/olap.XXXXXX)
sqlite3 -bail :memory: <<SQL
.read outputs/mo_hinh_local.sql
.headers on
.mode csv
.once "$out/fact_sales_daily.csv"
SELECT * FROM fact_sales_daily;
.once "$out/fact_purchase_receipt.csv"
SELECT * FROM fact_purchase_receipt;
.once "$out/fact_inventory_snapshot.csv"
SELECT * FROM fact_inventory_snapshot;
.once "$out/fact_ap_invoice.csv"
SELECT * FROM fact_ap_invoice;
SQL
cp outputs/dimension/dim_*.csv "$out/"
ls -lh "$out"
echo "$out"
)
```

Nhập đúng 5 CSV chiều và 4 CSV Fact từ cùng lần xuất. Xem **bước 5–7** trong [hướng dẫn OLAP](Data%20model%20OLAP/README.md) để thiết lập quan hệ, nhập DAX và đối chiếu số liệu. Tệp bán và nhập có hơn một triệu dòng mỗi tệp, nên nhập trực tiếp vào Power BI. Không mở rồi lưu lại qua trang tính Excel.

## 6. Khi chạy lại hoặc gặp lỗi

| Dấu hiệu | Cách xử lý |
|---|---|
| Báo thiếu script dù đã tải dự án | Kiểm tra thư mục hiện tại bằng `pwd`. Nếu Git chưa có đủ mã nguồn, lấy cả hai thư mục sql và docs từ máy gốc. |
| CSV tồn tại nhưng không đọc được | Chạy `ls -lhL data/raw/` để kiểm tra đích liên kết. Nếu thấy tệp chỉ chứa một đường dẫn, thay bằng CSV thật trong bản sao trên máy mới. |
| nap.sh báo đã có staging.db | Nếu cùng bộ raw, chạy lại từ chay.sh. Nếu đổi bộ raw, dùng thư mục dự án mới hoặc đóng SQLite rồi sao lưu thư mục outputs cũ trước khi nạp lại. |
| Lỗi nhập CSV hoặc sai số dòng | Đọc `outputs/sqlite_dq/tmp.*/import.log`, kiểm tra tiêu đề và đối chiếu lại SHA-256. Các mốc kiểm tra được viết cho bộ 2024 này. |
| Thiếu bảng, view hoặc lỗi mở DB ở bước OLAP | Kiểm tra đã chạy chay.sh và build.py thành công, rồi chạy nguyên khối mục 4 từ gốc dự án. Tệp `mo_hinh_local.sql` phải được tạo trước lệnh .read. |
| SQLite báo thiếu hàm hoặc lỗi cú pháp | Kiểm tra cả hai phiên bản ở mục 1. CLI chạy các tệp SQL, còn build.py dùng SQLite đi kèm Python. |
| Terminal chưa in kết quả | Nạp và nối hơn 15 triệu dòng có thể mất vài phút. Kiểm tra dung lượng trống bằng `df -h .` và chờ lệnh hoàn tất trước khi chạy bước kế tiếp. |
