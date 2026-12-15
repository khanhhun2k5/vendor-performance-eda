# Vendor Performance Analysis 2024 · Checklist nghiệm thu dashboard

**100 tiêu chí · 10 nhóm · Phạm vi mặc định từ 01/01 đến hết 31/12/2024**

Dùng để trả lời ba câu hỏi của người phụ trách mua hàng. Chi tiêu tập trung ở đâu? Nhà cung cấp nào cần xem xét? Có thể truy đến chứng từ nào để xác minh?

Chỉ tên dự án được dùng để xác định bối cảnh. Các chỉ số, công thức và số liệu thử dưới đây là đề xuất để kiểm tra, chưa phản ánh dữ liệu hoặc tính năng thực tế. Giả định dùng năm dương lịch và đánh giá từ phía bên mua.

## Cách ghi kết quả

- Đánh dấu `[x]` khi kiểm tra đạt. Với mục chưa đạt, ghi ngay sau tiêu chí giá trị kỳ vọng, kết quả quan sát và liên kết bằng chứng. Ô trống chưa có ghi chú nghĩa là chưa kiểm tra.
- Dấu **◇** chỉ mục phụ thuộc phạm vi hoặc dữ liệu. Ghi **N/A** kèm lý do nếu ngoài phạm vi. Nếu đã cam kết tính năng nhưng thiếu dữ liệu, ghi **Bị chặn** và giữ mục đó trong mẫu số.
- Tỷ lệ hoàn thành = số mục đạt / (100 − số mục N/A). Ví dụ 72 mục đạt và 10 mục N/A cho kết quả 80%. Ghi riêng các lỗi sai số liệu dù tỷ lệ hoàn thành cao.
- Mẫu ghi nhận cho mỗi lần rà soát — Ngày ______ · Người kiểm tra ______ · Phiên bản ______ · Dữ liệu đến ______ · Đạt ___ · Chưa đạt ___ · Bị chặn ___ · Chưa kiểm tra ___ · N/A ___

**Nguồn** — Ralph Kimball & Margy Ross, *The Data Warehouse Toolkit, 3rd Edition (2013)*. Số trang theo bản in. Mỗi nhóm ghi phần cơ sở trong sách. Các phép thử và quy ước nghiệp vụ là cách vận dụng cho dự án.

## 01 · Tổng quan và quyết định mua hàng

*Chương 5, tr. 141–143 · Chương 17, tr. 422–424*

- [ ] **001** Tiêu đề nêu rõ đối tượng là nhà cung cấp và kỳ đang phân tích.
- [ ] **002** Trang đầu cho biết tổng giá trị mua, số nhà cung cấp có giao dịch và nhà cung cấp chiếm tỷ trọng lớn nhất.
- [ ] **003** Nhãn chỉ rõ giá trị mua được tính theo đơn đặt, hàng nhận hay hóa đơn.
- [ ] **004** Người xem tìm được định nghĩa của từng KPI (chỉ số hiệu quả), gồm công thức, đơn vị và trường hợp loại trừ.
- [ ] **005** Chọn một nhà cung cấp và xác định được giá trị mua của họ so với toàn bộ phạm vi đang xét.
- [ ] **006** Từ trang đầu, người mua tìm được danh sách nhà cung cấp cần rà soát và lý do từng bên xuất hiện.
- [ ] **007** Phân biệt rõ chỉ số mô tả quy mô mua với chỉ số đánh giá việc thực hiện cam kết.
- [ ] **008** ◇ Nếu dùng màu cảnh báo, chú giải nêu ngưỡng, chiều tốt/xấu và căn cứ chọn ngưỡng.
- [ ] **009** ◇ Nếu có mục tiêu, hiển thị giá trị thực tế, mục tiêu và độ lệch trên cùng đơn vị.
- [ ] **010** Người xem xác định được ngày dữ liệu mới nhất và biết kỳ báo cáo đã đủ dữ liệu hay chưa.

## 02 · Chứng từ và mức chi tiết

*Chương 2, tr. 39–44, 51 · Chương 5, tr. 143–147*

