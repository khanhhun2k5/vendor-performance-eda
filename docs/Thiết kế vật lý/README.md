[Mục lục tài liệu](../README.md) · [Mô hình chiều](../Mô%20hình%20chiều/README.md)

# Thiết kế lưu trữ vật lý · bản 0.2

Tra cách phân lớp dữ liệu, sơ đồ quan hệ (ERD), kiểu cột, khóa và điều kiện lưu trữ theo thiết kế v0.2. Để kiểm tra cấu trúc của kho hiện tại, xem [DDL của kho SQLite](../../src/warehouse/sql/schema.sql), mã khai báo bảng và ràng buộc.

## Bản vẽ thiết kế vật lý

[Mở bộ bản vẽ PDF 3 trang](thiet-ke-vat-ly.pdf) · [Mã nguồn Matplotlib](ve_thiet_ke_vat_ly.py)

| Trang | Phạm vi | Bản vẽ |
|---|---|---|
| 1 | Quan hệ khóa của 5 chiều, 4 Fact và 3 bảng hỗ trợ trong thiết kế v0.2 | [PDF](erd-vat-ly.pdf) · [SVG](erd-vat-ly.svg) · [PNG](erd-vat-ly.png) |
| 2 | Tên cột, kiểu dữ liệu, khóa ghép và khả năng nhận NULL | [PDF](luoc-do-cot.pdf) · [SVG](luoc-do-cot.svg) · [PNG](luoc-do-cot.png) |
| 3 | Hai tệp SQLite, các chỉ mục tiêu biểu và 4 view tạm của bản đã chạy | [PDF](luu-tru-sqlite.pdf) · [SVG](luu-tru-sqlite.svg) · [PNG](luu-tru-sqlite.png) |

![Sơ đồ quan hệ khóa theo đề xuất v0.2](erd-vat-ly.svg)

**Cách đọc.** Mỗi chấm là một quan hệ từ chiều ở đầu cột đến bảng trên hàng. Cột L gộp các vai trò ngày. Theo quy ước khóa ngày phụ, bản vẽ tính `ngay_lap_khop_key` của `fact_nhan_hang` là khóa tham chiếu `dim_lich`, dù bảng đặc tả dưới đây liệt kê trường này trong cột lưu trữ. Đây là cách diễn giải cho thiết kế v0.2, cần xác nhận khi viết DDL.

![Lược đồ cột và kiểu dữ liệu của 12 bảng](luoc-do-cot.svg)

## Phân lớp · MC-057–064, 072–078

SQLite staging.db chứa bảy bảng cùng tên CSV. Mỗi dòng có mã tệp và số thứ tự bản ghi, giữ tệp gốc UTF-8 kèm mã băm. SQLite analytics.db giữ kết quả xử lý và đối soát theo lô. DuckDB dựng bảng kiểu chặt, kiểm ràng buộc rồi đóng gói 12 tệp Parquet, mỗi bảng một tệp cùng tên. Nếu đọc lại CSV để dựng chi tiết, chỉ chấp nhận đúng mã băm đã nạp. Mọi bảng mang run_id VARCHAR và loaded_at TIMESTAMP UTC. Khóa dưới đây có phạm vi một bản dựng. Trong cơ sở lưu nhiều lô, thêm run_id vào khóa.

**Quy ước lược đồ.** Dùng tên chữ thường phân cách bằng gạch dưới. I = INTEGER, B = BIGINT, T = VARCHAR UTF-8, D = DATE, F = BOOLEAN, M = DECIMAL(18,2), P = DECIMAL(18,4). Mặc định NOT NULL, dấu ? cho phép NULL. SQLite lưu tiền bằng số nguyên cent, đơn giá theo 1/10.000 và ngày bằng chuỗi ISO trước chuyển kiểu. Kiểm độ chính xác trước chuyển đổi. Không dùng REAL để so bằng tiền.

| Bảng | Khóa chính | Cột nghiệp vụ và điều kiện |
|---|---|---|
| dim_lich | lich_key I | ngay D? duy nhất, thu I?, tuan_iso I?, nam_iso I?, thang I?, ten_thang T, nam_thang I?, quy I?, nam I?, cuoi_tuan F?, ngay_le F?. Khóa YYYYMMDD. Tháng 1–12, quý 1–4, tuần 1–53 |
| dim_san_pham | san_pham_key I | brand T duy nhất, ten_san_pham T, size T?, volume T?, classification T?, so_don_vi_loc I? dương |
| dim_cua_hang | cua_hang_key I | store T duy nhất, ten_cua_hang T, city T? |
| dim_ncc | ncc_key I | vendor_number T duy nhất, ten_ncc T |
| dim_anh_ton | anh_ton_key I | ma_anh T duy nhất thuộc DAU, CUOI hoặc UNKNOWN, ten_anh T, thu_tu I |

