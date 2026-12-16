# Tối ưu hóa điều chuyển hàng tồn kho giữa các cửa hàng

**Đề xuất mở rộng dashboard quản lý kho 2024** · Đã tính thử quy mô mất cân đối trên SQLite. Các bước lập kế hoạch, kiểm định và giao diện bên dưới là thiết kế đề xuất.

## 1. Quyết định cần hỗ trợ

Mỗi tuần, quản lý chuỗi cần biết cửa hàng nào sắp thiếu một mã hàng, nơi nào có thể nhường hàng, nên chuyển bao nhiêu và phần nào vẫn cần đặt mua. Người duyệt cần thấy cả rủi ro tại nơi gửi, ngày hàng đến và giả định chi phí. Trong phạm vi đồ án, kết quả là danh sách đề nghị để xem xét. Chưa phát sinh phiếu xuất hay thay đổi tồn thực tế.

**Câu hỏi nghiên cứu** — Với cùng dữ liệu đầu kỳ, quy tắc bảo vệ nơi gửi và mạng lưới tuyến, thuật toán tối ưu giảm được bao nhiêu thiếu hụt so với giữ nguyên và tiết kiệm bao nhiêu chi phí so với ghép tuần tự?

## 2. Từ dữ liệu hiện có đến cơ hội điều chuyển

Đối chiếu [kiến trúc kho](KIEN_TRUC_KHO.md), [thiết kế giao diện](THIET_KE_DASHBOARD.md), [từ điển](../data/data_dictionary.md) và [báo cáo EDA](../reports/eda_findings.md).

| Nguồn | Cách sử dụng | Giới hạn |
|---|---|---|
| staging.db · end_inventory | Tồn thực ghi nhận ngày 31/12/2024 theo Store × Brand | Không có dòng chưa đủ căn cứ kết luận tồn bằng 0 |
| staging.db · sales | Cộng SalesQuantity theo cửa hàng, mã hàng, ngày | Lượng bán bị giới hạn khi hết hàng. Không quan sát được khách bỏ đi |
| begin_inventory, purchases, sales | Tái dựng tồn để mô phỏng trong năm, lấy ngày nhận ReceivingDate | Thiếu nhật ký điều chỉnh và chuyển hàng. Đơn đã nhận trong tương lai chưa chắc đã được biết lúc ra quyết định |
| analytics.db · mart_stock_flow, mart_inventory | Đối soát theo InventoryId và kiểm tra tình trạng xuất hiện ở hai mốc | Tổng cả năm không thể thay thế tốc độ bán gần ngày lập kế hoạch |
| dim_product, dim_store | Bổ sung mô tả, quy cách, cửa hàng và giá tham khảo | Freight của đơn mua không phải cước chuyển giữa hai cửa hàng. City chưa đủ để suy ra quãng đường |

Trong bộ dữ liệu này Brand là mã sản phẩm. Giữ InventoryId để truy vết trong từng cửa hàng. Khi tìm nơi nhận, ghép cùng Brand và Size, rà lại mô tả, dung tích, đơn vị đóng gói trước khi cho phép chuyển. Tổng hợp bán, nhập và tồn độc lập trước khi nối. Khi xét cả năm cần kiểm tra riêng các Store 46 và 81 có nhiều InventoryId cho cùng cặp Store × Brand.

### Thử nghiệm tại mốc 31/12/2024

1. Ảnh cuối có 224.489 cặp Store × Brand duy nhất, 80 cửa hàng và 4.885.776 đơn vị. Trong đó 7.230 dòng ghi rõ tồn bằng 0.
2. Cộng lượng bán từ 04/12 đến hết 31/12. Cả 28 ngày đều có giao dịch ở cấp chuỗi. Giữ 188.720 cặp có mặt ở ảnh cuối và có tổng bán dương. Tách 35.769 cặp còn lại để rà soát riêng, tránh tự động xuất hết hàng bán chậm.
3. Gọi I là tồn cuối, d là lượng bán 28 ngày chia 28. Tính riêng từng cặp trước khi cộng. Làm tròn lên số đơn vị cần giữ.

| Đại lượng | Công thức | Ý nghĩa |
|---|---|---|
| Số ngày đủ bán | I / d | Ước tính nếu tốc độ bán giữ nguyên |
| Có thể gửi | max(0, I − ceil(21 × d)) | Duy trì ít nhất 21 ngày tại nơi gửi |
| Cần nhận | max(0, ceil(14 × d) − I) | Bù đến 14 ngày tại nơi nhận |
| Cận trên theo mặt hàng | min(tổng có thể gửi, tổng cần nhận) | Giả định mọi nơi ghép được, giao ngay, chưa xét chi phí |