- [ ] **011** Mỗi bảng chi tiết ghi rõ một dòng đại diện cho đơn hàng, dòng hàng, lần nhận hay dòng hóa đơn.
- [ ] **012** Thử một chứng từ có ba dòng hàng. Số chứng từ phải là 1 và số dòng phải là 3.
- [ ] **013** Hai chứng từ trùng số nhưng khác đơn vị phát hành vẫn được đếm riêng nếu mã chỉ duy nhất trong từng đơn vị.
- [ ] **014** Một nghiệp vụ xuất hiện ở cả bước đặt, nhận và lập hóa đơn chỉ đóng góp một lần vào chỉ số giá trị mua đã chọn.
- [ ] **015** ◇ Đơn 100 đơn vị được nhận hai đợt 60 và 40 vẫn hiển thị lượng đặt là 100.
- [ ] **016** ◇ Một hóa đơn thanh toán hai lần không làm tăng gấp đôi giá trị hóa đơn.
- [ ] **017** ◇ Phí vận chuyển cấp đơn được phân bổ hoặc trình bày riêng để tổng phí không tăng theo số dòng hàng.
- [ ] **018** ◇ Khi so sánh đặt và nhận, tổng từng bên khớp với báo cáo riêng sau khi tổng hợp về cùng nhà cung cấp và mặt hàng.
- [ ] **019** ◇ Đơn chưa nhận hàng vẫn xuất hiện trong báo cáo đơn mở dù chưa có chứng từ nhận.
- [ ] **020** Từ một giá trị tổng hợp, truy được mã chứng từ và mã dòng đủ để đối chiếu với nguồn.

## 03 · Danh tính và lịch sử nhà cung cấp

*Chương 5, tr. 143, 147–164 · Chương 2, tr. 47–48*

- [ ] **021** Hai nhà cung cấp trùng tên nhưng khác mã được phân biệt trong danh sách chọn.
- [ ] **022** Một nhà cung cấp đổi tên vẫn được đếm một lần trong chỉ số số nhà cung cấp duy nhất theo mã nghiệp vụ ổn định.
- [ ] **023** Giao dịch thiếu mã nhà cung cấp được gom vào nhóm “Chưa xác định” và giá trị vẫn nằm trong tổng.
- [ ] **024** Nhóm “Chưa xác định” được tách khỏi số nhà cung cấp đã nhận diện.
- [ ] **025** Quy tắc xác định nhà cung cấp có giao dịch nêu rõ cách xử lý bên chỉ có giao dịch hủy hoặc hoàn trả.
- [ ] **026** ◇ Nhà cung cấp đã ngừng hoạt động nhưng từng phát sinh giao dịch năm 2024 vẫn có trong báo cáo lịch sử.
- [ ] **027** ◇ Nếu phân tích theo vùng, nhãn phân biệt địa chỉ nhà cung cấp với địa điểm nhận hàng.
- [ ] **028** ◇ Nếu nhà cung cấp chuyển vùng giữa năm, thử hai giao dịch trước và sau ngày chuyển để kiểm tra quy tắc phân vùng lịch sử hoặc hiện tại.
- [ ] **029** ◇ Mở rộng một công ty mẹ xuống các công ty con và đối chiếu tổng giá trị với cấp mẹ, kể cả phần mua trực tiếp từ công ty mẹ.
- [ ] **030** ◇ Khi lọc nhà cung cấp ưu tiên, kiểm tra một trường hợp thay đổi trạng thái theo đúng ngày hiệu lực đã công bố.

## 04 · Thời gian và so sánh kỳ

*Chương 2, tr. 43–44, 48 · Chương 5, tr. 145–147*

