# Các bước vẽ Data Warehouse và Data Pipeline · Vendor Performance 2024

Hai sơ đồ mô tả **thiết kế đề xuất theo khảo sát Phần I**. Tên bảng trong hình là tên đích ở trang 37–38 của PDF. Hệ thống đang triển khai có thể dùng tên và cấu trúc khác.

| Hình | Chỉnh sửa | Chèn vào slide | In hoặc phóng to |
|---|---|---|---|
| Data Warehouse · 5 tầng | [SVG](data-warehouse.svg) | [PNG](data-warehouse.png) | [PDF](data-warehouse.pdf) |
| Data Pipeline · 6 bước | [SVG](data-pipeline.svg) | [PNG](data-pipeline.png) | [PDF](data-pipeline.pdf) |

## 1. Chuẩn bị nguồn và bản mẫu

1. Mở [báo cáo khảo sát](../../../../Data/Interim/Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf). Đọc trang 15–21 để chọn KPI, trang 22–26 để kiểm tra nguồn, trang 33–38 để xác định khóa và bảng đích. Đếm trang bìa là trang 1.
2. Đối chiếu [Data/raw](../../../../Data/raw) với bảng dưới. Thư mục này có **6 CSV**, gồm 5 tệp nghiệp vụ và 1 tệp đối chiếu. Bổ sung vào danh sách đầu vào duy nhất [sales.csv](../../../data/raw/sales.csv) từ `vendor-performance-eda/data/raw`. Sáu tệp trùng tên ở hai nơi giống nhau từng byte, chỉ đọc mỗi tệp một lần.
3. Mở hai bản SVG trong thư mục này bằng Inkscape để chỉnh tiếp. Nếu dựng lại từ đầu, sao chép `Data_WareHouse_2024.svg` và `PipeLine_2024.svg` từ [thư mục mẫu](../../../../src/Kiến%20trúc%20Data%20Warehouse/Data_Warehouse). Giữ kích thước trang, số cột, màu, mũi tên, các khung nét đứt và vị trí biểu tượng. Dùng công cụ văn bản để thay nhãn trong từng khung.

| Tệp CSV | Dòng dữ liệu | Cột | Nội dung đưa vào hình |
|---|---:|---:|---|
| begin_inventory | 206.529 | 9 | Tồn ngày 01/01 |
| end_inventory | 224.489 | 9 | Tồn ngày 31/12 |
| purchase_prices | 12.261 | 9 | Sản phẩm, giá và nhà cung cấp (NCC) |
| purchases | 2.372.474 | 16 | Dòng nhận hàng theo đơn mua (PO) |
| sales † | 12.825.363 | 14 | Bán hàng tại điểm bán (POS) |
| vendor_invoice | 5.543 | 10 | Hóa đơn phải trả (AP), cước và phê duyệt |
| vendor_sales_summary * | 10.692 | 18 | Chỉ đối chiếu, loại khỏi phép tính KPI |
| **Tổng** | **15.657.351** | **85** | **15.646.659 dòng nghiệp vụ và 10.692 dòng đối chiếu** |

Số dòng trên đã trừ tiêu đề. Dấu † chỉ nguồn bổ sung. Dấu * đánh dấu bảng tổng hợp có cước lặp. Các mốc KPI bên dưới lấy từ báo cáo để kiểm thử khi triển khai ETL.

## 2. Vẽ kiến trúc Data Warehouse

![Kiến trúc kho dữ liệu theo năm tầng](data-warehouse.svg)

Dùng trang **1608 × 720**. Điền lần lượt từ trái sang phải.

1. **Data Sources** — Ghi tên 7 bảng theo thứ tự trên, bỏ đuôi CSV. Đặt giải thích hai ký hiệu vào ô dưới danh sách.
2. **Staging Area** — Chia thành ba phần gồm trích xuất bằng Python, nạp vào SQLite `staging.db`, hợp nhất toàn lô vào `analytics.db`. Mũi tên đi sang kho mang dữ liệu đã chuẩn hóa và kết quả ghép của cùng một lô.
3. **Data Warehouse** — Đặt mô hình sao ở trên, 5 chiều ở giữa và 4 bảng sự kiện ở dưới. Dùng chiều ngày, cửa hàng, sản phẩm, NCC và đầu đơn PO. Đặt Approval và nhóm quy mô đơn ở đầu đơn. Tồn đầu và cuối là hai mốc trong cùng bảng tồn.
4. **Data Marts** — Tạo bốn ô theo bảng dưới. Mỗi ô là một góc phân tích trên kho chung. Ghi mã dashboard và chỉ số tiêu biểu để thể hiện quan hệ với cột cuối.
5. **Business Intelligence** — Đặt Power BI, Power Query và DAX ở đầu cột. Giữ bốn thẻ D1–D4, bỏ dòng D5 của mẫu. Ưu tiên D3 khi trình bày theo trang 38.

| Dashboard | Dữ liệu kết hợp | Mốc kiểm tra theo khảo sát |
|---|---|---|
| D1 · Thu mua và nhà cung cấp | Nhận hàng, đầu đơn PO, NCC | Giá trị PO có Approval chiếm 56,33%. Thời gian nhận trung bình 7,62 ngày/dòng |
| D2 · Cước nhập hàng và công nợ AP | Hóa đơn, PO đối sánh, ngày lập và ngày trả | Cước khoảng 1,64 triệu USD. Thời gian thanh toán 35,47 ngày/PO |
| D3 · Quản trị tồn kho | Tồn hai mốc, nhập và bán theo cửa hàng × sản phẩm | 6.044 vị trí hết tồn đầu kỳ và 7.230 cuối kỳ. Tách cửa hàng 46 và 81 khi tính vòng quay đủ năm |
| D4 · Sức bán và biên lợi nhuận | POS, giá vốn theo sản phẩm và tổng cước AP | Doanh thu khoảng 452,06 triệu USD. Chỉ trừ tổng cước khi tính lãi toàn chuỗi |

