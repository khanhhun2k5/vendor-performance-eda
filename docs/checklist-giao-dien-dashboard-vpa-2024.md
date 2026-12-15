# Vendor Performance Analysis 2024 · 100 mục kiểm tra giao diện dashboard

**Phạm vi** — Đánh giá những gì người xem nhìn thấy và thao tác được trên màn hình. Các ví dụ về chỉ số và thành phần giao diện được suy ra từ tên dự án. Danh sách này chưa chấm giao diện hiện tại.

**Cơ sở giáo trình** — Kimball & Ross, *The Data Warehouse Toolkit, ấn bản 3*, chương 17, tr. 422–424 về bố cục, điều khiển nhất quán, điều hướng và kiểm thử ứng dụng BI (phân tích kinh doanh). Chương 2, tr. 47 và chương 5, tr. 141–147 cung cấp bối cảnh xem chi tiết và mua hàng. Các phép thử cụ thể về màu sắc, bàn phím và kích thước màn hình là đề xuất thực hành bổ sung.

**Cách dùng** — Mỗi lượt kiểm tra ghi tên trang, thiết bị và mức thu phóng. Đánh dấu `[x]` khi đạt. Nếu chưa đạt, ghi bước tái hiện và đính kèm ảnh. Ghi `N/A` kèm lý do cho thành phần ngoài phạm vi, chẳng hạn bảng phân trang trên trang chỉ có biểu đồ. Ô trống là chưa kiểm tra.

Trang ______ · Thiết bị ______ · Thu phóng ______ · Ngày ______ · Người kiểm tra ______

## 01 · Bố cục và thứ tự đọc

- [ ] **001** Ở màn hình đầu tiên, người xem nhận ra ngay đây là trang phân tích nhà cung cấp.
- [ ] **002** Kỳ đang xem nằm gần tiêu đề trang, đọc được mà không cần mở bộ lọc.
- [ ] **003** Chỉ số quan trọng nhất nằm trong vùng nhìn thấy trước khi cuộn.
- [ ] **004** Thứ tự đọc dẫn từ tổng quan đến so sánh nhà cung cấp rồi đến chi tiết.
- [ ] **005** Các biểu đồ cùng trả lời một câu hỏi nằm trong cùng một cụm có tiêu đề.
- [ ] **006** Khoảng cách giữa hai cụm lớn hơn khoảng cách giữa các thành phần trong một cụm.
- [ ] **007** Mép trái và phải của các khối cùng cột thẳng hàng.
- [ ] **008** Tiêu đề từng khối nằm gần nội dung của chính khối đó hơn nội dung khối phía trên.
- [ ] **009** Logo và hình trang trí không đẩy nội dung chính ra khỏi vùng nhìn đầu tiên.
- [ ] **010** Khi đổi từ một nhà cung cấp sang nhiều nhà cung cấp, vị trí các khối chính vẫn ổn định.

## 02 · Chữ, nhãn và định dạng số

- [ ] **011** Tiêu đề trang, tiêu đề khối và nhãn phụ phân biệt được bằng cỡ chữ hoặc độ đậm.
- [ ] **012** Các tiêu đề cùng cấp dùng cùng kiểu chữ, cỡ chữ và cách viết hoa.
- [ ] **013** Các chữ có dấu trong “Nhà cung cấp”, “Tỷ trọng” và “Giá trị mua” hiển thị trọn vẹn.
- [ ] **014** Cùng một khái niệm dùng cùng tên trên thẻ, biểu đồ, bảng và bộ lọc.
- [ ] **015** Thuật ngữ viết tắt lạ có diễn giải ngay trên trang hoặc trong phần trợ giúp dễ mở.
- [ ] **016** Dấu phân cách hàng nghìn và phần thập phân được dùng nhất quán xuyên suốt các trang.
- [ ] **017** Ký hiệu tiền tệ và bậc rút gọn được ghi rõ, chẳng hạn “triệu đồng” thay cho “M”.
- [ ] **018** Các giá trị cùng loại trong một cột có cùng số chữ số sau dấu thập phân.
- [ ] **019** Số âm có dấu trừ hoặc dấu ngoặc rõ ràng ngay cả khi bỏ màu.
- [ ] **020** Chú thích phân biệt ký hiệu thiếu dữ liệu với số 0 và giá trị không áp dụng.

