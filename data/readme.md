# Dữ liệu dự án

Thư mục này chứa từ điển dữ liệu, quyết định đối soát đơn mua và các vùng lưu trữ của pipeline. Bộ nguồn mô tả hoạt động bán lẻ đồ uống trong năm 2024. Tra tên trường, đơn vị và cách đọc dữ liệu tại [từ điển dữ liệu](data_dictionary.md).

## Chuẩn bị CSV nguồn

Đặt bảy tệp sau trong `data/raw/`. CSV nguồn được lưu riêng. Giữ nguyên tên tệp và hàng tiêu đề khi sao chép.

| Tệp | Vai trò |
|---|---|
| `begin_inventory.csv` | Ảnh tồn đầu kỳ theo cửa hàng và mã hàng |
| `end_inventory.csv` | Ảnh tồn cuối kỳ theo cửa hàng và mã hàng |
| `purchase_prices.csv` | Danh mục sản phẩm, giá và nhà cung cấp |
| `purchases.csv` | Dòng nhận hàng theo đơn mua (PO) |
| `sales.csv` | Dòng bán hàng theo ngày, cửa hàng và mã hàng |
| `vendor_invoice.csv` | Hóa đơn nhà cung cấp, cước và ngày thanh toán |
| `vendor_sales_summary.csv` | Bảng tham chiếu để đối chiếu. Tổng cước sử dụng dữ liệu hóa đơn vì trường cước trong bảng này bị lặp. |

## Vị trí lưu trữ

| Đường dẫn | Nội dung |
|---|---|
| `raw/` | CSV nguồn dùng để nạp lại |
| `interim/staging.db` | Dữ liệu nguồn sau khi kiểm tra và chuẩn hóa cho bước dựng kho |
| `processed/warehouse.db` | Kho SQLite với bảng chiều, bảng sự kiện và các view phân tích |
| `processed/public/` | Tệp Parquet dùng để làm mới báo cáo Power BI |
| [reference/po_resolution.csv](reference/po_resolution.csv) | Quyết định chọn dữ liệu phía nhận hàng hoặc hóa đơn dựa trên chứng từ |

Để tạo lại cơ sở dữ liệu, làm theo [hướng dẫn dựng kho](../README.md#dựng-và-kiểm-tra-kho-dữ-liệu). Để xuất dữ liệu cho Power BI, xem [hướng dẫn dashboard](../dashboard/README.md). Các phát hiện và giới hạn của bộ 2024 được ghi trong [hồ sơ chất lượng dữ liệu](../docs/Chất%20lượng%20dữ%20liệu/README.md).
