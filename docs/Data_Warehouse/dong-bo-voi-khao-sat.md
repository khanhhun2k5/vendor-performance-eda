# Đồng bộ kiến trúc kho dữ liệu và Pipeline với khảo sát Phần I

**Chưa khớp ở ba điểm chính** gồm phạm vi dashboard, cách biểu diễn đầu đơn PO và nguồn tính cước AP. Ưu tiên chốt ba điểm này trước khi vẽ lại để tránh sửa cả sơ đồ, mô hình và báo cáo nhiều lần.

Tài liệu lấy [khảo sát Phần I](../Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf) làm mốc nghiệp vụ. Số trang tính từ trang bìa PDF là 1. Nội dung văn bản trích xuất từ cả 39 trang khớp với bản trong `Data/Interim`. Các ô dưới đây là việc cần làm, chưa xác nhận triển khai.

## 1. Phân biệt các phiên bản trước khi sửa

| Tài liệu | Đã có | Cần sửa hoặc xác nhận |
|---|---|---|
| [Data_WareHouse_2024.svg](../../../src/Kiến%20trúc%20Data%20Warehouse/Data_Warehouse/Data_WareHouse_2024.svg) | 7 CSV, tách tệp đối chiếu, 5 tầng, 4 fact | Làm rõ đường đi từ staging tới kho. Thay OLAP Web và danh sách trang cũ bằng đầu ra Power BI theo mục 2. |
| [PipeLine_2024.png](../../../src/Kiến%20trúc%20Data%20Warehouse/Data_Warehouse/PipeLine_2024.png) | Đúng số dòng, đọc theo lô, có kiểm định | Chuyển đối soát sau nạp về đúng bước. Bỏ nhánh đọc lại CSV để xuất `data.js` khỏi luồng BI chính. Sửa [SVG nguồn](../../../src/Kiến%20trúc%20Data%20Warehouse/Data_Warehouse/PipeLine_2024.svg) rồi xuất lại PNG. |
| [Mô hình mới](Img/data-warehouse.svg) | Nêu quan hệ, mức chi tiết, 3 bảng kiểm toán | Vẫn dùng `dim_anh_ton`, `fact_don_mua`. Cần giải thích cách lọc PO và xác định nguồn AP. |
| [Pipeline mới](Img/data-pipeline.svg) | Đã có SQLite → DuckDB → Parquet → Power BI, chặn phát hành khi kiểm định lỗi | Giữ luồng này làm phương án thiết kế. Kiểm tra tên và vai trò 12 tệp thực tế, bổ sung quy tắc nghiệp vụ và lịch chạy. |

Hai hình mới được sinh từ [draw_figures.py](draw_figures.py). Khi thay nội dung, sửa mã nguồn rồi xuất đồng bộ SVG, PNG và PDF. Hai hình năm 2024 nằm ngoài kho Git `vendor-performance-eda`, liên kết đến chúng cần cấu trúc thư mục BTL đầy đủ.

## 2. P0 · Chốt đầu ra Power BI

**Căn cứ PDF tr. 15–21, 26 và 38.** Giữ bốn chủ đề D1–D4 xuyên suốt từ cây yêu cầu đến báo cáo. Có thể giữ các trang điều hướng và kiểm định làm trang hỗ trợ. Số trang kỹ thuật có thể lớn hơn số dashboard nghiệp vụ.

| Mã và tên cần dùng | Dữ liệu phải truy được | Kiểm tra trên báo cáo |
|---|---|---|
| D1 · Thu mua và nhà cung cấp | Nhận hàng, đầu đơn PO, NCC, ngày đặt và ngày nhận | Tỷ trọng giá trị PO có Approval 56,33%. Lead Time 7,62 ngày/dòng và 7,67 ngày/PO có nhãn riêng. |
| D2 · Cước nhập hàng và công nợ AP | Hóa đơn, PO đã đối sánh, ngày lập và ngày trả | Cước khoảng 1,64 triệu USD. PayLag 35,47 ngày/PO. InvoiceLag 8,87 ngày/dòng và 8,78 ngày/PO. |
| D3 · Quản trị tồn kho | Tồn hai mốc, nhận hàng và bán hàng theo cửa hàng × SKU | Hết tồn đầu/cuối là 6.044/7.230 vị trí. Tách CH 46/81 khi tính vòng quay năm, giữ cả hai khi đối soát chuỗi. |
| D4 · Sức bán và biên lợi nhuận | POS, giá vốn theo SKU, thuế và tổng cước AP | Doanh thu khoảng 452,06 triệu USD. Biên trước cước theo SKU/cửa hàng. Lãi sau cước ước tính 118,06 triệu USD chỉ ở cấp chuỗi. |

