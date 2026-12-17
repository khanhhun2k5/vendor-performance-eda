# Từ điển dữ liệu

## 1. Tổng quan dữ liệu

### 1.1. Phạm vi và cách đọc

* Sáu tệp CSV mô tả tồn kho, mua hàng, giá tham chiếu, bán hàng và hóa đơn nhà cung cấp.
* Số bản ghi trong bảng đã loại trừ dòng tiêu đề.

### 1.2. Số bản ghi và số cột

| Tệp | Số bản ghi tham chiếu | Số cột | Dung lượng CSV | Một dòng đại diện cho |
| --- | ---: | ---: | ---: | --- |
| `begin_inventory.csv` | 206.529 | 9 | 17,4 MB | Số lượng tồn của một mặt hàng tại một cửa hàng ở đầu kỳ |
| `end_inventory.csv` | 224.489 | 9 | 19,0 MB | Số lượng tồn của một mặt hàng tại một cửa hàng ở cuối kỳ |
| `purchases.csv` | 2.372.474 | 16 | 361,6 MB | Một dòng chi tiết mua mặt hàng cho cửa hàng trong một đơn mua |
| `purchase_prices.csv` | 12.261 | 9 | 1,0 MB | Một mục giá tham chiếu cho mặt hàng và nhà cung cấp |
| `sales.csv` | 12.825.363 | 14 | 1,6 GB | Một ghi nhận bán mặt hàng tại cửa hàng vào một ngày |
| `vendor_invoice.csv` | 5.543 | 10 | 0,5 MB | Một ghi nhận hóa đơn của nhà cung cấp gắn với đơn mua |

### 1.3. Quy ước đọc các bảng

* **Mã** là giá trị định danh dùng để tra cứu hoặc ghép bảng. `Brand` là mã mặt hàng, còn `Description` là tên hoặc mô tả hiển thị.
* **Ngày** có dạng `YYYY-MM-DD` trong mẫu. Mốc tồn đầu kỳ là `2024-01-01` và mốc tồn cuối kỳ là `2024-12-31`. Mẫu mua hàng có đơn đặt cuối năm 2023 và nhận đầu năm 2024.
* **Tiền** được trình bày theo quy ước USD. Các cột CSV chỉ chứa số, và giả định đơn vị tiền chưa được xác nhận từ mẫu. `Price`, `PurchasePrice` và `SalesPrice` là đơn giá. `Dollars`, `SalesDollars`, `Freight` và `ExciseTax` là số tiền ở cấp dòng tương ứng.
* **Số lượng** được ghi theo đơn vị hàng. Mặt hàng bán theo lốc cần quy đổi theo quy cách khi tính số chai.
* **Dung tích** xuất hiện dưới dạng quy cách chữ như `750mL` và dạng số như `750`. Hai trường này có thể cần tra cứu thêm quy cách khi mặt hàng bán theo bộ.

**Chú ý** Mẫu đầu tệp chỉ xác nhận định dạng và giá trị quan sát được ở những dòng đã đọc.

## 2. Mô tả cột theo tệp

### 2.1. Tồn kho đầu kỳ (`begin_inventory.csv`)

* **Mức chi tiết** Tồn của một mặt hàng tại một cửa hàng ở ngày chốt đầu kỳ.
* **Trường đối chiếu** `InventoryId`, với `startDate` xác định mốc chốt.

