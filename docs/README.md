# Tài liệu kho dữ liệu bán hàng và tồn kho

Tài liệu phục vụ việc tra cứu nghiệp vụ, thiết kế và nghiệm thu kho dữ liệu bán lẻ đồ uống năm 2024.

[Đối chiếu và phản biện](doi-chieu.md) · [Phản biện kiến trúc vòng 3](phan-bien-kien-truc.md) · [Báo cáo khảo sát](Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf) · [Checklist Excel](Checklists/Checklists%20-%20Dashboard%20Kho%20dữ%20liệu.xlsx) · [Tra cứu theo mã](Checklists/truy-vet.md)

Để chạy phiên bản hiện tại, xem [hướng dẫn dựng kho](../README.md) và [hướng dẫn làm mới Power BI](../dashboard/README.md). Các tài liệu mang nhãn v0.2 lưu quyết định thiết kế cùng mốc kiểm tra tương ứng. [Tái cấu trúc hệ thống](Tái%20cấu%20trúc%20hệ%20thống/README.md) mô tả các thay đổi đối với đơn mua, bảng tổng hợp và chỉ số.

![Luồng dữ liệu](assets/luong.svg)

## Đọc theo mục đích

| Nội dung | Tài liệu |
|---|---|
| ![Nghiệp vụ](assets/icons/kho.svg) Nghiệp vụ | [01 · Khảo sát nghiệp vụ](Khảo%20sát%20nghiệp%20vụ/README.md) · [07 · Đặc tả BI, OLAP và Dashboard](Đặc%20tả%20BI,%20OLAP%20và%20Dashboard/README.md) |
| ![Kiến trúc](assets/icons/luong.svg) Kiến trúc | [02 · Kiến trúc dữ liệu](Kiến%20trúc%20dữ%20liệu/README.md) · [03 · Mô hình chiều](Mô%20hình%20chiều/README.md) · [04 · Thiết kế vật lý](Thiết%20kế%20vật%20lý/README.md) |
| ![Đối soát](assets/icons/bien.svg) Đối soát | [05 · Đặc tả ETL](Đặc%20tả%20ETL/README.md) · [06 · Chất lượng dữ liệu](Chất%20lượng%20dữ%20liệu/README.md) |
| ![Vận hành](assets/icons/ban.svg) Bàn giao | [08 · Kiểm thử và nghiệm thu](Kiểm%20thử%20và%20nghiệm%20thu/README.md) · [09 · Triển khai và vận hành](Triển%20khai%20và%20vận%20hành/README.md) |
| Thực hành SQLite | [Nạp lại từ CSV](Chay_lai_tu_Raw.md) · [Dựng Dimension](Dimension/README.md) · [Thực hành OLAP](Data%20model%20OLAP/README.md) |
| Sơ đồ và minh chứng | [Hướng dẫn vẽ và xuất sơ đồ](Data_Warehouse/Img/README.md) · [Tổng quan ETL](Đặc%20tả%20ETL/Tong_quan/README.md) · [Minh chứng trước ETL](Đặc%20tả%20ETL/Before_Img/README.md) |

## Sơ đồ có thể chỉnh sửa

Các sơ đồ trong bảng dưới được dựng bằng Matplotlib. Để xuất lại, chạy `python docs/assets/ve_hinh.py` từ thư mục gốc. Tệp SVG giữ chữ dạng văn bản để chỉnh sửa. Biểu tượng nằm trong [assets/icons](assets/icons/). Hai sơ đồ tổng quan có [bản chỉnh trực tiếp trong trình duyệt](Data_Warehouse/Img/editable/README.md).

| Hình | Thông điệp | Dùng tại |
|---|---|---|
| [Luồng năm lớp](assets/luong.svg) | Báo cáo chỉ đọc bộ Parquet đã kiểm định cùng lô | 02 |
| [Pipeline và cổng kiểm](assets/pipeline.svg) | Mỗi bước chỉ mở khi cổng trước đạt | 05 |
| [Mô hình sao](assets/sao.svg) | Chiều dùng chung, không nối hai sự kiện | 03 |
| [Ma trận bus](assets/bus.svg) | Chiều nào áp dụng cho quy trình nào | 03 |
| [Ghép hóa đơn](assets/ghep.svg) | Chỉ nhận cặp tốt nhất duy nhất hai chiều | 05 |
| [KPI theo mức chi tiết](assets/kpi.svg) | KPI nào cần ghép nhiều sự kiện, cách tổng hợp | 01 |
| [Điều hướng trang](assets/dieu-huong.svg) | D1 là điểm vào, mỗi trang một vai trò | 07 |
| [Khung trang](assets/khung-trang.svg) | Giải phẫu trang theo Guide | 07 |
| [Phụ thuộc tài liệu](assets/phu-thuoc.svg) | Thứ tự phụ thuộc khác thứ tự đánh số | Phản biện |

## Căn cứ thiết kế

- [Từ điển dữ liệu](../data/data_dictionary.md), mục 1–5, xác định phạm vi, tên trường, phép đối soát và chỉ số. Các phát hiện mới trong phần chất lượng đến từ quét CSV tại data/raw.
- *The Data Warehouse Toolkit*, ấn bản 3, chương 4, phân biệt ảnh tồn theo mốc và giao dịch.
- Các tài liệu mang số 03, 09, 10, 33 và 49 trong bộ 50 nguồn lần lượt trình bày mô hình tồn, ma trận quy trình và chiều, mô hình sao Power BI, các phân hệ ETL và điều hướng phân cấp.
- *Guide to becoming a Data Storyteller*, trang PDF 12–18, định hướng biểu tượng, bảng màu, tương phản và phân cấp thông tin. Bản sao tài liệu tham khảo được lưu riêng.

## Skill đã dùng

system-design, engineering-system-design, architecture, sql-queries, risk-assessment, write-spec, architecture-review và claude-xlsx. Dùng Graphviz, Mermaid và Markdown để bàn giao tại chỗ. Đối chiếu qua PDF, slide và ảnh thay cho liên kết Canva không truy cập được.
