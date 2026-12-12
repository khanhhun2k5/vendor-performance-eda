# Dashboard quản lý kho | Kiến trúc dữ liệu từ CSV đến Power BI

**BTL Kho dữ liệu · 13/12/2026 · Thiết kế kỹ thuật v2 · trạng thái đề xuất**

> **Quyết định đề xuất** — Chạy theo lô trên một máy Windows. Python điều phối, DuckDB xử lý SQL, DuckLake quản lý các bảng Parquet và lịch sử phiên bản. Dựng Data Warehouse theo Kimball ngay trong DuckLake. Power BI Desktop nhập các bảng báo cáo đã kiểm tra.
>
> **Câu hỏi mở đầu buổi demo** — Cuối năm còn bao nhiêu hàng, ở đâu, và có thể giải thích số đó bằng chứng từ nhập và bán hay không?

**Ba con số cần nhớ khi bảo vệ**

| Câu hỏi | Kết luận có thể kiểm tra | Hệ quả thiết kế |
|---|---|---|
| Bao nhiêu tồn cuối? | 4.885.776 đơn vị, tăng 666.501 so với đầu kỳ | Tách tồn tại một thời điểm khỏi lượng giao dịch trong kỳ |
| Bao nhiêu mã có đủ bằng chứng ở cả hai đầu kỳ? | 174.976 trong 276.389 mã. 101.413 mã còn lại thiếu ít nhất một ảnh | Công bố mức độ đầy đủ cạnh số dư, giữ cả giá trị gốc và giả định |
| Vì sao cần ghép lại hóa đơn? | Nối theo số PO cho phí đúng ở 9/126 nhà cung cấp (NCC) trong tập đối chiếu. Sau ghép đạt 126/126 | Kiểm cả phân bổ theo NCC lẫn tổng tiền toàn chuỗi |

