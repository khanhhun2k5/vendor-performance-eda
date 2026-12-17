# Kho dữ liệu bán hàng và tồn kho

**Phiên bản 0.2 · Thiết kế cho chuỗi bán lẻ đồ uống, kỳ 2024**

[Đối chiếu và phản biện](doi-chieu.md) · [Báo cáo khảo sát](Bao_Cao_Khao_Sat_Phan_I_Slides.pptx.pdf) · [Checklist Excel](Checklists/Checklists%20-%20Dashboard%20Kho%20dữ%20liệu.xlsx) · [Tra cứu theo mã](Checklists/truy-vet.md)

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

Graphviz dựng SVG từ tệp DOT cùng tên. Bộ icon SVG nét mảnh nằm trong [assets/icons](assets/icons/).

| Sơ đồ | Bản xem | Nguồn |
|---|---|---|
| Luồng xử lý | [SVG](assets/luong.svg) | [DOT](assets/luong.dot) |
| Pipeline sáu bước | [SVG](assets/pipeline.svg) | [DOT](assets/pipeline.dot) |
| Mô hình chiều | [SVG](assets/sao.svg) | [DOT](assets/sao.dot) |
| Ghép hóa đơn | [SVG](assets/ghep.svg) | [DOT](assets/ghep.dot) |

## Căn cứ thiết kế

- [Từ điển dữ liệu](../data/data_dictionary.md), mục 1–5, xác định phạm vi, tên trường, phép đối soát và chỉ số. Các phát hiện mới trong phần chất lượng đến từ quét CSV tại data/raw.
- [The Data Warehouse Toolkit, ấn bản 3](Tài%20liệu%20tham%20khảo/The%20Data%20Warehouse%20Toolkit,%203rd%20Edition%282013%29.pdf), chương 4, phân biệt tồn tại mốc và giao dịch.
- Trong [kho 50 nguồn](Tài%20liệu%20tham%20khảo/Kho%20tài%20liệu%20tham%20khảo%20-%2050%20nguồn/), tài liệu 03 về mô hình tồn, 09 về ma trận quy trình và chiều, 10 về mô hình sao Power BI, 33 về các phân hệ ETL và 49 về điều hướng phân cấp là các mục tra cứu tương ứng.
- [Guide to becoming a Data Storyteller](Tài%20liệu%20tham%20khảo/Guide_to_becoming_a_data_storyteller.pdf), trang PDF 12–18, định hướng icon, bảng màu, tương phản và phân cấp thông tin.

## Skill đã dùng

system-design, engineering-system-design, architecture, sql-queries, risk-assessment, write-spec, architecture-review và claude-xlsx. Dùng Graphviz, Mermaid và Markdown để bàn giao tại chỗ. Đối chiếu qua PDF, slide và ảnh thay cho liên kết Canva không truy cập được.
