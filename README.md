# Quản trị tồn kho chuỗi bán lẻ đồ uống

[Kiến trúc kho dữ liệu](docs/data-warehouse.html)

Thư mục data chứa nguồn và từ điển. docs chứa đặc tả. notebooks dành cho khám phá, src cho xử lý, test cho kiểm thử, dashboard cho Power BI, report cho bằng chứng. graphify-out lưu đồ thị tri thức.

## Dựng kho dữ liệu

Cần Python 3.12 trở lên, bảy tệp CSV trong `data/raw/` và khoảng 6 GB trống. Gói `src/warehouse` chỉ dùng thư viện chuẩn.

```powershell
$env:PYTHONPATH = "src"
python -m warehouse
```

Lệnh nạp CSV vào `data/interim/staging.db`, ghép đơn mua với hóa đơn, rồi dựng `data/processed/warehouse.db` gồm 5 bảng chiều, 4 bảng sự kiện, các bảng gom theo tháng, 4 mart và lớp chỉ số `kpi_*`. Nếu một kiểm tra chặn không đạt, bản cũ được giữ nguyên. Chạy riêng từng bước bằng `--steps staging` hoặc `--steps warehouse`. Khi dùng bộ CSV khác bộ 2024, thêm `--no-reference`.

Có 1.409 cặp PO và hóa đơn khác nhau ở số PO hoặc ngày giữa hai bảng nguồn. Kho giữ cả hai phía, đánh dấu chỗ lệch và ghi trạng thái ở `dim_po.po_status`. Khi có chứng từ, điền phía được chọn vào `data/reference/po_resolution.csv` rồi chạy `python -m warehouse --steps warehouse`.

Báo cáo Power BI gồm 4 dashboard, đọc tệp Parquet do `python -m build` xuất từ `warehouse.db`. Cách dựng và đưa lên web: xem [dashboard/README.md](dashboard/README.md).

Kiểm thử bằng `pytest test/warehouse`. Thêm `-m real_data` để chạy trên dữ liệu thật.

## Khám phá dữ liệu

Cần `data/processed/warehouse.db` và `data/interim/staging.db`, R 4.x với ggplot2, gridExtra, showtext và psych, font Latin Modern Sans (gói `lm` của TeX), Excel trên Windows có Analysis ToolPak. Chạy lần lượt các ô trong `notebooks/EDA.ipynb`. Mã nằm ở `src/eda/story.py`; đối soát PO ở `po.py`, kiểm định phía sai số PO ở `po_side.py`, kiểm định và hồi quy ở `regression.py`, chuỗi thời gian ở `series.py`, PCA, phân cụm và phân lớp ở `models.py`, font và màu ở `style.py`. Caption trong hình chỉ nêu tên biểu đồ, nhận định viết ở ô markdown. Hình PNG lưu ở `report/figure`, bản PDF ở `report/pdf`, bảng ở `report/table`.

Sơ đồ tái cấu trúc, mô hình chỉ số, cách xử lý PO và kế hoạch nằm ở [Tái cấu trúc hệ thống](docs/Tái%20cấu%20trúc%20hệ%20thống/README.md).

## Trạng thái bản công bố

Repo lưu hồ sơ thiết kế, đặc tả nghiệp vụ, mô hình dữ liệu, checklist và đồ thị tri thức. Báo cáo Power BI nằm ở `dashboard/KhoDuLieu.pbix`. Dữ liệu nguồn trong `data/raw/` và các bản sao tài liệu tham khảo được lưu riêng. Xem [từ điển dữ liệu](data/data_dictionary.md) để tra cấu trúc bộ dữ liệu.