Khoảng giữa 14 và 21 ngày tạo vùng giữ nguyên để hạn chế chuyển qua lại. Đây là tham số thử nghiệm. Có 144.843 cặp có phần dư theo ngưỡng, 20.933 cặp dưới mục tiêu và 22.944 cặp nằm giữa. Trong 241.921 đơn vị thiếu theo mục tiêu, tối đa 187.548 đơn vị có nguồn bù cùng mã và quy cách, trải trên 3.707 mã. Còn ít nhất 54.373 đơn vị chưa được bù trong tập xét. Phần còn lại cần kiểm tra lịch nhập và nhu cầu trước khi đặt mua.

| Nơi gửi giữ tối thiểu | Nơi nhận hướng đến | Mã có cả dư và thiếu | Cận trên bù nội bộ | Tỷ lệ bù tối đa |
|---:|---:|---:|---:|---:|
| 14 ngày | 14 ngày | 3.733 | 202.890 | 83,87% |
| 21 ngày | 14 ngày | 3.707 | 187.548 | 77,52% |
| 28 ngày | 14 ngày | 3.692 | 170.538 | 70,49% |

Nâng mức bảo vệ từ 21 lên 28 ngày làm giảm 17.010 đơn vị có thể bù. Cần mô phỏng rủi ro thiếu mới tại nơi gửi để đánh giá lợi ích của mức bảo vệ cao hơn. Tháng 12 có thể chịu ảnh hưởng mùa lễ. Các tỷ lệ này mô tả mức khớp cung cầu theo quy tắc, chưa đo tỷ lệ đáp ứng khách hàng.

### Một dòng đề xuất có thể giải thích

Brand 597 · Baileys Irish Cream · Liter. Các số bán và tồn lấy từ nguồn. Giả định minh họa giao ngay, không có lô đang về.

| Cửa hàng | Bán 28 ngày | Tồn | Ngày đủ bán | Quy tắc | Sau khi chuyển |
|---|---:|---:|---:|---|---|
| 10 · HORNSEY | 28 | 38 | 38 | Giữ 21, có thể gửi 17 | 26 đơn vị, đủ 26 ngày |
| 15 · WANBORNE | 56 | 16 | 8 | Mục tiêu 28, thiếu 12 | 28 đơn vị, đủ 14 ngày |

Chuyển thử 12 đơn vị từ 10 sang 15. Tổng vẫn là 54. Nếu 15 đã có 12 đơn vị xác nhận về ngày mai, theo cùng mục tiêu 14 ngày tính từ hôm nay thì không cần chuyến này. Nếu giao sau ngày thứ 8, cần cảnh báo nguy cơ gián đoạn trước khi hàng tới. Đây là một cặp khả thi về lượng, chưa so với các cửa hàng khác.

## 3. Lập kế hoạch điều chuyển

**Bước 1 — Lập trạng thái.** Bắt đầu với ảnh cuối và tốc độ bán 28 ngày. Ở bản tiếp theo, tính tồn khả dụng sau khi trừ hàng đã giữ chỗ, hỏng hoặc đang chờ xuất. Tách hàng đang đi khỏi tồn bán được. Chỉ ghi nhận lô sắp về có thông tin xác nhận tại thời điểm lập kế hoạch.

**Bước 2 — Lọc tuyến.** Chỉ nối nơi dư với nơi thiếu cùng quy cách. Loại tuyến tự chuyển, tuyến cấm và hàng không thuộc danh mục nơi nhận. Khi chưa có bảng tuyến, thử kịch bản giao ngay để lấy cận trên, rồi lập bảng giả định có thời gian và cước riêng. Gắn nhãn mô phỏng trên mọi trang liên quan.

**Bước 3 — So sánh hai cách phân bổ.** Cách tham chiếu ưu tiên nơi ít ngày đủ bán nhất, lấy từ nơi gửi rẻ nhất còn dư rồi cập nhật số dư ngay. Cách tối ưu dùng luồng chi phí tối thiểu (min-cost flow) theo từng mã hàng, miễn là các mã không dùng chung giới hạn xe hoặc phí mở chuyến.

Gọi x(i,j,k) là lượng nguyên không âm chuyển từ i đến j cho mã k. Giới hạn tổng gửi theo từng i,k bằng phần có thể gửi và tổng nhận theo từng j,k bằng phần cần nhận. Chỉ tạo biến cho tuyến hợp lệ. Tối ưu hai lượt trên cùng tập tuyến.

1. Tối đa hóa tổng x, thu được lượng có thể bù Q.
2. Giữ tổng x bằng Q và tối thiểu hóa tổng c(i,j,k) × x(i,j,k), với c là chi phí mỗi đơn vị.