| Cột | Ý nghĩa nghiệp vụ | Kiểu SQLite đề xuất | Kiểu pandas đề xuất | Đơn vị / định dạng | Miền giá trị tham chiếu | Ô trống tham chiếu | Ghi chú |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| `InventoryId` | Mã mặt hàng tại cửa hàng, có dạng cửa hàng–thành phố–mặt hàng trong mẫu. | `TEXT` | `string` | — | 206.529 mã | 0 | Ứng viên khóa của bảng tồn đầu kỳ |
| `Store` | Mã cửa hàng giữ hàng tồn. | `INTEGER` | `Int16` | — | 1–79 | 0 | Mã cửa hàng |
| `City` | Thành phố nơi cửa hàng hoạt động. | `TEXT` | `category` | văn bản | 67 thành phố | 0 | Tên địa điểm |
| `Brand` | Mã mặt hàng trong danh mục. | `INTEGER` | `Int32` | — | 58–90.090, 8.094 mã | 0 | Dùng tra danh mục |
| `Description` | Tên hoặc mô tả thương mại của mặt hàng. | `TEXT` | `string` | văn bản | 7.291 tên | 0 | Tên có thể dùng cho nhiều mã hàng |
| `Size` | Quy cách đóng gói hoặc dung tích ghi trên mặt hàng. | `TEXT` | `category` | quy cách | 41 giá trị | 0 | Giữ quy cách nguyên bản |
| `onHand` | Số đơn vị hàng còn trong kho lúc chốt đầu kỳ. | `INTEGER` | `Int32` | đơn vị hàng | 0–1.251 | 0 | Số lượng tại mốc chốt |
| `Price` | Giá bán ghi nhận trên một đơn vị mặt hàng tại mốc đầu kỳ. | `NUMERIC` | `object` chứa `Decimal` | USD/đơn vị | 0–13.999,90 | 0 | Kiểm tra các dòng có giá bằng 0 |
| `startDate` | Ngày chốt số liệu tồn kho đầu kỳ. | `TEXT` | `datetime64[ns]` | YYYY-MM-DD | 2024-01-01 | 0 | Mốc chốt |

**Chú ý** `onHand` là số lượng tại một thời điểm, nên chỉ cộng các bản ghi có cùng mốc chốt khi tính tổng tồn đầu kỳ.

### 2.2. Tồn kho cuối kỳ (`end_inventory.csv`)

* **Mức chi tiết** Tồn của một mặt hàng tại một cửa hàng ở ngày chốt cuối kỳ.
* **Trường đối chiếu** `InventoryId`, với `endDate` xác định mốc chốt.

| Cột | Ý nghĩa nghiệp vụ | Kiểu SQLite đề xuất | Kiểu pandas đề xuất | Đơn vị / định dạng | Miền giá trị tham chiếu | Ô trống tham chiếu | Ghi chú |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| `InventoryId` | Mã mặt hàng tại cửa hàng dùng để đối chiếu qua các kỳ. | `TEXT` | `string` | — | Ví dụ 1_HARDERSFIELD_58 | Chưa rõ | Ứng viên khóa của bảng tồn cuối kỳ |
| `Store` | Mã cửa hàng giữ hàng tồn. | `INTEGER` | `Int16` | — | 1–81, 80 cửa hàng | Chưa rõ | Khoảng mã có thể có khoảng trống |
| `City` | Thành phố nơi cửa hàng hoạt động. | `TEXT` | `category` | văn bản | Ví dụ HARDERSFIELD | 1.284 | Kiểm tra bảng tra cửa hàng trước khi điền Store 46 |
| `Brand` | Mã mặt hàng trong danh mục. | `INTEGER` | `Int32` | — | 58–90.631, 9.653 mã | Chưa rõ | Dùng tra danh mục |
| `Description` | Tên hoặc mô tả thương mại của mặt hàng. | `TEXT` | `string` | văn bản | Ví dụ Gekkeikan Black & Gold Sake | Chưa rõ | Đối chiếu theo Brand |
| `Size` | Quy cách đóng gói hoặc dung tích ghi trên mặt hàng. | `TEXT` | `category` | quy cách | 47 giá trị | Chưa rõ | Giữ quy cách nguyên bản |
| `onHand` | Số đơn vị hàng còn trong kho lúc chốt cuối kỳ. | `INTEGER` | `Int32` | đơn vị hàng | 0–3.676 | Chưa rõ | Số lượng tại mốc chốt |
| `Price` | Giá bán ghi nhận trên một đơn vị mặt hàng tại mốc cuối kỳ. | `NUMERIC` | `object` chứa `Decimal` | USD/đơn vị | 0,49–13.999,90 | Chưa rõ | Giá ghi nhận tại mốc chốt |
| `endDate` | Ngày chốt số liệu tồn kho cuối kỳ. | `TEXT` | `datetime64[ns]` | YYYY-MM-DD | 2024-12-31 | Chưa rõ | Mốc chốt |

**Chú ý** Khi đối chiếu đầu kỳ và cuối kỳ, giữ riêng các mã tồn chỉ xuất hiện ở một bên để xác minh trước khi quy về số lượng bằng 0.

### 2.3. Chi tiết mua hàng (`purchases.csv`)

* **Mức chi tiết** Một dòng mua mặt hàng cho cửa hàng trong một đơn mua.
* **Trường đối chiếu** `InventoryId` để tra mặt hàng tại cửa hàng. Khi đối chiếu hóa đơn, tổng hợp chi tiết theo đơn mua và nhà cung cấp trước.

