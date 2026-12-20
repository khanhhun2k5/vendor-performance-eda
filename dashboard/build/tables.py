"""Khai báo bảng, quan hệ và phân cấp của mô hình Power BI."""
from __future__ import annotations

HIDE = {"hide": True}
SUM = {"sum": True}         # cột cộng được: ẩn, chỉ dùng qua measure


def key(name: str) -> tuple:
    return name, name, "i", HIDE


def same(name: str, kind: str = "s", **opt) -> tuple:
    return name, name, kind, opt


# tên bảng: (tệp Parquet, [(tên cột, cột nguồn, kiểu, tùy chọn)]); kiểu: i số nguyên, f số thực, s chữ, d ngày
TABLES: dict[str, tuple[str, list[tuple]]] = {
    "Lịch": ("ngay", [
        same("Ngày", "d", key=True), same("Năm", "i"), same("Quý", sort="Thứ tự quý"), same("Thứ tự quý", "i", hide=True),
        same("Tháng", sort="Thứ tự tháng"), same("Thứ tự tháng", "i", hide=True), same("Đầu tháng", "d", hide=True),
        same("Thứ", sort="Thứ tự thứ"), same("Thứ tự thứ", "i", hide=True)]),
    "Cửa hàng": ("cua_hang", [
        same("store_key", "i", hide=True, key=True), same("Số cửa hàng", "i"), same("Thành phố"), same("Cửa hàng"), same("Kỳ hoạt động")]),
    "Nhà cung cấp": ("nha_cung_cap", [same("vendor_key", "i", hide=True, key=True), same("Mã nhà cung cấp", "i"), same("Nhà cung cấp")]),
    "Phân khúc": ("phan_khuc", [same("segment_key", "i", hide=True, key=True), same("Nhóm hàng"), same("Hạng ABC")]),
    "Mặt hàng": ("mat_hang", [
        same("product_key", "i", hide=True, key=True), key("segment_key"), same("Mã hàng", "i"), same("Mặt hàng"),
        same("Dải giá", sort="Thứ tự giá"), same("Thứ tự giá", "i", hide=True)]),
    "Bán ngày": ("ban_ngay", [
        same("Ngày", "d", hide=True), key("store_key"), key("segment_key"), ("Lượng", "quantity", "i", SUM), ("Tiền", "amount", "f", SUM)]),
    "Bán tháng": ("ban_thang", [
        same("Ngày", "d", hide=True), key("store_key"), key("product_key"), key("vendor_key"),
        ("Lượng", "quantity", "i", SUM), ("Tiền", "amount", "f", SUM)]),
    "Nhập tháng": ("nhap_thang", [
        same("Ngày", "d", hide=True), key("store_key"), key("vendor_key"), key("segment_key"),
        ("Lượng", "quantity", "i", SUM), ("Tiền", "amount", "f", SUM)]),
    "Tồn tháng": ("ton_thang", [same("Ngày", "d", hide=True), key("store_key"), key("segment_key"), ("Lượng", "quantity", "i", SUM)]),
    "Tồn kỳ": ("ton_ky", [
        key("store_key"), key("product_key"), ("Đầu", "begin_qty", "i", SUM), ("Nhận", "received_qty", "i", SUM), ("Bán", "sold_qty", "i", SUM),
        ("Cuối", "end_qty", "i", SUM), ("Có mốc cuối", "in_end", "i", SUM), ("Giá trị cuối", "end_value", "f", SUM)]),
    "Hóa đơn": ("hoa_don", [
        same("Số PO", "i"), key("vendor_key"), same("Ngày hóa đơn", "d"), same("Ngày đặt", "d"), ("Số ngày nhận", "days_receipt", "i", {}),
        ("Số ngày trả", "days_pay", "i", {}), ("Tiền", "amount", "f", SUM), ("Cước", "freight", "f", SUM), ("Có phê duyệt", "has_approval", "i", SUM),
        same("Trạng thái PO"), ("Cỡ đơn (USD)", "Cỡ đơn", "s", {"sort": "Thứ tự cỡ đơn"}), same("Thứ tự cỡ đơn", "i", hide=True)]),
    "Kiểm tra": ("kiem_tra", [
        same("Mã kiểm tra"), same("Giai đoạn"), same("Mức"), ("Đạt", "passed", "i", SUM), ("Vi phạm", "violations", "i", SUM), same("Nội dung kiểm tra")]),
    "Bảng kho": ("bang_kho", [same("Bảng"), same("Loại bảng"), ("Dòng", "rows", "i", SUM)]),
    "Định nghĩa": ("dinh_nghia", [same("Chỉ số"), same("Cách tính"), same("Đơn vị")]),
    "Danh mục dashboard": ("danh_muc", [
        same("Thứ tự", "i", hide=True), same("Dashboard", sort="Thứ tự"), same("Loại"), same("Câu hỏi"), same("Người dùng"),
        ("Biểu đồ", "Số biểu đồ", "i", SUM), ("Thẻ", "Số thẻ chỉ số", "i", SUM), ("Lọc", "Số bộ lọc", "i", SUM)]),
    "Loại biểu đồ": ("loai_bieu_do", [same("Loại biểu đồ"), same("Dashboard"), ("Số", "Số lượng", "i", SUM)]),
    "Lần chạy": ("lan_chay", [same("Ngày dựng kho", "d")]),
}