- [ ] **031** Khi mở mặc định, các giao dịch ngày 01/01 và 31/12/2024 được tính, hai ngày liền kề ngoài năm bị loại.
- [ ] **032** Giao dịch ngày 29/02/2024 xuất hiện đúng trong tháng 2 và quý I.
- [ ] **033** Trục tháng sắp từ tháng 1 đến tháng 12 theo thời gian, kể cả khi nhãn tháng là văn bản.
- [ ] **034** Tháng đã nạp đủ nhưng không phát sinh mua hàng hiển thị giá trị mua bằng 0.
- [ ] **035** Tháng chưa nạp dữ liệu được ghi “Chưa có dữ liệu” và không bị tính thành mức giảm 100%.
- [ ] **036** Mỗi biểu đồ ghi rõ ngày dùng để lọc, chẳng hạn ngày đặt, ngày nhận hoặc ngày hóa đơn.
- [ ] **037** ◇ Đơn đặt tháng 12/2023 và nhận tháng 1/2024 được tính vào lượng nhận năm 2024, loại khỏi lượng đặt năm 2024.
- [ ] **038** Tổng giá trị mua của bốn quý bằng tổng năm khi áp dụng cùng bộ lọc và cùng ngày nghiệp vụ.
- [ ] **039** ◇ Khi so sánh kỳ chưa kết thúc, hai kỳ có cùng khoảng thời gian quan sát hoặc có cảnh báo chênh lệch độ dài.
- [ ] **040** ◇ Nếu kỳ gốc bằng 0, mức tăng theo phần trăm hiển thị “Không xác định” và vẫn xem được chênh lệch tuyệt đối.

## 05 · Giá trị mua và đơn giá

*Chương 2, tr. 42, 60 · Chương 5, tr. 142–146*

- [ ] **041** Một dòng mua 12 đơn vị với đơn giá 50 cho thành tiền trước điều chỉnh là 600.
- [ ] **042** Chú thích giá trị mua nêu rõ có bao gồm thuế, phí, chiết khấu và hàng trả lại hay không.
- [ ] **043** ◇ Mua 1.000 và trả lại 150 cho giá trị mua ròng 850 khi không có điều chỉnh khác.
- [ ] **044** ◇ Khoản chiết khấu đã trừ trong giá nguồn không bị trừ lần nữa khi tính giá ròng.
- [ ] **045** ◇ Giao dịch bị hủy hoàn toàn không đóng góp vào giá trị mua thực hiện.
- [ ] **046** Cùng một mặt hàng, mua 2 đơn vị giá 10 và 8 đơn vị giá 20 cho đơn giá bình quân gia quyền bằng 18.
- [ ] **047** Khi lượng dùng làm mẫu số bằng 0, đơn giá bình quân hiển thị “Không xác định”.
- [ ] **048** ◇ Các lượng tính theo thùng và chiếc chỉ được cộng sau khi quy đổi về cùng đơn vị.
- [ ] **049** ◇ Khi có nhiều loại tiền, kiểm tra một giao dịch theo tỷ giá, ngày quy đổi và đồng tiền báo cáo được ghi rõ.
- [ ] **050** ◇ Chênh lệch giá so với hợp đồng dùng đúng mặt hàng, đơn vị tính và hợp đồng còn hiệu lực tại ngày áp dụng.

## 06 · Giao hàng và thực hiện cam kết

*Chương 5, tr. 145–147 · Chương 2, tr. 42, 44*

- [ ] **051** ◇ Tỷ lệ đúng hạn ghi rõ đơn vị đánh giá là đơn, dòng hàng hay lần giao và công bố mẫu số.
- [ ] **052** ◇ Mốc cam kết dùng để chấm đúng hạn được phân biệt với ngày bên mua yêu cầu và ngày thực nhận.
- [ ] **053** ◇ Nếu lịch giao thay đổi, kiểm tra một đơn đổi hẹn để xác nhận dashboard dùng đúng phiên bản cam kết đã chọn.
- [ ] **054** ◇ Theo quy ước giao trước hoặc trong ngày hẹn là đúng hạn, thử ba ca sớm một ngày, đúng ngày và trễ một ngày.
- [ ] **055** ◇ Đơn chưa đến hạn và chưa nhận được tách khỏi nhóm quá hạn tại ngày chốt báo cáo.
- [ ] **056** ◇ Đơn đến hạn ngày 20/12 và chưa nhận đến hết 31/12/2024 hiển thị quá hạn 11 ngày nếu dùng ngày lịch.
- [ ] **057** ◇ Đặt 100, nhận 60 trước hạn và 40 sau hạn cho tỷ lệ đáp ứng số lượng tại hạn là 60%.
- [ ] **058** ◇ Nếu đánh giá giao đúng hạn và đủ lượng, đơn giao đủ sau hạn không được tính đạt dù đợt đầu đến sớm.
- [ ] **059** ◇ Đặt ngày 03/04, nhận đủ ngày 08/04 cho thời gian hoàn tất là 5 ngày lịch khi tính theo hiệu hai ngày.
- [ ] **060** ◇ Dòng thiếu ngày hẹn được thống kê riêng để người xem biết bao nhiêu dòng không thể chấm đúng hạn.