| Cột | Ý nghĩa nghiệp vụ | Kiểu SQLite đề xuất | Kiểu pandas đề xuất | Đơn vị / định dạng | Miền giá trị tham chiếu | Ô trống tham chiếu | Ghi chú |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| `InventoryId` | Mã mặt hàng tồn kho tại cửa hàng nhận hàng. | `TEXT` | `string` | — | 245.907 mã | 0 | Có thể lặp qua các dòng mua |
| `Store` | Mã cửa hàng gắn với dòng mua hàng. | `INTEGER` | `Int16` | — | 1–81 | 0 | Cửa hàng nhận hàng |
| `Brand` | Mã mặt hàng được mua. | `INTEGER` | `Int32` | — | 10.664 mã | 0 | Dùng tra danh mục |
| `Description` | Tên hoặc mô tả mặt hàng được mua. | `TEXT` | `string` | văn bản | 9.652 tên | 0 | Giữ tên trên dòng mua |
| `Size` | Quy cách đóng gói hoặc dung tích của mặt hàng. | `TEXT` | `category` | quy cách | 51 giá trị | 3 | Quy cách có thể trống |
| `VendorNumber` | Mã nhà cung cấp bán hàng cho doanh nghiệp. | `INTEGER` | `Int32` | — | 2–201.359, 126 mã | 0 | Dùng nhận diện nhà cung cấp |
| `VendorName` | Tên nhà cung cấp ghi trên dòng mua hàng. | `TEXT` | `string` | văn bản | 129 tên | 0 | Mẫu có khoảng trắng cuối |
| `PONumber` | Số đơn đặt mua hàng (*Purchase Order*, viết tắt là PO). | `INTEGER` | `Int32` | — | 8.106–13.661, 5.543 mã | 0 | Mã nhóm dòng mua, cần xác minh khi ghép hóa đơn |
| `PODate` | Ngày lập đơn đặt mua. | `TEXT` | `datetime64[ns]` | YYYY-MM-DD | 2023-12-20 đến 2024-12-23 | 0 | Ngày đặt |
| `ReceivingDate` | Ngày ghi nhận đã nhận hàng. | `TEXT` | `datetime64[ns]` | YYYY-MM-DD | 2024-01-01 đến 2024-12-31 | 0 | Ngày nhận |
| `InvoiceDate` | Ngày ghi trên hóa đơn của nhà cung cấp. | `TEXT` | `datetime64[ns]` | YYYY-MM-DD | 2024-01-04 đến 2025-01-10 | 0 | Có thể sang kỳ sau |
| `PayDate` | Ngày ghi nhận thanh toán cho nhà cung cấp. | `TEXT` | `datetime64[ns]` | YYYY-MM-DD | 2024-02-04 đến 2025-02-19 | 0 | Có thể sang kỳ sau |
| `PurchasePrice` | Đơn giá mua thực tế trên dòng chi tiết. | `NUMERIC` | `object` chứa `Decimal` | USD/đơn vị | 0–5.681,81 | 0 | Giá thực tế trên dòng mua |
| `Quantity` | Số đơn vị mặt hàng ghi trên dòng mua. | `INTEGER` | `Int32` | đơn vị hàng | 1–3.816 | 0 | Có thể là số lốc nếu bán theo lốc |
| `Dollars` | Thành tiền hàng của dòng mua. | `NUMERIC` | `object` chứa `Decimal` | USD | 0–50.175,70 | 0 | Đối chiếu với đơn giá nhân số lượng |
| `Classification` | Mã nhóm mặt hàng theo phân loại trong dữ liệu. | `TEXT` | `category` | mã nhóm | 1, 2 | 0 | Nhãn của từng mã chưa xác nhận |

**Chú ý** Đơn mua `8137` xuất hiện trên nhiều dòng trong mẫu, nên `PONumber` dùng để nhóm chi tiết của đơn.

### 2.4. Danh mục giá (`purchase_prices.csv`)

* **Mức chi tiết** Một mục giá tham chiếu của mặt hàng và nhà cung cấp.
* **Trường đối chiếu** `Brand` là ứng viên khóa của danh mục. So sánh thêm mã nhà cung cấp nếu phép tra giá cần đúng nhà cung cấp.

