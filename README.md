<p align="center">
  <img src="dashboard/assets/logo.svg" alt="" width="88">
</p>

<h1 align="center">Kho dữ liệu quản trị tồn kho chuỗi bán lẻ đồ uống</h1>

<p align="center">
  Từ 15.6 triệu dòng CSV đến kho dữ liệu đã đối soát và báo cáo Power BI
</p>

<p align="center">
  <a href="#dựng-và-kiểm-tra-kho-dữ-liệu"><img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white" alt="Python 3.12 trở lên"></a>
  <a href="src/warehouse/sql/"><img src="https://img.shields.io/badge/SQLite-kho%20d%E1%BB%AF%20li%E1%BB%87u-003B57?logo=sqlite&logoColor=white" alt="Kho dữ liệu SQLite"></a>
  <a href="dashboard/README.md"><img src="https://img.shields.io/badge/Power%20BI-4%20dashboard-CC4802" alt="Bốn dashboard Power BI"></a>
  <a href="test/warehouse/"><img src="https://img.shields.io/badge/ki%E1%BB%83m%20th%E1%BB%AD-pytest-0A9EDC?logo=pytest&logoColor=white" alt="Kiểm thử bằng pytest"></a>
</p>

<p align="center">
  <a href="#bắt-đầu">Bắt đầu</a> ·
  <a href="#kết-quả-chính">Kết quả chính</a> ·
  <a href="#kiến-trúc">Kiến trúc</a> ·
  <a href="dashboard/README.md">Power BI</a> ·
  <a href="docs/README.md">Tài liệu</a> ·
  <a href="data/data_dictionary.md">Từ điển dữ liệu</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="dashboard/assets/screenshots/trang-chu-toi.png">
    <img src="dashboard/assets/screenshots/trang-chu.png" alt="Trang chủ báo cáo Power BI: doanh thu 452 triệu USD, tồn cuối kỳ 4,886 nghìn đơn vị, cùng các biểu đồ theo cửa hàng, tháng, hạng ABC và nhà cung cấp" width="100%">
  </picture>
</p>

Dự án biến bảy tệp CSV về bán hàng, nhập hàng, tồn kho và hóa đơn năm 2024 thành một kho dữ liệu SQLite đã đối soát và một báo cáo Power BI. Kết quả giúp trả lời câu hỏi: **vì sao tồn kho tăng 15.8% trong năm, và nên điều chỉnh việc nhập hàng ở đâu?**

- **Số liệu đối soát được.** Tồn đầu cộng nhập trừ bán khớp tồn cuối ở cả 274,649 cặp cửa hàng và mặt hàng.
- **Có cổng kiểm chất lượng.** Khi một kiểm tra mức `BLOCK` thất bại, pipeline giữ lại tệp đầu ra trước đó.
- **Truy vết được nguồn.** Kho giữ giá trị của cả hai phía khi đơn mua (PO) và hóa đơn ghi khác nhau.
- **Mở ra dùng ngay.** Tệp PBIX đã có sẵn dữ liệu, gồm bốn dashboard, nền sáng và tối, bố cục cho điện thoại.

## Bắt đầu