## 07 · Xếp hạng và mức độ phụ thuộc

*Chương 5, tr. 141–143 · Chương 2, tr. 42, 47 · Chương 17, tr. 423*

- [ ] **061** Bảng xếp hạng ghi rõ tiêu chí và chiều sắp xếp, ví dụ giá trị mua giảm dần.
- [ ] **062** Với ba nhà cung cấp có giá trị 50, 30 và 20, tỷ trọng của hai bên lớn nhất là 80%.
- [ ] **063** Khi chỉ hiển thị hai bên lớn nhất trong ví dụ trên, mẫu số tỷ trọng toàn nhóm vẫn là 100.
- [ ] **064** Nếu gộp phần còn lại thành “Khác”, tổng nhóm dẫn đầu và “Khác” bằng tổng phạm vi đang xét.
- [ ] **065** Khi hai bên bằng điểm ở vị trí cuối danh sách, kết quả tuân theo quy tắc đồng hạng hoặc tiêu chí phụ đã nêu.
- [ ] **066** Đổi bộ lọc thời gian và đối chiếu thứ hạng với bảng giá trị đã sắp xếp trong kỳ mới.
- [ ] **067** ◇ Với mỗi mặt hàng, nhận diện được trường hợp chỉ có một nhà cung cấp phát sinh mua trong kỳ.
- [ ] **068** ◇ Bên cạnh tỷ lệ đúng hạn có số ca đủ điều kiện để phân biệt kết quả 1/1 với 100/100.
- [ ] **069** ◇ Nếu dùng điểm tổng hợp, tính lại được điểm của một nhà cung cấp từ các thành phần, trọng số và quy tắc chuẩn hóa.
- [ ] **070** ◇ Nhà cung cấp thiếu một thành phần điểm được xử lý theo quy tắc công bố, tránh tự động gán điểm tối đa.

## 08 · Lọc và truy tìm nguyên nhân

*Chương 2, tr. 47, 50–51 · Chương 17, tr. 423*

- [ ] **071** Người xem nhận biết được tất cả bộ lọc đang tác động tới kết quả, kể cả bộ lọc chuyển từ trang khác.
- [ ] **072** Chọn hai nhà cung cấp cùng lúc cho tổng giá trị bằng tổng hai lần chọn riêng trong cùng kỳ.
- [ ] **073** ◇ Chọn đồng thời một nhà cung cấp và một nhóm hàng chỉ trả về giao dịch thỏa cả hai điều kiện.
- [ ] **074** Khi chọn một tháng trên biểu đồ, các bảng liên quan cập nhật đúng tháng hoặc ghi rõ phạm vi cố định.
- [ ] **075** Từ tổng năm có thể mở xuống quý và tháng mà vẫn giữ nguyên nhà cung cấp đang chọn.
- [ ] **076** ◇ Từ nhóm hàng có thể mở xuống từng mặt hàng và xác định mặt hàng đóng góp lớn nhất vào giá trị mua.
- [ ] **077** Từ một nhà cung cấp trong bảng xếp hạng, mở chi tiết chỉ thấy chứng từ thuộc nhà cung cấp và kỳ đã chọn.
- [ ] **078** Quay lại trang tổng quan từ trang chi tiết vẫn giữ được lựa chọn trước đó.
- [ ] **079** Tổ hợp bộ lọc không có giao dịch hiển thị thông báo rõ ràng và không giữ số liệu của lần chọn trước.
- [ ] **080** Thao tác đặt lại bộ lọc khôi phục phạm vi năm 2024 và các tổng ban đầu.