## 03 · Màu sắc và độ tương phản

- [ ] **021** Khi nheo mắt nhìn toàn trang, màu nhấn hướng sự chú ý đến nội dung ưu tiên.
- [ ] **022** Cùng một trạng thái như “Cần xem xét” có cùng màu trên mọi trang.
- [ ] **023** Một nhà cung cấp được gán màu riêng vẫn giữ màu đó khi đổi thứ tự xếp hạng.
- [ ] **024** Khi xem ở thang xám, người xem vẫn phân biệt được các trạng thái nhờ chữ hoặc biểu tượng.
- [ ] **025** Các đường biểu diễn giao nhau vẫn có thể lần theo nhờ kiểu nét, dấu điểm hoặc nhãn trực tiếp.
- [ ] **026** Chữ trên nền thẻ màu đọc được ở cả vùng sáng nhất và tối nhất của nền.
- [ ] **027** Nhãn trục và chú thích phụ vẫn đọc rõ ở mức thu phóng mặc định.
- [ ] **028** Đường lưới mờ hơn nét biểu diễn dữ liệu và không lấn át các điểm nhỏ.
- [ ] **029** Mục đang chọn có dấu hiệu khác với mục chỉ đang được trỏ chuột, chẳng hạn dấu tích.
- [ ] **030** Thang màu liên tục có chú giải chỉ rõ hai đầu thấp và cao cùng đơn vị đo.

## 04 · Thẻ chỉ số chính (KPI)

- [ ] **031** Mỗi thẻ có tên đủ cụ thể để hiểu khi xem riêng, chẳng hạn “Số nhà cung cấp có giao dịch”.
- [ ] **032** Giá trị chính nổi bật hơn nhãn, biểu tượng và dòng so sánh trên cùng thẻ.
- [ ] **033** Các giá trị chính trong cùng hàng thẻ nằm trên một đường ngang.
- [ ] **034** Đơn vị nằm sát giá trị hoặc trong nhãn của chính thẻ đó.
- [ ] **035** Thử giá trị dài nhất dự kiến để kiểm tra số cuối và đơn vị không bị cắt.
- [ ] **036** Dòng so sánh ghi rõ mốc đối chiếu, chẳng hạn “so với tháng trước”.
- [ ] **037** Nhãn biến động phân biệt phần trăm thay đổi với điểm phần trăm.
- [ ] **038** Mũi tên tăng hoặc giảm đi kèm nhãn đánh giá riêng khi chiều tăng có thể bất lợi, như tăng tỷ lệ giao trễ.
- [ ] **039** Nếu có biểu đồ nhỏ trong thẻ, người xem nhận ra khoảng thời gian mà đường xu hướng thể hiện.
- [ ] **040** Thẻ có thể bấm để mở chi tiết có dấu hiệu nhận biết trước khi người xem bấm.

## 05 · Biểu đồ so sánh và xu hướng

- [ ] **041** Tiêu đề biểu đồ nêu cả đại lượng và chiều so sánh, chẳng hạn “Giá trị mua theo nhà cung cấp”.
- [ ] **042** Biểu đồ xếp hạng hiển thị thứ tự từ cao xuống thấp hoặc ghi rõ quy tắc sắp xếp khác.
- [ ] **043** Tên nhà cung cấp dài đọc được cạnh thanh tương ứng mà không đè lên thanh kế bên.
- [ ] **044** Trục đo độ dài cột hoặc thanh bắt đầu từ 0 để thể hiện đúng chênh lệch quy mô.
- [ ] **045** Trên biểu đồ thời gian, các tháng đi từ trái sang phải theo thứ tự lịch.
- [ ] **046** Khi thu hẹp biểu đồ, nhãn trục được rút gọn hoặc giảm mật độ trước khi chồng lên nhau.
- [ ] **047** Nhãn dữ liệu ở cột cao nhất và điểm ngoài cùng không bị khung biểu đồ cắt mất.
- [ ] **048** Chú giải xuất hiện theo thứ tự dễ đối chiếu với các phần xếp chồng hoặc chuỗi trên biểu đồ.
- [ ] **049** Nếu chỉ hiện nhóm dẫn đầu, tiêu đề ghi rõ số lượng được hiển thị và nhãn “Khác” giải thích phần còn lại.
- [ ] **050** Các biểu đồ đặt cạnh nhau để so sánh trực tiếp cùng một đại lượng dùng chung thang đo hoặc đánh dấu rõ khác biệt.

