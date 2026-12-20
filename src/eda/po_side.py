"""Kiểm định phía nào ghi sai số PO: bảng nhận hàng hay hóa đơn, chỉ dùng dữ liệu của kho.

Số PO gắn với ngày đặt, ngày hóa đơn và ngày trả (phần đầu phiếu). Nhà cung cấp, lượng, tiền, ngày nhận và cước là
nội dung. Hai phía gán phần đầu khác nhau cho cùng nội dung. Giai đoạn trước điểm gãy, hai phía trùng nhau, là chuẩn:
nếu nội dung có liên hệ với phần đầu thì phía nào giữ liên hệ đó sau điểm gãy là phía đúng.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from scipy.special import xlogy
from sklearn.compose import make_column_transformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from statsmodels.stats.multitest import multipletests

from .po import _load
from .style import ACCENT, BLUE, INK, AutoTicks, figure, pv, save, table

HEAD = {"po_date": "Ngày đặt", "invoice_date": "Ngày hóa đơn", "pay_date": "Ngày trả tiền"}
BODY = {"first_receipt": "Ngày nhận đầu", "last_receipt": "Ngày nhận cuối", "quantity": "Lượng", "amount": "Tiền hàng",
        "freight_rate": "Tỷ lệ cước"}
SIDES = {"po": "Nhận hàng", "inv": "Hóa đơn"}
NUMERIC = ["first_receipt", "last_receipt", "log_quantity", "log_amount", "freight_rate"]


def change_point(y) -> tuple[int, float]:
    """Vị trí đầu tiên của đoạn sau và log tỉ số hợp lý của mô hình Bernoulli có một điểm gãy."""
    y = np.asarray(y, dtype=float)
    n, k, c = len(y), np.arange(1, len(y)), y.cumsum()

    def ll(s, m):
        return xlogy(s, s / m) + xlogy(m - s, 1 - s / m)

    gain = ll(c[:-1], k) + ll(c[-1] - c[:-1], n - k) - ll(c[-1], n)
    return int(gain.argmax()) + 1, float(gain.max())


def week_rank_corr(d: pd.DataFrame, a: str, b: str) -> float:
    """Tương quan hạng giữa hai cột sau khi bỏ trung bình của từng đợt đặt hàng."""
    r = d.groupby("week")[[a, b]].rank()
    r -= r.groupby(d["week"]).transform("mean")
    return float(r[a].corr(r[b]))


def shuffle(d: pd.DataFrame, col: str, rng) -> np.ndarray:
    """Hoán vị một cột trong từng đợt đặt hàng."""
    return d.groupby("week")[col].transform(lambda v: rng.permutation(v.to_numpy())).to_numpy()


def _pairs(s) -> pd.DataFrame:
    po, inv, audit = _load(s)
    freight = s.q("SELECT row_no, freight_cents::DOUBLE / dollars_cents AS freight_rate FROM g.vendor_invoice")
    d = (po.merge(audit[["po_number", "row_no", "method"]], on="po_number").merge(inv, on="row_no", suffixes=("_po", "_inv"))
         .merge(freight, on="row_no").rename(columns={"vendor_number_po": "vendor", "quantity_po": "quantity", "amount_po": "amount"})
         .sort_values("po_number", ignore_index=True))
    start = d["po_date_po"].min()                                                # mỗi đợt đặt bắt đầu vào cùng một thứ
    d["week"] = (d["po_date_po"] - start).dt.days // 7
    assert d["week"].eq((d["po_date_inv"] - start).dt.days // 7).all(), "có cặp nằm ở hai đợt đặt khác nhau"
    for c in [f"{h}_{k}" for h in HEAD for k in SIDES] + ["first_receipt", "last_receipt"]:
        d[f"raw_{c}"], d[c] = d[c], (d[c] - start).dt.days - d["week"] * 7
    d["log_quantity"], d["log_amount"] = np.log(d["quantity"]), np.log(d["amount"])
    d["swapped"] = d["po_number"].ne(d["invoice_po_number"])
    d["differs"] = d["swapped"] | np.any([d[f"{h}_po"].ne(d[f"{h}_inv"]) for h in HEAD], axis=0)
    return d


def _model(kind: str):
    prep = make_column_transformer((OneHotEncoder(handle_unknown="ignore", min_frequency=15), ["vendor"]), (StandardScaler(), NUMERIC))
    return make_pipeline(prep, LogisticRegression(C=0.01, max_iter=2000) if kind == "logit" else
                         RandomForestClassifier(400, min_samples_leaf=40, random_state=0, n_jobs=-1))


def side_tests(s, draws: int = 2000) -> None:
    """Điểm gãy, tính ngẫu nhiên của hoán đổi, liên hệ nội dung với ngày và tỉ số hợp lý giữa hai phía."""
    rng, d = np.random.default_rng(0), _pairs(s)
    cut, gain = change_point(d["differs"])
    first_swap = int(d["po_number"][d["swapped"]].min())
    post = d[d["po_number"] >= first_swap]
    # ngày thứ 7 của đợt chỉ có ở hai đợt đặt bổ sung nên không thuộc nền chuẩn
    pre = d.iloc[:cut][lambda t: t["po_date_po"] < 6]

    fixed = [int((shuffle(post, "po_number", rng) == post["po_number"]).sum()) for _ in range(draws)]
    same = [int((shuffle(post, "po_date_po", rng) == post["po_date_po"]).sum()) for _ in range(draws)]
    rows = [("PO đầu tiên sau điểm gãy", d["po_number"][cut], "", f"log tỉ số hợp lý {gain:.0f}".replace(".", ",")),
            ("PO đầu tiên bị đổi số", first_swap, "", "")]
    for name, obs, sim in (("Cặp trùng số PO sau khi đổi số", int((~post["swapped"]).sum()), fixed),
                           ("Cặp trùng ngày đặt sau khi đổi số", int(post["po_date_po"].eq(post["po_date_inv"]).sum()), same)):
        lo, hi = np.percentile(sim, [2.5, 97.5])
        rows.append((name, obs, round(np.mean(sim), 1), f"{lo:.0f} đến {hi:.0f}"))
    for k, name in SIDES.items():
        num = "po_number" if k == "po" else "invoice_po_number"
        rows.append((f"Lần số PO tăng mà ngày đặt giảm, phía {name.lower()}",
                     int(d.sort_values(num)[f"raw_po_date_{k}"].diff().dt.days.lt(0).sum()), "", ""))
    table(pd.DataFrame(rows, columns=["Chỉ tiêu", "Quan sát", "Kỳ vọng nếu ngẫu nhiên", "Khoảng 95% hoặc ghi chú"]).astype(str),
          "1_13_diem_gay_so_po")

    rows = []
    for b, bn in BODY.items():
        for h, hn in HEAD.items():
            r = [week_rank_corr(pre, b, f"{h}_po"), *(week_rank_corr(post, b, f"{h}_{k}") for k in SIDES)]
            rows.append([bn, hn, *r, *(2 * stats.norm.sf(abs(v) * np.sqrt(n - 1)) for v, n in zip(r, (len(pre), len(post), len(post))))])
    t = pd.DataFrame(rows, columns=["Nội dung", "Phần đầu", "r chuẩn", "r nhận hàng", "r hóa đơn", "p1", "p2", "p3"])
    holm = multipletests(t[["p1", "p2", "p3"]].to_numpy().ravel(), method="holm")[1].reshape(-1, 3)
    for j, c in enumerate(("p Holm chuẩn", "p Holm nhận hàng", "p Holm hóa đơn")):
        t[c] = [pv(v) for v in holm[:, j]]
    table(t.drop(columns=["p1", "p2", "p3"]), "1_14_lien_he_noi_dung_ngay")

    feats, rows, null, score = ["vendor", *NUMERIC], [], {}, {}
    at, y = np.arange(len(post)), pre["po_date_po"].to_numpy()
    prior = np.bincount(y, minlength=6) / len(y)
    for kind, name in (("logit", "Logistic đa lớp"), ("forest", "Rừng ngẫu nhiên")):
        cv = cross_val_predict(_model(kind), pre[feats], y, groups=pre["week"], cv=GroupKFold(8), method="predict_proba")
        lift = np.log(cv[np.arange(len(y)), y] / prior[y])
        logp = np.log(_model(kind).fit(pre[feats], y).predict_proba(post[feats]))
        null[kind] = np.array([logp[at, shuffle(post, "po_date_po", rng)].sum() for _ in range(draws)])
        score[kind] = {k: logp[at, post[f"po_date_{k}"]].sum() for k in SIDES}
        p = {k: (1 + (null[kind] >= v).sum()) / (draws + 1) for k, v in score[kind].items()}
        rows.append((name, lift.mean(), lift.std(ddof=1) / np.sqrt(len(lift)), score[kind]["po"], score[kind]["inv"],
                     score[kind]["po"] - score[kind]["inv"], pv(p["po"]), pv(p["inv"]), "Có" if lift.mean() > 0 else "Không"))
    table(pd.DataFrame(rows, columns=["Mô hình", "Lợi ích CV (nat/PO)", "Sai số chuẩn", "Log hợp lý nhận hàng", "Log hợp lý hóa đơn",
                                      "Log tỉ số hợp lý", "p hoán vị nhận hàng", "p hoán vị hóa đơn", "Mô hình dự báo được"]), "1_15_ti_so_hop_ly_hai_phia")

    n = post.groupby(["vendor", "week"])["po_number"].transform("size")
    w = post.assign(sole=np.where(n.eq(1), "x", ""))[post["swapped"]].sort_values("amount", ascending=False)
    table(w[["row_no", "vendor", "quantity", "amount", "po_number", "invoice_po_number", "raw_po_date_po", "raw_po_date_inv", "method", "sole"]]
          .assign(result="Chưa xác định được").set_axis(
        ["Dòng hóa đơn", "Mã NCC", "Lượng", "Tiền hàng (USD)", "Số PO phía nhận hàng", "Số PO phía hóa đơn", "Ngày đặt phía nhận hàng",
         "Ngày đặt phía hóa đơn", "Cách ghép", "Duy nhất theo NCC và đợt đặt", "Phía ghi sai"], axis=1), "1_16_ket_qua_ra_po", show=False)
    _plot(d, null["logit"], score["logit"])


def _plot(d: pd.DataFrame, null: np.ndarray, score: dict[str, float]) -> None:
    fig, (a, b) = figure("Biểu đồ đường tỷ lệ lệch theo đợt đặt và biểu đồ tần suất phân phối hoán vị", 1, 2, size=(15, 6.4))
    g = d.groupby("week")[["swapped", "differs"]].mean() * 100
    a.plot(g.index + 1, g["differs"], color=BLUE, lw=2.4, label="Lệch số PO hoặc ngày")
    a.plot(g.index + 1, g["swapped"], color=ACCENT, lw=2.4, ls="--", label="Lệch số PO")
    a.set(title="Tỷ lệ cặp lệch theo đợt đặt", xlabel="Đợt đặt hàng (tuần)", ylabel="Tỷ lệ cặp (%)")
    b.hist(null, bins=40, color="#C9D3DE", label="Ngày đặt hoán vị trong đợt")
    for k, color, ls in (("po", BLUE, "-"), ("inv", ACCENT, "--")):
        b.axvline(score[k], color=color, lw=2.6, ls=ls, label=f"Phía {SIDES[k].lower()}")
    b.set(title="Log hợp lý của ngày đặt, mô hình logistic", xlabel="Tổng log hợp lý", ylabel="Số lần hoán vị")
    for ax in (a, b):
        for x in (ax.xaxis, ax.yaxis):
            x.set_major_formatter(AutoTicks())
        ax.spines[["left", "bottom"]].set_color(INK)
    fig.legend(loc="outside lower center", ncols=5, fontsize=13)
    save(fig, "1_7_kiem_dinh_phia_sai_po")
