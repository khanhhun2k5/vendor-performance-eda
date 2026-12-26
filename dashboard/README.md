# Báo cáo Power BI quản trị tồn kho

Mở [KhoDuLieu.pbix](KhoDuLieu.pbix) bằng Power BI Desktop trên Windows để xem bản báo cáo có dữ liệu đã nhập. Báo cáo gồm bốn dashboard theo [thiết kế kho dữ liệu](../docs/data-warehouse.html) và [pipeline](../docs/data-pipeline.html).

| Dashboard | Kiểu | Trả lời câu hỏi |
|---|---|---|
| D1. Thu mua và nhà cung cấp | Vận hành | Mua của ai, đơn nào nhận chậm? |
| D2. Cước nhập hàng và công nợ AP | Vận hành, tài chính | Cước nào bất thường, còn nợ bao nhiêu? |
| D3. Quản trị tồn kho | Phân tích tồn kho | Hàng dư nằm ở cửa hàng và mặt hàng nào? |
| D4. Sức bán và xu hướng tiêu thụ | Dòng thời gian, OLAP (phân tích đa chiều) | Mặt hàng nào bán được, ở đâu và vào thời điểm nào? |

Trang chủ tổng hợp năm chỉ số chính, doanh thu theo cửa hàng, nhập, bán, tồn theo tháng, kết quả theo quý, cơ cấu theo hạng ABC, nhà cung cấp chủ lực và khối "Điểm cần chú ý và việc cần làm" (số liệu đổi theo bộ lọc, biểu tượng mở dashboard chi tiết). Báo cáo có năm trang menu và tám trang tooltip (thông tin khi rê chuột, trong đó ba trang là định nghĩa của thẻ PO cước cao, Đơn nhận chậm, Mặt hàng tồn vượt bán), mỗi trang có một bản nền sáng và một bản nền tối.

## Thao tác chính

Trong Power BI Desktop, giữ Ctrl khi bấm nút. Trên web chỉ cần bấm.

| Việc cần làm | Cách làm |
|---|---|
| Drill-through sang dashboard khác | Bấm chuột phải vào một ô hoặc một thanh rồi chọn **Drill through**. Trang đích chỉ hiện số liệu của ô vừa chọn |
| Lọc dữ liệu | Biểu tượng phễu ở dải trái mở menu bộ lọc |
| Quay lại, bỏ ô vừa chọn | Nút **Quay lại** trên thanh menu quay về trang trước. Biểu tượng phễu gạch chéo ở dải trái xóa mọi bộ lọc, kể cả ô vừa drill-through |
| Kiểm tra phạm vi đang xem | Dòng "Phạm vi" ở chân trang |
| Đổi nền sáng, tối | Biểu tượng mặt trăng, mặt trời ở góc phải trên. Bộ lọc ở menu trái được giữ nguyên |
| Bảng pivot (D4) | Ô **Hàng** chọn một hoặc nhiều chiều (giữ Ctrl để chọn thêm), ô **Cột** chọn một chiều, ô **Chỉ số** chọn số liệu. Dấu + mở cấp tiếp theo của hàng |
| Cây phân rã (D4) | Dấu + thêm cấp, mũi tên ở đầu và cuối mỗi cột cuộn lên, xuống, kéo nền để cuộn ngang |

Drill-through chỉ nối Trang chủ và bốn dashboard.

| Từ | Sang |
|---|---|
| Trang chủ | D1, D2, D3, D4 |
| D1 | D2, D4 |
| D2 | D1, D4 |
| D3 | D4 |
| D4 | D1, D2, D3 |

### Xem trên điện thoại

Năm trang menu và năm bản nền tối có bố cục riêng cho điện thoại (Mobile layout, khung rộng 324 px). Ứng dụng Power BI Mobile tự mở bố cục này khi xoay dọc, xoay ngang thì hiện bố cục máy tính. Trong Power BI Desktop, xem và chỉnh bố cục ở **View > Mobile layout**.