- [ ] Đổi nhãn D1–D4 trên cả hai sơ đồ năm 2024. Đưa D5 tối ưu đặt hàng và OLAP Web vào phần mở rộng nếu vẫn giữ. Cảnh báo hết hàng trong ngày cần nguồn tồn vận hành bổ sung.
- [ ] Đồng bộ [đặc tả BI](../Đặc%20tả%20BI,%20OLAP%20và%20Dashboard/README.md), liên kết điều hướng, bộ lọc, công thức và kịch bản demo. Đặc tả hiện vẫn nói đến D1–D5.
- [ ] Rà dự án `data/processed/powerbi/VPA_Dashboard.Report`. Năm tên trang hiện có là Tổng quan, Khám phá OLAP, Đơn mua & giao nhận, Tồn kho, Ma trận bus & chất lượng dữ liệu. Tận dụng trang đơn mua cho D1, tồn kho cho D3. Kiểm tra nội dung trước khi tách hoặc bổ sung D2 và D4. Tên trang chưa đủ để kết luận thiếu KPI.
- [ ] Trên sơ đồ, nối chủ điểm mua hàng và NCC tới D1, hóa đơn AP và mua hàng tới D2, tồn–nhập–bán tới D3, bán hàng và tổng cước chuỗi tới D4. Không cần ép từng data mart chỉ cấp dữ liệu cho một dashboard.

## 3. P0 · Chốt chiều, fact và nguồn cước

**Căn cứ PDF tr. 15, 21, 23, 35, 37–38.** Cùng số lượng 5 chiều và 4 fact chưa đảm bảo cùng ý nghĩa.

| Đích theo khảo sát | Tên trên hình mới | Việc cần làm |
|---|---|---|
| `dim_date`, `dim_store`, `dim_brand_product`, `dim_vendor` | `dim_lich`, `dim_cua_hang`, `dim_san_pham`, `dim_ncc` | Giữ tên vật lý và công bố bảng đối chiếu. Lịch bao phủ 20/12/2023–19/02/2025 cho các vai trò ngày đặt, nhận, lập hóa đơn, trả và bán. |
| `dim_po_header` | `dim_anh_ton` | Hai chiều phục vụ hai nhu cầu khác nhau. Để khớp nguyên thiết kế PDF, thêm chiều đầu đơn chứa mã PO đã đối sánh, Approval và nhóm quy mô đơn. Chuyển loại đầu/cuối kỳ thành thuộc tính của ảnh tồn nếu giữ đúng 5 chiều. |
| `fact_sales_daily` | `fact_ban_hang` | Ghi rõ một dòng theo Store × Brand × SalesDate. |
| `fact_purchase_receipt` | `fact_nhan_hang` | Ghi rõ một dòng theo PO × Store × Brand × ReceivingDate. |
| `fact_inventory_snapshot` | `fact_ton_kho` | Ghi rõ Store × Brand × ngày chốt. Chỉ cộng trong cùng mốc. Phân biệt thiếu bản ghi và tồn bằng 0. |
| `fact_ap_invoice` | `fact_don_mua` và `audit_hoa_don` trên hình | Đơn mua theo NCC × PO và hóa đơn nguồn là hai đối tượng riêng. Xác định bảng lưu đủ 5.543 hóa đơn, gồm ngày lập, ngày trả, cước và trạng thái đối sánh. Chỉ định một nguồn duy nhất tính tổng cước. |

- [ ] Nếu giữ mô hình vật lý hiện có, ghi quyết định thay đổi tại [mô hình chiều](../Mô%20hình%20chiều/README.md) và sửa PDF tr. 15, 37–38 tương ứng. Chứng minh lọc được theo Approval, quy mô PO và tính đúng KPI AP, kể cả hóa đơn chưa ghép chắc chắn.
- [ ] Nếu đổi mô hình để khớp PDF, cập nhật đồng thời khóa, quan hệ, tệp Parquet, Power Query, DAX và kiểm thử. Không chỉ đổi tên bảng trên hình.
- [ ] Kiểm tra tổng cước trước và sau ghép. Không cộng cước đã gán cho đơn với cước hóa đơn gốc. Không nhân cước theo dòng nhận hoặc phân bổ xuống SKU/cửa hàng khi chưa có quy tắc.

## 4. P1 · Sửa trình tự ETL và kiểm định

**Căn cứ PDF tr. 21–26, 33, 35 và 38.** Dùng trình tự sau cho sơ đồ Pipeline. Sơ đồ kiến trúc chỉ cần ghi công cụ, nơi lưu và đầu ra từng tầng.