| Cột | Ý nghĩa nghiệp vụ | Kiểu SQLite đề xuất | Kiểu pandas đề xuất | Đơn vị / định dạng | Miền giá trị tham chiếu | Ô trống tham chiếu | Ghi chú |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| `Brand` | Mã mặt hàng trong danh mục giá. | `INTEGER` | `Int32` | — | 58–90.631, 12.261 mã | 0 | Ứng viên khóa danh mục |
| `Description` | Tên hoặc mô tả thương mại của mặt hàng. | `TEXT` | `string` | văn bản | 11.114 tên | 1 | Tên có thể trùng giữa các mã hàng |
| `Price` | Giá bán tham chiếu trên một đơn vị mặt hàng. | `NUMERIC` | `object` chứa `Decimal` | USD/đơn vị | 0–13.999,90 | 0 | Giá bán tham chiếu |
| `Size` | Quy cách đóng gói hoặc dung tích hiển thị, ví dụ `750mL`. | `TEXT` | `category` | quy cách | 56 giá trị | 1 | Có thể gặp Unknown hoặc khác cách viết |
| `Volume` | Dung tích ở dạng số, ví dụ `750` tương ứng với `750mL` trong mẫu. | `REAL` | `Float64` | mL | 20–20.000 ở các giá trị số | 1 | Lưu giá trị thô khi gặp Unknown |
| `Classification` | Mã nhóm mặt hàng theo phân loại trong dữ liệu. | `TEXT` | `category` | mã nhóm | 1, 2 | 0 | Nhãn của từng mã chưa xác nhận |
| `PurchasePrice` | Đơn giá mua tham chiếu của mặt hàng từ nhà cung cấp. | `NUMERIC` | `object` chứa `Decimal` | USD/đơn vị | 0–11.111,03 | 0 | Giá mua tham chiếu |
| `VendorNumber` | Mã nhà cung cấp gắn với mục giá. | `INTEGER` | `Int32` | — | 131 mã | 0 | Thuộc tính nhà cung cấp của mục giá |
| `VendorName` | Tên nhà cung cấp gắn với mục giá. | `TEXT` | `string` | văn bản | 136 tên | 0 | Dùng mã để nhận diện nhà cung cấp |

**Chú ý** Dùng `purchases.PurchasePrice` khi cần đơn giá thực tế của một lần mua.

### 2.5. Bán hàng (`sales.csv`)

* **Mức chi tiết** Một ghi nhận bán mặt hàng tại cửa hàng vào một ngày, có thể gồm nhiều đơn vị.
* **Trường đối chiếu** `InventoryId` để tra hàng tại cửa hàng và `VendorNo` để tra nhà cung cấp.

| Cột | Ý nghĩa nghiệp vụ | Kiểu SQLite đề xuất | Kiểu pandas đề xuất | Đơn vị / định dạng | Miền giá trị tham chiếu | Ô trống tham chiếu | Ghi chú |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| `InventoryId` | Mã mặt hàng tồn kho tại cửa hàng bán hàng. | `TEXT` | `string` | — | 267.552 mã | 0 | Có thể lặp theo ngày bán |
| `Store` | Mã cửa hàng ghi nhận bán hàng. | `INTEGER` | `Int16` | — | 1–81 | 0 | Cửa hàng bán |
| `Brand` | Mã mặt hàng được bán. | `INTEGER` | `Int32` | — | 11.237 mã | 0 | Dùng tra danh mục |
| `Description` | Tên hoặc mô tả mặt hàng được bán. | `TEXT` | `string` | văn bản | 10.182 tên | 0 | Giữ tên trên dòng bán |
| `Size` | Quy cách đóng gói hoặc dung tích của mặt hàng. | `TEXT` | `category` | quy cách | 51 giá trị | 0 | Giữ quy cách nguyên bản |
| `SalesQuantity` | Số đơn vị bán trên dòng ghi nhận. | `INTEGER` | `Int32` | đơn vị hàng | 1–1.231 | 0 | Có thể là số lốc nếu bán theo lốc |
| `SalesDollars` | Thành tiền bán hàng ghi trên dòng. | `NUMERIC` | `object` chứa `Decimal` | USD | 0–26.061,14 | 0 | Dùng khi tổng hợp doanh thu |
| `SalesPrice` | Đơn giá bán thực tế trên dòng. | `NUMERIC` | `object` chứa `Decimal` | USD/đơn vị | 0–5.799,99 | 0 | Giá bán thực tế |
| `SalesDate` | Ngày ghi nhận bán hàng. | `TEXT` | `datetime64[ns]` | YYYY-MM-DD | 2024-01-01 đến 2024-12-31 | 0 | Khoảng ngày chưa khẳng định đủ từng ngày |
| `Volume` | Dung tích mặt hàng ở dạng số, ví dụ `750.0` với quy cách `750mL`. | `REAL` | `Float64` | mL | 50–20.000 | 0 | Đối chiếu số đơn vị mỗi lốc trong Size khi cần |
| `Classification` | Mã nhóm mặt hàng theo phân loại trong dữ liệu. | `TEXT` | `category` | mã nhóm | 1, 2 | 0 | Nhãn của từng mã chưa xác nhận |
| `ExciseTax` | Số tiền thuế tiêu thụ đặc biệt ghi trên dòng bán. | `NUMERIC` | `object` chứa `Decimal` | USD | 0,01–1.260,52 | 0 | Dùng số thuế đã ghi nhận |
| `VendorNo` | Mã nhà cung cấp của mặt hàng bán. | `INTEGER` | `Int32` | — | 127 mã | 0 | Tương ứng về nghĩa với VendorNumber |
| `VendorName` | Tên nhà cung cấp của mặt hàng bán. | `TEXT` | `string` | văn bản | 130 tên | 0 | Mẫu có khoảng trắng cuối |