Nếu mọi tuyến đều được phép và cùng chi phí, phép tính cận trên đã cho biết tổng lượng tối đa. Khi ấy giá trị của thuật toán nằm ở phân bổ cụ thể. Muốn chứng minh lợi ích về chi phí, cần tuyến có chi phí khác nhau hoặc giới hạn thực sự.

**Ví dụ kiểm thử giả lập.** A và B mỗi nơi dư 10, C và D mỗi nơi cần 10. Chi phí đơn vị A→C, A→D, B→C, B→D lần lượt là 1, 2, 2, 9. Nếu ưu tiên C, ghép rẻ nhất trước tốn 100. Ghép A→D và B→C tốn 40, cùng bù 20. Dùng ví dụ này để kiểm tra bộ giải.

**Bước 4 — Kiểm tra hiệu quả kinh tế.** Mục tiêu bù tối đa có thể tạo chuyến lỗ. Khi có dữ liệu, cho phép bỏ qua chuyến và tối đa hóa lãi gộp tăng thêm toàn mạng so với không chuyển, trừ cước và phí xử lý. Tính cả lượng có thể mất bán tại nơi gửi. Hàng nhận về chưa chắc bán được. Nếu tính phí cố định mỗi chuyến, dùng quy hoạch nguyên hỗn hợp (MILP) với biến mở chuyến theo tuyến và ngày, gom nhiều mã chung tải, tính phí một lần. Nếu phải chuyển nguyên thùng, ràng buộc lượng theo bội số đóng gói.

**Bước 5 — Xét thời gian.** Với thời gian giao thực, mô phỏng từng ngày từ lúc xuất đến hết kỳ. Trừ tại nguồn lúc xuất, cộng tại đích khi nhận. Chỉ tính phần thiếu còn cứu được sau ngày đến. Nếu nhiều tuyến đến khác ngày, dùng một lịch tồn chung ở đích để tránh bù trùng. Kiểm tra tồn toàn mạng gồm hàng đang đi.

## 4. Tổ chức kho dữ liệu và báo cáo

Giữ quy trình SQLite hiện tại để chạy thử. Dùng Python xử lý theo lô và xuất bảng kết quả cho dashboard. Có thể chuyển cùng cấu trúc sang lớp dữ liệu phục vụ báo cáo trong kiến trúc DuckDB đã đề xuất. Chưa cần API hoặc dịch vụ trực tuyến.

| Bảng đề xuất | Mỗi dòng đại diện cho | Trường cần có |
|---|---|---|
| dim_scenario | Một lần chạy | run_id, ngày chốt, cửa sổ bán, hai ngưỡng, phiên bản tuyến, thuật toán, loại dữ liệu |
| mart_store_product_balance | Một lần chạy × Store × Brand | tồn, bán, số ngày hợp lệ, tốc độ bán, dư, thiếu trước và sau, cờ chất lượng |
| dim_transfer_route | Một tuyến có hướng theo thời gian hiệu lực và kịch bản | nơi gửi, nơi nhận, ngày vận chuyển, cước, giới hạn, nguồn giả định |
| fact_transfer_plan | Một lần chạy × tuyến × mã × ngày xuất | lượng, ngày dự kiến nhận, chi phí biến đổi, lý do |
| mart_transfer_evaluation | Một kỳ thử × kịch bản × chính sách | thiếu hai phía, lượng chuyển, chi phí, lượng bán mô phỏng, lỗi ràng buộc |

Tách hai vai trò cửa hàng gửi và nhận bằng hai bản tham chiếu dim_store. Dùng chung chiều sản phẩm và lần chạy. Tính thiếu trước/sau từ bảng cân đối để không nhân bản khi một đích nhận từ nhiều nguồn. Tính lượng chuyển từ bảng kế hoạch một lần. Nếu có phí chuyến, lưu ở cấp chuyến. Chỉ chọn một lần chạy khi hiển thị tổng. Bộ lọc trên dashboard chọn kế hoạch đã tính sẵn. Thay đổi ngưỡng cần chạy lại bộ giải hoặc chọn kịch bản đã tính trước.

### Trải nghiệm người dùng