## 06 · Bảng xếp hạng và bảng chi tiết

- [ ] **051** Tên nhà cung cấp nằm ở cột dễ thấy khi bắt đầu đọc mỗi hàng.
- [ ] **052** Hai nhà cung cấp trùng tên có mã hoặc nhãn phụ để phân biệt ngay trong bảng.
- [ ] **053** Tên và mô tả căn trái, các số dùng để so sánh căn phải.
- [ ] **054** Tiêu đề cột nhiều dòng vẫn nằm đúng phía trên dữ liệu của cột tương ứng.
- [ ] **055** Khi cuộn dọc bảng dài, tiêu đề cột vẫn nằm trong tầm nhìn.
- [ ] **056** Khi cuộn ngang bảng rộng, cột nhận diện nhà cung cấp vẫn hiển thị.
- [ ] **057** Cột đang sắp xếp có chỉ báo chiều tăng hoặc giảm ngay cạnh tiêu đề.
- [ ] **058** Có thể lần theo một hàng từ tên nhà cung cấp đến cột cuối nhờ đường phân cách hoặc nền xen kẽ.
- [ ] **059** Dòng tổng có nhãn và kiểu trình bày riêng để không bị đọc nhầm là một nhà cung cấp.
- [ ] **060** Khi phân trang, bảng cho biết khoảng dòng đang xem và tổng số dòng, chẳng hạn “21–40 trong 128”.

## 07 · Bộ lọc và tìm kiếm

- [ ] **061** Các bộ lọc dùng chung nằm ở vị trí nhất quán giữa các trang.
- [ ] **062** Tên trường vẫn hiển thị sau khi chọn giá trị, chẳng hạn “Năm” bên cạnh “2024”.
- [ ] **063** Người xem phân biệt được bộ lọc áp dụng cho toàn trang với bộ lọc riêng của một biểu đồ.
- [ ] **064** Khi thu gọn vùng lọc, giao diện vẫn cho biết đang có điều kiện nào được áp dụng.
- [ ] **065** Danh sách nhà cung cấp dài có ô tìm kiếm dễ nhận ra khi mở danh sách.
- [ ] **066** Kết quả tìm kiếm hiển thị đủ tên hoặc mã để phân biệt những nhà cung cấp có tên gần giống nhau.
- [ ] **067** Khi chọn nhiều mục, danh sách đánh dấu từng mục đã chọn và hiển thị số lượng đã chọn.
- [ ] **068** Nếu cần bấm “Áp dụng”, giao diện báo rõ khi thay đổi còn đang chờ xác nhận.
- [ ] **069** Người xem có thể bỏ một điều kiện bằng nút xóa nằm cạnh điều kiện đó.
- [ ] **070** Nút “Đặt lại tất cả” có nhãn và vị trí phân biệt rõ với nút xóa một điều kiện.

## 08 · Điều hướng và tương tác