| Phần | Trên điện thoại |
|---|---|
| Đầu trang | Tên trang, nút đổi nền, hàng sáu ô Quay lại và năm trang |
| Bộ lọc | Phễu, phễu gạch chéo và dòng "Phạm vi" nằm ngay dưới đầu trang. Menu bộ lọc phủ cả màn hình, nút × để đóng |
| Nội dung | Thẻ chỉ số, biểu đồ và bảng xếp thành một cột theo thứ tự đọc của bản máy tính. Bảng rộng cuộn ngang |
| Chân trang | Nguồn dữ liệu, biểu tượng và ngày dựng kho |

Nhãn đầu trang (mốc dữ liệu, tiền tệ) chỉ có ở bản máy tính. Thêm hoặc xóa visual trong PBIX thì bố cục điện thoại không tự cập nhật. Khi đó chỉnh tay trong Mobile layout, hoặc chạy lại `python -m build.mobile_layout KhoDuLieu.pbix KhoDuLieu.moi.pbix` từ thư mục `dashboard` (đóng PBIX trước) rồi thay file.

### Phím số chuyển trang

Dùng [tiện ích phím số](phim-so.ps1) khi mở báo cáo bằng Power BI Desktop trên Windows. Chạy từ thư mục gốc của repository.

```powershell
powershell -ExecutionPolicy Bypass -File dashboard\phim-so.ps1
```

Phím 1 đến 5 mở trang theo thứ tự trên thanh menu, phím 0 đổi nền. Phím chỉ có tác dụng khi cửa sổ `KhoDuLieu` đang ở trước và con trỏ không nằm trong ô nhập. Nhấn Ctrl + C để dừng. Nếu đổi tên file, thêm `-Ten "tên mới"`.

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

Script xuất 16 tệp Parquet vào `data/processed/public/` và đối chiếu doanh thu, hàng nhận, tồn kho, hóa đơn và cước với kho. Khi lệnh báo đối chiếu đạt, mở PBIX, đặt tham số `ThuMucDuLieu` trỏ đến thư mục Parquet trong **Transform data > Edit parameters** rồi chọn **Refresh**.

## Chỉnh sửa báo cáo

Tiêu đề và chú thích viết bằng cụm danh từ, không viết thành câu khẳng định.

Chỉnh sửa báo cáo bàn giao trực tiếp trong PBIX. `KhoDuLieu.pbip` và các script dựng mô hình, trang báo cáo trong `build/` lưu bản dựng ban đầu. Lệnh `python -m build` ghi lại bộ PBIP và chỉ nên dùng khi cần tái tạo bản dựng đó.

| Tệp | Nội dung |
|---|---|
| `build/export_data.py` | Xuất Parquet ra `data/processed/public/` và đối chiếu tổng với kho |
| `build/tables.py`, `build/measures.py` | Bảng, quan hệ, phân cấp và DAX |
| `build/pages.py` | Nội dung và bố cục từng trang |
| `build/model.py`, `build/pbir.py` | Ghi TMDL và PBIR |
| `build/mobile_layout.py` | Sinh bố cục điện thoại cho PBIX |
| `assets/` | Logo, theme và biểu tượng của bản dựng ban đầu |
| [phim-so.ps1](phim-so.ps1) | Phím số chuyển trang trong Power BI Desktop |

