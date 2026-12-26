"""DAX của báo cáo. Mỗi dòng: (thư mục, tên, DAX, định dạng, mô tả).

Định dạng là chuỗi tĩnh, ``Dynamic(<DAX>)`` cho định dạng động, hoặc ``None`` cho measure trả chữ.
Mọi số hiện ra là số nguyên (đổi sang nghìn, triệu khi lớn). Riêng số ngày có một chữ số thập phân.
Phân cách theo en-US ở mọi nơi: dấu phẩy cho hàng nghìn, dấu chấm cho thập phân (1,000 và 9.9).
"""
from __future__ import annotations

from typing import NamedTuple

BLUE, ORANGE, SKY, GOLD, INK = "#1F5A96", "#CC4802", "#1E9BC9", "#A9780A", "#3C4650"
INT, PCT, GROWTH, DAYS = "#,0", "0%", "▲ 0%;▼ 0%;0%", '0.0" ngày"'


class Dynamic(NamedTuple):
    dax: str


def scaled_dax(unit: str = "", sign: bool = False) -> str:
    """Biểu thức chọn định dạng theo độ lớn: 452 triệu, 435 nghìn, 872.

    Dấu chấm sau dấu phẩy là bắt buộc: thiếu nó thì Power BI Desktop bỏ qua phép chia khi có chữ theo sau.
    """
    def fmt(mask: str, word: str) -> str:
        words = f"{word} {unit}".strip()
        body = mask + (f'"" {words}""' if words else "")
        return f'"+{body};-{body};0"' if sign else f'"{body}"'
    return (f'SWITCH(TRUE(), ABS(SELECTEDMEASURE()) >= 1E7, {fmt("#,0,,.", "triệu")}, '
            f'ABS(SELECTEDMEASURE()) >= 1E4, {fmt("#,0,.", "nghìn")}, {fmt("#,0", "")})')


BIG, BIG_USD, BIG_SIGNED = Dynamic(scaled_dax()), Dynamic(scaled_dax("USD")), Dynamic(scaled_dax(sign=True))


def text(expr: str, fmt: str = INT) -> str:
    return f'FORMAT({expr}, "{fmt}", "en-US")'


def top(values: str, by: str, n: int = 1, order: str = "DESC") -> str:
    return f"TOPN({n}, FILTER(VALUES({values}), NOT ISBLANK({by})), {by}, {order})"


MONTH, WEEKDAY, STORE = "'Lịch'[Tháng]", "'Lịch'[Thứ]", "'Cửa hàng'[Cửa hàng]"
BY_PRODUCT = "ISFILTERED('Mặt hàng') || ISFILTERED('Nhà cung cấp')"
OLAP_PICK = "SELECTEDVALUE('Chọn chỉ số'[Chỉ số xem], \"Doanh thu\")"
MATCHED, DISPUTED = "'Hóa đơn'[Trạng thái PO] = \"Đã khớp\"", "'Hóa đơn'[Trạng thái PO] = \"Đang tranh chấp\""

HIGH_FREIGHT = "FILTER('Hóa đơn', 1000 * 'Hóa đơn'[Cước] > 10 * 'Hóa đơn'[Tiền])"
AT_DATE = "VAR moc = MIN(MAX('Lịch'[Ngày]), DATE(2024, 12, 31))"
UNPAID = ("FILTER(ALL('Hóa đơn'[Ngày hóa đơn], 'Hóa đơn'[Số ngày trả]), "
          "'Hóa đơn'[Ngày hóa đơn] <= moc && 'Hóa đơn'[Ngày hóa đơn] + 'Hóa đơn'[Số ngày trả] > moc)")

