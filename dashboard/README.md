# Báo cáo Power BI quản trị tồn kho

Mở [KhoDuLieu.pbix](KhoDuLieu.pbix) bằng Power BI Desktop trên Windows để xem bản báo cáo có dữ liệu đã nhập. Báo cáo gồm bốn dashboard theo [thiết kế kho dữ liệu](../docs/data-warehouse.html) và [pipeline](../docs/data-pipeline.html).

| Dashboard | Kiểu | Trả lời câu hỏi |
|---|---|---|
| D1. Thu mua và nhà cung cấp | Vận hành, cảnh báo | Mua của ai, đơn nào nhận chậm? |
| D2. Cước nhập hàng và công nợ AP | Vận hành, tài chính | Cước nào bất thường, còn nợ bao nhiêu? |
| D3. Quản trị tồn kho | Phân tích tồn kho | Hàng dư nằm ở cửa hàng và mặt hàng nào? |
| D4. Sức bán và biên lợi nhuận | Dòng thời gian, OLAP (phân tích đa chiều) | Mặt hàng nào bán được, ở đâu và vào thời điểm nào? |

Các trang hỗ trợ gồm Trang chủ, Cảnh báo cần xử lý, Readme (thống kê dự án, ma trận bus), Phím tắt, năm trang drill-through để xem chi tiết theo đối tượng và năm trang tooltip để giải thích khi rê chuột. Mỗi trang có một bản nền sáng và một bản nền tối.

## Thao tác chính

Trong Power BI Desktop, giữ Ctrl khi bấm nút. Trên web chỉ cần bấm.

| Việc cần làm | Cách làm |
|---|---|
| Xem cảnh báo | Mở trang Cảnh báo, hoặc bảng "Việc cần xử lý" ở Trang chủ. Chọn một dòng rồi bấm "Chi tiết cảnh báo" |
| Đi tiếp từ cảnh báo | Ở trang chi tiết, chọn một dòng trong danh sách rồi bấm "Chi tiết nhà cung cấp", "Chi tiết cửa hàng" hoặc "Chi tiết mặt hàng", tùy cột nào của dòng có dữ liệu |
| Drill-through từ biểu đồ | Chọn một đối tượng rồi bấm biểu tượng vừa sáng lên ở dải trái, hoặc bấm chuột phải và chọn **Drill through** |
| Đổi nền sáng, tối | Biểu tượng mặt trăng, mặt trời ở góc phải trên. Bộ lọc ở menu trái được giữ nguyên |
| Cây phân rã (D4) | Dấu + thêm cấp, mũi tên ở đầu và cuối mỗi cột cuộn lên, xuống, kéo nền để cuộn ngang |
| Khuynh hướng, mùa vụ (D4) | Tab "Khuynh hướng, mùa vụ": đường khuynh hướng theo ngày, chỉ số mùa vụ theo thứ, tháng và thành phố |

### Phím số chuyển trang

Dùng [tiện ích phím số](phim-so.ps1) khi mở báo cáo bằng Power BI Desktop trên Windows. Chạy từ thư mục gốc của repository.

```powershell
powershell -ExecutionPolicy Bypass -File dashboard\phim-so.ps1
```

Phím 1 đến 8 mở trang theo thứ tự trên thanh menu, phím 0 đổi nền. Phím chỉ có tác dụng khi cửa sổ `KhoDuLieu` đang ở trước và con trỏ không nằm trong ô nhập. Nhấn Ctrl + C để dừng. Nếu đổi tên file, thêm `-Ten "tên mới"`.

## Cập nhật dữ liệu

Sau khi có `data/processed/warehouse.db`, chạy từ thư mục gốc trong PowerShell.

```powershell
python -m pip install "duckdb>=1.2"
Push-Location dashboard
try {
    python -m build.export_data
} finally {
    Pop-Location
}
```

Script xuất 15 tệp Parquet vào `data/processed/public/` và đối chiếu doanh thu, hàng nhận, tồn kho, hóa đơn và cước với kho. Giữ trong cùng thư mục hai tệp thống kê giao diện đã có là `danh_muc.parquet` và `loai_bieu_do.parquet`. Khi lệnh báo đối chiếu đạt, mở PBIX, đặt tham số `ThuMucDuLieu` trỏ đến thư mục Parquet trong **Transform data > Edit parameters** rồi chọn **Refresh**.