**Đường đọc** · Người thiết kế xem [màn hình](#screens) và [quy tắc KPI](#metrics). Người làm dữ liệu xem [luồng](#flow), [mô hình](#model) và [nghiệm thu](#qa). Claude bắt đầu ở [kế hoạch thực thi](#claude).

[Sơ đồ triển khai](#deploy) · [Hợp đồng nguồn](#contract) · [Thuật toán nghiệp vụ](#rules) · [Xử lý sự cố](#ops) · [Chỉ mục ADR](#adr) · [Kiểm toán Claude](#audit)

Các sơ đồ dùng Mermaid. Mở Markdown Preview có hỗ trợ Mermaid để xem hình. Số liệu có nguồn từ dự án, các mục tiêu hiệu năng và cấu hình triển khai là đề xuất của nhóm thiết kế.

## 1. Phạm vi và điểm xuất phát

Giả định môn học cho phép công nghệ cục bộ, cần chứng minh cả Data Lakehouse và Data Warehouse, một người trình bày, ngân sách hạ tầng bổ sung bằng 0. Chưa thấy rubric quy định nền tảng hoặc thời hạn trong repo. Trước khi khóa công nghệ, đối chiếu yêu cầu giảng viên về công cụ bắt buộc.

**Đối tượng** gồm quản lý chuỗi, nhân viên mua hàng và người kiểm tra dữ liệu. “Kho” trong bộ này là tồn tại cửa hàng. Không có vị trí kệ, kho trung tâm, phiếu chuyển kho hoặc luồng ghi nhận giao dịch trực tiếp. Phạm vi là phân tích kỳ 2024. Loại khỏi bản đầu các thao tác nhập xuất, đặt hàng tự động, dự báo và báo tồn thời gian thực.

| Đã có trong dự án | Tận dụng thế nào |
|---|---|
| [Từ điển](../data/data_dictionary.md) và [hồ sơ nguồn](../reports/table/01_table_overview.csv) | 6 CSV nghiệp vụ khoảng 2 GB. 12.825.363 dòng bán, 2.372.474 dòng mua, 206.529 dòng tồn đầu, 224.489 dòng tồn cuối, 12.261 mã hàng, 5.543 hóa đơn |
| [Pipeline SQLite](../sql/README.md) và [báo cáo EDA](../reports/eda_findings.md) | Giữ nguyên staging.db → analytics.db → notebook 01–04 để kiểm chứng độc lập. Các bảng tổng hợp hiện tại thiếu chi tiết cho một số tổ hợp bộ lọc |
| [Bộ nạp DuckDB](../eda_extension/lib/load.py) và [tiến độ](CHECKLIST_EDA_400.md) | Tái dùng quy ước kiểu và số thứ tự dòng. Tiến độ thay đổi theo lần chạy. Dùng bằng chứng theo mã E và run_id trong [nhật ký](../eda_extension/progress.csv). Thư mục mở rộng chưa được Git theo dõi, cần bảo đảm bản triển khai chạy được trên máy mới |
| [Môi trường](../requirements.txt) | Chưa khai báo DuckDB trong danh sách này. Đã thử DuckLake trong môi trường tạm với DuckDB 2.0.1, xem §7. Các lớp dưới đây là thiết kế mới |

### Hình 1 · Ranh giới hệ thống và trách nhiệm

```mermaid
flowchart LR
    S["Bộ CSV 2024"] --> K["Hệ thống phân tích kho"]
    O["Người vận hành"] -->|Chọn lô và duyệt| K
    K -->|Tồn và luân chuyển| M["Quản lý chuỗi"]
    K -->|Giao hàng và chi phí| P["Mua hàng"]
    K -->|Mã lỗi và chứng từ| Q["Kiểm soát dữ liệu"]
    D["Claude và nhóm phát triển"] -.->|Đề xuất thay đổi qua review| O
```

Claude hỗ trợ phát triển ngoài luồng chạy. Khi không có kết nối mạng hoặc phiên Claude, nhóm vẫn cần mở được bản báo cáo đã nhập và tái hiện phép tính bằng công cụ đã cài.

<a id="flow"></a>

## 2. Luồng vật lý và luồng điều khiển

### Hình 2 · Từ nguồn tới báo cáo

```mermaid
flowchart TD
    A["6 CSV nghiệp vụ"] --> B["Bronze · bản gốc và manifest"]
    B --> C["Silver · chuẩn hóa và ghép chứng từ"]
    C --> D["Gold · chiều và sự kiện Kimball"]
    D --> E["Mart · bảng chuyên cho từng câu hỏi"]
    E --> F{"Kiểm tra bản phát hành"}
    R["SQLite EDA và CSV tham chiếu"] -.-> F
    F -->|Đạt| G["Thư mục CSV theo run_id"]
    F -->|Lỗi| H["Ghi lỗi và giữ bản đã duyệt"]
    G --> I["Power BI Import"]
    I --> J["Tổng quan · Tồn kho · Mua hàng · Kiểm chứng"]
    subgraph L["DuckLake · catalog cục bộ và Parquet"]
        C
        D
        E
    end
```

**Lakehouse** chịu trách nhiệm lưu bảng, quản lý giao dịch và đọc lại phiên bản cũ. **Warehouse** quy định ý nghĩa mỗi dòng, khóa, lịch và phép cộng hợp lệ. Hai lớp dùng chung dữ liệu vật lý. **Mart** là bảng phục vụ một nhóm câu hỏi, giúp Power BI tránh nạp toàn bộ giao dịch. Python chạy tuần tự các bước và ghi nhật ký, không cần dịch vụ API cho mô hình Import.

| Bước | Đầu vào → đầu ra | Quy tắc vận hành |
|---|---|---|
| Bronze | `data/raw/` → danh sách tệp, SHA-256, số dòng, tiêu đề, thời điểm nhận | Giữ nguyên byte gốc, lưu riêng mỗi bộ nguồn thay đổi. Chỉ nhận sáu tên trong §3. `vendor_sales_summary.csv` chỉ dùng đối chiếu. Bỏ qua `inventory.db` |
| Silver | CSV → bảng cùng tên trong `silver`, thêm `map_invoice_po` | Đọc kiểu tường minh, ngày DATE, lượng số nguyên, tiền USD DECIMAL(18,2) sau kiểm tra độ chính xác, giữ giá đơn vị đủ chữ số. Lưu hash tệp và số bản ghi. Ghi lý do với dòng lỗi |
| Gold | Silver → `dw.dim_*`, `dw.fact_*` | Nạp chiều trước, kiểm khóa rồi tạo sự kiện. Dựng lại toàn kỳ cho dữ liệu tĩnh. Mỗi lần chỉ một tiến trình ghi |
| Phát hành | `bi.*` → `exports/<run_id>/` | Xuất vào thư mục tạm, kiểm lại số dòng và tổng sau xuất. Ghi manifest kèm phiên bản DuckLake, mã nguồn và kết quả kiểm tra. Chỉ công bố thư mục đủ bộ |
| Tiêu thụ | Thư mục đã duyệt → Power BI Desktop | Dùng một tham số đường dẫn cho toàn bộ Power Query. CSV UTF-8, ngày ISO, tiền dùng dấu chấm thập phân, khai báo kiểu và locale. Refresh toàn bộ rồi kiểm thẻ tổng trước khi lưu PBIX |

Cách chia lớp dựa trên [kiến trúc Medallion](https://learn.microsoft.com/en-us/azure/databricks/lakehouse/medallion). Ở đây Bronze chỉ là kho tệp bất biến kèm manifest, tức bảng kê định danh tệp. Phạm vi giao dịch DuckLake bắt đầu từ Silver. Bản sao CSV xuất ra ngoài catalog cần cơ chế phát hành riêng.

<a id="deploy"></a>

### Hình 3 · Triển khai trên một máy

```mermaid
flowchart TB
    subgraph W["Windows · máy xây dựng"]
        P["Python runner · khóa một writer"] --> D["DuckDB và extension DuckLake"]
        R["Bronze chỉ đọc"] --> D
        D <--> C[("Catalog DuckLake")]
        D <--> F[("Dữ liệu Parquet")]
        D --> T["Vùng tạm cho sort và join"]
        P --> A["Nhật ký lô ngoài giao dịch"]
        D --> E["Thư mục ứng viên theo run_id"]
    end
    E --> V{"Đã kiểm tra và duyệt?"}
    V -->|Có| B["Power BI Desktop · Import"]
    V -->|Không| X["Cách ly và giữ bản trước"]
    B --> U["PBIX đã duyệt cho buổi demo"]
```

**Ranh giới ghi.** Người vận hành nạp tệp và kích hoạt runner. Runner có quyền ghi catalog, vùng dữ liệu, thư mục ứng viên và nhật ký. Người kiểm duyệt chuyển phiên bản sang trạng thái dùng được. Power Query chỉ đọc thư mục của một bản được chọn. Không sửa Parquet trực tiếp hoặc dùng glob quét toàn bộ thư mục của DuckLake, vì có thể đọc cả tệp thuộc phiên bản cũ. [Cấu hình DuckLake](https://ducklake.select/docs/stable/duckdb/introduction).

### Hình 4 · DAG phụ thuộc của một batch

```mermaid
flowchart TD
    A["Xác minh tệp và schema"] --> B["Lập manifest"]
    B --> S["Chuẩn hóa bán"]
    B --> R["Chuẩn hóa nhận"]
    B --> I["Ảnh đầu và cuối"]
    B --> V["Danh mục và hóa đơn"]
    R --> P["Gom PO"]
    P --> M["Ghép hóa đơn"]
    V --> M
    S --> K["Hợp khóa và dựng chiều"]
    I --> K
    R --> K
    V --> K
    K --> F["Fact bán, nhận và tồn"]
    K --> O["Fact PO"]
    M --> O
    F --> Y["Số dư năm và luồng tháng"]
    O --> Z["Phân tích NCC"]
    Y --> Q{"Kiểm tra liên bảng"}
    Z --> Q
    Q -->|Đạt| E["Đóng phiên bản và xuất"]
    Q -->|Lỗi| H["Dừng và ghi bằng chứng"]
```

DAG là đồ thị phụ thuộc không chu trình. Các nhánh biểu thị điều kiện đủ để bước sau chạy. Bản đầu chạy tuần tự, để DuckDB tự phân luồng trong từng truy vấn. Nhật ký lỗi nằm ngoài giao dịch dữ liệu để có thể điều tra sau rollback.

<a id="contract"></a>

### 2.1. Hợp đồng nguồn và thay đổi schema

| Nguồn | Định danh và trường bắt buộc | Bất thường cần xử lý |
|---|---|---|
| sales | Tệp + số bản ghi, SalesDate, InventoryId, Store, Brand, VendorNo, SalesQuantity, SalesDollars | Giữ dòng giống nhau nếu chưa có khóa chứng từ xác nhận trùng. Đổi tên VendorNo sau khi lưu giá trị gốc |
| purchases | Tệp + số bản ghi, PONumber, PODate, ReceivingDate, InventoryId, Store, Brand, VendorNumber, Quantity, Dollars | Đơn chia nhiều đợt hợp lệ. Kiểm NCC và ngày đặt phụ thuộc duy nhất vào PO |
| begin_inventory, end_inventory | InventoryId duy nhất trong từng ảnh, Store, Brand, startDate hoặc endDate, onHand, Price | City trống không được làm mất dòng. Phân biệt không có bản ghi và bản ghi thiếu lượng |
| purchase_prices | Brand duy nhất, Classification, VendorNumber, Price, PurchasePrice | Volume phi số giữ chuỗi gốc và cờ lỗi, không ép thành 0 |
| vendor_invoice | Tệp + số bản ghi, PONumber gốc, VendorNumber, PODate, InvoiceDate, PayDate, Quantity, Dollars, Freight | Approval trống không suy ra từ chối. PONumber gốc chỉ là thuộc tính đối chiếu |

**Kiểm tra đầu vào.** Đối chiếu toàn bộ tên cột với [schema nguồn](../sql/staging/00_schema.sql), mã hóa và quy ước dấu thập phân trước khi nạp. Bổ sung cột tùy chọn thì giữ ở Bronze, ghi cảnh báo và chỉ đưa xuống Silver khi đã cập nhật hợp đồng. Thiếu cột bắt buộc, đổi nghĩa đơn vị, đổi khóa hoặc mất độ chính xác thì dừng lô. Không âm thầm đổi tên theo vị trí. Ghi số phiên bản hợp đồng và phép chuyển đổi tương ứng. [Các phép đổi schema DuckLake](https://ducklake.select/docs/stable/duckdb/usage/schema_evolution).

**Đường đi của dòng lỗi.** Ghi `run_id, source_hash, record_no, column_name, raw_value, rule_id, severity` trong vùng hạn chế truy cập. Nếu CSV hỏng cấu trúc đến mức không xác định ranh giới bản ghi, cách ly toàn tệp. Với tệp đọc được, đối chiếu số dòng nguồn bằng số dòng hợp lệ cộng số dòng bị loại duy nhất. Một dòng có thể vi phạm nhiều luật. Bất kỳ dòng tài chính bị loại nào cũng chặn phát hành.

**Chạy lại và phục hồi.** Nhận diện lô bằng hash của danh sách sáu tệp đã sắp theo tên, phiên bản hợp đồng, mã biến đổi, môi trường và cấu hình. Mỗi lần thử có run_id riêng. Hash tệp kiểm chứng chỉ ảnh hưởng kết quả kiểm chứng. Lô đã thành công thì dùng lại, lô lỗi dựng lại ở vùng riêng. Ghi từng bước, thời gian, số dòng vào/ra, dòng loại, trạng thái và mã phiên bản. Nếu lỗi, giữ nguyên tham số BI và bản PBIX đã duyệt. Khôi phục bằng cách chọn thư mục cũ rồi refresh. Giữ catalog cùng các tệp dữ liệu trong thời gian demo. Phiên bản lưu trữ DuckLake khác với ngày chụp tồn nghiệp vụ.

<a id="model"></a>

## 3. Thiết kế Data Warehouse

**Grain** là ý nghĩa của đúng một dòng. Mỗi dòng trong bảng sau là một quy trình với grain riêng. Dùng chiều chung để người xem lọc nhất quán.

| Bảng đích | Grain và nguồn | Khóa chiều và số đo |
|---|---|---|
| `fact_sales` | Một bản ghi của `sales.csv`, không suy ra số hóa đơn bán | SalesDate, Store, Brand, VendorNo → VendorNumber, InventoryId. SalesQuantity, SalesDollars, ExciseTax |
| `fact_receipt` | Một bản ghi của `purchases.csv`, giữ mọi lần giao | ReceivingDate, PODate, Store, Brand, VendorNumber, InventoryId, PONumber. Quantity, Dollars |
| `fact_stock_snapshot` | Một InventoryId × mốc quan sát, ghép dọc `begin_inventory.csv` và `end_inventory.csv` | Ngày, loại đầu/cuối, Store, Brand. onHand, Price, onHand × Price |
| `fact_po` | Một đơn mua (PO) tổng hợp từ purchases, cập nhật các mốc từ `vendor_invoice.csv` sau ghép | PONumber, VendorNumber, ngày đặt, nhận đầu/cuối, hóa đơn, trả tiền. Freight, lead_days, pay_days, match_type |
| `dim_product` | Một Brand từ `purchase_prices.csv` | Tên, dung tích, nhóm, giá danh mục. Brand là mã sản phẩm trong nguồn này |

- **Khóa.** Dùng khóa số ổn định cho chiều, giữ mã nguồn để truy vết. Bán và nhận dùng cặp hash tệp + số bản ghi làm định danh nguồn. Không xóa dòng chỉ vì trùng ngày, hàng hoặc PO. Kiểm một PO thuộc một NCC và một ngày đặt trước khi tổng hợp.
- **Chiều chung.** `dim_store` lấy hợp hai ảnh theo Store, điền City còn thiếu từ mốc kia khi duy nhất. `dim_vendor` hợp mã danh mục và giao dịch, chuẩn hóa khoảng trắng, giữ bảng tên thay thế. `dim_date` liên tục từ 01/01/2023 đến 31/12/2025 để giữ đơn đặt cuối 2023 và thanh toán đầu 2025. Dùng lịch theo vai trò cho ngày đặt và ngày nhận.
- **Lịch sử.** Bản đầu cập nhật thuộc tính mô tả theo Type 1 (ghi đè khi sửa). Giữ giá thực tế trên từng sự kiện. Chỉ mở lịch sử Type 2 khi có ngày hiệu lực đáng tin. Khóa thiếu đưa vào nhóm “Chưa xác định” và báo lỗi để rà soát trước phát hành.
- **NCC.** 91 mã hàng có NCC giao dịch khác danh mục. Dùng NCC trên từng giao dịch. Tồn kho thiếu thông tin lô theo NCC nên không có quan hệ NCC → tồn. Kiểm tra cục bộ cho thấy 132 mã trong `dim_vendor` SQLite và 129 dòng trong `mart_vendor`. Nhãn phải nêu rõ phạm vi đếm.
- **Chống nhân bản.** Không nối trực tiếp hai bảng sự kiện theo Brand. Tổng hợp từng nguồn về cùng grain trước khi kết hợp. Một PO có thể phục vụ nhiều cửa hàng, phí chỉ cộng một lần trên PO.

### 3.1. Ma trận quy trình và chiều dùng chung

Theo [Kimball Bus Matrix](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/enterprise-data-warehouse-bus-matrix/), đọc theo hàng để chọn grain, theo cột để xác định những quy trình có thể đối chiếu. Dấu — nghĩa là không có quan hệ trực tiếp ở grain đó.

| Quy trình | Loại fact | Vai trò ngày | Store | Product | Vendor | PO | InventoryId |
|---|---|---|---|---|---|---|---|
| Bán | Giao dịch | Bán | ✓ | ✓ | Thực bán | — | ✓ |
| Nhận | Giao dịch | Nhận, đặt | ✓ | ✓ | Thực mua | ✓ | ✓ |
| Tồn | Ảnh định kỳ thưa | Đầu, cuối | ✓ | ✓ | — | — | ✓ |
| Hoàn tất đơn | Ảnh tích lũy | Đặt, nhận đầu/cuối, hóa đơn, trả | — | — | Thực mua | ✓ | — |

PO là mã chứng từ giữ trực tiếp trong fact (degenerate dimension). Với dữ liệu tĩnh, dựng toàn bộ các mốc một lần. Khi có dữ liệu từng đợt, cập nhật lại cùng dòng PO. Ngày nhận cuối chỉ là đại diện cho nhận đủ trong bộ này. Khi chạy thực tế phải có lượng đặt hoặc trạng thái đóng đơn để xác nhận.

### Hình 5 · Quan hệ logic của kho chiều

```mermaid
erDiagram
    DIM_STORE ||--o{ FACT_SALES : store_key
    DIM_STORE ||--o{ FACT_RECEIPT : store_key
    DIM_STORE ||--o{ FACT_STOCK_SNAPSHOT : store_key
    DIM_PRODUCT ||--o{ FACT_SALES : product_key
    DIM_PRODUCT ||--o{ FACT_RECEIPT : product_key
    DIM_PRODUCT ||--o{ FACT_STOCK_SNAPSHOT : product_key
    DIM_VENDOR ||--o{ FACT_SALES : vendor_key
    DIM_VENDOR ||--o{ FACT_RECEIPT : vendor_key
    DIM_VENDOR ||--o{ FACT_PO : vendor_key
    DIM_DATE ||--o{ FACT_SALES : sold
    DIM_DATE ||--o{ FACT_RECEIPT : received
    DIM_DATE ||--o{ FACT_STOCK_SNAPSHOT : observed
    DIM_DATE ||--o{ FACT_PO : ordered
```

Hình chỉ vẽ vai trò ngày chính để tránh chồng đường. Các vai trò còn lại dùng cùng bảng lịch trong DW. PK là khóa chính logic, FK là khóa tham chiếu logic. [DuckLake chưa cưỡng chế PK, UNIQUE và FK](https://ducklake.select/docs/stable/duckdb/unsupported_features). Runner phải kiểm bằng truy vấn và chặn lô lỗi.

| Cấu trúc vật lý đề xuất | Cách sinh và bất biến |
|---|---|
| dim_date.date_key INTEGER | YYYYMMDD, thêm năm, quý, tháng, ngày cuối tháng, cờ kỳ 2024. Ngày sự kiện chưa xảy ra để trống, phân biệt với ngày sai |
| dim_store, dim_product, dim_vendor | Khóa BIGINT cấp một lần theo bảng ánh xạ mã nguồn → khóa. Giữ ánh xạ giữa các lần dựng. Dự trữ 0 cho mã chưa biết. Không dùng số thứ tự xếp lại trên từng lô |
| Fact dòng | source_hash, record_no, run_id, date_key và các FK, lượng BIGINT, tiền tính bằng cent BIGINT hoặc DECIMAL tương đương. Tạo mã dòng trước khi lọc hoặc sắp xếp |
| Fact ảnh | Khóa logic gồm InventoryId, snapshot_date_key, snapshot_type. Cờ thiếu ảnh đặt ở bảng đối soát. Không tạo quan sát giả trong fact |
| Fact đơn | PONumber duy nhất trong bộ 2024. Nếu thêm năm hoặc hệ thống, xác minh phạm vi tái sử dụng số trước khi chọn khóa ghép |
| Bảng kiểm khóa | Đếm nhóm trùng, anti-join tìm FK mồ côi, đếm khóa 0 và so số dòng trước/sau nối chiều. Cả bốn phải giải thích được trước duyệt |

**Khi chuyển sang SCD Type 2.** Mỗi phiên bản thuộc tính có khóa riêng, khoảng hiệu lực nửa mở [valid_from, valid_to). Kiểm không chồng lấn và một phiên bản đang hiệu lực trên mỗi mã. Tra khóa theo ngày nghiệp vụ của fact. Nếu chứng từ đến muộn, xác định khoảng bị ảnh hưởng, tra lại khóa và dựng lại mart liên quan. Hai ảnh tồn không đủ để suy ra ngày đổi nhà cung cấp của sản phẩm.

<a id="rules"></a>

### 3.2. Số dư và phép nối an toàn



**Cân đối tồn.** Lập tập khóa từ hợp InventoryId của tồn đầu, tồn cuối, mua và bán. Kiểm tra mỗi mã ánh xạ duy nhất tới Store × Brand. Tổng hợp bốn nguồn riêng rồi nối vào tập khóa. Giữ cờ hiện diện từng nguồn. Với bộ 2024 đã đối chiếu, quy ước thiếu dòng ảnh là 0 khi cân đối, giữ nguyên dữ liệu quan sát trong fact. Có 20.347 mã chỉ xuất hiện trong giao dịch. Nếu chỉ nối hai ảnh sẽ mất nhóm này.

**Tách khóa kiểm toán và khóa hiển thị.** Truy vấn chỉ đọc trên `mart_stock_flow` cho thấy 276.389 InventoryId tương ứng **274.649 cặp Store × Brand**. Có 1.704 cặp ở cửa hàng 46 và 36 cặp ở cửa hàng 81 mang nhiều InventoryId. Ví dụ `46_TYWARDREATH_58` và `46__58` cùng chỉ cửa hàng 46, mã 58. Giữ từng ID gốc khi kiểm toán, sau đó cộng riêng từng thành phần về Store × Brand cho giao diện. Không nối các dòng ID gốc với tổng tháng vì sẽ lặp số. Tính cờ rà soát sau khi gộp, giữ số ID lệch từ bước trước.

### Hình 6 · Từ bốn nguồn về một số dư

```mermaid
flowchart TD
    B["Ảnh đầu"] --> K["Hợp khóa InventoryId"]
    E["Ảnh cuối"] --> K
    R["Nhận theo mã"] --> K
    S["Bán theo mã"] --> K
    K --> C{"Có đủ hai ảnh?"}
    C -->|174.976| A["Cân bằng số quan sát"]
    C -->|101.413| D["Giả định ảnh thiếu bằng 0 và giữ cờ"]
    A --> G["Kiểm độ lệch từng ID"]
    D --> G
    G --> H["Gộp thành 274.649 cặp Store và Brand"]
    H --> T["Thẻ năm và bảng rà soát"]
```

**Điều kiện biên.** Tính cả giao dịch 01/01 và 31/12. [E253–255](../eda_extension/evidence/13/E253_E255_conventions.csv) cho thấy loại ngày đầu làm lệch 25.178 mã đủ ảnh, loại ngày cuối làm lệch 59.602 mã. [E260](../eda_extension/evidence/13/E260_balance_conclusion.md) phân biệt 81.066 mã thiếu một ảnh và 20.347 mã thiếu cả hai qua các kiểm tra liên quan. Cân được phương trình chỉ chứng minh nhất quán nội bộ. Dữ liệu thiếu sự kiện hao hụt và chuyển kho để kết luận về vận hành thực.

**Tách phép tổng hợp (multipass SQL).** [E079](../eda_extension/evidence/04/E079_join_explosion.csv) ước tính nối trực tiếp từng dòng bán và mua theo InventoryId sinh 287.908.822 dòng. Theo [Kimball](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/multipass-sql/), gom mỗi nguồn riêng theo tháng × Store × Brand rồi nối trên khóa chung. Một cách tương đương cho lượng là xếp dọc hai luồng có cột nhận và bán riêng, sau đó nhóm một lần. Đối chiếu tổng từng cột với nguồn trước khi tính tỷ lệ.

**Mart số dư tháng tùy chọn.** Lấy 274.649 cặp hợp lệ nhân 12 tháng thành 3.295.788 dòng. Nối trái các phát sinh tháng, số dư tháng trước chuyển sang tháng sau kể cả khi không phát sinh. Tính lũy kế theo Store × Brand, sắp theo tháng, từ dòng đầu tới dòng hiện tại. Giữ cờ tháng có ngày trống và giả định đầu kỳ. So tháng 12 với tồn cuối cho từng cặp. Nếu có số âm, đưa vào danh sách điều tra, không chặn dưới bằng 0. Xuất bảng thưa cho biểu đồ phát sinh, chỉ dùng bảng dày khi cần xem số dư.

### 3.3. Ghép đơn mua và hóa đơn bằng tối ưu tổ hợp

[SQL SQLite](../sql/build/03_purchase_marts.sql) dùng hai lượt ghép cặp gần nhau. Thiết kế mới dùng [E167–E175](../eda_extension/groups/g09.py) để có thể kiểm tra nghiệm duy nhất. Trên bộ hiện tại, so trực tiếp theo cặp số PO hóa đơn → PO mua giữa [E175](../eda_extension/evidence/09/E175_invoice_map.csv) và map_invoice_po cho **0 khác biệt trên 5.543 cặp**. Lý do đổi thuật toán là phát hiện tranh chấp khi dữ liệu thay đổi.

### Hình 7 · Quy trình ghép một-một

```mermaid
flowchart TD
    A["Gom 2.372.474 dòng nhận thành 5.543 PO"] --> C["Sinh cạnh theo NCC, lượng và cent"]
    B["5.543 hóa đơn"] --> C
    C --> D["7.333 cạnh ứng viên"]
    D --> E["5.264 thành phần liên thông"]
    E --> F["Tối đa số cặp rồi tối thiểu tổng lệch ngày"]
    F --> G{"Ghép đủ và nghiệm duy nhất?"}
    G -->|Không| H["Cách ly cụm kèm danh sách cạnh"]
    G -->|Có| I["Lưu ánh xạ và lý do"]
    I --> J["Kiểm cước theo PO và NCC"]
```

1. Gom lượng và cent của từng PO. Tạo đồ thị hai phía, một bên hóa đơn, một bên PO. Chỉ tạo cạnh nếu cùng VendorNumber, lượng và tổng cent. Không ép khớp số PO hoặc loại ứng viên theo ngưỡng ngày trước khi giải.
2. Có 407 hóa đơn có nhiều ứng viên. Chọn gần nhất riêng lẻ tạo [tranh chấp ở PO 12806 và 13123](../eda_extension/evidence/09/E172_po_conflicts.csv). Giải từng cụm độc lập, tối đa số cặp hợp lệ trước rồi tối thiểu tổng trị tuyệt đối chênh ngày đặt. Xem [bài toán gán tuyến tính của SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linear_sum_assignment.html). Nếu dùng nút giả cho trường hợp thiếu cặp, phạt bỏ cặp cao hơn tổng chi phí ngày khả dĩ trong cụm và cấm cạnh sai khóa.
3. Cấm lần lượt từng cạnh đã chọn rồi giải lại. Nếu cùng số cặp và cùng chi phí thì đánh dấu đa nghiệm. Lưu số ứng viên, cụm, ngày lệch có dấu, số PO gốc, số PO thực ghép, phiên bản luật. [E174](../eda_extension/evidence/09/E174_ambiguous_clusters.csv) không ghi nhận cụm đa nghiệm. Kết quả là duy nhất theo tiêu chí đã chọn, chưa phải xác nhận từ hệ thống phát hành hóa đơn.
4. Dùng InvoiceDate và PayDate từ hóa đơn đã ghép. Tính lead time từ PODate của dòng mua đến lần nhận cuối. [E180](../eda_extension/evidence/09/E180_freight_vendor_compare.csv) kiểm trong sai số 0,01 USD trên từng NCC. Cước theo NCC gốc hóa đơn đã đúng 126/126, nối thẳng số PO làm giảm còn 9/126, ánh xạ khôi phục 126/126. Tổng đúng toàn chuỗi vẫn có thể che giấu sai người nhận phí.

**Nếu cần giá nhập gồm cước.** Giữ Freight ở cấp PO. Tạo bảng phân bổ riêng theo dòng nhận, dùng trọng số tiền mua. Với cước F cent và trọng số w, lấy phần nguyên của F × w / tổng w rồi chia cent dư theo phần dư giảm dần, phá hòa bằng mã dòng ổn định. Ví dụ 100 cent chia đều ba dòng thành 34, 33, 33. Tổng trọng số bằng 0 hoặc chưa ghép đưa vào sổ chưa phân bổ. Kiểm tổng phân bổ cộng sổ treo bằng tổng cước từng PO. Không cộng cước gốc và cước phân bổ trên cùng chỉ số. Quy tắc dựa trên [E186–E190](../eda_extension/groups/g10.py).

<a id="screens"></a>

## 4. Bản thiết kế dashboard

**Bố cục đề xuất cho trang đầu · 16:9**

```text
TỔNG QUAN KHO 2024                  Cửa hàng ▾   Nhóm hàng ▾   Đặt lại
Tồn đầu (SL)      Nhận (SL)         Bán (SL)         Tồn cuối (SL)
4.219.275         +33.584.377       −32.917.876      4.885.776
┌───────────────────────────────────┬────────────────────────────────┐
│ Nhận và bán theo tháng            │ Cửa hàng có tồn cuối cao nhất  │
│ Cột ghép, cùng đơn vị số lượng    │ Thanh ngang, chọn để lọc       │
├───────────────────────────────────┴────────────────────────────────┤
│ Mã hàng · Tên · Tồn đầu · Nhận · Bán · Tồn cuối · Chênh lệch     │
└────────────────────────────────────────────────────────────────────┘
Kỳ dữ liệu · Phiên bản · Cảnh báo ngày thiếu · Mở trang kiểm chứng
```

| Trang và quyết định | Thành phần và tương tác | Dữ liệu Power BI cần nhập |
|---|---|---|
| 01 · Tổng quan — hàng tăng ở đâu? | Bốn thẻ theo phép cân đối, cột tháng, xếp hạng cửa hàng. Chọn cửa hàng lọc cả trang. Chọn tháng chỉ tô sáng dòng nhập/bán, giữ các thẻ cả năm | `bi.stock_year` một dòng/năm × Store × Brand và `bi.flow_month` một dòng/tháng × Store × Brand |
| 02 · Tồn kho — nên kiểm tra mặt hàng nào? | Lọc Store, nhóm, Brand. Bảng ưu tiên tồn cuối lớn, cờ bán/nhận thấp, giá trị bán lẻ. Drill-through (mở chi tiết) sang lịch sử nhập/bán tháng của mã đã chọn | Hai mart trên. Giữ Store và Brand khi chuyển trang. Hiện cờ thiếu ảnh và phân biệt “không có bản ghi” với số 0 quan sát |
| 03 · Mua hàng — NCC nào giao lâu? | Lọc NCC và tháng đặt. Số PO, trung vị và P90 số ngày nhận đủ, phí vận chuyển, danh sách PO và loại ghép. Bấm NCC xem PO chậm nhất. Không áp bộ lọc cửa hàng hay Brand | `bi.po` một dòng/PO, có ngày đặt gốc, ngày nhận cuối, ngày chứng từ và cờ ghép. Thêm số cửa hàng và số ngày nhận bằng `COUNT(DISTINCT Store)` và `COUNT(DISTINCT ReceivingDate)` theo PO từ `fact_receipt`. Mặc định toàn bộ PO có nhận trong 2024 |
| 04 · Kiểm chứng — số nào cần thận trọng? | Số mã lệch tồn, số hóa đơn ghép lại, lịch ngày trống, trạng thái kiểm tra. Mở bảng ngoại lệ có mã nguồn, mức độ và lý do | `bi.checks` một dòng/phép kiểm/lô, `bi.calendar` một dòng/ngày 2024, `bi.exceptions` một dòng/vấn đề/khóa nguồn |

**Hợp đồng lọc.** Xuất kèm chiều Store, Product, Vendor, Month và ngày đặt. Quan hệ 1 → nhiều, lọc một chiều từ chiều tới mart. Store và Product nối cả stock_year và flow_month. Month chỉ nối flow_month. Vendor và ngày đặt chỉ nối po. Trang kiểm chứng độc lập với các bộ lọc nghiệp vụ. Không nối mart trực tiếp với nhau. [Hướng dẫn mô hình sao của Microsoft](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema).

**Quy ước giao diện.** Nhập dùng xanh lam, bán dùng cam, sai lệch dùng ký hiệu cảnh báo kèm chữ. Cố định đơn vị ngay trên thẻ. Hiển thị “—” kèm lý do khi thiếu dữ liệu. Nếu không có kết quả lọc, cho phép đặt lại. Ghi riêng kỳ nghiệp vụ và thời điểm dựng báo cáo. Ngày thiếu dữ liệu không được vẽ thành số bán bằng 0.

### Hình 8 · Mô hình ngữ nghĩa Power BI

```mermaid
flowchart TD
    S["Store"] --> Y["stock_year"]
    P["Product"] --> Y
    S --> F["flow_month"]
    P --> F
    M["Month"] --> F
    V["Vendor"] --> O["po"]
    D["OrderDate"] --> O
    L["Lô đã chọn"] -.-> Q["checks và exceptions"]
    L -.-> C["calendar"]
```

Các mũi tên liền biểu thị quan hệ 1 → nhiều. Đường chấm biểu thị chọn thư mục nguồn khi refresh. Nếu cần lọc ngày đặt và ngày nhận cuối đồng thời, tạo hai bản lịch theo vai trò với quan hệ hoạt động riêng theo [khuyến nghị của Microsoft](https://learn.microsoft.com/en-us/power-bi/guidance/relationships-active-inactive). Chỉ công khai trường lọc từ bảng chiều, ẩn khóa kỹ thuật và trường số dễ cộng nhầm.

| Mart | Các cột tối thiểu ngoài khóa | Kiểm thử tại nơi tiêu thụ |
|---|---|---|
| stock_year | begin_qty, received_qty, sold_qty, end_qty, begin_retail_cents, end_retail_cents, inventory_id_count, begin_present_count, end_present_count, both_present_count, bad_id_count, review_flag | 274.649 dòng. Đếm cặp cần rà soát bằng tổng cờ 0/1, không áp ngưỡng trên grand total |
| flow_month | month_key, received_qty, sold_qty, sales_cents, purchase_cents, coverage_flag | Không trùng Store × Brand × tháng. Tổng nhập và bán năm bằng stock_year |
| po | po_number, order_date, last_receipt_date, vendor_key, lead_days, pay_days, freight_cents, store_count, receipt_day_count, match_type | Một PO một dòng, các thẻ thống kê chỉ xét ngày hợp lệ |
| checks, calendar, exceptions | rule_id, observed, expected, status hoặc date_key và cờ phủ lịch hoặc mã bản ghi và lý do lỗi theo từng bảng | Không trộn các lô. Phiên bản hiển thị lấy từ manifest đã nhập |

**Quy tắc cho người viết measure** (phép tính trong mô hình BI). Dùng tổng lượng theo bộ lọc hiện tại trước khi chia. Ở trang 02 dùng lượng cả năm từ stock_year để xét cờ. Ở biểu đồ theo tháng dùng flow_month. Bộ lọc Month không được làm người dùng hiểu thẻ tồn là số cuối tháng đã chọn. Tắt tương tác không hợp lệ và ghi “Cả năm 2024” trên thẻ. Đối với tiền, cộng cent rồi mới đổi sang USD. Ẩn tổng cộng của cột đơn giá, tỷ lệ từng dòng và số ngày.

<a id="metrics"></a>

## 5. Từ điển KPI dùng chung

| Tên hiển thị | Phép tính trong ngữ cảnh lọc | Giới hạn |
|---|---|---|
| Tồn đầu / cuối | Tổng onHand tại đúng mốc 01/01 đầu ngày hoặc 31/12 cuối ngày | Cộng qua cửa hàng và hàng hóa, không cộng hai thời điểm |
| Chênh lệch kiểm kê | Đầu + nhận − bán − cuối, kiểm theo từng InventoryId | Đếm mã có chênh lệch khác 0 và cộng trị tuyệt đối để tránh bù trừ |
| Giá trị tồn bán lẻ | Tổng onHand × Price từng dòng ảnh tại mốc chọn | Không dùng giá danh mục hiện tại hoặc gắn nhãn giá vốn |
| Doanh thu / tiền nhận hàng | Tổng SalesDollars theo SalesDate / tổng Dollars theo ReceivingDate, hiển thị thành hai chỉ số riêng trong chi tiết tháng | Chênh lệch doanh thu và tiền mua trong EDA chưa xét biến động tồn nên không gọi là lợi nhuận gộp kế toán |
| Tỷ lệ bán trên nhận | Tổng lượng bán chia tổng lượng nhận cùng phạm vi. Mẫu 0 trả trống | Có thể vượt 100% do tồn đầu. Không lấy trung bình các tỷ lệ dòng |
| Cần rà soát | Đề xuất cho từng Store × Brand có tồn cuối > 0, nhận > 0, bán/nhận < 50% | Tách riêng có tồn nhưng không nhận. Ngưỡng gợi ý, khác cấp NCC × Brand của [phân tích cũ](../sql/queries/slow_moving_brands.sql) |
| Thời gian giao / trả tiền | Ngày nhận cuối − ngày đặt / ngày trả − ngày hóa đơn, tính riêng từng PO | Tính phân vị trên PO hợp lệ, kèm số PO. Chưa có ngày hẹn nên không kết luận trễ hạn |
| Phí vận chuyển | Tổng Freight trên PO ghép thành công | Không lặp phí theo số lần nhận |

**Nếu cần đường tồn cuối tháng**, tính tồn đầu năm + lũy kế nhận − lũy kế bán đến cuối tháng trên từng mã. Gắn nhãn “ước tính từ giao dịch”, báo kỳ có ngày thiếu và kiểm mốc tháng 12. Chỉ có hai ảnh quan sát thật. Chưa đủ căn cứ tính số ngày hết hàng thực tế hay lượng đặt hàng tối ưu.

<a id="qa"></a>

## 6. Nghiệm thu và kịch bản bảo vệ

Các mốc dưới đây chỉ áp dụng cho bộ nguồn 2024 đang khảo sát. Khi thay dữ liệu, ghi chênh lệch và kiểm nguyên nhân trước khi cập nhật mốc.

| Kiểm tra | Kết quả kỳ vọng | Khi sai |
|---|---|---|
| Đếm dòng, khóa, đối chiếu tiền | Đúng số dòng §1, khóa chiều duy nhất, không mất giao dịch. Doanh thu 452.062.952,02 USD, tiền nhận 321.900.765,53 USD, phí 1.640.474,69 USD | Chặn xuất nếu lệch sau quy đổi cent. So từng nguồn, tháng và NCC |
| Cân đối toàn chuỗi | 4.219.275 + 33.584.377 − 32.917.876 = 4.885.776. 174.976 mã đủ ảnh và 101.413 mã áp giả định ảnh thiếu bằng 0. Tổng trị tuyệt đối chênh lệch bằng 0 | Chặn xuất, liệt kê mã sai và bốn thành phần |
| Giá trị tồn | Đầu 68.053.780,17 USD, cuối 79.704.851,13 USD | Kiểm giá theo từng mốc và bản ghi bị nhân |
| PO và hóa đơn | 5.543 cặp duy nhất, 1.336 ghép lại theo baseline SQLite. Không còn cặp mơ hồ trước khi duyệt | Chặn xuất nếu còn mơ hồ, thất lạc hoặc nhân phí. Điều tra nếu cách ghép khác baseline |
| Lịch 366 ngày | Thiếu bán 27/03 và 24/11, thiếu nhận 27/03 và 25/12 | Cảnh báo trên báo cáo. Kiểm tra riêng nếu phát sinh ngày thiếu mới |
| Bộ lọc và chạy lại | Cùng lô cho cùng tổng và số dòng. Lọc tháng không đổi tồn quan sát. Lỗi giữa chừng không đổi bản BI đã duyệt | Dừng phát hành nếu kiểm thử thất bại |

**Đọc số lượng ảnh sau khi gộp.** Với từng cặp Store × Brand, số mã thiếu ảnh đầu bằng inventory_id_count trừ begin_present_count. Tương tự cho ảnh cuối. Số mã thiếu ít nhất một ảnh bằng inventory_id_count trừ both_present_count. Một dòng có onHand bằng 0 vẫn được đếm là ảnh hiện diện. Đếm các cờ trên từng ID trước khi cộng về cấp cặp.

### Hình 9 · Vì sao chọn đúng phép nối quan trọng?

```mermaid
flowchart LR
    A["126 NCC có mốc phí"] --> B["Theo NCC gốc"]
    A --> C["Theo số PO chưa sửa"]
    A --> D["Theo ánh xạ tối ưu"]
    B --> E["126 khớp"]
    C --> F["9 khớp, 117 lệch"]
    D --> G["126 khớp"]
    style F fill:#ffe6df,stroke:#ab351c,color:#542114
    style G fill:#daf3e5,stroke:#14734a,color:#10422f
```

**Demo 5 phút.** Mở tổng quan, giải thích tồn tăng 666.501 đơn vị. Lọc cửa hàng 10, mã hàng 1003. Bản ghi `10_HORNSEY_1003` có đầu 0 theo quy ước, nhận 227, bán 154, cuối 73. Sau đó chọn PO 10417, chỉ ra 12 cửa hàng, 4 ngày nhận và thời gian nhận đủ 7 ngày. Mở trang kiểm chứng để giải thích ngày trống. Kết thúc bằng việc đọc cùng bảng thử nghiệm ở hai phiên bản DuckLake.

**Căn cứ kiểm tra** gồm [KPI xuất sẵn](../reports/table/04_kpi_overview.csv), [kiểm tra liên bảng](../reports/table/01_consistency_checks.csv), [phạm vi ngày](../reports/table/01_date_profile.csv), [hồ sơ PO](../eda_extension/evidence/08/E141_po_profile.csv) và bảng `mart_stock_flow`, `dq_calendar` trong analytics.db tại máy khảo sát.

### Hai biểu đồ định lượng cho phần bảo vệ

**A · Mức độ đầy đủ của ảnh tồn.** Mẫu số là 276.389 mã thô. Hai phần nhỏ thể hiện các trường hợp cần giả định khi đối chiếu. Nguồn [E260](../eda_extension/evidence/13/E260_balance_conclusion.md) và [kiểm tra liên bảng](../reports/table/01_consistency_checks.csv).

```mermaid
pie showData
    title Số mã tồn theo bằng chứng quan sát
    "Đủ hai ảnh" : 174976
    "Thiếu một ảnh" : 81066
    "Thiếu hai ảnh" : 20347
```

**B · Độ nhạy của phép kiểm kê với ngày biên.** Chỉ xét 174.976 mã đủ hai ảnh. Cột đầu có giá trị 0. Bỏ giao dịch đầu năm làm sai 25.178 mã, bỏ giao dịch cuối năm làm sai 59.602 mã. Nguồn [E253–E255](../eda_extension/evidence/13/E253_E255_conventions.csv).

```mermaid
xychart-beta
    title "Số mã không cân đối theo quy ước thời gian"
    x-axis ["Đủ hai ngày", "Bỏ 01/01", "Bỏ 31/12"]
    y-axis "Số mã lệch" 0 --> 65000
    bar [0, 25178, 59602]
```

<a id="ops"></a>

## 7. Vận hành, kiểm thử và phục hồi

### Hình 10 · Giao dịch dữ liệu và phát hành báo cáo

```mermaid
sequenceDiagram
    actor U as Người vận hành
    participant R as Runner
    participant L as DuckLake
    participant X as Thư mục ứng viên
    participant B as Power BI
    U->>R: Chọn bộ nguồn và phiên bản luật
    R->>R: Khóa writer, xác minh hash và schema
    R->>L: Mở giao dịch, dựng bảng, chạy kiểm tra
    alt Có lỗi chặn
        R->>L: Rollback
        R-->>U: Ghi lỗi ngoài giao dịch
    else Đạt
        R->>L: Commit và ghi snapshot_id
        L-->>X: Đọc đúng snapshot và xuất CSV
        R->>X: Kiểm hash, kiểu, số dòng và tổng tiền
        alt Đủ bộ và được duyệt
            U->>B: Chọn thư mục và refresh bản nháp
            B-->>U: Xác minh KPI và lưu PBIX
        else Xuất hoặc refresh lỗi
            R-->>U: Giữ bản cũ và mã lần thử
        end
    end
```

**Biên giao dịch.** Chỉ các bảng trong cùng catalog thuộc giao dịch DuckLake. Giữ khóa ghi đến khi lấy được snapshot đã commit. Nếu thao tác thay đổi schema cần tách giao dịch, thực hiện trên vùng ứng viên cô lập trước khi dựng lô. Khóa phiên bản khi xuất bằng [time travel](https://ducklake.select/docs/stable/duckdb/usage/time_travel). Việc xuất tệp, chuyển đường dẫn và lưu PBIX có các bước kiểm độc lập. Không hứa giao dịch xuyên cả ba hệ thống.

### Hình 11 · Trạng thái của một bản phát hành

```mermaid
stateDiagram-v2
    [*] --> Registered
    Registered --> Building
    Building --> Rejected : schema hoặc dữ liệu lỗi
    Building --> Committed : qua kiểm tra kho
    Committed --> Exporting
    Exporting --> ExportFailed : thiếu tệp hoặc sai tổng
    ExportFailed --> Exporting : cùng snapshot
    Exporting --> Ready : manifest đã kiểm
    Ready --> Verified : refresh và đối chiếu đạt
    Ready --> Held : BI lỗi
    Held --> Ready : sửa mô hình và kiểm lại
    Verified --> Published : duyệt báo cáo
    Published --> Archived : thay thế
    Rejected --> [*]
    Archived --> [*]
```

**Chống nạp lặp.** Tách batch_key (nội dung) khỏi run_id (lần thử) và release_id (bộ dữ liệu cùng phiên bản báo cáo được duyệt). Lưu khóa nghiệp vụ của lô trong bảng kiểm soát cùng giao dịch dữ liệu. Nếu mất điện sau commit trước khi cập nhật nhật ký ngoài, dò khóa này và đối chiếu lịch sử catalog trước khi chạy lại. Chỉ thử lại lỗi I/O tạm thời có giới hạn. Lỗi kiểm tra nghiệp vụ luôn cần sửa nguyên nhân và lập bản ghi mới.

### 7.1. Truy vết và giám sát

Mượn ba khái niệm Dataset, Job, Run từ [OpenLineage](https://openlineage.io/docs/spec/object-model/). Lưu quan hệ trong bảng cục bộ là đủ cho BTL. Chưa có dịch vụ OpenLineage.

| Bảng kiểm soát đề xuất | Trường cần lưu | Câu hỏi trả lời được |
|---|---|---|
| ops.run | run_id, batch_key, code_hash, config_hash, contract_version, started_utc, ended_utc, status | Dữ liệu nào được dựng bằng luật nào? |
| ops.step | run_id, step_id, attempt, rows_read, rows_written, rejected_rows, elapsed_ms, error_code | Bước nào chậm hoặc làm mất dòng? |
| ops.lineage | run_id, job, input_dataset, input_version, output_dataset, output_version | Khi thay một tệp phải dựng lại gì? |
| ops.rule_result | run_id, rule_id, grain, actual, expected, severity, evidence_path | Vì sao lô bị chặn? |
| ops.release | release_id, run_id, snapshot_id, manifest_hash, model_version, approver, published_utc | PBIX đang dùng dữ liệu và mô hình nào? |

### Hình 12 · Truy vết một thẻ KPI về nguồn

```mermaid
flowchart RL
    T["Tồn cuối bằng 73"] --> Y["stock_year · Store 10, Brand 1003"]
    Y --> E["Ảnh cuối · 73"]
    Y --> K["Kiểm tra độc lập"]
    K --> B["Đầu theo quy ước · 0"]
    K --> R["Nhận · 227"]
    K --> S["Bán · 154"]
    E --> L["Hash tệp và số bản ghi"]
    R --> L
    S --> L
```

Khi có khiếu nại số liệu, bắt đầu từ release_id và các bộ lọc. Tra manifest để lấy snapshot_id, tìm dòng mart, truy nguyên các ID thành phần rồi đối chiếu chứng từ. Không dùng phiên bản mới nhất để giải thích ảnh chụp báo cáo cũ.

### 7.2. Kiểm thử từ dữ liệu giả đến báo cáo

| Cấp | Tình huống tối thiểu | Tiêu chí đạt |
|---|---|---|
| Đơn vị | Hai dòng nhận và ba dòng bán cùng mã | Tổng bằng hai nguồn riêng, không sinh sáu dòng giá trị bị lặp |
| Thuộc tính | Đảo thứ tự xử lý sau khi đã cấp mã dòng, thêm tháng không giao dịch | Các tổng và ánh xạ không đổi, số dư được chuyển tiếp |
| Tích hợp | Hai hóa đơn tranh một PO, hai nghiệm cùng chi phí, phí không chia hết | Cụm mơ hồ bị giữ, phân bổ bảo toàn từng cent |
| Hồi quy | Cố ý bỏ 01/01, nối PO thô, chỉ dùng hai ảnh lập khóa | Bộ kiểm tra phải phát hiện cả ba sai lệch đã biết |
| Đầu cuối | Dựng sạch, chạy lặp, ngắt sau commit, làm thiếu một tệp export | Một bản được duyệt, có thể xuất lại, không đổi báo cáo đang dùng |
| BI | Lọc một Store, một Brand, một tháng và một NCC theo thứ tự, sau đó reset | Đúng phạm vi từng trang, số liệu trở về §6, không có quan hệ mơ hồ |

**Quy trình tích hợp.** Trên mỗi thay đổi, chạy kiểm tra schema, fixture nhỏ và đối chiếu kết quả kỳ vọng. Trước demo chạy đủ dữ liệu tại máy có CSV, giữ nhật ký cùng manifest. Kiểm tra PBIX thủ công trên máy đích. Không đưa CSV nguồn, catalog làm việc hoặc thông tin đăng nhập lên kho mã. Khi cần chia sẻ, gửi đúng bản báo cáo đã duyệt và kiểm tra quyền được chia sẻ dữ liệu nhập trong PBIX.

### 7.3. Hiệu năng, dung lượng và khôi phục

- **Đo trước khi phân vùng.** Ghi số dòng đọc, số dòng đầu ra và thời gian từng phép nối qua EXPLAIN ANALYZE. So hai bố trí trên cùng lô và cùng truy vấn lọc tháng, cửa hàng, sản phẩm. Bắt đầu bằng bảng không phân vùng, thử sắp theo ngày và Store. Nếu đạt quy mô nhiều năm, thử phân vùng theo tháng giao dịch. Tránh tách riêng từng Brand vì sinh quá nhiều tệp nhỏ.
- **Ngân sách đĩa.** Cộng Bronze đang giữ, dữ liệu catalog và Parquet còn được tham chiếu, bản ứng viên, vùng tạm đỉnh, export, PBIX và bản sao lưu. Đo từng phần sau một lô mẫu. SQLite hiện hữu còn chiếm khoảng 2,18 GB staging và 0,089 GB analytics. Không suy dung lượng Parquet chỉ từ kích thước CSV.
- **Mục tiêu do nhóm đặt.** Một phiên trình bày, một writer, nạp lại khi nguồn thay đổi. Đo 20 lần lọc sau khi mở, ít nhất 19 lần dưới 2 giây. Ghi cấu hình máy và tách thời gian truy vấn với thời gian vẽ bằng [Power BI Performance Analyzer](https://learn.microsoft.com/en-us/power-bi/create-reports/performance-analyzer). Đo riêng lần đầu và những lần có cache.
- **Phục hồi.** Mục tiêu mở lại bản được duyệt gần nhất trong 5 phút, không mất bản đã duyệt gần nhất nếu còn bản sao độc lập. Chưa đo. Đóng writer, sao lưu nhất quán catalog, dữ liệu được tham chiếu, manifest, nguồn và PBIX sang vị trí riêng. Tập khôi phục ở thư mục khác, xác nhận đường dẫn dữ liệu, kiểm tra tổng và mã mẫu. Lịch sử snapshot trên cùng đĩa không bảo vệ khỏi mất đĩa. Trước khi [hết hạn snapshot](https://ducklake.select/docs/stable/duckdb/maintenance/expire_snapshots), kiểm tra các phiên bản release còn cần và chạy xem trước.
- **Mở rộng.** Nếu cùng cơ cấu tăng 10 lần, khoảng 20 GB CSV và 128 triệu dòng bán. Khi nguồn có định danh bền và nhật ký sửa, mới chuyển sang nạp tăng dần. Hash + số dòng có thể đổi khi tải lại cả tệp, vì vậy không dùng cặp này để suy ra thay đổi nghiệp vụ giữa hai tệp khác nhau.

### Hình 13 · Tác động của chứng từ đến muộn

```mermaid
flowchart TD
    A["Dòng nhận được sửa"] --> B["Tìm cả khóa cũ và mới"]
    B --> C["PO và cụm ứng viên liên quan"]
    B --> D["Store, Brand và tháng bị tác động"]
    C --> E["Ghép lại cụm và phân bổ phí"]
    D --> F["Dựng lại dòng phát sinh tháng"]
    F --> G["Tính lại số dư từ tháng sớm nhất đến cuối kỳ"]
    G --> H["Đối chiếu lại toàn năm"]
    E --> H
    H --> I["Phát hành phiên bản mới"]
```

Nếu chỉ có bản trích xuất toàn kỳ như bộ hiện nay, dựng lại toàn bộ vẫn là lựa chọn mặc định. Khi mở rộng, lưu cả khóa cũ và mới để xử lý giao dịch chuyển cửa hàng, chuyển tháng hoặc bị xóa.

**Bằng chứng thử nghiệm cục bộ.** Đã thử DuckDB 2.0.1 với extension DuckLake trả mã build `08089b16dc` trong thư mục tạm. Tạo bảng thử có lượng 227, cập nhật thành 73, đóng kết nối rồi mở lại. Đọc phiên bản 1 trả 227, đọc hiện tại trả 73. Sau khi thử cập nhật thành −1 và rollback, giá trị vẫn là 73. Kết quả chỉ xác nhận thao tác cơ bản trên bảng thử. Chưa kiểm chứng toàn bộ pipeline mới, thời gian dựng, Power BI hoặc mục tiêu phục hồi.

<a id="adr"></a>

## 8. Sổ quyết định kiến trúc

Bản dự thảo ngày **13/12/2026**. Trạng thái chung **proposed**. Người quyết định dự kiến là nhóm BTL sau khi đối chiếu rubric với giảng viên. Các quyết định nằm trong một tài liệu để tiện bàn giao.

| ADR | Bối cảnh và lựa chọn đề xuất | Hai phương án khác và lý do chưa chọn | Hệ quả, biện pháp giảm rủi ro và điều kiện xem lại |
|---|---|---|---|
| 0001 · Nền tảng | Tệp 2024 khoảng 2 GB, đã dùng DuckDB cho EDA. Chọn DuckLake cục bộ cùng DuckDB | SQLite đơn giản nhưng thiếu lịch sử bảng Lakehouse. Nền tảng dùng chung hỗ trợ cộng tác tốt nhưng cần hạ tầng và quyền | Một máy đủ cho thử nghiệm, phụ thuộc extension. Khóa môi trường đã thử, xem lại khi cần nhiều writer hoặc môn học chỉ định nền tảng |
| 0002 · Mô hình | Kho có nhiều grain. Chọn chòm sao gồm bốn fact và các chiều dùng chung | Bảng phẳng dễ nhập nhưng lặp phí và số dư. Mô hình chuẩn hóa dễ bảo toàn chứng từ nhưng phức tạp cho người làm báo cáo | Tái sử dụng chiều và kiểm soát phép cộng. Cần nhiều bảng, bắt buộc kiểm FK và chống nối fact trực tiếp |
| 0003 · Nạp dữ liệu | CSV là bản toàn kỳ. Dựng lại theo batch có dấu vân tay nội dung | Nối thêm tệp nhanh nhưng dễ trùng. CDC theo dõi thay đổi tốt nhưng thiếu nhật ký nguồn | Dễ tái lập, tốn thời gian khi tăng dữ liệu. Đo thời gian và chuyển sang tăng dần khi có khóa bền và SLA phù hợp |
| 0004 · Chứng từ | PO trên hóa đơn xáo trộn. Chọn ghép tối ưu theo cụm | Nối số PO rẻ nhưng sai phân bổ. Ghép gần nhất từng dòng dễ giải thích nhưng gây tranh chấp | Chứng minh được nghiệm theo tiêu chí. Tăng chi phí giải lại, cần cách ly đa nghiệm. Ưu tiên khóa chứng từ xác thực nếu nguồn bổ sung |
| 0005 · Phân phối | Ưu tiên demo ngoại tuyến. Chọn Power BI Import từ mart có phiên bản | Truy vấn trực tiếp giảm bản sao nhưng phụ thuộc kết nối. Ứng dụng web linh hoạt nhưng phải xây thêm giao diện và vận hành | Ít phụ thuộc lúc trình bày, có độ trễ refresh. Hiện ngày dữ liệu, release_id, kiểm lại khi cần số liệu trong ngày |
| 0006 · Tồn theo thời gian | Chỉ có hai mốc thật. Giữ ảnh thưa và tách bảng ước tính tháng | Chỉ hiển thị ảnh thật an toàn nhưng thiếu diễn biến. Lưu tồn ngày suy diễn chi tiết nhưng dễ tạo cảm giác chính xác giả | Xem được xu hướng nếu công bố giả định. Gắn cờ thiếu ngày, kiểm tháng 12 và thay bằng quan sát khi nguồn cung cấp |

<a id="claude"></a>

## 9. Kế hoạch thực thi cho Claude và nhóm

| Chặng | Công việc và đầu ra đề xuất | Điều kiện chuyển bước |
|---|---|---|
| 0 · Thử công nghệ | Thử DuckLake trong thư mục riêng, tạo bảng nhỏ, ghi hai phiên bản, đóng và mở lại. Nhập thử một mart CSV có tiền và ngày vào Power BI | Đọc lại được phiên bản cũ và đúng kiểu trong BI. Ghi phiên bản tương thích. Nếu không dùng được extension, tạm làm DuckDB + Parquet, ghi rõ còn thiếu quản lý phiên bản Lakehouse |
| 1 · Lát cắt đầu tiên | Tạo `pipeline/` và `sql/lakehouse/` riêng. Nạp sáu nguồn, làm chiều, bán, nhận, tồn, stock_year và flow_month. Dựng trang 01–02 | Khớp toàn chuỗi, mã mẫu §6 và 274.649 dòng stock_year, kiểm riêng cửa hàng 46 và 81, có kiểm thử khóa chỉ xuất hiện trong giao dịch |
| 2 · Chứng từ | Dựng ánh xạ hóa đơn, fact_po, mart PO, bảng ngoại lệ, trang 03–04 | Thử PO nhiều đợt, ghép sai số PO, ghép mơ hồ, ngày vắt năm và mẫu số 0 |
| 3 · Bàn giao | Tạo lệnh dựng một lần, hướng dẫn môi trường, kiểm thử trong `tests/`, file `powerbi/Kho2024.pbix`, manifest và bằng chứng demo | Dựng từ thư mục sạch có CSV nguồn, chạy lại hai lần, thử lô lỗi, kiểm bộ lọc và khôi phục bản trước |

**Chỉ dẫn có thể gửi thẳng cho Claude**

> Đọc tài liệu này cùng README, sql/README.md và AGENTS.md nếu có. Xác định các tệp hiện có trước khi chỉnh sửa. Bảo toàn pipeline EDA và thay đổi chưa commit. Bắt đầu từ chặng 0 rồi hoàn thành luồng tồn kho trước khi làm PO. Không sao chép thẳng cú pháp SQLite sang DuckDB. Đối chiếu từng mart với SQLite, báo số kỳ vọng, số thực tế, sai khác và cách tái hiện. Giữ đủ khóa truy vết, không dùng CSV tham chiếu để tính KPI. Nếu thiếu Power BI Desktop, bàn giao bảng nhập, sơ đồ quan hệ và danh sách thao tác chưa kiểm chứng. Chỉ đánh dấu hoàn thành phần đã chạy thử.

<a id="audit"></a>

## 10. Kiểm toán quy trình bàn giao cho Claude

**Phát hiện ưu tiên.** Đây là kiểm toán tĩnh giao diện giữa trợ lý lập trình và repo. Chưa tìm thấy vòng lặp gọi LLM trong mã Python/TypeScript được rà. Không có log nền tảng Claude hoặc cấu hình model để kết luận về hành vi runtime. Mức độ dưới đây xếp theo hậu quả nếu dùng nhầm bằng chứng, độ tin cậy đánh giá cơ chế trong mã.

| Mức | Lớp, bằng chứng và cơ chế | Biện pháp ưu tiên |
|---|---|---|
| Cao · 0,99 | Lớp 12, trạng thái lưu. [data_loader.py dòng 135 và 217](../src/data_loader.py#L135) tái sử dụng DB khi tệp còn tồn tại và không ép dựng lại. Có thể lấy kết quả cũ sau thay đổi nguồn | So hash cả nguồn và SQL trước khi tái dùng. Xác minh staging và mart độc lập. Gắn run_id vào kết quả kiểm |
| Cao · 0,98 | Lớp 8, diễn giải kết quả. [Báo cáo EDA mục 1](../reports/eda_findings.md) tóm tắt cân tuyệt đối. [E260](../eda_extension/evidence/13/E260_balance_conclusion.md) cho thấy 101.413 mã cần giả định | Bắt buộc trả riêng số đủ ảnh, số giả định và độ lệch trong kết quả máy đọc được. Không chuyển câu tóm tắt thành kết luận kiểm kê |
| Vừa · 0,95 | Lớp 6–7, chọn và thực thi công cụ. [requirements.txt](../requirements.txt) chưa khai báo DuckDB trong khi [bộ nạp mở rộng](../eda_extension/lib/load.py) cần thư viện này. Máy mới có thể dừng trước khi chạy kiểm tra | Kiểm môi trường từ đầu, ghi phiên bản, lệnh, mã thoát và kết quả. Không suy ra đã chạy từ việc có file báo cáo |

**Chẩn đoán 12 lớp.** Lớp 1–5 về prompt, lịch sử và bộ nhớ chưa có dấu vết để xác minh. Lớp 6–8 và 12 có bằng chứng tĩnh như trên. Lớp 9–10 chỉ có thể kiểm phần Markdown và sơ đồ trong môi trường thử, chưa có đối chiếu với giao diện Claude. Lớp 11 chưa có bằng chứng về vòng sửa ngầm. Không đưa LLM vào quyết định duyệt số liệu.

**Trình tự khắc phục đề xuất** — (1) kiểm môi trường và khóa nguồn trước khi chạy, (2) buộc chương trình xuất kết quả có cấu trúc, (3) người độc lập đối chiếu lô và báo cáo. Hợp đồng kết quả tối thiểu gồm schema_version, run_id, source_hashes, code_hash, tool_versions, exit_code, rule_results, evidence_paths và trạng thái PASS, FAIL hoặc NOT_RUN. Chỉ chương trình kiểm tra được đặt PASS cho luật tự động. Người duyệt ghi kết quả BI riêng.

## 11. Nguồn và phạm vi kiểm chứng

- **Dữ liệu tại máy** · [Từ điển](../data/data_dictionary.md), [SQL dựng mart](../sql/README.md), [EDA mở rộng](../eda_extension/progress.csv), SQLite analytics.db. Bằng chứng mở rộng có thể chưa đi cùng bản clone. Các con số chính và quy tắc đã được ghi trực tiếp trong tài liệu.
- **Phương pháp** · [Kimball Group về thiết kế chiều](https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/), [Microsoft về mô hình sao](https://learn.microsoft.com/en-us/power-bi/guidance/star-schema). Các liên kết chuyên sâu nằm tại mục áp dụng. Mục tiêu hiệu năng, chính sách phát hành và ngưỡng rà soát là lựa chọn thiết kế cần thử nghiệm.
- **Skill đã dùng:** `system-design`, `architecture-decision-records`, `agent-architecture-audit`, `skill-installer` và [mermaid-diagrams](https://github.com/softaworks/agent-toolkit/tree/main/skills/mermaid-diagrams). Dự phòng cho thiết kế lõi, đặc tả và rủi ro bằng mẫu system-design, tài liệu chính thức và kiểm tra trực tiếp. ADR trình bày dạng sổ dự thảo trong file này. Architect và reviewer rà soát độc lập.