| Bạn muốn | Cách làm |
|---|---|
| Xem báo cáo | Tải [KhoDuLieu.pbix](dashboard/KhoDuLieu.pbix) và mở bằng Power BI Desktop trên Windows |
| Đọc phân tích | Mở [notebook EDA](notebooks/EDA.ipynb) |
| Tự dựng kho | Chuẩn bị bảy CSV rồi làm theo [phần dựng kho](#dựng-và-kiểm-tra-kho-dữ-liệu) |
| Hiểu thiết kế | Bắt đầu từ [mục lục tài liệu](docs/README.md) |

## Kết quả chính

**Nhập nhiều hơn bán 666,501 đơn vị.** Tồn kho tăng từ 4,219,275 lên 4,885,776 đơn vị.

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="report/figure/3_8_ton_tang_theo_cua_hang.png" alt="Biểu đồ cột chênh lệch tồn cuối và tồn đầu của 80 cửa hàng, cao nhất ở cửa hàng 50, 74 và 81"><br>
      <b>Ba cửa hàng chiếm 55.6% mức tăng ròng.</b> Đó là cửa hàng 50, 74 và 81. Cửa hàng 81 chỉ bắt đầu bán từ cuối tháng 8.
    </td>
    <td width="50%" valign="top">
      <img src="report/figure/4_1_nhap_ban_theo_thang.png" alt="Biểu đồ lượng nhập, lượng bán và chênh lệch theo tháng, tháng 8 nhập dư nhiều nhất"><br>
      <b>Tháng 8 nhập dư nhiều nhất.</b> Lượng nhập vượt lượng bán 435,852 đơn vị, ngay sau tháng 7 bán mạnh.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <img src="report/figure/2_2_pareto_nha_cung_cap.png" alt="Biểu đồ Pareto doanh thu theo nhà cung cấp"><br>
      <b>Năm nhà cung cấp mang lại 44% doanh thu.</b> Riêng Diageo chiếm 15.2%.
    </td>
    <td valign="top">
      <img src="report/figure/3_2_co_cau_abc.png" alt="Biểu đồ cơ cấu hạng ABC theo số mặt hàng, doanh thu và vốn tồn"><br>
      <b>13.7% mặt hàng tạo ra 80% doanh thu.</b> Hạng C chỉ đóng góp 5% doanh thu nhưng giữ 58% vốn tồn chậm.
    </td>
  </tr>
</table>

Bảng số liệu của từng hình nằm trong [report/table/](report/table/).

## Báo cáo Power BI

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="dashboard/assets/screenshots/d1-thu-mua.png"><img src="dashboard/assets/screenshots/d1-thu-mua.png" alt="Dashboard D1. Thu mua và nhà cung cấp"></a><br>
      <b>D1. Thu mua và nhà cung cấp</b><br>Mua của ai, đơn nào nhận chậm?
    </td>
    <td width="50%" valign="top">
      <a href="dashboard/assets/screenshots/d2-cuoc-cong-no.png"><img src="dashboard/assets/screenshots/d2-cuoc-cong-no.png" alt="Dashboard D2. Cước nhập hàng và công nợ"></a><br>
      <b>D2. Cước nhập hàng và công nợ</b><br>Cước nào bất thường, còn nợ bao nhiêu?
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="dashboard/assets/screenshots/d3-ton-kho.png"><img src="dashboard/assets/screenshots/d3-ton-kho.png" alt="Dashboard D3. Quản trị tồn kho"></a><br>
      <b>D3. Quản trị tồn kho</b><br>Hàng dư nằm ở cửa hàng và mặt hàng nào?
    </td>
    <td width="50%" valign="top">
      <a href="dashboard/assets/screenshots/d4-suc-ban.png"><img src="dashboard/assets/screenshots/d4-suc-ban.png" alt="Dashboard D4. Sức bán và xu hướng tiêu thụ"></a><br>
      <b>D4. Sức bán và xu hướng tiêu thụ</b><br>Mặt hàng nào bán được, ở đâu và khi nào?
    </td>
  </tr>
</table>

Trang chủ tổng hợp các chỉ số chính. Từ đó, bấm chuột phải vào một biểu đồ và chọn **Drill through** để mở dashboard chi tiết với đúng phạm vi vừa chọn. Xem [hướng dẫn Power BI](dashboard/README.md) để biết các thao tác, phím tắt và cách làm mới dữ liệu.

## Kiến trúc

```mermaid
flowchart LR
    CSV["7 tệp CSV<br/>15.6 triệu dòng"] --> STG["Staging<br/>SQLite"]
    STG --> MATCH["Ghép PO<br/>và hóa đơn"]
    MATCH --> DWH["Kho dữ liệu<br/>5 chiều, 4 sự kiện"]
    DWH --> MART["4 data mart<br/>và lớp KPI"]
    MART --> PQ["Parquet"]
    PQ --> BI["Power BI<br/>4 dashboard"]
    DQ{{"Cổng kiểm chất lượng"}} -.-> STG
    DQ -.-> MATCH
    DQ -.-> DWH
```

| Lớp | Công cụ | Mã nguồn |
|---|---|---|
| Nạp và chuẩn hóa | Python (thư viện chuẩn), SQLite | [staging.py](src/warehouse/staging.py) |
| Ghép PO, mô hình sao, data mart, KPI | SQL | [src/warehouse/sql/](src/warehouse/sql/) |
| Kiểm tra chất lượng | Python, SQL | [quality.py](src/warehouse/quality.py) |
| Xuất dữ liệu cho báo cáo | DuckDB, Parquet | [export_data.py](dashboard/build/export_data.py) |
| Phân tích khám phá | pandas, statsmodels, scikit-learn, R | [src/eda/](src/eda/) |

Xem thêm [sơ đồ kho dữ liệu](docs/data-warehouse.html), [mô hình chiều](docs/Mô%20hình%20chiều/README.md) và [đặc tả ETL](docs/Đặc%20tả%20ETL/README.md).

## Dựng và kiểm tra kho dữ liệu

Bạn cần Python 3.12 trở lên và khoảng 6 GB dung lượng trống. Bước dựng kho không cần cài thêm thư viện.

**1. Tải mã nguồn**

```powershell
git clone https://github.com/khanhhun2k5/vendor-performance-eda.git
cd vendor-performance-eda
```

**2. Đặt bảy CSV vào `data/raw/`.** Repository không kèm các tệp này. Xem tên tệp và vai trò trong [hướng dẫn dữ liệu](data/readme.md).

**3. Dựng kho**

```powershell
$env:PYTHONPATH = "src"
python -m warehouse
```

Lệnh tạo `data/interim/staging.db` và `data/processed/warehouse.db`, rồi in kết quả từng phép kiểm.

**4. Chạy kiểm thử**

```powershell
python -m pip install "pytest>=8"
python -m pytest test/warehouse
```

<details>
<summary><b>Tùy chọn khi dựng kho và kiểm thử</b></summary>

| Lệnh | Tác dụng |
|---|---|
| `python -m warehouse --steps staging` | Chỉ nạp staging |
| `python -m warehouse --steps warehouse` | Chỉ dựng kho, cần staging đã nạp |
| `python -m warehouse --no-reference` | Bỏ đối chiếu với các mốc năm 2024, dùng cho dữ liệu thử nghiệm cùng cấu trúc |
| `python -m pytest test/warehouse -m real_data` | Kiểm thử trên bộ CSV năm 2024, dựng kho trong thư mục tạm |

</details>

<details>
<summary><b>Chạy lại phân tích khám phá (EDA)</b></summary>

Cần có `staging.db` và `warehouse.db` từ bước trên.

```powershell
python -m pip install -r requirements.txt jupyterlab
python -m jupyterlab
```

Mở [EDA.ipynb](notebooks/EDA.ipynb) và chạy các ô theo thứ tự. Phần dựng hình bằng R cần R 4.x, `ggplot2`, `gridExtra`, `showtext`, `psych` và font Latin Modern Sans. Phần Analysis ToolPak cần Excel trên Windows. Kết quả được ghi vào `report/table/`, `report/figure/` và `report/pdf/`.

</details>

## Giới hạn của số liệu

- **PO và hóa đơn còn lệch.** 1,409 cặp có mã hoặc ngày khác nhau giữa hai nguồn. Tiền và lượng vẫn khớp, nhưng không nên xếp hạng nhà cung cấp theo số ngày trả tiền. Khi có chứng từ, cập nhật [po_resolution.csv](data/reference/po_resolution.csv) theo [quy trình xác minh PO](docs/Tái%20cấu%20trúc%20hệ%20thống/README.md) rồi dựng lại kho.
- **Chỉ có dữ liệu một năm.** Chưa thể tách mùa vụ lặp lại hằng năm khỏi biến động riêng của năm 2024.
- **Chưa công bố biên lợi nhuận và vòng quay tồn.** Giá vốn mới là ước tính theo giá mua danh mục. Xem quy tắc A04 trong [khảo sát nghiệp vụ](docs/Khảo%20sát%20nghiệp%20vụ/README.md).

## Cấu trúc repository

| Thư mục | Nội dung |
|---|---|
| [src/warehouse/](src/warehouse/) | Pipeline dựng kho, quy tắc ghép PO và phép kiểm chất lượng |
| [src/eda/](src/eda/) và [notebooks/](notebooks/) | Mã và notebook phân tích khám phá |
| [dashboard/](dashboard/README.md) | Báo cáo PBIX, mã xuất Parquet và tiện ích phím số |
| [data/](data/readme.md) | Hướng dẫn nguồn, từ điển dữ liệu và quyết định đối soát |
| [test/](test/) | Kiểm thử pipeline và phân tích |
| [report/](report/) | Hình và bảng kết quả |
| [docs/](docs/README.md) | Hồ sơ nghiệp vụ, thiết kế, nghiệm thu và vận hành |
| [Slides/](Slides/Final/) | Slide trình bày |
| [outputs/etl_stg/](outputs/etl_stg/README.md) | Công cụ tạo SQLite theo từng CSV để truy vết nguồn |
| [graphify-out/](graphify-out/GRAPH_REPORT.md) | Đồ thị tri thức của dự án |

## Đồ thị tri thức

Dự án có sẵn đồ thị liên kết mã nguồn, SQL, báo cáo và tài liệu, tạo bằng [Graphify](https://github.com/Graphify-Labs/graphify). Đọc [báo cáo tổng quan](graphify-out/GRAPH_REPORT.md), hoặc tải [graph.html](graphify-out/graph.html) về và mở bằng trình duyệt. Khi đã cài Graphify, bạn có thể hỏi trực tiếp:

```powershell
graphify query "Power BI lấy dữ liệu từ đâu?"
graphify update .
```

## Giấy phép

Mã nguồn phát hành theo [giấy phép MIT](LICENSE).