Biểu tượng trong PBIX lấy từ [Phosphor Icons](https://phosphoricons.com), kiểu Light, giấy phép MIT.

## Công bố báo cáo trên web

Công bố qua **Publish to web** cần tài khoản Power BI có quyền tạo mã nhúng và tính năng được quản trị viên cho phép. Mọi người có thể truy cập báo cáo và dữ liệu nền của mô hình mà không cần đăng nhập. Chỉ dùng với dữ liệu đã được duyệt công khai. [Hướng dẫn Microsoft Learn](https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web).

1. Mở `KhoDuLieu.pbix`, chọn **Home > Publish** rồi chọn workspace đích.
2. Mở báo cáo trên [app.powerbi.com](https://app.powerbi.com), chọn **File > Embed report > Publish to web (public)**, rồi **Create embed code**.
3. Dùng liên kết nhận được để chia sẻ, hoặc dán đoạn `iframe` vào trang web.

Để ngừng công bố, xóa mã nhúng trong **Settings > Manage embed codes** của workspace.

## Quy ước số liệu

- Số được làm tròn đến hàng nguyên, nghìn hoặc triệu, phân cách hàng nghìn bằng dấu phẩy (1,000), phân cách thập phân bằng dấu chấm. Riêng số ngày có một chữ số thập phân (9.9 ngày).
- Báo cáo dùng ngôn ngữ `en-US` để trục biểu đồ theo cùng quy ước, nên trục ngày ở D4 ghi tháng bằng tiếng Anh (Jan 2024).
- Đơn vị của biểu đồ (triệu, nghìn hoặc để nguyên) đổi theo phạm vi lọc và ghi ở tiêu đề.
- Cột thời gian của bảng pivot ở D4 và bảng kết quả theo kỳ ở Trang chủ hiện quý khi chưa lọc thời gian, hiện tháng khi đã chọn quý hoặc tháng.
- Trong bảng pivot ở D4, "Tăng trưởng so với kỳ trước" so tháng với tháng liền trước, quý với quý liền trước. Cột Tổng để trống vì không có dữ liệu năm 2023.
- Thẻ "Tồn cuối kỳ" lấy mốc cuối quý hoặc tháng đang chọn. Không chọn thì lấy 31/12/2024.
- Bảng "Tồn vượt lượng bán cả năm" ở D3 chỉ cộng các mặt hàng có tồn cuối lớn hơn lượng bán cả năm, ở mọi cấp của bảng.
- Chỉ số mùa vụ là doanh thu bình quân ngày của một tháng so với mức chung của phạm vi đang xem (100). Cột "Đã trừ khuynh hướng" so với đường hồi quy tuyến tính theo ngày.
- Trong biểu đồ "Tồn tăng theo thành phố và cửa hàng" ở D3, màu cam là tồn tăng so với đầu kỳ, màu xanh là tồn giảm.

## Lưu ý về số liệu

- Biên lợi nhuận, vòng quay và số ngày đủ bán chưa được công bố, theo quy tắc A04 trong [khảo sát nghiệp vụ](../docs/Kh%E1%BA%A3o%20s%C3%A1t%20nghi%E1%BB%87p%20v%E1%BB%A5/README.md). Giá vốn cũng không có trong dữ liệu xuất ra.
- Báo cáo coi dữ liệu hiện tại trong kho là chuẩn, nên mọi PO và hóa đơn đều được tính như nhau. Không xếp hạng nhà cung cấp theo số ngày trả tiền.
- Dữ liệu chỉ có năm 2024, nên chỉ số theo tháng chưa tách được mùa vụ lặp lại hằng năm với biến động riêng của năm đó.
- Tồn kho không ghi theo nhà cung cấp. Khi lọc nhà cung cấp, thẻ "Tồn cuối kỳ" giữ số của mọi nhà cung cấp và ghi rõ "gồm mọi NCC".
- Bán và tồn kho dừng ở 31/12/2024, còn hóa đơn mua có đến 10/01/2025 vì hóa đơn được lập sau ngày nhận hàng.
- Dự báo 31 ngày tới ở D4 bằng doanh thu bình quân 28 ngày cuối nhân hệ số của từng thứ trong tuần. Biểu đồ vẽ đường bình quân 7 ngày, dải màu nhạt là khoảng 80%. Dự báo tính lại theo cửa hàng đang lọc, và ẩn khi lọc nhà cung cấp, mặt hàng hoặc khi kỳ đang chọn không chứa ngày bán cuối.
- Thử lại dự báo trên T5 đến T12 năm 2024, tổng tháng lệch từ -14% đến +24%. Dữ liệu chỉ có một năm nên dự báo không biết mức giảm sau Tết Dương lịch. Dự báo T1/2025 xuất phát từ mức cao của T12 nên có thể cao hơn thực tế.
- Công nợ không gồm nợ mang sang từ năm 2023, vì dữ liệu nguồn không có.