- [ ] **071** Tên các trang mô tả nội dung đích, chẳng hạn “Tổng quan” và “Chi tiết nhà cung cấp”.
- [ ] **072** Trang hiện tại có dấu hiệu nhận biết trong thanh điều hướng, kể cả khi con trỏ ở nơi khác.
- [ ] **073** Các mục điều hướng giữ cùng thứ tự khi chuyển trang.
- [ ] **074** Trang chi tiết hiển thị tên nhà cung cấp đang xem ở đầu trang.
- [ ] **075** Nút quay lại ghi rõ nơi sẽ trở về, chẳng hạn “Về bảng xếp hạng”.
- [ ] **076** Khi quay lại từ chi tiết, người xem tìm lại được hàng vừa mở mà không phải dò từ đầu bảng.
- [ ] **077** Biểu đồ cho phép mở xuống cấp chi tiết có nút hoặc gợi ý thao tác nhìn thấy được.
- [ ] **078** Khi chọn một thanh để lọc biểu đồ khác, phần bị tác động có chỉ báo về lựa chọn đang chi phối nó.
- [ ] **079** Hộp thông tin khi trỏ chuột nằm trọn trong màn hình, kể cả ở bốn góc biểu đồ.
- [ ] **080** Có cách bỏ lựa chọn trên biểu đồ dễ tìm mà không cần đặt lại toàn bộ bộ lọc.

## 09 · Phản hồi khi tải, trống và lỗi

- [ ] **081** Khi mở trang qua kết nối chậm, vùng chờ có thông báo đang tải để phân biệt với trang trống.
- [ ] **082** Khi đổi bộ lọc, nếu số cũ còn trên màn hình thì có dấu hiệu rõ ràng rằng nội dung đang cập nhật.
- [ ] **083** Nếu chỉ một biểu đồ đang tải, chỉ báo chờ nằm trong vùng của biểu đồ đó.
- [ ] **084** Khi bộ lọc không trả về kết quả, thông báo cho biết điều kiện hiện tại không khớp dữ liệu nào.
- [ ] **085** Ngay tại trạng thái không có kết quả, người xem thấy cách sửa hoặc xóa bộ lọc.
- [ ] **086** Khi tìm tên không tồn tại trong danh sách, thông báo trống xuất hiện trong danh sách thay vì che toàn trang.
- [ ] **087** Nếu một biểu đồ lỗi, thông báo xác định được biểu đồ gặp sự cố và các khối khác vẫn đọc được.
- [ ] **088** Thông báo lỗi dùng ngôn ngữ dễ hiểu và cung cấp hành động tiếp theo như “Thử lại”.
- [ ] **089** Khi nhập khoảng ngày ngược, lời nhắc sửa nằm cạnh trường ngày và chỉ rõ ngày nào cần đổi.
- [ ] **090** Thông báo nổi sau thao tác không che nút cần dùng tiếp theo và có thể đóng nếu còn trên màn hình.

## 10 · Kích thước màn hình và khả năng tiếp cận

- [ ] **091** Ở kích thước màn hình nhỏ nhất dự kiến hỗ trợ, trang không buộc người xem cuộn ngang để tới bộ lọc chính.
- [ ] **092** Khi chiếu toàn màn hình, nhãn và số chính đọc được từ vị trí người ngồi cuối phòng thử nghiệm.
- [ ] **093** Khi phóng to 200% trên trình duyệt, người xem vẫn tiếp cận được các nút điều khiển và nội dung chính.
- [ ] **094** Nếu hỗ trợ điện thoại, khi xoay dọc thiết bị, thứ tự các khối vẫn giữ mạch đọc từ tổng quan đến chi tiết.
- [ ] **095** Trên màn hình cảm ứng, có thể chạm từng nút liền kề mà không kích hoạt nhầm nút bên cạnh.
- [ ] **096** Dùng phím Tab để đi qua các điều khiển theo thứ tự đọc hợp lý trên màn hình.
- [ ] **097** Trong mỗi bước dùng bàn phím, vị trí đang nhận thao tác có đường viền hoặc dấu hiệu dễ thấy.
- [ ] **098** Có thể mở, chọn và đóng danh sách bộ lọc chỉ bằng bàn phím.
- [ ] **099** Khi đóng hộp thoại bằng phím Esc, vị trí nhận thao tác trở về nút đã mở hộp thoại.
- [ ] **100** Thông tin thiết yếu chỉ hiện khi trỏ chuột cũng có thể đọc bằng cách chọn điểm dữ liệu, dùng bàn phím hoặc mở bảng thay thế.