## 09 · Trình bày và diễn giải

*Chương 17, tr. 422–424 · Chương 2, tr. 42, 47*

- [ ] **081** Mỗi biểu đồ có tiêu đề nêu đại lượng và đối tượng so sánh, chẳng hạn “Giá trị mua theo nhà cung cấp”.
- [ ] **082** Ký hiệu tiền tệ và hệ số rút gọn như nghìn hoặc triệu xuất hiện ngay cạnh số hoặc trên trục.
- [ ] **083** Cùng một chỉ số dùng thống nhất tên gọi và quy tắc làm tròn trên các trang.
- [ ] **084** Các cột so sánh quy mô giá trị mua bắt đầu từ mốc 0 để chiều dài cột phản ánh đúng tỷ lệ.
- [ ] **085** Biểu đồ xu hướng thể hiện được khoảng thời gian thiếu dữ liệu mà không nối liền như thể có quan sát.
- [ ] **086** ◇ Tỷ lệ tăng từ 80% lên 85% được mô tả là tăng 5 điểm phần trăm nếu hiển thị hiệu hai tỷ lệ.
- [ ] **087** ◇ Khi tắt màu, người xem vẫn phân biệt được trạng thái đạt và chưa đạt qua chữ hoặc ký hiệu.
- [ ] **088** Tên nhà cung cấp dài hoặc gần giống nhau có thể xem đầy đủ kèm mã để tránh chọn nhầm.
- [ ] **089** Số rút gọn trên biểu đồ có thể đối chiếu với giá trị đầy đủ qua chú giải khi trỏ chuột hoặc bảng chi tiết.
- [ ] **090** Ở kích thước màn hình dự kiến để trình bày, tiêu đề, bộ lọc và số chính không bị cắt hoặc đè lên nhau.

## 10 · Đối soát và nghiệm thu

*Chương 17, tr. 423–425 · Chương 18, tr. 445–455 · Chương 2, tr. 42*

- [ ] **091** Đối chiếu tổng giá trị mua năm 2024 với phép tính độc lập từ nguồn theo cùng quy tắc loại trừ và làm tròn.
- [ ] **092** Chọn một tháng và một nhà cung cấp, so từng mã chứng từ để phát hiện cả dòng thiếu lẫn dòng thừa dù tổng tiền khớp.
- [ ] **093** Một nhà cung cấp xuất hiện trong hai tháng chỉ được đếm một lần trong tổng số nhà cung cấp của cả kỳ.
- [ ] **094** ◇ Với hai nhóm đạt 9/10 và 1/2, tỷ lệ chung tính từ 10/12, xấp xỉ 83,33%.
- [ ] **095** Kiểm tra số dòng trùng theo khóa nghiệp vụ và xác nhận mỗi trường hợp đã được xử lý hoặc giải thích.
- [ ] **096** Đối chiếu số dòng và giá trị bị loại với danh sách lý do loại trừ để giải thích chênh lệch so với nguồn.
- [ ] **097** Nạp lại cùng một bộ dữ liệu hai lần cho cùng số dòng, số chứng từ và tổng giá trị mua.
- [ ] **098** ◇ Khi xuất bảng đã lọc, kiểm tra số dòng, tổng giá trị và mã có số 0 ở đầu so với màn hình.
- [ ] **099** Đo thời gian mở trang và đổi bộ lọc với khối lượng dữ liệu dự kiến, ghi kết quả so với mục tiêu đã thống nhất.
- [ ] **100** Nhờ người dùng thử tự tìm nhà cung cấp lớn nhất, xác định tháng mua nhiều nhất của bên đó và mở chứng từ chứng minh. Ghi lại kết quả và bước gây khó khăn.