**Chú ý** `InventoryId` lặp theo các ngày bán trong mẫu, nên cột này dùng để nhận diện mặt hàng tại cửa hàng khi tổng hợp doanh số.

### 2.6. Hóa đơn nhà cung cấp (`vendor_invoice.csv`)

* **Mức chi tiết** Một ghi nhận hóa đơn nhà cung cấp gắn với một đơn mua.
* **Trường đối chiếu** Tìm đơn mua ứng viên theo nhà cung cấp, tổng số lượng và tổng tiền hàng. Dùng `PODate` để hỗ trợ chọn trong các ứng viên, đồng thời kiểm tra các trường hợp có nhiều ứng viên cách ngày như nhau hoặc có ngày lệch.

| Cột | Ý nghĩa nghiệp vụ | Kiểu SQLite đề xuất | Kiểu pandas đề xuất | Đơn vị / định dạng | Miền giá trị tham chiếu | Ô trống tham chiếu | Ghi chú |
| --- | --- | --- | --- | --- | --- | ---: | --- |
| `VendorNumber` | Mã nhà cung cấp phát hành hóa đơn. | `INTEGER` | `Int32` | — | 126 mã | 0 | Dùng đối chiếu nhà cung cấp |
| `VendorName` | Tên nhà cung cấp trên hóa đơn. | `TEXT` | `string` | văn bản | 129 tên | 0 | Mẫu có khoảng trắng cuối |
| `InvoiceDate` | Ngày ghi trên hóa đơn. | `TEXT` | `datetime64[ns]` | YYYY-MM-DD | 2024-01-04 đến 2025-01-10 | 0 | Dùng kiểm tra chênh lệch ngày |
| `PONumber` | Số đơn đặt mua mà hóa đơn tham chiếu. | `INTEGER` | `Int32` | — | 5.543 mã | 0 | Tính duy nhất trong tệp và độ khớp giữa hai tệp là hai kiểm tra riêng |
| `PODate` | Ngày lập đơn đặt mua liên quan. | `TEXT` | `datetime64[ns]` | YYYY-MM-DD | 2023-12-20 đến 2024-12-23 | 0 | Mốc hỗ trợ tìm PO gần nhất |
| `PayDate` | Ngày ghi nhận thanh toán hóa đơn. | `TEXT` | `datetime64[ns]` | YYYY-MM-DD | 2024-02-04 đến 2025-02-19 | 0 | Ngày thanh toán ghi trên hóa đơn |
| `Quantity` | Tổng số đơn vị hàng ghi trên bản ghi hóa đơn. | `INTEGER` | `Int32` | đơn vị hàng | 1–141.660 | 0 | Đối chiếu với tổng số lượng theo đơn mua |
| `Dollars` | Tổng tiền hàng ghi trên bản ghi hóa đơn. | `NUMERIC` | `object` chứa `Decimal` | USD | 4,14–1.660.435,88 | 0 | Đối chiếu với tổng tiền hàng theo đơn mua |
| `Freight` | Chi phí vận chuyển ghi trên bản ghi hóa đơn. | `NUMERIC` | `object` chứa `Decimal` | USD | 0,02–8.468,22 | 0 | Chỉ cộng một lần ở cấp bản ghi hóa đơn |
| `Approval` | Trường ghi thông tin phê duyệt, để trống trong các dòng mẫu. | `TEXT` | `string` | văn bản | Một tên người duyệt được ghi nhận | 5.169 | Ô trống thể hiện thiếu thông tin phê duyệt |