## Chỉnh sửa báo cáo

Tiêu đề và chú thích viết bằng cụm danh từ, không viết thành câu khẳng định.

Chỉnh sửa báo cáo bàn giao trực tiếp trong PBIX. `KhoDuLieu.pbip` và các script dựng mô hình, trang báo cáo trong `build/` lưu bản dựng ban đầu. Lệnh `python -m build` ghi lại bộ PBIP và chỉ nên dùng khi cần tái tạo bản dựng đó.

| Tệp | Nội dung |
|---|---|
| `build/export_data.py` | Xuất Parquet ra `data/processed/public/` và đối chiếu tổng với kho |
| `build/tables.py`, `build/measures.py` | Bảng, quan hệ, phân cấp và DAX |
| `build/pages.py` | Nội dung và bố cục từng trang |
| `build/model.py`, `build/pbir.py` | Ghi TMDL và PBIR |
| `assets/` | Logo, theme và biểu tượng của bản dựng ban đầu |
| [phim-so.ps1](phim-so.ps1) | Phím số chuyển trang trong Power BI Desktop |

Biểu tượng trong PBIX lấy từ [Uicons by Flaticon](https://www.flaticon.com/uicons). Giấy phép miễn phí yêu cầu ghi nguồn, vì vậy cần giữ dòng ghi nguồn ở chân trang.

## Công bố báo cáo trên web

Công bố qua **Publish to web** cần tài khoản Power BI có quyền tạo mã nhúng và tính năng được quản trị viên cho phép. Mọi người có thể truy cập báo cáo và dữ liệu nền của mô hình mà không cần đăng nhập. Chỉ dùng với dữ liệu đã được duyệt công khai. [Hướng dẫn Microsoft Learn](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web).

1. Mở `KhoDuLieu.pbix`, chọn **Home > Publish** rồi chọn workspace đích.
2. Mở báo cáo trên [app.powerbi.com](https://app.powerbi.com), chọn **File > Embed report > Publish to web (public)**, rồi **Create embed code**.
3. Dùng liên kết nhận được để chia sẻ, hoặc dán đoạn `iframe` vào trang web.

Để ngừng công bố, xóa mã nhúng trong **Settings > Manage embed codes** của workspace.

## Quy ước số liệu

- Số được làm tròn đến hàng nguyên, nghìn hoặc triệu, phân cách hàng nghìn bằng dấu phẩy (1,000). Riêng số ngày có một chữ số thập phân (9,9 ngày).
- Thẻ "Tồn cuối kỳ" lấy mốc cuối quý hoặc tháng đang chọn. Không chọn thì lấy 31/12/2024.
- Bảng "Việc cần xử lý" ở Trang chủ ghi "Cần rà" từ 20%, "Theo dõi" từ 10% số đối tượng.
- Chỉ số mùa vụ là doanh thu bình quân ngày của một thứ hoặc tháng so với mức chung của phạm vi đang xem (100). Cột "Sau khi trừ khuynh hướng" so với đường hồi quy tuyến tính theo ngày.
- Trong biểu đồ "Tồn tăng theo thành phố và cửa hàng" ở D3, màu cam là tồn tăng so với đầu kỳ, màu xanh là tồn giảm.

## Lưu ý về số liệu

- Biên lợi nhuận, vòng quay và số ngày đủ bán chưa được công bố, theo quy tắc A04 trong [khảo sát nghiệp vụ](../docs/Kh%E1%BA%A3o%20s%C3%A1t%20nghi%E1%BB%87p%20v%E1%BB%A5/README.md). Giá vốn cũng không có trong dữ liệu xuất ra.
- Hóa đơn tranh chấp luôn hiện cạnh số ngày nhận và số ngày trả. Không xếp hạng nhà cung cấp theo số ngày trả tiền.
- Dữ liệu chỉ có năm 2024, nên chỉ số theo tháng chưa tách được mùa vụ lặp lại hằng năm với biến động riêng của năm đó.
- Công nợ không gồm nợ mang sang từ năm 2023, vì dữ liệu nguồn không có.