def _links(fact: str, *dims: tuple[str, str, str]) -> list[tuple[str, str, str, str]]:
    return [(fact, own, dim, other) for own, dim, other in dims]


DATE, STORE = ("Ngày", "Lịch", "Ngày"), ("store_key", "Cửa hàng", "store_key")
VENDOR, SEGMENT = ("vendor_key", "Nhà cung cấp", "vendor_key"), ("segment_key", "Phân khúc", "segment_key")
PRODUCT = ("product_key", "Mặt hàng", "product_key")
RELATIONSHIPS = [
    *_links("Bán ngày", DATE, STORE, SEGMENT), *_links("Bán tháng", DATE, STORE, PRODUCT, VENDOR), *_links("Mặt hàng", SEGMENT),
    *_links("Nhập tháng", DATE, STORE, VENDOR, SEGMENT), *_links("Tồn tháng", DATE, STORE, SEGMENT), *_links("Tồn kỳ", STORE, PRODUCT),
    *_links("Hóa đơn", ("Ngày hóa đơn", "Lịch", "Ngày"), VENDOR), *_links("Loại biểu đồ", ("Dashboard", "Danh mục dashboard", "Dashboard")),
]
HIERARCHIES = {"Lịch": ("Thời gian", ["Năm", "Quý", "Tháng", "Ngày"]), "Cửa hàng": ("Địa điểm", ["Thành phố", "Cửa hàng"])}

# Bảng tính bằng DAX, không nối với bảng nào: lựa chọn của người xem.
CALCULATED = {
    "Chọn chỉ số": (
        ('DATATABLE("Chỉ số xem", STRING, "Thứ tự", INTEGER, '
        '{{"Doanh thu", 1}, {"Lượng bán", 2}, {"Giá bán bình quân", 3}, {"Tăng trưởng tháng", 4}})'),
        [same("Chỉ số xem", sort="Thứ tự"), same("Thứ tự", "i", hide=True)]),
    "Ngưỡng nhận chậm": ('SELECTCOLUMNS(GENERATESERIES(8, 14, 1), "Ngưỡng (ngày)", [Value])', [same("Ngưỡng (ngày)", "i")]),
}
# Field parameter: (nhãn, bảng, cột)
FIELD_PARAM = ("Chọn chiều", [
    ("Thành phố", "Cửa hàng", "Thành phố"), ("Cửa hàng", "Cửa hàng", "Cửa hàng"), ("Nhà cung cấp", "Nhà cung cấp", "Nhà cung cấp"),
    ("Mặt hàng", "Mặt hàng", "Mặt hàng"), ("Dải giá", "Mặt hàng", "Dải giá"), ("Hạng ABC", "Phân khúc", "Hạng ABC"),
    ("Nhóm hàng", "Phân khúc", "Nhóm hàng")])