SALES = [
    ("Doanh thu", f"IF({BY_PRODUCT}, SUM('Bán tháng'[Tiền]), SUM('Bán ngày'[Tiền]))", BIG,
     "Tổng thành tiền bán, USD. Lọc theo mặt hàng hoặc nhà cung cấp thì đọc bảng tháng, còn lại đọc bảng ngày; hai bảng cùng tổng."),
    ("Lượng bán", f"IF({BY_PRODUCT}, SUM('Bán tháng'[Lượng]), SUM('Bán ngày'[Lượng]))", BIG, "Tổng số lượng bán, đơn vị hàng."),
    ("Giá bán bình quân", "DIVIDE([Doanh thu], [Lượng bán])", '#,0" USD"', "Doanh thu chia lượng bán."),
    ("Số ngày có bán", "DISTINCTCOUNT('Bán ngày'[Ngày])", INT, "Số ngày phân biệt có bán."),
    ("Doanh thu bình quân ngày", "DIVIDE([Doanh thu], [Số ngày có bán])", BIG, "Doanh thu chia số ngày có bán."),
    ("Nghìn USD mỗi ngày", "DIVIDE([Doanh thu bình quân ngày], 1000)", INT, "Doanh thu bình quân ngày, đơn vị nghìn USD."),
    ("Doanh thu trung bình 7 ngày",
     ("IF(ISINSCOPE('Lịch'[Ngày]) && NOT ISBLANK([Doanh thu]), "
     "AVERAGEX(DATESINPERIOD('Lịch'[Ngày], MAX('Lịch'[Ngày]), -7, DAY), [Doanh thu]))"), BIG, "Trung bình trượt 7 ngày, chỉ hiện ở cấp ngày."),
    ("Tỷ trọng doanh thu", "DIVIDE([Doanh thu], CALCULATE([Doanh thu], ALLSELECTED()))", PCT, "Phần đóng góp trong phạm vi đang chọn."),
    ("Xếp hạng doanh thu", f"IF(ISINSCOPE({STORE}) && NOT ISBLANK([Doanh thu]), RANKX(ALLSELECTED('Cửa hàng'), [Doanh thu]))", INT,
     "Thứ hạng cửa hàng theo doanh thu."),
]
GROWTHS = [
    ("Doanh thu tháng trước", "CALCULATE([Doanh thu], DATEADD('Lịch'[Ngày], -1, MONTH))", BIG, "Doanh thu của tháng liền trước."),
    ("Tăng trưởng tháng",
     ("VAR truoc = [Doanh thu tháng trước] VAR nay = [Doanh thu] "
     f"RETURN IF(HASONEVALUE({MONTH}) && NOT ISBLANK(truoc) && NOT ISBLANK(nay), DIVIDE(nay - truoc, truoc))"), GROWTH,
     "(Tháng này trừ tháng trước) chia tháng trước."),
    ("Màu tăng trưởng", f'IF([Tăng trưởng tháng] < 0, "{ORANGE}", "{BLUE}")', None, "Cam khi giảm, xanh khi tăng."),
    ("Ngày bán cuối", "MAX('Bán ngày'[Ngày])", "dd/mm/yyyy", "Ngày cuối có bán trong phạm vi đang chọn."),
    ("Tăng trưởng tháng cuối",
     ("VAR dau = EOMONTH([Ngày bán cuối], -1) + 1 VAR dauTruoc = EDATE(dau, -1) "
     "VAR nay = CALCULATE([Doanh thu], REMOVEFILTERS('Lịch'), 'Lịch'[Đầu tháng] = dau) "
     "VAR truoc = CALCULATE([Doanh thu], REMOVEFILTERS('Lịch'), 'Lịch'[Đầu tháng] = dauTruoc) "
     "RETURN DIVIDE(nay - truoc, truoc)"), GROWTH, "Tăng trưởng của tháng cuối trong phạm vi đang chọn."),
]
OVER_SOLD = "[Tồn cuối kỳ] > [Bán cả năm]"
EACH_PRODUCT = "VALUES('Mặt hàng'[product_key])"
STOCK = [
    ("Lượng nhập", "IF(ISFILTERED('Mặt hàng'), SUM('Tồn kỳ'[Nhận]), SUM('Nhập tháng'[Lượng]))", BIG, "Lượng hàng nhận. Lọc theo mặt hàng thì là số cả năm."),
    ("Tiền nhập", "SUM('Nhập tháng'[Tiền])", BIG, "Giá trị hàng nhận, USD."),
    ("Nhập trừ bán", "VAR nhap = [Lượng nhập] VAR ban = [Lượng bán] RETURN IF(NOT ISBLANK(nhap) || NOT ISBLANK(ban), nhap - ban)", BIG_SIGNED,
     "Dương: tồn tăng. Âm: tồn giảm."),
    ("Nhập trừ bán (nghìn)", "DIVIDE([Nhập trừ bán], 1000)", "+#,0;-#,0;0", "Nhập trừ bán, đơn vị nghìn."),
    ("Tồn đầu kỳ", "SUM('Tồn kỳ'[Đầu])", BIG, "Tồn tại mốc 01/01/2024."),
    ("Nhập cả năm", "SUM('Tồn kỳ'[Nhận])", BIG, "Lượng nhận năm 2024."),
    ("Bán cả năm", "SUM('Tồn kỳ'[Bán])", BIG, "Lượng bán năm 2024."),
    ("Tồn cuối kỳ", "SUM('Tồn kỳ'[Cuối])", BIG, "Tồn tại mốc 31/12/2024."),
    ("Cặp đối soát", "COUNTROWS('Tồn kỳ')", INT, "Số cặp cửa hàng và SKU đã so tồn đầu cộng nhập trừ bán với tồn cuối."),
    ("Cặp lệch", "COUNTROWS(FILTER('Tồn kỳ', 'Tồn kỳ'[Đầu] + 'Tồn kỳ'[Nhận] - 'Tồn kỳ'[Bán] <> 'Tồn kỳ'[Cuối])) + 0", INT, "Số cặp có tồn cuối khác kết quả tính."),
    ("Tồn tăng", "[Tồn cuối kỳ] - [Tồn đầu kỳ]", BIG_SIGNED, "Tồn cuối kỳ trừ tồn đầu kỳ."),
    ("Tỷ lệ tồn tăng", "DIVIDE([Tồn tăng], [Tồn đầu kỳ])", GROWTH, "Tồn tăng chia tồn đầu kỳ."),
    ("Tồn cuối tháng", "VAR moc = MAX('Tồn tháng'[Ngày]) RETURN CALCULATE(SUM('Tồn tháng'[Lượng]), 'Tồn tháng'[Ngày] = moc)", BIG,
     "Số dư cuối tháng, không cộng qua các tháng."),
    ("Giá trị tồn cuối kỳ", "SUM('Tồn kỳ'[Giá trị cuối])", BIG_USD, "Tồn cuối nhân giá bán tại mốc kiểm kê."),
    ("Tỷ lệ cặp hết tồn", "DIVIDE(CALCULATE(COUNTROWS('Tồn kỳ'), 'Tồn kỳ'[Có mốc cuối] = 1, 'Tồn kỳ'[Cuối] = 0), SUM('Tồn kỳ'[Có mốc cuối]))", PCT,
     "Cặp cửa hàng và mặt hàng có tồn bằng 0 ở mốc cuối, chia tổng số cặp."),
    ("Mặt hàng tồn vượt bán", f"SUMX({EACH_PRODUCT}, IF({OVER_SOLD}, 1))", INT, "Số mặt hàng có tồn cuối lớn hơn lượng bán cả năm."),
    ("Giá trị tồn vượt bán", f"SUMX({EACH_PRODUCT}, IF({OVER_SOLD}, [Giá trị tồn cuối kỳ]))", BIG_USD,
     "Giá trị tồn cuối của các mặt hàng có tồn vượt lượng bán cả năm."),
    ("Màu tồn tăng", f'IF([Tồn tăng] > 0, "{ORANGE}", "{BLUE}")', None, "Cam khi tồn tăng, xanh khi tồn giảm."),
    ("Cảnh báo tồn", f'SWITCH(TRUE(), ISBLANK([Tồn cuối kỳ]), BLANK(), {OVER_SOLD}, "▲ Vượt bán", [Tồn tăng] > 0, "Tăng", "Giảm")', None,
     "Vượt bán: tồn cuối lớn hơn lượng bán cả năm."),
    ("Màu cảnh báo tồn", f'IF({OVER_SOLD}, "{ORANGE}", "{INK}")', None, "Màu chữ của cảnh báo tồn."),
]
PURCHASING = [
    ("Số hóa đơn", "COUNTROWS('Hóa đơn')", INT, "Số hóa đơn theo tháng của ngày hóa đơn hiệu lực."),
    ("Tiền hàng hóa đơn", "SUM('Hóa đơn'[Tiền])", BIG, "Tổng thành tiền trên hóa đơn, USD."),
    ("Cước nhập", "SUM('Hóa đơn'[Cước])", BIG_USD, "Tổng cước, mỗi hóa đơn một lần."),
    ("Cước trên 1,000 USD hàng", "1000 * DIVIDE([Cước nhập], [Tiền hàng hóa đơn])", '#,0" USD"', "Cước phải trả cho mỗi 1,000 USD tiền hàng."),
    ("Hóa đơn tranh chấp", f"IF(NOT ISBLANK([Số hóa đơn]), CALCULATE([Số hóa đơn], KEEPFILTERS({DISPUTED})) + 0)", INT,
     "Hóa đơn có số PO hoặc ngày khác nhau giữa hai bảng nguồn, chưa chọn phía."),
    ("Tỷ lệ tranh chấp", "DIVIDE([Hóa đơn tranh chấp], [Số hóa đơn])", PCT, "Hóa đơn tranh chấp chia số hóa đơn."),
    ("Ngày nhận đủ hàng", "AVERAGE('Hóa đơn'[Số ngày nhận])", DAYS, "Bình quân số ngày từ ngày đặt đến lần nhận cuối."),
    ("Ngày nhận, PO đã khớp", f"CALCULATE([Ngày nhận đủ hàng], KEEPFILTERS({MATCHED}))", DAYS, "Chỉ tính PO đã khớp, dùng khi so nhà cung cấp."),
    ("Ngày trả tiền", "AVERAGE('Hóa đơn'[Số ngày trả])", DAYS,
     "Bình quân số ngày từ ngày hóa đơn đến ngày trả. Không dùng để xếp hạng nhà cung cấp."),
    ("Tỷ trọng có phê duyệt", "DIVIDE(CALCULATE([Tiền hàng hóa đơn], KEEPFILTERS('Hóa đơn'[Có phê duyệt] = 1)), [Tiền hàng hóa đơn])", PCT,
     "Giá trị PO có thông tin phê duyệt chia tổng giá trị PO. Không có thông tin chưa có nghĩa là chưa duyệt."),
    ("PO cước cao", f"IF(NOT ISBLANK([Số hóa đơn]), COUNTROWS({HIGH_FREIGHT}) + 0)", INT, "Số PO có cước trên 10 USD cho mỗi 1,000 USD hàng, gấp đôi mức chung."),
    ("Cước của PO cước cao", f"SUMX({HIGH_FREIGHT}, 'Hóa đơn'[Cước])", BIG_USD, "Tổng cước của các PO có cước cao."),
    ("Cước thường", "[Cước nhập] - [Cước của PO cước cao]", BIG_USD, "Cước của các PO còn lại."),
    ("Màu cước", f'IF([Cước trên 1,000 USD hàng] > 10, "{ORANGE}", "{BLUE}")', None, "Cam khi cước trên 10 USD cho mỗi 1,000 USD hàng."),
    ("Công nợ cuối tháng", f"{AT_DATE} RETURN IF(MIN('Lịch'[Ngày]) <= moc, CALCULATE(SUM('Hóa đơn'[Tiền]), REMOVEFILTERS('Lịch'), {UNPAID}))", BIG,
     "Tiền hàng của hóa đơn đã lập nhưng chưa trả ở ngày cuối kỳ đang chọn, muộn nhất 31/12/2024. Không có nợ mang sang từ năm 2023."),
    ("Hóa đơn chưa trả", f"{AT_DATE} RETURN CALCULATE(COUNTROWS('Hóa đơn'), REMOVEFILTERS('Lịch'), {UNPAID})", INT, "Số hóa đơn chưa trả ở ngày cuối kỳ."),
    ("Ngưỡng ngày", "SELECTEDVALUE('Ngưỡng nhận chậm'[Ngưỡng (ngày)], 12)", INT, "Ngưỡng nhận chậm do người xem chọn, mặc định 12 ngày."),
    ("Đơn nhận chậm", "VAR nguong = [Ngưỡng ngày] RETURN IF(NOT ISBLANK([Số hóa đơn]), CALCULATE([Số hóa đơn], KEEPFILTERS('Hóa đơn'[Số ngày nhận] > nguong)) + 0)",
     INT, "Đơn có số ngày nhận lớn hơn ngưỡng đang chọn."),
    ("Tỷ lệ nhận chậm", "DIVIDE([Đơn nhận chậm], [Số hóa đơn])", PCT, "Đơn nhận chậm chia số hóa đơn."),
    ("Tỷ lệ nhận chậm, PO đã khớp", f"CALCULATE([Tỷ lệ nhận chậm], KEEPFILTERS({MATCHED}))", PCT, "Dùng để so nhà cung cấp: chỉ tính PO đã khớp."),
    ("Mức nhận chậm chung", "CALCULATE([Tỷ lệ nhận chậm, PO đã khớp], REMOVEFILTERS('Nhà cung cấp'))", PCT, "Tỷ lệ nhận chậm của toàn chuỗi, để so nhà cung cấp."),
    ("Màu theo ngưỡng", f"IF(MAX('Hóa đơn'[Số ngày nhận]) > [Ngưỡng ngày], \"{ORANGE}\", \"{BLUE}\")", None, "Cam khi vượt ngưỡng nhận chậm."),
    ("Mức cảnh báo",
     ("VAR r = [Tỷ lệ nhận chậm, PO đã khớp] VAR chung = [Mức nhận chậm chung] "
     'RETURN SWITCH(TRUE(), ISBLANK(r), BLANK(), r >= 2 * chung && r > 0, "▲ Cần rà", r > chung, "Theo dõi", "Bình thường")'), None,
     "Cần rà khi tỷ lệ nhận chậm từ 2 lần mức chung; theo dõi khi cao hơn mức chung."),
    ("Màu cảnh báo", f'SWITCH([Mức cảnh báo], "▲ Cần rà", "{ORANGE}", "Theo dõi", "{GOLD}", "{INK}")', None, "Màu của mức cảnh báo."),
]
OLAP = [
    ("Giá trị OLAP", (f'SWITCH({OLAP_PICK}, "Lượng bán", [Lượng bán], "Giá bán bình quân", [Giá bán bình quân], '
     '"Tăng trưởng tháng", [Tăng trưởng tháng], [Doanh thu])'),
     Dynamic(f'SWITCH({OLAP_PICK}, "Giá bán bình quân", "#,0"" USD""", "Tăng trưởng tháng", "{GROWTH}", {scaled_dax()})'), "Đổi theo chỉ số người xem chọn."),
]
PROJECT = [
    ("Số dashboard", "COUNTROWS('Danh mục dashboard')", INT, "Số dashboard trong báo cáo."),
    ("Số biểu đồ", "SUM('Danh mục dashboard'[Biểu đồ])", INT, "Biểu đồ và bảng, không tính thẻ chỉ số và nút."),
    ("Số thẻ chỉ số", "SUM('Danh mục dashboard'[Thẻ])", INT, "Số thẻ chỉ số."),
    ("Số bộ lọc", "SUM('Danh mục dashboard'[Lọc])", INT, "Số slicer."),
    ("Số kiểu biểu đồ", "DISTINCTCOUNT('Loại biểu đồ'[Loại biểu đồ])", INT, "Số kiểu biểu đồ khác nhau."),
    ("Số lượng theo kiểu", "SUM('Loại biểu đồ'[Số])", INT, "Số biểu đồ theo kiểu."),
    ("Dòng trong kho", "SUM('Bảng kho'[Dòng])", BIG, "Tổng số dòng của các bảng trong kho."),
    ("Số bảng", "COUNTROWS('Bảng kho')", INT, "Số bảng chiều, sự kiện và bảng gom."),
    ("Số kiểm tra", "COUNTROWS('Kiểm tra')", INT, "Số kiểm tra chất lượng."),
    ("Kiểm tra đạt", "SUM('Kiểm tra'[Đạt])", INT, "Số kiểm tra đạt."),
    ("Kiểm tra chưa đạt", "[Số kiểm tra] - [Kiểm tra đạt]", INT, "Số kiểm tra chưa đạt."),
    ("Tỷ lệ kiểm tra đạt", "DIVIDE([Kiểm tra đạt], [Số kiểm tra])", PCT, "Kiểm tra đạt chia số kiểm tra."),
    ("Số vi phạm", "SUM('Kiểm tra'[Vi phạm])", INT, "Số dòng vi phạm của kiểm tra."),
    ("Mốc 100%", "1", PCT, "Giá trị lớn nhất của đồng hồ đo."),
]