**Chú ý** Chỉ cộng `Freight` ở cấp hóa đơn hoặc theo quy tắc phân bổ để tránh tính lặp khi ghép với chi tiết mua.

## 3. Sơ đồ thực thể liên kết (ERD)

* `MAT_HANG_TAI_CUA_HANG`, `MAT_HANG` và `NHA_CUNG_CAP` là thực thể khái niệm, được nhận diện qua các mã trong sáu tệp nguồn.
* Ký hiệu `||` biểu thị một bản ghi theo mô hình, `o|` biểu thị không hoặc một và `o{` biểu thị không hoặc nhiều.

```mermaid
erDiagram
    MAT_HANG ||--o{ MAT_HANG_TAI_CUA_HANG : Brand
    MAT_HANG_TAI_CUA_HANG ||--o{ BEGIN_INVENTORY : InventoryId
    MAT_HANG_TAI_CUA_HANG ||--o{ END_INVENTORY : InventoryId
    MAT_HANG_TAI_CUA_HANG ||--o{ PURCHASES : InventoryId
    MAT_HANG_TAI_CUA_HANG ||--o{ SALES : InventoryId
    MAT_HANG ||--o{ PURCHASE_PRICES : Brand
    NHA_CUNG_CAP ||--o{ PURCHASE_PRICES : VendorNumber
    NHA_CUNG_CAP ||--o{ PURCHASES : VendorNumber
    NHA_CUNG_CAP ||--o{ SALES : VendorNo
    NHA_CUNG_CAP ||--o{ VENDOR_INVOICE : VendorNumber
    VENDOR_INVOICE o|--o{ PURCHASES : "qua đối soát đơn mua"
```

| Đối chiếu nghiệp vụ | Cột dùng để đối chiếu | Cách đọc kết quả |
| --- | --- | --- |
| Tồn đầu kỳ, tồn cuối kỳ, mua và bán | `InventoryId` | Đối chiếu cùng mặt hàng tại cùng cửa hàng. Tổng hợp mua và bán theo mã và kỳ trước khi nối với các mốc tồn. |
| Danh mục giá với mua hoặc bán | `Brand` | Kiểm tra tính duy nhất của `Brand` trong danh mục. So sánh `VendorNumber` với `VendorNo` khi tra giá theo nhà cung cấp. |
| Hóa đơn với đơn mua đã tổng hợp | Mã nhà cung cấp, tổng số lượng, tổng tiền hàng và `PODate` | `PONumber` trên hóa đơn có thể lệch với số đơn thực tế. Tìm theo mã nhà cung cấp, tổng số lượng và tổng tiền hàng làm tròn đến đơn vị tiền nhỏ nhất. Khi còn nhiều ứng viên, so khoảng cách `PODate` và giữ riêng trường hợp cách ngày như nhau hoặc chưa đủ căn cứ. |

**Chú ý** Các bội số trên ERD mô tả quan hệ nghiệp vụ dự kiến và cần được kiểm tra về tính duy nhất trước khi triển khai ghép dữ liệu.

## 4. Quy tắc đối chiếu khi sử dụng

### 4.1. Kiểm tra dữ liệu trước khi tổng hợp