| Trang | Câu hỏi | Nội dung |
|---|---|---|
| 5 · Tồn kho cửa hàng | Mã nào cần xem? | Giữ thẻ cân đối hiện có, thêm số ngày đủ bán và nút xem chi tiết theo Brand |
| 7 · Cân bằng tồn kho | Thiếu ở đâu và có thể bù bao nhiêu? | Thẻ thiếu mục tiêu, cận trên, lượng đề xuất, thiếu còn lại. Ma trận cửa hàng × mã có nhãn dư, thiếu, giữ nguyên, thiếu dữ liệu |
| 8 · Kế hoạch điều chuyển | Nên gửi từ đâu đến đâu? | Bảng tuyến có thể xuất, ngày dự kiến đến, lượng, chi phí, ngày đủ bán hai bên trước/sau, lý do và cảnh báo |
| 9 · Đánh giá kịch bản | Chính sách nào tốt hơn? | So sánh giữ nguyên, ghép tuần tự, tối ưu. Tách cận trên khỏi lượng đề xuất và kết quả mô phỏng |

Khi đi từ cửa hàng 15 sang trang kế hoạch, giữ bộ lọc mã 597 và đặt 15 vào vai trò nơi nhận. Để trống bộ lọc nơi gửi để người dùng nhìn thấy cả cửa hàng 10 và các nguồn thay thế. Giữ trang 6 cho chất lượng dữ liệu, bổ sung số cặp bị loại và lý do.

## 5. Chứng minh kết quả

Không có kỳ bán sau 31/12/2024 trong phạm vi hiện tại. Dùng ảnh cuối để trình diễn. Đánh giá riêng trên các mốc trong năm có đủ 28 ngày trước và 14 ngày sau.

1. Tái dựng tồn cuối ngày bằng tồn đầu kỳ cộng nhận lũy kế trừ bán lũy kế. So với ảnh cuối để đánh giá sai lệch, báo riêng tồn âm và mốc thiếu. Không dùng ảnh cuối chỉnh ngược dữ liệu đầu vào của các quyết định trong năm.
2. Kiểm tra lịch bán, đặc biệt 27/03 và 24/11. Bỏ cửa sổ thiếu dữ liệu khỏi thí nghiệm chính hoặc công bố cách xử lý. Tách ngày đóng cửa, ngày thiếu dữ liệu và ngày bán bằng 0 nếu đủ bằng chứng.
3. Tại mỗi mốc, dùng dữ liệu đã biết để lập ba phương án. Phát lại cùng lịch nhận và cùng chuỗi nhu cầu đại diện trong 14 ngày sau. Chạy độc lập từng mốc. Không cộng lợi ích của cửa sổ chồng lấn thành tổng lợi ích năm.
4. Trong mỗi ngày, ghi nhận hàng về trước khi bán theo giả định nhất quán. Lượng phục vụ bằng min(tồn khả dụng, nhu cầu). Ghi riêng phần chưa đáp ứng, không cho tồn âm. Theo dõi thiếu mới ở nguồn, thiếu giảm ở đích và chênh lệch toàn mạng.
5. Do bán lịch sử thường đã được phục vụ, phát lại có thể cho thiếu bằng 0. Báo cáo trung thực và chạy riêng tình huống giả lập chậm nhận hàng, tăng cầu hoặc tăng cước. Không suy doanh thu thực thu từ lượng điều chuyển.

**Tiêu chí nghiệm thu** — Không chuyển sai mã, không vượt mức dư hay thiếu, không tự chuyển, không phát sinh hàng, kiểm tra được ví dụ chi phí 100 so với 40. Với cùng lượng bù và tập ràng buộc, chi phí tối ưu không cao hơn ghép tuần tự. Nếu lượng bù khác nhau, trình bày cả hai đại lượng. Khi không có thiếu, tỷ lệ bù để trống.

## 6. Thứ tự triển khai

1. **Bản trình diễn** — Chốt bảng cân đối 31/12, tái hiện ba kịch bản và ví dụ mã 597. Kiểm kê các cặp bị loại.
2. **Bản tối ưu** — Xây dựng tuyến giả lập có nguồn gốc rõ ràng, chạy hai thuật toán, lưu kế hoạch, bổ sung trang 7 và 8. Chỉ sinh tuyến từ nhóm dư đến nhóm thiếu theo mã để giảm số cặp.
3. **Bản đánh giá** — Tái dựng tồn, chọn mốc đủ dữ liệu, đối chiếu các chính sách và xây trang 9. Khi số kịch bản tăng, lưu kết quả tổng hợp cho tất cả lần chạy và chi tiết cho các lần cần truy vết.
4. **Mở rộng vận hành** — Thu thập lịch nhập dự kiến, tồn khả dụng, quy cách, chi phí và phiếu chuyển thật. Sau đó mới xét tải xe, gom chuyến, xác nhận xuất và nhận.

Skill đã dùng: system-design. Dùng mẫu và quy trình dự phòng cho đặc tả, thiết kế lõi, mô hình dữ liệu, quyết định kiến trúc và rủi ro. Có phản biện độc lập về cách kiểm định và mục tiêu kinh tế.