Khóa thay thế nguyên không mang nghĩa ngoài khóa lịch. SCD 1 chỉ một hàng hiện hành mỗi mã, không cần cờ hiện hành. Khóa 0 là thành viên chưa rõ. Với lịch, dòng 0 có ngày trống, loại khi tạo lịch liên tục trong Power BI. Chặn ngày chính thiếu trước xuất, khóa phụ 0 đổi sang trống ở lớp báo cáo. Lịch bao phủ trọn năm của tất cả ngày nguồn kể cả ngày đặt ngoài 2024.

**Bộ khóa ngoại** dùng ký hiệu L, S, C, N, A cho lich_key, san_pham_key, cua_hang_key, ncc_key, anh_ton_key kiểu I. Các khóa ngày phụ cũng trỏ dim_lich. Khóa dòng B của tệp đơn là thứ tự bản ghi gốc. Mã nguồn và dòng truy vết nằm trong bảng kê theo lô.

| Bảng | Khóa chính | Khóa ngoại | Cột lưu trữ và ý nghĩa |
|---|---|---|---|
| fact_ban_hang | sale_id B | L, S, C, N | inventory_id T, sales_quantity B, sales_dollars M, sales_price P?, excise_tax M? |
| fact_nhan_hang | receipt_id B | L, S, C, N, dat_key I, hoa_don_key I, tra_key I | inventory_id T, po_number T, quantity B, dollars M, purchase_price P?, ngay_lap_khop_key I |
| fact_ton_kho | L + C + S | L, S, C, A | inventory_id T, row_no B, on_hand B, price P?, gia_tri_ban M? tính từ lượng nhân đơn giá rồi làm tròn cent |
| fact_don_mua | N + po_number T | N, L, nhan_dau_key I, nhan_cuoi_key I, hoa_don_key I, tra_key I | quantity B, dollars M, freight_khop M?, co_thong_tin_duyet F?, match_status T. L là ngày đặt duy nhất trong đơn |
| audit_hoa_don | invoice_id B | L, N, dat_key I, tra_key I | po_number T?, matched_po_number T?, quantity B, dollars M, freight M?, co_thong_tin_duyet F, match_status T, match_reason T, so_ung_vien I |
| audit_ton | C + S | S, C | ma_dau T?, ma_cuoi T?, ton_dau B?, nhan B?, ban B?, ton_cuoi B?, chenh_lech B?, trang_thai T. Một kỳ 2024 trong lô |
| audit_dq | rule_id T + scope_id T | Không | so_kiem B, so_loi B, trang_thai T, ly_do T?. Một quy tắc trong một phạm vi, ví dụ mã nguồn và ngày |

Số ứng viên và các bộ đếm không âm. match_status chỉ nhận khớp, cần xác minh hoặc chưa tìm thấy. Chỉ điền matched_po_number khi khớp, kiểm duy nhất theo NCC và số đã ghép. Giữ chi tiết ứng viên ở analytics.db theo run_id, invoice_id, ncc_key và po_number. Các bảng Parquet không tự cưỡng chế khóa, vì vậy kiểm trùng và kiểm khóa mồ côi trước lẫn sau khi ghi.

## ERD vật lý rút gọn

Các cạnh lịch gộp các vai trò ngày phụ nêu trên. audit_dq độc lập với mô hình bán hàng.

```mermaid
erDiagram
    dim_lich { int lich_key PK }
    dim_cua_hang { int cua_hang_key PK }
    dim_san_pham { int san_pham_key PK }
    dim_anh_ton { int anh_ton_key PK }
    dim_ncc { int ncc_key PK }
    fact_ban_hang { bigint sale_id PK }
    fact_nhan_hang { bigint receipt_id PK }
    fact_ton_kho {
        int lich_key PK,FK
        int cua_hang_key PK,FK
        int san_pham_key PK,FK
    }
    fact_don_mua {
        int ncc_key PK,FK
        string po_number PK
    }
    audit_hoa_don { bigint invoice_id PK }
    audit_ton {
        int cua_hang_key PK,FK
        int san_pham_key PK,FK
    }
    dim_lich ||--o{ fact_ban_hang : ban
    dim_lich ||--o{ fact_nhan_hang : nhan
    dim_lich ||--o{ fact_don_mua : dat
    dim_lich ||--o{ fact_ton_kho : chot
    dim_lich ||--o{ audit_hoa_don : lap
    dim_ncc ||--o{ audit_hoa_don : lap
    dim_ncc ||--o{ fact_don_mua : dat
    dim_ncc ||--o{ fact_ban_hang : ban
    dim_ncc ||--o{ fact_nhan_hang : giao
    dim_cua_hang ||--o{ fact_ban_hang : ban
    dim_cua_hang ||--o{ fact_nhan_hang : nhan
    dim_cua_hang ||--o{ fact_ton_kho : ton
    dim_cua_hang ||--o{ audit_ton : kiem
    dim_san_pham ||--o{ fact_ban_hang : ban
    dim_san_pham ||--o{ fact_nhan_hang : nhan
    dim_san_pham ||--o{ fact_ton_kho : ton
    dim_san_pham ||--o{ audit_ton : kiem
    dim_anh_ton ||--o{ fact_ton_kho : moc
```