SIGNED_PCT, SIGNED_INT = "+0%;-0%;0%", "+#,0;-#,0;0"
FILTER_COLUMNS = (MONTH, "'Cửa hàng'[Thành phố]", STORE, "'Phân khúc'[Nhóm hàng]", "'Phân khúc'[Hạng ABC]", "'Nhà cung cấp'[Nhà cung cấp]")
LABELS = [
    ("Nhãn kỳ dữ liệu", f'"Dữ liệu đến " & {text("CALCULATE([Ngày bán cuối], ALL())", "dd/MM/yyyy")}'),
    ("Nhãn cập nhật", "\"Kho dữ liệu dựng ngày \" & " + text("MAX('Lần chạy'[Ngày dựng kho])", "dd/MM/yyyy")),
    ("Nhãn bộ lọc", "VAR n = " + " + ".join(f"INT(ISFILTERED({c}))" for c in FILTER_COLUMNS)
     + ' RETURN IF(n = 0, "Đang xem: toàn chuỗi, cả kỳ", "Đang lọc theo " & n & " chiều")'),
    ("Phụ đề doanh thu", f'VAR g = [Tăng trưởng tháng cuối] RETURN IF(NOT ISBLANK(g), "T" & MONTH([Ngày bán cuối]) & " " & {text("g", GROWTH)} & " so với tháng trước")'),
    ("Màu phụ đề doanh thu", f'IF([Tăng trưởng tháng cuối] < 0, "{ORANGE}", "{BLUE}")'),
    ("Phụ đề lượng bán", f'"đơn vị, giá bình quân " & {text("[Giá bán bình quân]")} & " USD"'),
    ("Phụ đề nhập", f'"đơn vị, nhập trừ bán " & {text("[Nhập trừ bán]", SIGNED_INT)}'),
    ("Tháng bán cao nhất", f"MAXX({top(MONTH, '[Doanh thu]')}, {MONTH})"),
    ("Phụ đề tháng cao nhất", f"VAR v = MAXX({top(MONTH, '[Doanh thu]')}, [Doanh thu]) RETURN {text('v / 1E6')} & \" triệu USD\""),
    ("Phụ đề bình quân ngày", '"USD, trên " & [Số ngày có bán] & " ngày có bán"'),
    ("Tiêu đề xu hướng", ('"Doanh thu: cao nhất ở " & [Tháng bán cao nhất] & ", thấp nhất ở " & '
     f"MAXX({top(MONTH, '[Doanh thu]', order='ASC')}, {MONTH})")),
    ("Tiêu đề tăng trưởng", (f"VAR t = {top(MONTH, '[Tăng trưởng tháng]')} RETURN IF(ISEMPTY(t), \"Tăng trưởng so với tháng trước\", "
     f"\"Tăng trưởng tháng: mạnh nhất ở \" & MAXX(t, {MONTH}) & \" (\" & {text('MAXX(t, [Tăng trưởng tháng])', SIGNED_PCT)} & \")\")")),
    ("Tiêu đề thứ", (f"VAR t = {top(WEEKDAY, '[Doanh thu bình quân ngày]')} RETURN MAXX(t, 'Lịch'[Thứ]) & \" bán cao nhất: bình quân \" & "
     f"{text('MAXX(t, [Doanh thu bình quân ngày]) / 1E3')} & \" nghìn USD mỗi ngày\"")),
    ("Tiêu đề nhập bán", (f"VAR t = {top(MONTH, '[Nhập trừ bán]')} VAR v = MAXX(t, [Nhập trừ bán]) RETURN IF(v > 0, "
     f"\"Nhập vượt bán nhiều nhất ở \" & MAXX(t, {MONTH}) & \": \" & {text('v')} & \" đơn vị\", \"Bán nhiều hơn nhập ở mọi tháng đang chọn\")")),
    ("Tiêu đề thác nước", '[Tiêu đề nhập bán] & " (cột: nghìn đơn vị)"'),
    ("Tiêu đề cửa hàng tồn tăng", (f"VAR t = {top(STORE, '[Tồn tăng]', 3)} VAR v = SUMX(t, [Tồn tăng]) VAR a = [Tồn tăng] RETURN "
     f"IF(a > 0 && v < a, \"Ba cửa hàng đầu chiếm \" & {text('DIVIDE(v, a)', PCT)} & \" lượng tồn tăng\", \"Tồn tăng theo cửa hàng\")")),
    ("Phụ đề tồn cuối", f'"đơn vị, đầu kỳ có " & {text("[Tồn đầu kỳ]")}'),
    ("Phụ đề tồn tăng", f'"đơn vị, " & {text("[Tỷ lệ tồn tăng]", SIGNED_PCT)} & " so với đầu kỳ"'),
    ("Phụ đề tồn vượt bán", f'"mặt hàng, giữ " & {text("DIVIDE([Giá trị tồn vượt bán], 1E6)")} & " triệu USD"'),
    ("Phụ đề giá trị PO", f'"USD, " & {text("[Số hóa đơn]")} & " PO của " & DISTINCTCOUNT(\'Hóa đơn\'[vendor_key]) & " nhà cung cấp"'),
    ("Phụ đề phê duyệt", '"chỉ có ở đơn từ 100,000 USD"'),
    ("Phụ đề cước cao", f'"giữ " & {text("DIVIDE([Cước của PO cước cao], 1E3)")} & " nghìn USD cước"'),
    ("Phụ đề công nợ", f'"USD, " & {text("[Hóa đơn chưa trả]")} & " hóa đơn chưa trả"'),
    ("Phụ đề đối soát", f'{text("[Cặp lệch]")} & " cặp lệch, " & {text("[Tỷ lệ cặp hết tồn]", PCT)} & " cặp hết tồn"'),
    ("Trạng thái biên", '"Chưa công bố"'),
    ("Tiêu đề giá trị PO", (f"VAR t = {top(MONTH, '[Tiền hàng hóa đơn]')} RETURN \"Giá trị PO cao nhất ở \" & MAXX(t, {MONTH}) & \": \" & "
     f"{text('MAXX(t, [Tiền hàng hóa đơn]) / 1E6')} & \" triệu USD\"")),
    ("Tiêu đề cước", (f"VAR t = {top(MONTH, '[PO cước cao]')} VAR n = [PO cước cao] RETURN IF(n > 0, \"Cước cao bất thường nhiều nhất ở \" & MAXX(t, {MONTH}) "
     "& \": \" & MAXX(t, [PO cước cao]) & \" trên \" & n & \" PO\", \"Không có PO cước cao trong phạm vi chọn\")")),
    ("Tiêu đề công nợ", (f"VAR t = {top(MONTH, '[Công nợ cuối tháng]')} RETURN \"Công nợ cuối tháng cao nhất ở \" & MAXX(t, {MONTH}) & \": \" & "
     f"{text('MAXX(t, [Công nợ cuối tháng]) / 1E6')} & \" triệu USD\"")),
    ("Phụ đề hóa đơn", f'"tiền hàng " & {text("DIVIDE([Tiền hàng hóa đơn], 1E6)")} & " triệu USD"'),
    ("Phụ đề tranh chấp", f'{text("[Tỷ lệ tranh chấp]", PCT)} & " số hóa đơn, chưa chọn phía"'),
    ("Phụ đề cước", f'"mỗi 1,000 USD hàng trả " & {text("[Cước trên 1,000 USD hàng]")} & " USD"'),
    ("Phụ đề nhận chậm", f'{text("[Tỷ lệ nhận chậm]", PCT)} & " số đơn, quá " & [Ngưỡng ngày] & " ngày"'),
    ("Phụ đề ngày có tranh chấp", f'"gồm " & {text("[Hóa đơn tranh chấp]")} & " hóa đơn tranh chấp"'),
    ("Tiêu đề nhận hàng", f'"Thời gian nhận đủ hàng: " & {text("[Đơn nhận chậm]")} & " đơn quá " & [Ngưỡng ngày] & " ngày"'),
    ("Tiêu đề OLAP", f'{OLAP_PICK} & " theo địa điểm và thời gian"'),
    ("Tiêu đề OLAP chiều", f'{OLAP_PICK} & " theo chiều đang chọn"'),
    ("Tiêu đề cửa hàng", f'SELECTEDVALUE({STORE}, "Tất cả cửa hàng")'),
    ("Tiêu đề nhà cung cấp", "SELECTEDVALUE('Nhà cung cấp'[Nhà cung cấp], \"Tất cả nhà cung cấp\")"),
    ("Tiêu đề tooltip", (f"VAR d = SELECTEDVALUE('Lịch'[Ngày]) VAR m = SELECTEDVALUE({MONTH}) RETURN "
     f"SWITCH(TRUE(), NOT ISBLANK(d), {text('d', 'dd/MM/yyyy')}, NOT ISBLANK(m), \"Tháng \" & SUBSTITUTE(m, \"T\", \"\"), \"Phạm vi đang chọn\")")),
    ("Phụ đề kiểm tra", '[Kiểm tra đạt] & " trên " & [Số kiểm tra] & " kiểm tra đạt"'),
    ("Phụ đề dashboard", '[Số biểu đồ] & " biểu đồ, " & [Số bộ lọc] & " bộ lọc"'),
    ("Phụ đề kiểu biểu đồ", '"thuộc " & [Số kiểu biểu đồ] & " kiểu"'),
    ("Phụ đề dòng kho", '"dòng, trong " & [Số bảng] & " bảng"'),
    ("Nhãn trang chủ", (f"VAR t = {top(MONTH, '[Nhập trừ bán]')} VAR s = {top(STORE, '[Tồn tăng]', 3)} RETURN "
     f"\"Năm 2024 chuỗi nhập nhiều hơn bán \" & {text('[Tồn tăng]')} & \" đơn vị. \" & MAXX(t, {MONTH}) & \" dư nhiều nhất (\" & {text('MAXX(t, [Nhập trừ bán])')} "
     f"& \" đơn vị), và ba cửa hàng chiếm \" & {text('DIVIDE(SUMX(s, [Tồn tăng]), [Tồn tăng])', PCT)} & \" lượng tồn tăng.\"")),
]

FOLDERS = {"1. Bán": SALES, "2. Tăng trưởng": GROWTHS, "3. Nhập và tồn": STOCK, "4. Mua hàng": PURCHASING, "5. OLAP": OLAP, "6. Dự án": PROJECT,
           "7. Nhãn động": [(n, dax, None, "Nhãn hoặc tiêu đề đổi theo bộ lọc.") for n, dax in LABELS]}
MEASURES = [(folder, *m) for folder, items in FOLDERS.items() for m in items]