1. **Chốt nguồn.** Ghi mã lô, số dòng và mã băm của 7 CSV. Tách 6 tệp nghiệp vụ gồm 15.646.659 dòng và 10.692 dòng `vendor_sales_summary` chỉ dùng đối chiếu.
2. **Trích xuất và nạp staging.** Python kiểm tra cấu trúc trước nạp, đọc tối đa 200.000 dòng/khối, lưu vào SQLite `staging.db`. Kiểm đếm sau nạp. Phân biệt kích thước khối với lịch chạy ban đêm T+1 đề xuất.
3. **Hợp nhất và làm sạch.** Dùng SQL và Python xử lý các quy tắc bên dưới. Ghi kết quả và dấu vết đối sánh vào `analytics.db`.
4. **Dựng kho.** Ghi rõ DuckDB đọc dữ liệu đã chuẩn hóa và kết quả ghép cùng lô, xuất Parquet. Xác minh luồng thực tế trước khi ghi đây là hệ thống đã vận hành.
5. **Kiểm định.** So số dòng, khóa trùng, khóa mồ côi, tổng tiền và cân đối tồn. Khi lỗi, lưu nguyên nhân và giữ bản đã duyệt gần nhất.
6. **Phát hành.** Power Query nhập cùng phiên bản dữ liệu vào Power BI. DAX tính chỉ số theo đúng vai trò ngày và cấp tổng hợp.

### Tám quy tắc cần thể hiện trên hình hoặc trang giải thích kèm theo

- [ ] Dùng `(Store, Brand)` đối soát tồn. Vá 1.284 giá trị City thiếu của CH 46 bằng TYWARDREATH.
- [ ] Phân biệt Approval trống hợp lệ với dữ liệu danh mục thiếu của Brand 4202. Giữ cờ duyệt gốc trước khi đổi nhãn NULL thành “Thường”.
- [ ] Đối sánh 1.351 PO từ 25/09, trong đó 1.336 PO lệch mã. Dùng NCC, số lượng, số tiền làm tròn 2 chữ số và thứ tự. Lưu ứng viên trùng để rà soát.
- [ ] Nối sản phẩm theo Brand, giữ NCC thực tế của giao dịch để bảo toàn 44 SKU nhập và 47 SKU bán thay đổi NCC.
- [ ] Thống nhất VendorNo/VendorNumber, cắt khoảng trắng tên, hợp nhất 132 NCC gồm mã 201359.
- [ ] Gắn cờ thời gian hoạt động của CH 46 và 81 để xác định tập cửa hàng đủ năm.
- [ ] Bảo toàn và gắn cờ 55 dòng POS có lượng bán dương nhưng doanh thu bằng 0.
- [ ] Cô lập `vendor_sales_summary` khỏi fact và KPI. Cước trong bảng này bị nhân khoảng 400,40 lần.

## 5. P1 · Kiểm tra trước khi chốt hình và báo cáo

| Phép kiểm | Điều kiện đạt theo khảo sát |
|---|---|
| Tổng nguồn | 15.646.659 + 10.692 = 15.657.351 dòng |
| Danh mục nghiệp vụ | 12.261 SKU, 80 cửa hàng, 132 NCC hợp nhất, 126 NCC có giao dịch AP |
| Dòng nguồn theo mức chi tiết | 12.825.363 dòng bán, 2.372.474 dòng nhận, 431.018 dòng tồn hai mốc, 5.543 hóa đơn |
| Cân đối toàn chuỗi | 4.219.275 + 33.584.377 − 32.917.876 = 4.885.776 chai |
| Tập cửa hàng đủ năm | Tồn cuối 4.792.042 chai sau khi tách CH 46/81 |
| Đầu ra BI | Mỗi KPI ở mục 2 có công thức, bảng nguồn, bộ lọc thử và kết quả đối chiếu SQL với Power BI |

**Chênh lệch cần giải quyết trước khi nghiệm thu.** Hình mới ghi 3 bảng kiểm toán là `audit_hoa_don`, `audit_ton`, `audit_dq`. Thư mục `data/processed/powerbi/data` hiện có 5 chiều, 4 fact và 3 tệp khác là `buoc_can_doi.parquet`, `bus_matrix.parquet`, `dq_kiem_tra.parquet`. Kiểm tra ánh xạ Power Query và nguồn hóa đơn AP. Chỉ xác nhận đủ dữ liệu sau khi đối chiếu nội dung từng tệp.

Các giá trị trên là mốc kiểm thử lấy từ PDF. Việc rà soát tài liệu và tên tệp chưa xác nhận kết quả chạy ETL hoặc DAX.