## Dung lượng và truy cập · MC-065–071, 079–084, 102–103

Ước lượng thô trước nén theo giả định độ rộng dòng, chưa tính chỉ mục hay phân bổ trang. Số mã là hợp phân biệt sáu nguồn nghiệp vụ trước thành viên 0. Mốc tham chiếu dưới đây cần tính lại khi thay nguồn.

| Bảng | Dòng dự kiến | Byte/dòng giả định | Dung lượng thập phân |
|---|---:|---:|---:|
| dim_lich | D ngày + 1 | 96 | 96 × (D + 1) byte |
| dim_san_pham | 12.262 | 200 | 2,45 MB |
| dim_cua_hang | 81 | 120 | 9,72 KB |
| dim_ncc | 133 | 120 | 15,96 KB |
| dim_anh_ton | 3 | 80 | 240 byte |
| fact_ban_hang | 12.825.363 | 128 | 1.641,65 MB |
| fact_nhan_hang | 2.372.474 | 144 | 341,64 MB |
| fact_ton_kho | 431.018 | 112 | 48,27 MB |
| fact_don_mua | 5.543 | 128 | 0,71 MB |
| audit_hoa_don | 5.543 | 192 | 1,06 MB |
| audit_ton | 274.649 cặp thuộc hợp bốn nguồn | 128 | 35,16 MB |
| audit_dq | R kết quả | 160 | 160 × R byte |

SQLite ưu tiên chỉ mục ghép VendorNumber và PONumber cho tra đơn, Store, Brand và ngày cho cân đối. Với bảng quan hệ lưu lâu, đo kế hoạch thực thi trước khi thêm chỉ mục từng khóa ngoại. Trên Parquet dùng nén cột, sắp ngày, cửa hàng, sản phẩm, chưa tách tệp tháng để giữ hợp đồng 12 tệp. Nếu làm mới vượt mục tiêu, thử tổng hợp tháng × cửa hàng × sản phẩm trong analytics.db, tính lại tổng lượng, tiền, thuế theo từng nhóm và chỉ dùng khi khớp chi tiết. Bảng tổng hợp không thay nguồn lọc NCC.

Power BI Import cho cả 12 bảng. Chỉ nhập trường phục vụ lọc, chỉ số và truy vết cần thiết. Loại loaded_at lặp lại, chuỗi băm, dòng kỹ thuật không dùng và lý do dài khỏi mô hình chính. Giữ ngày riêng, tiền kiểu thập phân cố định. Ẩn khóa, đặt thư mục Bán hàng, Mua hàng, Tồn kho, Nhà cung cấp và Kiểm soát, kèm mô tả đơn vị và ngày lọc. Đo MB sau nén trên mô hình thực, chưa có số đo.

Trước khi tạo quan hệ, so COUNT và số khóa phân biệt bên một. Với từng fact so số dòng, tập khóa, lượng và tiền trước và sau tra chiều. Kỳ vọng không tăng, không mất và không sót khóa. Các kiểm tra trên bản dựng, biên bản duyệt và đo sau nén vẫn chờ triển khai.

## Đối chiếu lưu trữ thực tế năm 2024

![Cấu trúc SQLite và bốn view trong phiên OLAP](luu-tru-sqlite.svg)

Theo [quyết định A3 và A4](../Kiến%20trúc%20dữ%20liệu/README.md), phương án Parquet giữ riêng một bộ 12 tệp theo lô để có thể kiểm định và phát hành lại. Bản SQLite hiện tại tiết kiệm dung lượng nhờ view tạm. Đổi lại, cần [tạo lại view](../Data%20model%20OLAP/Mo_hinh.sql) trong mỗi phiên và xuất dữ liệu trước khi đóng phiên. Đầu đơn mua nằm trong `dim_po_header` và hóa đơn nằm trong `fact_ap_invoice`. Xem [ma trận khóa hiện trạng](../Mô%20hình%20chiều/README.md).

Kích thước tệp đo tại lần vẽ là 2.185.142.272 byte cho `staging.db` và 1.425.408 byte cho `dimension.db`. Đây là kích thước SQLite trên đĩa, tách biệt với dự toán trước nén ở trên. Số dòng Fact lấy từ [kiểm tra OLAP](../Data%20model%20OLAP/Ket_qua_kiem_tra.txt). Chỉ dùng số tổng hợp và siêu dữ liệu trên hình. Trước khi chia sẻ đầu ra, kiểm tra khóa, tổng tiền và phạm vi trường được phép công bố.

Chạy `python3 ve_thiet_ke_vat_ly.py` trong thư mục này với Matplotlib để tái tạo PDF vector, SVG và PNG 300 dpi. Các nhãn và số liệu là bản chụp cố định. Khi thay nguồn hoặc đổi DDL, cập nhật mã vẽ sau khi đo lại.
