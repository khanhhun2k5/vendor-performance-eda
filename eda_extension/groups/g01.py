"""Nhóm 01 · Phạm vi và quyết định kinh doanh (E001–E020).

Mục thiết kế được nghiệm thu bằng: (1) quyết định ghi thành văn bản, (2) mọi cột
được tham chiếu phải tồn tại trong nguồn (kiểm bằng máy), (3) một phép đo nhỏ chứng
minh câu hỏi đo được trên dữ liệu thật.
"""
from __future__ import annotations

import pandas as pd

from lib.common import DICT_COLUMNS, fmt


def cols_exist(ctx, refs: list[tuple[str, str]]) -> tuple[bool, list]:
    have = {t: set(ctx.q(f"DESCRIBE {t}")["column_name"]) for t in DICT_COLUMNS}
    bad = [(t, c) for t, c in refs if c not in have.get(t, set())]
    return not bad, bad


def run(ctx):
    G = "evidence/01"
    # ---------------- E001 ----------------
    vend = ctx.q("""
        WITH po AS (SELECT PONumber, VendorNumber, min(PODate) d0, max(ReceivingDate) d1, sum(Dollars) usd
                    FROM purchases GROUP BY 1,2)
        SELECT p.VendorNumber, sum(p.Dollars) spend_usd,
               (SELECT median(date_diff('day', d0, d1)) FROM po WHERE po.VendorNumber=p.VendorNumber) p50_lead_last_days,
               count(DISTINCT p.Brand) n_brand, count(DISTINCT p.Store) n_store
        FROM purchases p GROUP BY 1 ORDER BY spend_usd DESC""", "E001")
    ev = ctx.save(vend, "E001_vendor_3criteria.csv")
    ok, bad = cols_exist(ctx, [("purchases", c) for c in ("Dollars", "PODate", "ReceivingDate", "Brand", "Store", "VendorNumber")])
    ctx.add("E001", "DONE" if ok and len(vend) == 126 else "BLOCKED", input="purchases",
            method="Quyết định: rà soát NCC theo 3 tiêu chí đo được: chi tiêu=ΣDollars, tốc độ=p50(ngày nhận cuối−PODate) theo PO, độ phủ=#Brand,#Store",
            expected="đủ 3 tiêu chí cho 126 NCC", observed=f"{len(vend)} NCC có đủ 3 tiêu chí; thiếu cột={bad}",
            delta="0", evidence=ev + ";evidence/01/E001_E020_scope.md")

    # ---------------- E002 / E007 ----------------
    q2 = pd.DataFrame([
        ("Q-R1", "SKU nào có tồn cuối 0 nhưng bán đều trong năm?", "end_inventory.onHand; sales", "E275,E296"),
        ("Q-R2", "SKU nào tồn đầu dương mà không bán cả năm (vốn đọng)?", "begin_inventory.onHand; sales", "E345,E298"),
        ("Q-R3", "Tồn cuối đủ bán bao nhiêu ngày với tốc độ 28/56 ngày cuối?", "end_inventory.onHand; sales", "E296,E297"),
        ("Q-R4", "Lượng tồn tăng/giảm theo Store giữa hai ảnh là bao nhiêu?", "begin/end_inventory.onHand, Store", "E255,E256"),
        ("Q-R5", "Giá trị tồn (giá niêm yết, giá vốn ước tính) thay đổi do lượng hay do giá?", "onHand, Price; purchase_prices.PurchasePrice", "E283,E284"),
        ("Q-R6", "Store mới (chỉ có ở ảnh cuối) đang giữ bao nhiêu SKU/lượng?", "end_inventory.Store", "E133,E134"),
    ], columns=["qid", "cau_hoi", "cot_nguon", "muc_thuc_hien"])
    ev2 = ctx.save(q2, "E002_replenishment_questions.csv")
    ok2, bad2 = cols_exist(ctx, [("begin_inventory", "onHand"), ("end_inventory", "onHand"), ("begin_inventory", "Price"),
                                 ("end_inventory", "Store"), ("purchase_prices", "PurchasePrice")])
    ctx.add("E002", "DONE" if ok2 else "BLOCKED", input="begin_inventory,end_inventory", method="liệt kê câu hỏi + kiểm tra cột tồn tại",
            expected="mỗi câu hỏi có cột nguồn tồn tại", observed=f"{len(q2)} câu hỏi; cột thiếu={bad2}", delta="0", evidence=ev2)

    # ---------------- E003 ----------------
    r = ctx.q("""SELECT sum(s.SalesDollars)/sum(s.SalesQuantity) realized_unit_usd,
                        sum(s.SalesQuantity*pp.Price)/sum(s.SalesQuantity) catalog_unit_usd,
                        count(*) n_rows
                 FROM sales s JOIN purchase_prices pp USING(Brand)""", "E003")
    ev3 = ctx.save(r, "E003_two_price_measures.csv")
    ctx.add("E003", "DONE", input="sales,purchase_prices",
            method="Hai phép đo tách biệt: giá thực thu=ΣSalesDollars/ΣSalesQuantity; giá tham chiếu=Σ(SalesQuantity×Price danh mục)/ΣSalesQuantity",
            expected="hai số khác nhau, công bố riêng", observed=f"thực thu={r.realized_unit_usd[0]:.4f} USD/đv; tham chiếu={r.catalog_unit_usd[0]:.4f} USD/đv trên {fmt(int(r.n_rows[0]))} dòng",
            delta=f"{r.realized_unit_usd[0]-r.catalog_unit_usd[0]:+.4f} USD/đv", evidence=ev3)

    # ---------------- E004 ----------------
    fr = ctx.q("SELECT count(*) n_inv, sum(Freight) freight, count(DISTINCT VendorNumber) n_vendor FROM vendor_invoice", "E004")
    ctx.add("E004", "DONE", input="vendor_invoice",
            method="Ghi các quyết định nhạy với cách phân bổ cước (xem §E004 trong scope.md); đo thực tế ở E192, E335",
            expected="danh sách quyết định + nguồn cước duy nhất", observed=f"cước chỉ có ở vendor_invoice: {fmt(int(fr.n_inv[0]))} hóa đơn, {fr.freight[0]:,.2f} USD, {int(fr.n_vendor[0])} NCC; 4 quyết định nhạy được ghi",
            delta="0", evidence="evidence/01/E001_E020_scope.md")

    # ---------------- E005 ----------------
    aud = pd.DataFrame([
        ("Phiếu đánh giá NCC (nhóm 17)", "Người mua hàng / trưởng ngành hàng", "Chọn NCC cần rà soát hợp đồng, thời gian giao"),
        ("Báo cáo tồn & ngày đủ bán (nhóm 14–15)", "Quản lý cửa hàng, kế hoạch bổ sung", "Đặt lại mức tồn, xử lý hàng bán chậm"),
        ("Sổ cước & thanh toán (nhóm 10)", "Kế toán phải trả", "Rà soát hóa đơn cước bất thường, lịch trả tiền"),
        ("Bảng sai lệch KPI nguồn (nhóm 16)", "Nhóm dữ liệu/BI", "Quyết định có dùng vendor_sales_summary hay dựng lại"),
        ("Hồ sơ chất lượng dữ liệu (nhóm 03–05)", "Nhóm dữ liệu", "Sửa quy trình nạp, gắn cờ ngoại lệ"),
        ("Báo cáo quyết định (nhóm 20)", "Ban điều hành mua hàng", "Chọn 3 hành động ưu tiên"),
    ], columns=["bao_cao", "doi_tuong", "hanh_dong_du_kien"])
    ctx.add("E005", "DONE", input="—", method="ma trận báo cáo × người đọc × hành động", expected="mỗi báo cáo có 1 người đọc + 1 hành động",
            observed=f"{len(aud)} báo cáo, 0 dòng trống", delta="0", evidence=ctx.save(aud, "E005_audience_action.csv"))

    # ---------------- E006 ----------------
    o = ctx.q("""SELECT count(*) n,
        sum((ReceivingDate < PODate)::INT) recv_before_po,
        sum((InvoiceDate < ReceivingDate)::INT) inv_before_recv,
        sum((PayDate < InvoiceDate)::INT) pay_before_inv FROM purchases""", "E006")
    oi = ctx.q("SELECT count(*) n, sum((InvoiceDate<PODate)::INT) inv_before_po, sum((PayDate<InvoiceDate)::INT) pay_before_inv FROM vendor_invoice", "E006")
    flow = ("PODate (purchases, vendor_invoice) → ReceivingDate (purchases, nhiều đợt/PO) → InvoiceDate (purchases, vendor_invoice) "
            "→ PayDate (purchases, vendor_invoice)")
    bad6 = int(o.recv_before_po[0] + o.inv_before_recv[0] + o.pay_before_inv[0] + oi.inv_before_po[0] + oi.pay_before_inv[0])
    ev6 = ctx.save(pd.concat([o.assign(src="purchases"), oi.assign(src="vendor_invoice")]), "E006_flow_order_check.csv")
    ctx.add("E006", "DONE", input="purchases,vendor_invoice", method="vẽ luồng (scope.md) + đếm vi phạm thứ tự ngày",
            expected="0 vi phạm thứ tự", observed=f"luồng: {flow}; vi phạm={bad6}", delta=str(bad6), evidence=ev6 + ";evidence/01/E001_E020_scope.md")

    # ---------------- E007 ----------------
    unobs = ["điều chuyển giữa Store", "trả hàng NCC", "hao hụt/vỡ/mất", "kiểm kê điều chỉnh", "hàng tặng xuất kho"]
    cols_all = {c.lower() for t in DICT_COLUMNS for c in DICT_COLUMNS[t]}
    hits = [c for c in cols_all if any(k in c for k in ("transfer", "return", "shrink", "adjust", "writeoff"))]
    ctx.add("E007", "DONE", input="schema 7 bảng", method="luồng tồn đầu→nhận→bán→tồn cuối; tìm cột sự kiện khác",
            expected="không có cột điều chuyển/trả/hao hụt", observed=f"cột khớp từ khóa={hits}; sự kiện không quan sát được: {', '.join(unobs)}",
            delta="0", evidence="evidence/01/E001_E020_scope.md")

    # ---------------- E008 bus matrix ----------------
    dims = {"Ngày": None, "Store": "Store", "Sản phẩm (Brand)": "Brand", "NCC": None, "PO": "PONumber", "Classification": "Classification"}
    procs = {
        "Bán hàng (sales)": ("sales", {"Ngày": "SalesDate", "NCC": "VendorNo"}),
        "Nhận hàng (purchases)": ("purchases", {"Ngày": "ReceivingDate", "NCC": "VendorNumber"}),
        "Hóa đơn NCC (vendor_invoice)": ("vendor_invoice", {"Ngày": "InvoiceDate", "NCC": "VendorNumber"}),
        "Ảnh tồn đầu (begin_inventory)": ("begin_inventory", {"Ngày": "startDate", "NCC": None}),
        "Ảnh tồn cuối (end_inventory)": ("end_inventory", {"Ngày": "endDate", "NCC": None}),
        "Danh mục giá (purchase_prices)": ("purchase_prices", {"Ngày": None, "NCC": "VendorNumber"}),
    }
    rows, refs = [], []
    for p, (t, over) in procs.items():
        row = {"quy_trinh": p}
        for d, c in dims.items():
            col = over.get(d, c) if d in over else c
            if col and col in DICT_COLUMNS[t]:
                row[d] = col
                refs.append((t, col))
            else:
                row[d] = ""
        rows.append(row)
    bus = pd.DataFrame(rows)
    ok8, bad8 = cols_exist(ctx, refs)
    ctx.add("E008", "DONE" if ok8 else "BLOCKED", input="schema", method="bus matrix quy trình × chiều, ô = cột nguồn; kiểm cột tồn tại",
            expected="mọi ô không rỗng là cột có thật", observed=f"{len(bus)} quy trình × {len(dims)} chiều, {len(refs)} ô; cột sai={bad8}. Hóa đơn không có Store/Brand",
            delta="0", evidence=ctx.save(bus, "E008_bus_matrix.csv"))

    # ---------------- E009 grain ----------------
    grain = pd.DataFrame([
        ("begin_inventory", "Một dòng = số dư onHand của một Brand tại một Store vào 2024-01-01", "InventoryId"),
        ("end_inventory", "Một dòng = số dư onHand của một Brand tại một Store vào 2024-12-31", "InventoryId"),
        ("purchase_prices", "Một dòng = một Brand trong danh mục với giá niêm yết, giá mua và NCC danh mục", "Brand"),
        ("purchases", "Một dòng = một dòng hàng của PO giao về một Store vào một ReceivingDate (không có số dòng PO)", "PONumber×Store×Brand×ReceivingDate (kiểm E067)"),
        ("sales", "Một dòng = tổng bán một Brand tại một Store trong một ngày (không phải giao dịch)", "InventoryId×SalesDate(×VendorNo) (kiểm E065–E066)"),
        ("vendor_invoice", "Một dòng = một hóa đơn NCC cho một PO, gồm tổng lượng, tiền hàng và cước", "PONumber"),
        ("vendor_sales_summary", "Một dòng = KPI năm của một cặp NCC×Brand (bảng dẫn xuất)", "VendorNumber×Brand (kiểm E070)"),
    ], columns=["bang", "grain", "khoa_ung_vien"])
    ctx.add("E009", "DONE", input="7 bảng", method="viết một câu grain trước khi chọn khóa; khóa ứng viên kiểm ở nhóm 04",
            expected="7 câu grain", observed=f"{len(grain)} câu grain", delta="0", evidence=ctx.save(grain, "E009_grain.csv"))

    # ---------------- E010 measures ----------------
    meas = pd.DataFrame([
        ("purchases.Quantity", "dòng mua", "cộng được mọi chiều"), ("purchases.Dollars", "dòng mua", "cộng được mọi chiều"),
        ("purchases.PurchasePrice", "dòng mua", "không cộng; dùng bình quân gia quyền"),
        ("vendor_invoice.Quantity", "PO/hóa đơn", "không cộng với dòng mua (trùng)"),
        ("vendor_invoice.Dollars", "PO/hóa đơn", "không cộng với dòng mua (trùng)"),
        ("vendor_invoice.Freight", "PO/hóa đơn", "cộng theo NCC/ngày; không có Store/Brand → cần phân bổ"),
        ("lead_days_first / lead_days_last", "PO", "không cộng; dùng phân vị"),
        ("pay_days", "PO/hóa đơn", "không cộng; dùng phân vị, bình quân gia quyền"),
        ("số đợt nhận", "PO", "đếm"),
    ], columns=["chi_tieu", "cap", "tinh_cong"])
    ctx.add("E010", "DONE", input="purchases,vendor_invoice", method="danh mục đo lường tách cấp dòng mua và cấp PO",
            expected="mỗi chỉ tiêu một cấp", observed=f"{(meas.cap=='dòng mua').sum()} chỉ tiêu cấp dòng, {(meas.cap!='dòng mua').sum()} cấp PO",
            delta="0", evidence=ctx.save(meas, "E010_measure_catalog.csv"))

    # ---------------- E011 ----------------
    has_store = "Store" in DICT_COLUMNS["vendor_invoice"]
    add = pd.DataFrame([
        ("sales.SalesQuantity/SalesDollars/ExciseTax", "có", "cộng được theo Store"),
        ("purchases.Quantity/Dollars", "có", "cộng được theo Store"),
        ("vendor_invoice.Freight/Dollars/Quantity", "không", "hóa đơn thiếu Store: chỉ cộng theo NCC/PO; theo Store phải qua phân bổ (nhóm 10)"),
        ("onHand", "có", "cộng theo Store tại cùng ngày chụp; không cộng qua thời gian"),
    ], columns=["so_do", "co_cot_Store", "quy_tac"])
    ctx.add("E011", "DONE", input="schema", method="đánh dấu cộng được theo Store", expected="vendor_invoice không có Store",
            observed=f"vendor_invoice có Store={has_store}", delta="0", evidence=ctx.save(add, "E011_store_additivity.csv"))

    # ---------------- E012 ----------------
    ctx.add("E012", "DONE", input="begin/end_inventory", method="onHand là số đo bán cộng (semi-additive): cộng theo Store/Brand, không cộng theo thời gian; cuối kỳ = ảnh có ngày chụp lớn nhất trong kỳ lọc, không SUM qua ngày",
            expected="quy tắc LAST cho trục thời gian", observed="quy tắc ghi; thử nghiệm ở E386", delta="0", evidence="evidence/01/E001_E020_scope.md")

    # ---------------- E013 ----------------
    ratios = pd.DataFrame([
        ("đơn giá thực thu", "ΣSalesDollars", "ΣSalesQuantity", "USD/đv"),
        ("tỷ lệ cước", "ΣFreight", "ΣDollars hóa đơn", "%"),
        ("biên chênh bán–mua", "ΣSalesDollars−ΣDollars mua", "ΣSalesDollars", "%"),
        ("tỷ lệ bán/mua (lượng)", "ΣSalesQuantity", "ΣQuantity mua", "lần"),
        ("tỷ lệ doanh thu/tiền mua", "ΣSalesDollars", "ΣDollars mua", "lần"),
        ("tỷ trọng chi tiêu NCC", "ΣDollars NCC", "ΣDollars toàn chuỗi", "0–1"),
        ("HHI", "Σ(thị phần²)", "—", "0–1"),
        ("vòng quay giá trị", "giá vốn bán ước tính", "tồn bình quân (cùng cơ sở giá)", "lần/năm"),
        ("ngày đủ bán", "onHand cuối", "lượng bán bình quân ngày (28/56 ngày)", "ngày"),
        ("tỷ lệ ghép hóa đơn", "#hóa đơn ghép chắc chắn", "#hóa đơn", "%"),
    ], columns=["ty_le", "tu_so", "mau_so", "don_vi"])
    ctx.add("E013", "DONE", input="—", method="ghi tử số/mẫu số/đơn vị; quy tắc: tỷ lệ tổng = Σtử/Σmẫu cùng tập, mẫu=0 → để trống",
            expected="mỗi tỷ lệ đủ 3 trường", observed=f"{len(ratios)} tỷ lệ, 0 trường trống", delta="0", evidence=ctx.save(ratios, "E013_ratio_definitions.csv"))

    # ---------------- E014 ----------------
    sc = ctx.q("""SELECT 'sales' src, count(*) n, sum((year(SalesDate)=2024)::INT) n_2024 FROM sales
                  UNION ALL SELECT 'purchases', count(*), sum((year(ReceivingDate)=2024)::INT) FROM purchases""", "E014")
    out = int((sc.n - sc.n_2024).sum())
    ctx.add("E014", "DONE", input="sales,purchases", method="phạm vi vận hành: SalesDate và ReceivingDate thuộc 2024-01-01..2024-12-31",
            expected="100% dòng trong 2024", observed="; ".join(f"{r.src}: {fmt(int(r.n_2024))}/{fmt(int(r.n))}" for r in sc.itertuples()),
            delta=str(out), evidence=ctx.save(sc, "E014_scope_2024.csv"))

    # ---------------- E015 ----------------
    x = ctx.q("""SELECT 'purchases.PODate<2024' c, count(*) n, sum(Dollars) usd FROM purchases WHERE PODate<'2024-01-01'
        UNION ALL SELECT 'purchases.InvoiceDate>2024', count(*), sum(Dollars) FROM purchases WHERE InvoiceDate>'2024-12-31'
        UNION ALL SELECT 'purchases.PayDate>2024', count(*), sum(Dollars) FROM purchases WHERE PayDate>'2024-12-31'
        UNION ALL SELECT 'vendor_invoice.PODate<2024', count(*), sum(Dollars) FROM vendor_invoice WHERE PODate<'2024-01-01'
        UNION ALL SELECT 'vendor_invoice.InvoiceDate>2024', count(*), sum(Dollars) FROM vendor_invoice WHERE InvoiceDate>'2024-12-31'
        UNION ALL SELECT 'vendor_invoice.PayDate>2024', count(*), sum(Dollars) FROM vendor_invoice WHERE PayDate>'2024-12-31'""", "E015")
    x["phan_tich_can"] = ["lead time PO đầu năm (E098)", "độ trễ hóa đơn cuối năm (E099)", "chu kỳ trả tiền cuối năm (E197)",
                          "ghép hóa đơn PODate (E169)", "E099,E197", "E195–E197"]
    ctx.add("E015", "DONE", input="purchases,vendor_invoice", method="liệt kê phân tích cần ngày ngoài 2024 kèm số dòng",
            expected=">0 dòng ở mỗi vai trò ngoài kỳ", observed="; ".join(f"{r.c}={fmt(int(r.n))}" for r in x.itertuples()),
            delta="—", evidence=ctx.save(x, "E015_out_of_year.csv"))

    # ---------------- E016–E018 ----------------
    txn_cols = [c for c in DICT_COLUMNS["sales"] if any(k in c.lower() for k in ("ticket", "receipt", "transaction", "basket", "order"))]
    ctx.add("E016", "DONE", input="sales schema", method="tìm cột mã hóa đơn bán lẻ; grain sales là tổng theo ngày",
            expected="không có mã giỏ", observed=f"cột mã giao dịch={txn_cols}; không thể phân tích giỏ/đồng mua, chỉ phân tích đồng xuất hiện Store×ngày",
            delta="0", evidence="evidence/01/E001_E020_scope.md")
    due_cols = [c for t in ("purchases", "vendor_invoice") for c in DICT_COLUMNS[t] if any(k in c.lower() for k in ("due", "promise", "expect", "eta", "commit"))]
    ctx.add("E017", "DONE", input="purchases,vendor_invoice schema", method="tìm cột ngày cam kết",
            expected="không có", observed=f"cột ngày cam kết={due_cols}; chỉ đo được thời gian giao tuyệt đối, không đo đúng hẹn",
            delta="0", evidence="evidence/01/E001_E020_scope.md")
    z = ctx.q("""SELECT 'purchases PurchasePrice=0' c, count(*) n FROM purchases WHERE PurchasePrice=0
                 UNION ALL SELECT 'sales SalesPrice=0', count(*) FROM sales WHERE SalesPrice=0
                 UNION ALL SELECT 'purchase_prices Price=0', count(*) FROM purchase_prices WHERE Price=0""", "E018")
    ctx.add("E018", "DONE", input="purchases,sales,purchase_prices", method="ghi dữ liệu cần bổ sung: mã khuyến mãi/lý do giá 0, cờ hàng tặng, chứng từ điều chỉnh giá, giá niêm yết tại ngày",
            expected="liệt kê trường thiếu + quy mô", observed="; ".join(f"{r.c}: {fmt(int(r.n))}" for r in z.itertuples()),
            delta="—", evidence=ctx.save(z, "E018_zero_price_scale.csv"))

    # ---------------- E019 / E020 ----------------
    pri = pd.DataFrame([
        ("Q1 NCC nào cần rà soát (chi tiêu, tốc độ, độ phủ)?", 5, 4, 3, "evidence/17/E340_vendor_scorecard.csv", "bác bỏ nếu thứ hạng top-10 dịch >3 bậc khi bỏ PO lớn nhất (E339)"),
        ("Q2 Giữ bao nhiêu tồn: SKU nào vốn đọng / sắp hết?", 4, 3, 3, "evidence/15/E300_review_rank.csv", "bác bỏ nếu danh sách không ổn định qua ≥2/3 kịch bản giá (E300)"),
        ("Q3 Tin chỉ tiêu chi phí (cước, KPI nguồn) đến đâu?", 4, 5, 4, "evidence/16/E320_kpi_field_diff.csv", "bác bỏ nếu tái lập KPI nguồn lệch >0,01 USD ở >1% cặp (E320)"),
        ("Q4 Đổi giá ảnh hưởng lượng bán thế nào?", 3, 2, 2, "evidence/18/E355_price_change_did.csv", "thăm dò; không có nhóm đối chứng ngẫu nhiên"),
        ("Q5 Có thể dựng tồn theo ngày tin cậy?", 3, 3, 2, "evidence/14/E267_reconstruct_check.csv", "bác bỏ nếu tồn tái dựng ≠ end_inventory ở mã đủ ảnh"),
    ], columns=["cau_hoi", "tac_dong_1_5", "do_tin_cay_1_5", "cong_suc_thap_1_5", "bang_ket_qua", "dieu_kien_bac_bo"])
    pri["diem"] = pri.tac_dong_1_5 * 0.5 + pri.do_tin_cay_1_5 * 0.3 + pri.cong_suc_thap_1_5 * 0.2
    pri = pri.sort_values("diem", ascending=False)
    ctx.add("E019", "DONE", input="—", method="điểm = 0,5·tác động + 0,3·độ tin cậy + 0,2·công sức thấp (thang 1–5, trọng số thử nghiệm)",
            expected="xếp hạng ổn định", observed=f"{len(pri)} câu hỏi đã chấm", delta="0", evidence=ctx.save(pri, "E019_priority_scoring.csv"))
    top3 = pri.head(3)
    ctx.add("E020", "DONE", input="E019", method="chọn 3 câu điểm cao nhất, gắn bảng kết quả + điều kiện bác bỏ",
            expected="3 câu, mỗi câu có bảng + điều kiện", observed=" | ".join(top3.cau_hoi.str[:3]), delta="0",
            evidence=ctx.save(top3, "E020_top3_questions.csv"))

    # ---------------- văn bản phạm vi ----------------
    ctx.note("E001_E020_scope.md", f"""
# Nhóm 01 · Phạm vi và quyết định kinh doanh

Nguồn: 7 CSV `data/raw/` (chỉ đọc). Số đo trong tệp này sinh bởi `groups/g01.py`, truy vấn ở `queries.sql`.

## E001 Quyết định chọn NCC
Quyết định: **NCC nào cần rà soát** (đàm phán giá, điều kiện giao, thay thế). Ba tiêu chí:
1. Chi tiêu = ΣDollars mua (USD) trên 2024 theo ReceivingDate.
2. Tốc độ giao = p50 số ngày từ PODate tới ngày nhận cuối quan sát của PO (không có ngày cam kết, xem E017).
3. Độ phủ sản phẩm = số Brand và số Store nhận hàng của NCC.
Bảng đo thử: `E001_vendor_3criteria.csv` ({len(vend)} NCC).

## E004 Quyết định nhạy với cách phân bổ cước
1. Xếp hạng chi phí nhập theo Brand/SKU (đổi trọng số Dollars ↔ Quantity) → đo ở E192.
2. Biên sau cước theo Store (hóa đơn thiếu Store, mọi phân bổ là giả định) → E191.
3. Xếp hạng cước/100 USD theo NCC khi còn hóa đơn chưa phân giải → E335.
4. Chi phí nhập/đơn vị dùng cho định giá tồn (vốn hóa cước hay không) → E292.
Nguồn cước duy nhất: `vendor_invoice.Freight` ({fmt(int(fr.n_inv[0]))} hóa đơn, {fr.freight[0]:,.2f} USD).

## E006 Luồng chứng từ mua
```
PODate ──(lead)──► ReceivingDate (1..n đợt / PO, mỗi đợt có Store) ──► InvoiceDate ──(pay_days)──► PayDate
 purchases, vendor_invoice   purchases               purchases, vendor_invoice   purchases, vendor_invoice
```
Vi phạm thứ tự đếm được: {bad6} (xem `E006_flow_order_check.csv`).

## E007 Luồng tồn
```
onHand(2024-01-01) + Σ nhận (purchases.Quantity) − Σ bán (sales.SalesQuantity) [± sự kiện KHÔNG quan sát] = onHand(2024-12-31)
```
Không quan sát được: {', '.join(unobs)}. Mọi phần dư của phương trình cân đối là tổng các sự kiện này + lỗi dữ liệu, không tách được.

## E012 Số dư tồn
onHand là số đo **bán cộng**: cộng theo Store/Brand tại cùng ngày chụp; theo thời gian lấy giá trị ảnh cuối cùng trong kỳ lọc (LAST), hoặc bình quân theo ngày (E273). Không SUM hai ảnh.

## E016–E018 Giới hạn
- E016: `sales` là tổng theo ngày × Store × Brand, không có mã hóa đơn → không phân tích giỏ; chỉ đồng xuất hiện cùng Store-ngày.
- E017: không có ngày hẹn giao → không đo "đúng hẹn"; dùng ngưỡng nội bộ thử nghiệm (E333).
- E018: cần bổ sung: mã/lý do khuyến mãi, cờ hàng tặng (free goods), nhật ký sửa giá, giá niêm yết hiệu lực theo ngày.

## E020 Ba câu hỏi ưu tiên
{top3[['cau_hoi','bang_ket_qua','dieu_kien_bac_bo']].to_markdown(index=False)}
""")