| Nội dung | Cách đối chiếu |
| --- | --- |
| Thành tiền mua | So sánh `Dollars` với `Quantity × PurchasePrice`, có xét làm tròn. |
| Thành tiền bán | So sánh `SalesDollars` với `SalesQuantity × SalesPrice`, có xét làm tròn. |
| Hóa đơn và chi tiết mua | Đối chiếu từng hóa đơn với đơn mua đã tổng hợp. Chỉ đưa phí vận chuyển vào phân tích sau khi kiểm tra kết quả ghép. |
| Khoảng trắng và quy cách | Bỏ khoảng trắng đầu/cuối ở `VendorName` để hiển thị, dùng mã khi ghép. Giữ bản gốc của `Size` và `Volume` trước khi chuẩn hóa. |
| Giá và số lượng tồn | `onHand × Price` ước lượng giá trị theo giá bán. Khi cần giá trị tồn kho theo giá vốn, phải dùng chi phí đơn vị phù hợp. |
| Ngày nghiệp vụ | Chọn `PODate`, `ReceivingDate`, `InvoiceDate` hoặc `PayDate` theo mốc nghiệp vụ cần phân tích. |
| Mã phân loại và giá trị thiếu | Xác nhận bảng mã trước khi gán nhãn cho `Classification`. Ô trống ở `Approval` chỉ cho biết thiếu thông tin phê duyệt. |
| Dữ liệu thiếu theo ngày | Đối chiếu ngày bán và ngày nhận hàng với lịch của kỳ. Giữ riêng ngày thiếu dữ liệu và ngày đã xác nhận không phát sinh. |
| Biến động tồn kho | Đối chiếu `tồn đầu kỳ + số lượng nhận − số lượng bán` với tồn cuối kỳ theo `InventoryId`. Khi có chênh lệch, kiểm tra độ phủ dữ liệu và các nghiệp vụ điều chỉnh tồn nếu có. |

**Chú ý** Đây là các phép đối chiếu khi sử dụng dữ liệu, chưa có kết quả kiểm tra trên toàn bộ tệp.

### 4.2. Đối soát hóa đơn với đơn mua

* Tổng hợp các dòng `purchases` theo `VendorNumber` và `PONumber`, lấy tổng `Quantity` và `Dollars`. Kiểm tra `PODate` có nhất quán trong từng nhóm.
* Với mỗi bản ghi hóa đơn, tìm đơn mua khớp mã nhà cung cấp, số lượng và tiền hàng. So sánh ngày đặt để xếp hạng nếu có nhiều ứng viên.
* Ghi nhận kết quả theo ba trạng thái **khớp**, **cần xác minh** và **chưa tìm thấy**. Đưa các trường hợp đồng hạng, lệch ngày đáng kể hoặc dùng lại cùng một đơn mua vào nhóm cần xác minh.
* Trong mẫu đã đọc, ba dòng mua của nhà cung cấp `4466` cùng đơn `8137` có tổng `4 + 5 + 6 = 15` đơn vị và `37,40 + 47,05 + 56,10 = 140,55` USD, khớp hai giá trị trên hóa đơn. `Freight` của hóa đơn là `8,57` USD.

**Chú ý** Đơn `8137` minh họa cách đối soát trong mẫu. Khi lên báo cáo, ghi nhận phí vận chuyển một lần ở cấp hóa đơn hoặc phân bổ theo quy tắc đã xác định.

## 5. Chỉ số có thể tính cho dashboard

| Chỉ số | Công thức | Cấp tổng hợp / đơn vị |
| --- | --- | --- |
| Doanh thu bán hàng | Tổng `sales.SalesDollars` | Theo ngày bán, cửa hàng, mặt hàng hoặc nhà cung cấp · USD |
| Đơn giá bán bình quân gia quyền | Tổng `SalesDollars` chia tổng `SalesQuantity`, với tổng số lượng lớn hơn 0 | Theo mặt hàng và kỳ · USD/đơn vị hàng |
| Số lượng hàng nhận | Tổng `purchases.Quantity`, lọc theo `ReceivingDate` | Theo kỳ nhận, cửa hàng, mặt hàng hoặc nhà cung cấp · đơn vị hàng |
| Thời gian đến lần nhận cuối của đơn | Ngày `ReceivingDate` muộn nhất ghi nhận của đơn trừ `PODate` | Theo đơn mua · ngày |
| Thời gian thanh toán | `PayDate − InvoiceDate` trên từng bản ghi hóa đơn có đủ ngày | Theo hóa đơn · ngày |
| Tỷ lệ phí vận chuyển trên tiền hàng | Tổng `vendor_invoice.Freight` chia tổng `vendor_invoice.Dollars`, với mẫu số lớn hơn 0 | Cùng tập hóa đơn trong kỳ · % |
| Biến động tồn kho | `end_inventory.onHand − begin_inventory.onHand` cho các mã có hai mốc, hoặc có số tồn được xác nhận ở mốc còn thiếu | Theo `InventoryId` · đơn vị hàng |

**Chú ý** Nếu bổ sung lợi nhuận gộp, cần xác định giá vốn của hàng đã bán. Tổng giá trị hàng mua trong kỳ có thể bao gồm phần hàng còn tồn.
