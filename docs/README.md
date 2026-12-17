# Kho dữ liệu bán hàng và tồn kho

**Phiên bản 0.2 · Thiết kế cho chuỗi bán lẻ đồ uống, kỳ 2024**

[Đối chiếu và phản biện](doi-chieu.md) · [Phản biện kiến trúc vòng 3](phan-bien-kien-truc.md) · [Báo cáo khảo sát](Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf) · [Checklist Excel](Checklists/Checklists%20-%20Dashboard%20Kho%20dữ%20liệu.xlsx) · [Tra cứu theo mã](Checklists/truy-vet.md)

Bảy CSV đi qua SQLite và DuckDB. Sáu tệp hình thành dữ liệu nghiệp vụ, tệp tổng hợp cũ dùng kiểm tra. Power BI dự kiến đọc 12 Parquet và tổ chức bốn chủ điểm trên năm trang. Các số kiểm nguồn đã được tách khỏi mục tiêu hiệu năng và kết quả nghiệm thu chưa có.

![Luồng dữ liệu](assets/luong.svg)

## Đọc theo mục đích

| Nội dung | Tài liệu |
|---|---|
| ![Nghiệp vụ](assets/icons/kho.svg) Nghiệp vụ | [01 · Khảo sát nghiệp vụ](Khảo%20sát%20nghiệp%20vụ/README.md) · [07 · Đặc tả BI, OLAP và Dashboard](Đặc%20tả%20BI,%20OLAP%20và%20Dashboard/README.md) |
| ![Kiến trúc](assets/icons/luong.svg) Kiến trúc | [02 · Kiến trúc dữ liệu](Kiến%20trúc%20dữ%20liệu/README.md) · [03 · Mô hình chiều](Mô%20hình%20chiều/README.md) · [04 · Thiết kế vật lý](Thiết%20kế%20vật%20lý/README.md) |
| ![Đối soát](assets/icons/bien.svg) Đối soát | [05 · Đặc tả ETL](Đặc%20tả%20ETL/README.md) · [06 · Chất lượng dữ liệu](Chất%20lượng%20dữ%20liệu/README.md) |
| ![Vận hành](assets/icons/ban.svg) Bàn giao | [08 · Kiểm thử và nghiệm thu](Kiểm%20thử%20và%20nghiệm%20thu/README.md) · [09 · Triển khai và vận hành](Triển%20khai%20và%20vận%20hành/README.md) |

## Sơ đồ có thể chỉnh sửa

Mọi hình được dựng từ một nguồn là [ve_hinh.py](assets/ve_hinh.py), chạy bằng `python docs/assets/ve_hinh.py`. Script dùng matplotlib và giữ chữ dạng văn bản trong SVG. Trình bày theo Guide storytelling: một màu chính, một màu nhấn, màu cảnh báo chỉ dành cho trạng thái chặn, tiêu đề là câu thông điệp. Bản DOT cũ lưu tại [assets/ban-cu](assets/ban-cu/). Bộ icon SVG nét mảnh nằm trong [assets/icons](assets/icons/).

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
- [The Data Warehouse Toolkit, ấn bản 3](Tài%20liệu%20tham%20khảo/The%20Data%20Warehouse%20Toolkit,%203rd%20Edition%282013%29.pdf), chương 4, phân biệt tồn tại mốc và giao dịch.
- Trong [kho 50 nguồn](Tài%20liệu%20tham%20khảo/Kho%20tài%20liệu%20tham%20khảo%20-%2050%20nguồn/), tài liệu 03 về mô hình tồn, 09 về ma trận quy trình và chiều, 10 về mô hình sao Power BI, 33 về các phân hệ ETL và 49 về điều hướng phân cấp là các mục tra cứu tương ứng.
- [Guide to becoming a Data Storyteller](Tài%20liệu%20tham%20khảo/Guide_to_becoming_a_data_storyteller.pdf), trang PDF 12–18, định hướng icon, bảng màu, tương phản và phân cấp thông tin.

## Skill đã dùng

system-design, engineering-system-design, architecture, sql-queries, risk-assessment, write-spec, architecture-review và claude-xlsx. Dùng Graphviz, Mermaid và Markdown để bàn giao tại chỗ. Đối chiếu qua PDF, slide và ảnh thay cho liên kết Canva không truy cập được.
