# Dashboard Power BI

Báo cáo gồm đúng 4 dashboard theo [thiết kế kho dữ liệu](../docs/data-warehouse.html) và [pipeline](../docs/data-pipeline.html). Bản chính là [KhoDuLieu.pbix](KhoDuLieu.pbix). Mọi chỉnh sửa về sau làm trên tệp này.

| Dashboard | Kiểu | Trả lời câu hỏi |
|---|---|---|
| D1. Thu mua và nhà cung cấp | Vận hành, cảnh báo | Mua của ai, đơn nào nhận chậm? |
| D2. Cước nhập hàng và công nợ AP | Vận hành, tài chính | Cước nào bất thường, còn nợ bao nhiêu? |
| D3. Quản trị tồn kho | Phân tích tồn kho | Hàng dư nằm ở cửa hàng và mặt hàng nào? |
| D4. Sức bán và biên lợi nhuận | Dòng thời gian, OLAP | Bán được khi nào, ở đâu, mặt hàng nào? |

Ngoài ra có Trang chủ, Readme (kèm thống kê dự án), Phím tắt, bốn trang chi tiết để drill-through và năm trang tooltip. Các trang này không tính là dashboard.

## Mở và sửa

Mở `KhoDuLieu.pbix` bằng Power BI Desktop. Dữ liệu đã nằm trong tệp nên xem được ngay. Nút **Refresh** cần các tệp Parquet ở `data/processed/public/`; máy khác thì đổi tham số `ThuMucDuLieu` trong **Transform data > Edit parameters**.

Tiêu đề và chú thích viết bằng cụm danh từ, không viết thành câu khẳng định.

`KhoDuLieu.pbip` và mã trong `build/` là bản dựng ban đầu, không còn đồng bộ với tệp pbix. Riêng `python -m build.export_data` vẫn dùng để xuất lại dữ liệu từ kho.

| Tệp | Nội dung |
|---|---|
| `build/export_data.py` | Xuất Parquet ra `data/processed/public/` và đối chiếu tổng với kho |
| `build/tables.py`, `build/measures.py` | Bảng, quan hệ, phân cấp và DAX |
| `build/pages.py` | Nội dung và bố cục từng trang |
| `build/model.py`, `build/pbir.py` | Ghi TMDL và PBIR |
| `assets/` | Logo, theme, biểu tượng [Tabler](https://tabler.io/icons) (giấy phép MIT) |

## Đưa lên web, người xem không cần đăng nhập

Cần một tài khoản Power BI cơ quan hoặc trường học. Quản trị viên phải cho phép *Publish to web*.

1. Mở `KhoDuLieu.pbix`, bấm **Home > Publish**, chọn *My workspace*.
2. Mở báo cáo trên [app.powerbi.com](https://app.powerbi.com), chọn **File > Embed report > Publish to web (public)**, rồi **Create embed code**.
3. Dùng liên kết nhận được để chia sẻ, hoặc dán đoạn `iframe` vào trang web.

Ai có liên kết cũng xem được, và có thể đọc cả dữ liệu trong mô hình, không chỉ phần đang hiện trên màn hình. Gỡ công khai ở **Settings > Manage embed codes**.

## Quy ước số liệu

- Số được làm tròn đến hàng nguyên, nghìn hoặc triệu, phân cách hàng nghìn bằng dấu phẩy (1,000). Riêng số ngày có một chữ số thập phân (9,9 ngày).
- Thẻ "Tồn cuối kỳ" lấy mốc cuối quý hoặc tháng đang chọn. Không chọn thì lấy 31/12/2024.
- Bảng "Việc cần xử lý" ở Trang chủ ghi "Cần rà" từ 20%, "Theo dõi" từ 10% số đối tượng.

## Bản đồ ở Trang chủ

Bibitor là doanh nghiệp mô phỏng và dữ liệu không có tọa độ. Vị trí trên bản đồ là địa danh ở Anh cùng tên hoặc gần tên với thành phố của cửa hàng, chỉ để minh họa. Bảng đối chiếu nằm ở [dia_danh.csv](../data/reference/dia_danh.csv), lấy từ GeoNames (CC BY 4.0). Nền bản đồ từ Natural Earth.

Bản đồ có 49 trong 80 cửa hàng: 27 trùng tên, 22 gần tên. 31 cửa hàng còn lại không tìm được vị trí nên chỉ có trong các bảng và biểu đồ khác.

## Lưu ý về số liệu

- Biên lợi nhuận, vòng quay và số ngày đủ bán chưa được công bố, theo quy tắc A04 trong [khảo sát nghiệp vụ](../docs/Kh%E1%BA%A3o%20s%C3%A1t%20nghi%E1%BB%87p%20v%E1%BB%A5/README.md). Giá vốn cũng không có trong dữ liệu xuất ra.
- Hóa đơn tranh chấp luôn hiện cạnh số ngày nhận và số ngày trả. Không xếp hạng nhà cung cấp theo số ngày trả tiền.
- Công nợ không gồm nợ mang sang từ năm 2023, vì dữ liệu nguồn không có.
