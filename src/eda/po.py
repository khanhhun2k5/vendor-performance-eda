"""Đối soát PO giữa dòng nhận hàng (purchases) và hóa đơn nhà cung cấp (vendor_invoice).

Nguồn không có lượng đặt riêng nên đây là đối soát hai phía: hàng đã nhận và hóa đơn. Mỗi PO được nối theo hai cách:
nối thẳng bằng số PO, và nối qua ``audit_po_match``. Số liệu tính lại từ bảng staging, không lấy từ bảng ghép.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .style import ACCENT, BLUE, AutoTicks, GRAY, INK, figure, log_ticks, save, table, vn

CHECKS = {"vendor_number": "Mã nhà cung cấp", "quantity": "Lượng", "amount": "Tiền hàng", "po_date": "Ngày đặt",
          "invoice_date": "Ngày hóa đơn", "pay_date": "Ngày trả tiền"}
METHODS = {"exact": "Trùng cả số PO", "unique_group": "Nhóm NCC, lượng, tiền là duy nhất", "date_order": "Nhóm trùng, ghép theo thứ tự ngày"}


def compare(po: pd.DataFrame, invoice: pd.DataFrame, link: pd.DataFrame) -> pd.DataFrame:
    """Nối PO với hóa đơn theo ``link`` (po_number, row_no) rồi so từng tiêu chí; giữ cả bản ghi không nối được.

    Cột ``sai_<tiêu chí>`` chỉ đúng nghĩa ở dòng có đủ hai phía (``_merge == 'both'``).
    """
    d = (po.merge(link, on="po_number", how="left")
         .merge(invoice, on="row_no", how="outer", suffixes=("_po", "_inv"), indicator=True))
    both = d["_merge"].eq("both")
    for c in CHECKS:
        d[f"sai_{c}"] = both & d[f"{c}_po"].ne(d[f"{c}_inv"])
    d["lech_tien"] = d["amount_inv"] - d["amount_po"]
    return d


def _load(s) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    po = s.q("""SELECT po_number, min(vendor_number) AS vendor_number, sum(quantity)::BIGINT AS quantity,
            sum(dollars_cents)::DOUBLE / 100 AS amount, min(po_date)::DATE AS po_date, min(invoice_date)::DATE AS invoice_date,
            min(pay_date)::DATE AS pay_date, min(receiving_date)::DATE AS first_receipt, max(receiving_date)::DATE AS last_receipt,
            count(*) FILTER (dollars_cents <> quantity * purchase_price_cents) AS bad_lines,
            count(*) FILTER (receiving_date < po_date) AS early_lines
        FROM g.purchases GROUP BY 1""")
    inv = s.q("""SELECT row_no, po_number AS invoice_po_number, vendor_number, quantity::BIGINT AS quantity,
            dollars_cents::DOUBLE / 100 AS amount, po_date::DATE AS po_date, invoice_date::DATE AS invoice_date,
            pay_date::DATE AS pay_date FROM g.vendor_invoice""")
    audit = s.q("""SELECT po_number, invoice_row_no AS row_no, method, confidence, needs_review FROM w.audit_po_match
        WHERE po_number IS NOT NULL AND invoice_row_no IS NOT NULL""")
    return po, inv, audit


def reconcile(s) -> None:
    """Tổng kiểm soát, sai lệch từng tiêu chí theo hai cách nối, mức tin cậy của bảng ghép và danh sách cần rà."""
    po, inv, audit = _load(s)
    by_number = po[["po_number"]].merge(inv[["row_no", "invoice_po_number"]], left_on="po_number",
                                        right_on="invoice_po_number")[["po_number", "row_no"]]
    joins = {"Nối theo số PO": compare(po, inv, by_number),
             "Nối qua bảng ghép": compare(po, inv, audit[["po_number", "row_no"]])}

    total = pd.DataFrame([(n, f(po), f(inv)) for n, f in (
        ("Số PO, số hóa đơn", len), ("Lượng", lambda d: d["quantity"].sum()), ("Tiền hàng (USD)", lambda d: d["amount"].sum()),
        ("Số nhà cung cấp", lambda d: d["vendor_number"].nunique()))], columns=["Tổng kiểm soát", "Nhận hàng", "Hóa đơn"])
    total["Chênh lệch"] = (total["Hóa đơn"] - total["Nhận hàng"]).round(2) + 0.0
    table(total, "1_8_doi_soat_tong")

    rows = []
    for name, d in joins.items():
        ok = d["_merge"].eq("both")
        rows.append({"Cách nối": name, "Cặp nối được": ok.sum(), "PO hoặc hóa đơn lẻ": (~ok).sum()}
                    | {f"Sai {t.lower()}": d[f"sai_{c}"].sum() for c, t in CHECKS.items()}
                    | {"Tổng lệch tiền, có bù trừ (USD)": round(d["lech_tien"].sum(), 2) + 0.0,
                       "Tổng lệch tiền tuyệt đối (USD)": round(d["lech_tien"].abs().sum(), 2)})
    table(pd.DataFrame(rows).set_index("Cách nối").T.rename_axis("Chỉ tiêu").reset_index(), "1_9_doi_soat_tieu_chi")

    m = joins["Nối qua bảng ghép"].merge(audit[["row_no", "method", "confidence", "needs_review"]], on="row_no")
    g = m.groupby("method").agg(n=("row_no", "size"), amount=("amount_po", "sum"), review=("needs_review", "sum")).reindex(list(METHODS))
    g.insert(2, "share", g["amount"] / g["amount"].sum() * 100)
    table(g.rename(index=METHODS).reset_index().set_axis(
        ["Cách ghép", "Số cặp", "Tiền hàng (USD)", "% tiền hàng", "Cặp cần rà"], axis=1), "1_10_doi_soat_cach_ghep")

    # hai quy tắc cuối tính cho cả hai cách nối: quy tắc nào cho cùng kết quả thì không giúp phân biệt cách nối đúng
    a, b = joins.values()
    wrong = a["sai_vendor_number"]
    table(pd.DataFrame([
        ("Dòng nhận có tiền khác lượng nhân đơn giá", *[int(po["bad_lines"].sum())] * 2),
        ("Dòng nhận trước ngày đặt", *[int(po["early_lines"].sum())] * 2),
        ("Hóa đơn trả tiền trước ngày hóa đơn", *[int((inv["pay_date"] < inv["invoice_date"]).sum())] * 2),
        ("Hóa đơn lập trước lần nhận cuối của PO", *[int((d["invoice_date_inv"] < d["last_receipt"]).sum()) for d in (a, b)]),
        (f"Lệch ngày đặt trong {vn(wrong.sum())} hóa đơn sai số PO",
         int(a.loc[wrong, "sai_po_date"].sum()), int(b.loc[b["row_no"].isin(a.loc[wrong, "row_no"]), "sai_po_date"].sum())),
    ], columns=["Quy tắc", *joins]), "1_11_doi_soat_quy_tac")

    bad = m[m["po_number"].ne(m["invoice_po_number"]) | m["needs_review"].eq(1)].sort_values("amount_po", ascending=False)
    table(bad[["po_number", "invoice_po_number", "row_no", "vendor_number_po", "quantity_po", "amount_po", "po_date_po", "po_date_inv",
               "invoice_date_po", "invoice_date_inv", "method", "confidence", "needs_review"]].set_axis(
        ["PO đúng", "PO ghi trên hóa đơn", "Dòng hóa đơn", "Mã NCC", "Lượng", "Tiền hàng (USD)", "Ngày đặt (PO)", "Ngày đặt (hóa đơn)",
         "Ngày hóa đơn (PO)", "Ngày hóa đơn (hóa đơn)", "Cách ghép", "Độ tin cậy", "Cần rà"], axis=1),
        "1_12_danh_sach_po_can_ra", show=False)
    _plot_amount(joins)
    _plot_checks(joins)


def _plot_amount(joins: dict[str, pd.DataFrame]) -> None:
    fig, axes = figure("Biểu đồ phân tán: tiền hàng trên PO và trên hóa đơn theo hai cách nối", 1, 2, size=(14, 6.6), sharey=True)
    for ax, (name, d) in zip(axes, joins.items()):
        d = d[d["_merge"].eq("both")]
        lim = (d[["amount_po", "amount_inv"]].min().min() * 0.7, d[["amount_po", "amount_inv"]].max().max() * 1.4)
        ax.plot(lim, lim, color=INK, lw=1.4, zorder=1)
        bad = int(d["sai_amount"].sum())
        for wrong, color, label in ((False, BLUE, "Khớp tiền"), (True, ACCENT, "Lệch tiền")):
            k = d["sai_amount"].eq(wrong)
            ax.scatter(d.loc[k, "amount_po"], d.loc[k, "amount_inv"], s=14, color=color, alpha=0.45, lw=0, rasterized=True,
                       label=label)
        ax.set(xscale="log", yscale="log", xlim=lim, ylim=lim, title=f"{name}: {vn(len(d) - bad)} cặp khớp, {vn(bad)} cặp lệch",
               xlabel="Tiền hàng theo PO (USD, thang log)")
        ax.xaxis.set_major_formatter(log_ticks())
        ax.yaxis.set_major_formatter(log_ticks())
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=2, markerscale=3)
    axes[0].set_ylabel("Tiền hàng theo hóa đơn (USD, thang log)")
    save(fig, "1_5_doi_soat_tien_po")


def _plot_checks(joins: dict[str, pd.DataFrame]) -> None:
    fig, ax = figure("Biểu đồ thanh nhóm: số cặp PO và hóa đơn lệch theo từng tiêu chí đối soát", size=(13, 6.6))
    y = np.arange(len(CHECKS))
    for off, (name, d), color in ((-0.2, list(joins.items())[0], ACCENT), (0.2, list(joins.items())[1], BLUE)):
        v = np.array([d[f"sai_{c}"].sum() for c in CHECKS])
        ax.barh(y + off, v, 0.38, color=color, label=name)
        for i, n in enumerate(v):
            ax.text(n + 12, i + off, vn(n), va="center", fontsize=14)
    ax.set_yticks(y, list(CHECKS.values()))
    ax.invert_yaxis()
    ax.axvline(0, color=GRAY, lw=1.2)
    ax.set(xlabel=f"Số cặp lệch trên {vn(len(next(iter(joins.values()))))} cặp", xlim=(0, None))
    ax.xaxis.set_major_formatter(AutoTicks())
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower center", ncols=2)
    save(fig, "1_6_doi_soat_tieu_chi")