## 3. Vẽ Data Pipeline

![Quy trình từ tệp nguồn đến Power BI](data-pipeline.svg)

Dùng trang **1740 × 890**. Giữ sáu cột và đồng bộ tên bước với dải mũi tên dưới cùng. Theo [đặc tả ETL](../../Đặc%20tả%20ETL/README.md), nạp staging trước khi ghép toàn lô vì một PO có thể nằm trong nhiều khối đọc.

1. **Sources** — Ghi danh sách tệp cùng tổng số dòng nghiệp vụ và đối chiếu. Bộ tĩnh chạy theo yêu cầu. Chỉ đề xuất lô đêm T+1 khi có đủ nguồn hằng ngày.
2. **Extract & Validate** — Ghi mã lô, tên tệp, SHA-256 và số dòng. Kiểm tra UTF-8, tên và thứ tự cột. Đọc tối đa 200.000 dòng/khối và giữ số thứ tự dòng nguồn. Dừng nếu thiếu tệp hoặc sai cấu trúc.
3. **Load to Staging** — Nạp 7 bảng vào SQLite. Kiểm đếm từng bảng sau nạp, hoàn tác tệp lỗi. Tách bảng đối chiếu khỏi 6 bảng nghiệp vụ trước khi xử lý tiếp.
4. **Transform & Match** — Chuẩn hóa và ghép theo quy tắc bên dưới. Lưu dữ liệu sạch, khóa ghép, tình trạng đối sánh và mã lô vào `analytics.db`.
5. **Model** — Dùng DuckDB đọc cùng lô, tạo `dim_date`, `dim_store`, `dim_brand_product`, `dim_vendor`, `dim_po_header`. Tra khóa chiều cho từng bảng sự kiện rồi xuất Parquet. Lịch bao phủ 20/12/2023–19/02/2025 để tính cả ngày đặt và ngày trả ngoài năm 2024.
6. **Check & Publish** — Kiểm tra trùng khóa, khóa mồ côi, số dòng, tổng tiền và cân đối tồn. Khi đạt, Power Query nhập cả bộ cùng phiên bản và DAX tính KPI. Khi lỗi, ghi nguyên nhân theo mã lô và giữ bản đã duyệt gần nhất.

| Bảng sự kiện | Một dòng đại diện cho | Quy tắc kiểm tra |
|---|---|---|
| `fact_sales_daily` | Store × Brand × SalesDate | Giữ và gắn cờ 55 dòng có lượng bán dương nhưng doanh thu bằng 0 |
| `fact_purchase_receipt` | PO × Store × Brand × ReceivingDate | Giữ NCC thực tế trên giao dịch khi khác danh mục |
| `fact_inventory_snapshot` | Store × Brand × ngày chốt | Chỉ cộng trong cùng mốc, phân biệt thiếu dòng với tồn bằng 0 |
| `fact_ap_invoice` | Một hóa đơn nguồn | Giữ đủ 5.543 hóa đơn kể cả khi chưa ghép chắc chắn. Cộng Freight một lần tại đây |

**Quy tắc cần giải thích khi trình bày cột 4**

- Dùng cặp Store và Brand để đối soát tồn. Bổ sung TYWARDREATH cho 1.284 ô City thiếu của cửa hàng 46 sau khi kiểm tra với tồn đầu. Gắn cờ thời gian hoạt động của cửa hàng 46 và 81.
- Thống nhất VendorNo và VendorNumber, cắt khoảng trắng tên và hợp nhất 132 NCC, gồm mã 201359. Nối sản phẩm theo Brand, giữ NCC giao dịch cho 44 SKU nhập và 47 SKU bán đổi NCC.
- Giữ cờ Approval gốc khi gán nhãn cho ô trống hợp lệ. Đánh dấu riêng dữ liệu danh mục thiếu của Brand 4202.
- Đối sánh 1.351 PO từ 25/09, gồm 1.336 PO lệch mã. So NCC, số lượng, số tiền làm tròn đến cent và thứ tự. Lưu các ứng viên trùng để rà soát. Ghép trực tiếp cước vào từng dòng nhận sẽ làm tăng sai tổng cước.

## 4. Kiểm tra và xuất hình

1. Theo mũi tên từ trái sang phải. Kiểm tra cột nguồn của hai hình cùng số tệp, cột kho cùng 5 chiều và 4 bảng sự kiện, cột BI cùng thứ tự D1–D4.
2. Kiểm tra phép cân đối toàn chuỗi, gồm cả cửa hàng 46 và 81. **4.219.275 tồn đầu + 33.584.377 nhập − 32.917.876 bán = 4.885.776 chai tồn cuối.**
3. Lưu SVG với chữ còn chỉnh sửa được. Xuất PDF một trang theo khổ gốc, sau đó xuất PNG 300 dpi. Kiểm tra dấu tiếng Việt, nhãn dài `fact_inventory_snapshot`, các ký hiệu † và * cùng bốn thẻ dashboard ở mức thu phóng 100%.
4. Khi chia sẻ hình, chỉ đưa số liệu tổng hợp lên slide. Giới hạn quyền đọc tệp nguồn và bảng đối sánh theo vai trò.
