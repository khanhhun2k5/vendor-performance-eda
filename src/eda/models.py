"""PCA, phân tích nhân tố, phân cụm và phân lớp cho mặt hàng, cửa hàng. Dùng scikit-learn, SciPy và gói psych của R."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import seaborn as sns
from scipy.cluster import hierarchy
from scipy.stats import bootstrap
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.compose import make_column_transformer
from sklearn.decomposition import PCA
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (adjusted_rand_score, average_precision_score, balanced_accuracy_score, brier_score_loss, calinski_harabasz_score,
                             confusion_matrix, davies_bouldin_score, f1_score, precision_recall_curve, precision_score, recall_score,
                             roc_auc_score, silhouette_score)
from sklearn.mixture import GaussianMixture
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_validate, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier
from statsmodels.stats.contingency_tables import mcnemar

from .style import (ACCENT, BLUE, AutoTicks, DIV, GRAY, INK, LIGHT, NAVY, SEQ, TMP, figure, log_ticks, math, pv, run_r, save, table, ticks, vn)

SEED = 2024
PALETTE = [NAVY, ACCENT, LIGHT, "#7A7672", "#82143D", "#F7931E"]
FACTOR_VARS = {"price": "Giá bán", "margin": "Biên đơn vị", "begin_qty": "Tồn đầu", "received": "Nhập", "sold": "Bán", "end_qty": "Tồn cuối",
               "stores": "Số cửa hàng bán", "months": "Số tháng có bán"}
SKU_CLUSTER = {"price": "Giá bán", "daily_sold": "Bán bình quân ngày", "cover": "Số ngày tồn"}
STORE_CLUSTER = {"daily_sold": "Bán bình quân ngày", "sku_sold": "Số mặt hàng có bán", "cover": "Số ngày tồn", "growth": "Tồn tăng so với bán (%)"}


# ---------------------------------------------------------------- PCA và FA
def _factor_data(s) -> pd.DataFrame:
    """Biến đã đưa về log (trừ biên) của mặt hàng có bán và có giá. Không dùng doanh thu, số ngày tồn vì suy ra được từ biến khác."""
    reach = s.q("""SELECT p.brand, count(*) FILTER (b.sold_qty > 0)::DOUBLE AS stores, any_value(m.months)::DOUBLE AS months
        FROM w.agg_stock_balance b JOIN w.dim_product p USING (product_key)
        LEFT JOIN (SELECT product_key, count(*) AS months FROM w.agg_sales_month WHERE quantity > 0 GROUP BY 1) m USING (product_key) GROUP BY 1""")
    k = s.sku.merge(reach, on="brand")
    k = k[(k["sold"] > 0) & (k["price"] > 0) & k["margin"].notna()]
    x = k[list(FACTOR_VARS)].copy()
    cols = [c for c in x if c != "margin"]
    x[cols] = np.log1p(x[cols])
    return x.rename(columns=FACTOR_VARS).assign(slow=k["slow"])


def pca(s) -> None:
    """PCA trên ma trận tương quan: phương sai giải thích, hệ số tải và biplot."""
    x = _factor_data(s)
    slow = x.pop("slow").to_numpy()
    z = StandardScaler().fit_transform(x)
    m = PCA().fit(z)
    score, load = m.transform(z), m.components_.T * np.sqrt(m.explained_variance_)
    names = [f"PC{i + 1}" for i in range(x.shape[1])]
    table(pd.DataFrame({"Thành phần": names, "Trị riêng": m.explained_variance_, "% phương sai": m.explained_variance_ratio_ * 100,
                        "% lũy kế": m.explained_variance_ratio_.cumsum() * 100}), "3_23_pca_phuong_sai")
    table(pd.DataFrame(load[:, :3], columns=names[:3]).assign(**{"Biến": x.columns}).loc[:, ["Biến", *names[:3]]], "3_24_pca_he_so_tai")

    fig, (a, b) = figure("Biểu đồ scree và biplot PCA: chỉ tiêu của mặt hàng", 1, 2, size=(15.5, 7), width_ratios=[2, 3])
    v = m.explained_variance_ratio_ * 100
    a.bar(names, v, color=BLUE, width=0.65)
    a.plot(names, v.cumsum(), color=ACCENT, marker="o", ms=7, label="Lũy kế")
    for i, p in enumerate(v):
        a.text(i, p + (4 if i == 0 else 1.5), vn(p), ha="center", fontsize=13)
    a.set(ylabel="% phương sai giải thích", ylim=(0, 108), title="Scree")
    a.legend(loc="center right")
    for flag, col, lab in ((False, GRAY, "Còn lại"), (True, LIGHT, "Tồn chậm")):
        b.scatter(*score[slow == flag, :2].T, s=7, color=col, alpha=0.4, lw=0, rasterized=True, label=lab)
    scale = np.abs(score[:, :2]).max() * 0.8
    for i, c in enumerate(x.columns):
        end = load[i, :2] * scale
        b.annotate("", end, (0, 0), arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=2))
    _spread_labels(b, load[:, :2] * scale * 1.06, list(x.columns))
    b.axhline(0, color=INK, lw=0.8)
    b.axvline(0, color=INK, lw=0.8)
    b.set(xlim=(None, b.get_xlim()[1] + 1.6), xlabel=f"PC1 ({vn(v[0], 1)}%)", ylabel=f"PC2 ({vn(v[1], 1)}%)", title="Biplot")
    b.legend(markerscale=4, loc="lower left")
    for ax in (b.xaxis, b.yaxis):
        ax.set_major_formatter(AutoTicks())
    save(fig, "3_11_pca")


def _spread_labels(ax, pos: np.ndarray, labels: list[str]) -> None:
    """Ghi nhãn mũi tên, đẩy dọc các nhãn cùng phía khi chúng cách nhau dưới 5% chiều cao trục."""
    lo, hi = ax.get_ylim()
    gap = (hi - lo) * 0.055
    for side in (pos[:, 0] >= 0, pos[:, 0] < 0):
        idx = np.flatnonzero(side)
        idx = idx[np.argsort(pos[idx, 1])]
        y = pos[idx, 1].copy()
        for j in range(1, len(y)):
            y[j] = max(y[j], y[j - 1] + gap)
        y -= (y - pos[idx, 1]).mean() if len(y) else 0
        for i, yy in zip(idx, y):
            right = pos[i, 0] >= 0
            ax.annotate(labels[i], pos[i], (pos[idx, 0].max() + 0.35 if right else pos[i, 0] - 0.1, yy), ha="left" if right else "right",
                        va="center", color=NAVY, fontsize=13, fontweight="bold", arrowprops=dict(arrowstyle="-", color=NAVY, lw=0.8) if right else None)


def factor_analysis(s) -> None:
    """KMO, Bartlett, parallel analysis và EFA (R psych, xoay varimax khi có từ hai nhân tố); vẽ bản đồ nhiệt hệ số tải.

    Không đưa Nhập vào: tồn cuối = tồn đầu + nhập − bán, nên biến này gây Heywood case (communality vượt 1).
    """
    _factor_data(s).drop(columns=["slow", FACTOR_VARS["received"]]).to_csv(TMP / "factor.csv", index=False)
    run_r("factor", "3_12_fa", show=False)
    r, load, par, msa = (pd.read_csv(TMP / f"fa_{n}.csv") for n in ("summary", "loadings", "parallel", "msa"))
    r = r.iloc[0]
    table(pd.DataFrame([
        ("KMO chung", vn(r["kmo"], 3)), ("Bartlett chi bình phương", f"{vn(r['chisq'])} (df {int(r['df'])}, p {pv(r['p'])})"), ("Số mặt hàng", vn(r["n"])),
        ("Biến bị loại vì MSA dưới 0,5", str(r["dropped"]).replace(".", ",") if isinstance(r["dropped"], str) else "Không có"),
        ("Số nhân tố theo parallel analysis", str(int(r["nf_pa"]))), ("Số nhân tố dùng (tối thiểu 3 biến mỗi nhân tố)", str(int(r["nf"]))),
        ("RMSR", vn(r["rmsr"], 3)), ("RMSEA", vn(r["rmsea"], 3)), ("TLI", vn(r["tli"], 3))], columns=["Chỉ tiêu", "Giá trị"]), "3_25_fa_phu_hop")
    fac = [c for c in load if c not in ("var", "h2", "u2")]
    load = load.merge(msa, on="var")
    table(load.set_axis(["Biến", *[f"F{i + 1}" for i in range(len(fac))], "Communality", "Uniqueness", "MSA"], axis=1), "3_26_fa_he_so_tai")
    fig, (a, b) = figure("Biểu đồ parallel analysis và bản đồ nhiệt hệ số tải nhân tố của mặt hàng", 1, 2, size=(14.5, 6.4), width_ratios=[3, 3])
    a.plot(par["i"], par["fa"], color=NAVY, marker="o", ms=8, label="Dữ liệu")
    a.plot(par["i"], par["fa_sim"], color=ACCENT, ls="--", lw=2, label="Mô phỏng ngẫu nhiên")
    a.set(xlabel="Nhân tố", ylabel="Trị riêng (nhân tố chung)", title="Parallel analysis", xticks=par["i"])
    a.yaxis.set_major_formatter(AutoTicks())
    a.legend()
    h = load.set_index("var")[fac].set_axis([f"F{i + 1}" for i in range(len(fac))], axis=1)
    sns.heatmap(h, cmap=DIV, vmin=-1, vmax=1, ax=b, linewidths=2, annot=h.map(lambda v: vn(v, 2)), fmt="", annot_kws={"size": 15},
                cbar_kws={"format": ticks(d=1), "ticks": [-1, -0.5, 0, 0.5, 1]})
    b.set(xlabel="", ylabel="", title="Hệ số tải")
    b.tick_params(length=0, rotation=0)
    save(fig, "3_12_fa")


# ---------------------------------------------------------------- phân cụm
def choose_k(z: np.ndarray, make, ks=range(2, 9), boots: int = 20) -> pd.DataFrame:
    """Silhouette, Calinski-Harabasz, Davies-Bouldin và độ ổn định (ARI trung bình giữa cụm gốc và cụm trên mẫu bootstrap)."""
    rng = np.random.default_rng(SEED)
    rows = []
    for k in ks:
        lab = make(k).fit_predict(z)
        ari = []
        for _ in range(boots):
            i = np.unique(rng.integers(0, len(z), len(z)))
            ari.append(adjusted_rand_score(lab[i], make(k).fit_predict(z[i])))
        rows.append((k, silhouette_score(z, lab), calinski_harabasz_score(z, lab), davies_bouldin_score(z, lab), np.mean(ari)))
    return pd.DataFrame(rows, columns=["k", "Silhouette", "Calinski-Harabasz", "Davies-Bouldin", "Ổn định (ARI bootstrap)"])


def pick_k(q: pd.DataFrame, least: int = 3) -> int:
    """k có silhouette cao nhất trong các k từ ``least``: hai cụm chỉ tách lớn với nhỏ, không đủ để phân nhóm hành động."""
    return int(q[q["k"] >= least].set_index("k")["Silhouette"].idxmax())


def _kmeans(k: int) -> KMeans:
    return KMeans(k, n_init=10, random_state=SEED)


def _ward(k: int) -> AgglomerativeClustering:
    return AgglomerativeClustering(k, linkage="ward")


def cluster_sku(s) -> None:
    """K-means mặt hàng trên log giá, log tốc độ bán, log số ngày tồn; đối chiếu GMM, Ward và hạng ABC."""
    k = s.sku[(s.sku["sold"] > 0) & (s.sku["end_qty"] > 0) & (s.sku["price"] > 0)].copy()
    z = StandardScaler().fit_transform(np.log(k[list(SKU_CLUSTER)]))
    q = choose_k(z, _kmeans)
    table(q, "3_27_chon_k_mat_hang")
    n = pick_k(q)
    raw = _kmeans(n).fit_predict(z)
    order = k.groupby(raw)["cover"].median().sort_values().index                  # cụm 1 có số ngày tồn ngắn nhất
    k["cum"] = pd.Series(raw, index=k.index).map({c: i + 1 for i, c in enumerate(order)})
    g = k.groupby("cum")
    prof = pd.DataFrame({"Số mặt hàng": g.size()} | {f"{t} (trung vị)": g[c].median() for c, t in SKU_CLUSTER.items()} | {
        "% doanh thu": g["revenue"].sum() / k["revenue"].sum() * 100, "% vốn tồn": g["stock_value"].sum() / k["stock_value"].sum() * 100,
        "% tồn chậm": g["slow"].mean() * 100, "% hạng A": g["abc"].apply(lambda v: (v == "A").mean() * 100)})
    table(prof.rename_axis("Cụm").reset_index(), "3_28_ho_so_cum_mat_hang")
    gmm = GaussianMixture(n, n_init=3, random_state=SEED).fit_predict(z)
    table(pd.DataFrame([("GMM", adjusted_rand_score(raw, gmm)), ("Ward", adjusted_rand_score(raw, _ward(n).fit_predict(z))),
                        ("Hạng ABC", adjusted_rand_score(raw, k["abc"])), ("Nhãn tồn chậm", adjusted_rand_score(raw, k["slow"]))],
                       columns=["So với K-means", "ARI"]), "3_29_doi_chieu_cum")

    fig, (a, b, c) = figure("Phân cụm K-means mặt hàng: tiêu chí chọn k, vị trí cụm và tỷ trọng cụm", 1, 3, size=(18, 6.4), width_ratios=[3, 4, 3])
    for col, color in (("Silhouette", NAVY), ("Ổn định (ARI bootstrap)", ACCENT)):
        a.plot(q["k"], q[col], color=color, marker="o", ms=7, label=col)
    a.axvline(n, color=GRAY, lw=1.6, zorder=0)
    a.set(xlabel="Số cụm " + math("k"), ylim=(0, 1.15), title="Tiêu chí chọn " + math("k"))
    a.yaxis.set_major_formatter(AutoTicks())
    a.legend(loc="upper right", fontsize=12)
    for i in range(1, n + 1):
        v = k[k["cum"] == i]
        b.scatter(v["daily_sold"], v["cover"], s=9, color=PALETTE[i - 1], alpha=0.4, lw=0, rasterized=True, label=f"Cụm {i}")
    b.set(xscale="log", yscale="log", xlabel="Bán bình quân ngày (thang log)", ylabel="Số ngày tồn (thang log)", title="Vị trí cụm")
    for x in (b.xaxis, b.yaxis):
        x.set_major_formatter(log_ticks())
    p = prof.assign(sku=prof["Số mặt hàng"] / prof["Số mặt hàng"].sum() * 100)[["sku", "% doanh thu", "% vốn tồn"]]
    left = np.zeros(3)
    for i in p.index:
        v = p.loc[i].to_numpy()
        c.bar(["Mặt hàng", "Doanh thu", "Vốn tồn"], v, bottom=left, color=PALETTE[i - 1], width=0.65)
        for x, (lo, h) in enumerate(zip(left, v)):
            if h >= 5:
                c.text(x, lo + h / 2, f"{vn(h)}%", ha="center", va="center", color=INK if PALETTE[i - 1] == LIGHT else "white", fontweight="bold")
        left += v
    c.set(ylabel="%", ylim=(0, 100), title="Tỷ trọng cụm")
    fig.legend(*b.get_legend_handles_labels(), loc="outside lower center", ncols=n, markerscale=4)
    for t in fig.legends[0].legend_handles:
        t.set_alpha(1)
    save(fig, "3_13_phan_cum_mat_hang")


def cluster_store(s) -> None:
    """Phân cụm thứ bậc Ward cho cửa hàng theo quy mô bán, độ rộng mặt hàng, số ngày tồn và mức tăng tồn.

    Bỏ cửa hàng 46 (đóng trong năm) và 81 (mở trong năm): mức tăng tồn của chúng không so được với cửa hàng hoạt động cả năm.
    """
    d = s.store[(s.store["end_qty"] > 0) & (s.store["begin_qty"] > 0)].reset_index(drop=True)
    d["cover"], d["growth"] = d["end_qty"] / d["daily_sold"], d["change"] / d["sold"] * 100
    x = d[list(STORE_CLUSTER)].copy()
    x[["daily_sold", "sku_sold", "cover"]] = np.log(x[["daily_sold", "sku_sold", "cover"]])
    z = StandardScaler().fit_transform(x)
    q = choose_k(z, _ward, ks=range(2, 8), boots=50)
    table(q, "3_30_chon_k_cua_hang")
    n = pick_k(q)
    tree = hierarchy.linkage(z, "ward")
    raw = hierarchy.fcluster(tree, n, "maxclust")
    order = d.groupby(raw)["growth"].median().sort_values().index
    d["cum"] = pd.Series(raw).map({c: i + 1 for i, c in enumerate(order)})
    g = d.groupby("cum")
    prof = pd.DataFrame({"Số cửa hàng": g.size()} | {f"{t} (trung vị)": g[c].median() for c, t in STORE_CLUSTER.items()} | {
        "Tồn tăng ròng": g["change"].sum(), "Cửa hàng": g["store"].apply(lambda v: ", ".join(map(str, v)) if len(v) <= 12 else f"{len(v)} cửa hàng")})
    table(prof.rename_axis("Cụm").reset_index(), "3_31_ho_so_cum_cua_hang")
    table(d[["store", "city", "cum", *STORE_CLUSTER]].set_axis(["Cửa hàng", "Thành phố", "Cụm", *STORE_CLUSTER.values()], axis=1),
          "3_32_cum_tung_cua_hang", show=False)

    fig, (a, b) = figure("Phân cụm Ward cửa hàng: cây phân cấp và vị trí cụm", 1, 2, size=(18, 7), width_ratios=[3, 2])
    colors = {i: PALETTE[c - 1] for i, c in enumerate(d["cum"])}
    node = dict(colors)                                                       # nhánh nhận màu cụm khi hai con cùng màu
    for i, (l, r) in enumerate(tree[:, :2].astype(int)):
        node[len(d) + i] = node[l] if node[l] == node[r] else GRAY
    hierarchy.dendrogram(tree, ax=a, labels=d["store"].astype(str).to_numpy(), link_color_func=node.get, leaf_font_size=9)
    a.set(ylabel="Khoảng cách Ward", xlabel="Mã cửa hàng", title="Cây phân cấp")
    a.yaxis.set_major_formatter(AutoTicks())
    for i in range(1, n + 1):
        v = d[d["cum"] == i]
        b.scatter(v["cover"], v["growth"], s=60, color=PALETTE[i - 1], lw=0, label=f"Cụm {i} ({len(v)})")
    for r in d.nlargest(3, "growth").itertuples():
        b.annotate(str(r.store), (r.cover, r.growth), xytext=(-9, 0), textcoords="offset points", ha="right", va="center", fontsize=13)
    b.axhline(0, color=INK, lw=1)
    b.set(xscale="log", xlabel="Số ngày tồn (thang log)", ylabel="Tồn tăng ròng so với lượng bán (%)", title="Vị trí cụm")
    b.set_xticks([30, 50, 100, 200])
    b.minorticks_off()
    b.xaxis.set_major_formatter(AutoTicks())
    b.yaxis.set_major_formatter(AutoTicks())
    b.legend(loc="upper left")
    save(fig, "3_14_phan_cum_cua_hang")


# ---------------------------------------------------------------- phân lớp
NUMERIC = {"price": "Giá bán", "margin": "Biên đơn vị", "begin_qty": "Tồn đầu năm", "sold_h1": "Bán nửa đầu năm", "received_h1": "Nhập nửa đầu năm",
           "months_h1": "Số tháng có bán, nửa đầu năm", "stock_jun": "Tồn cuối tháng 6", "cover_jun": "Số ngày tồn cuối tháng 6"}
CATEGORICAL = {"category": "Nhóm hàng", "size": "Quy cách", "vendor": "Nhà cung cấp"}


def slow_dataset(s) -> pd.DataFrame:
    """Đặc trưng lượng chỉ lấy đến 30/06/2024; giá và biên lấy từ danh mục giá, nguồn không ghi ngày hiệu lực. Nhãn tồn chậm lấy cuối năm. Mẫu: mặt hàng đã có trước 01/07, kể cả hàng hết tồn cuối năm.

    ``slow_h2`` là nhãn kiểm tra độ vững: tốc độ bán chỉ tính từ 01/07 nên không dùng chung số liệu bán với đặc trưng.
    """
    h = s.q("""WITH b AS (SELECT product_key, sum(quantity) FILTER (year_month <= '2024-06') AS sold_h1,
                sum(quantity) FILTER (year_month > '2024-06') AS sold_h2,
                count(*) FILTER (year_month <= '2024-06' AND quantity > 0) AS months_h1 FROM w.agg_sales_month GROUP BY 1),
            r AS (SELECT product_key, sum(quantity) AS received_h1 FROM w.fact_purchase_receipt WHERE receipt_date_key < 20240701 GROUP BY 1)
        SELECT p.brand, coalesce(sold_h1, 0)::DOUBLE AS sold_h1, coalesce(sold_h2, 0)::DOUBLE AS sold_h2, coalesce(months_h1, 0)::DOUBLE AS months_h1,
            coalesce(received_h1, 0)::DOUBLE AS received_h1, coalesce(f.k, 99999999) AS first_key
        FROM w.dim_product p LEFT JOIN b USING (product_key) LEFT JOIN r USING (product_key) LEFT JOIN first_seen f USING (product_key)""")
    d = s.sku.merge(h, on="brand")
    d = d[(d["begin_qty"] > 0) | (d["first_key"] < 20240701)].reset_index(drop=True)
    d["stock_jun"] = d["begin_qty"] + d["received_h1"] - d["sold_h1"]
    start = pd.to_datetime(d["first_key"].where(d["begin_qty"].eq(0), 20240101).astype(int).astype(str))
    days = (pd.Timestamp("2024-06-30") - start).dt.days + 1
    d["cover_jun"] = np.where(d["stock_jun"] <= 0, 0, d["stock_jun"] / (np.maximum(d["sold_h1"], 0.5) / days))   # chưa bán: coi như 0,5 đơn vị
    d["slow_h2"] = (d["end_qty"] > 0) & (d["end_qty"] >= 180 * d["sold_h2"] / 184)
    return d


def _candidates() -> dict:
    num, cat = list(NUMERIC), list(CATEGORICAL)

    def prep():
        return make_column_transformer((make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), num), (OneHotEncoder(min_frequency=40, handle_unknown="infrequent_if_exist", sparse_output=False), cat))

    return {"Mốc: tỷ lệ lớp": DummyClassifier(strategy="prior"),
            "Hồi quy logistic": make_pipeline(prep(), LogisticRegression(max_iter=3000)),
            "Cây quyết định": make_pipeline(prep(), DecisionTreeClassifier(max_depth=5, min_samples_leaf=50, random_state=SEED)),
            "Rừng ngẫu nhiên": make_pipeline(prep(), RandomForestClassifier(400, min_samples_leaf=5, n_jobs=-1, random_state=SEED)),
            "Gradient boosting": make_pipeline(prep(), HistGradientBoostingClassifier(learning_rate=0.06, max_iter=200, random_state=SEED))}


def _features(d: pd.DataFrame) -> pd.DataFrame:
    x = d[[*NUMERIC, *CATEGORICAL]].copy()
    cols = ["price", "begin_qty", "sold_h1", "received_h1", "stock_jun", "cover_jun"]
    x[cols] = np.log1p(x[cols].clip(lower=0))
    x[list(CATEGORICAL)] = x[list(CATEGORICAL)].astype(object).where(x[list(CATEGORICAL)].notna(), "Không rõ").astype(str)
    return x


def classify_slow(s) -> None:
    """Dự báo mặt hàng tồn chậm cuối năm từ số liệu nửa đầu năm: chọn mô hình bằng CV trên tập huấn luyện, chấm trên tập kiểm tra."""
    d = slow_dataset(s)
    X, y = _features(d), d["slow"].astype(int)
    rule = d["cover_jun"].ge(180).astype(int)
    tr, te = train_test_split(d.index, test_size=0.25, stratify=y, random_state=SEED)
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    rows, prob = [], {}
    for name, m in _candidates().items():
        c = cross_validate(m, X.loc[tr], y[tr], cv=cv, scoring=("average_precision", "roc_auc"))
        cut = _best_cut(y[tr], cross_val_predict(m, X.loc[tr], y[tr], cv=cv, method="predict_proba")[:, 1])
        p = m.fit(X.loc[tr], y[tr]).predict_proba(X.loc[te])[:, 1]
        prob[name] = (m, p, p >= cut)
        rows.append((name, c["test_average_precision"].mean(), c["test_average_precision"].std(ddof=1), c["test_roc_auc"].mean(), *_score(y[te], p, p >= cut), cut))
    days = d.loc[te, "cover_jun"]
    rows.append(("Quy tắc: tồn tháng 6 đủ bán từ 180 ngày", *[np.nan] * 3, average_precision_score(y[te], days), roc_auc_score(y[te], days), np.nan,
                 *_score(y[te], None, rule[te])[3:], np.nan))
    cols = ["Mô hình", "PR-AUC CV", "SD CV", "ROC-AUC CV", "PR-AUC test", "ROC-AUC test", "Brier test", "Precision", "Recall", "F1", "Balanced accuracy", "Ngưỡng (CV)"]
    t = pd.DataFrame(rows, columns=cols)
    table(t, "3_33_phan_lop_so_mo_hinh")
    ranked = t.iloc[1:-1].sort_values("PR-AUC CV", ascending=False)["Mô hình"].tolist()
    best, (model, p, hit) = ranked[0], prob[ranked[0]]

    def test(a, b):
        a, b = (np.asarray(a) == y[te].to_numpy()), (np.asarray(b) == y[te].to_numpy())
        n01, n10 = int((a & ~b).sum()), int((~a & b).sum())
        return n01, n10, pv(mcnemar([[0, n01], [n10, 0]], exact=n01 + n10 < 25).pvalue)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ci = bootstrap((y[te].to_numpy(), p), average_precision_score, paired=True, vectorized=False, n_resamples=1000, method="percentile",
                       rng=np.random.default_rng(SEED)).confidence_interval
    # độ vững: nhãn chỉ dùng lượng bán nửa cuối năm
    y2 = d["slow_h2"].astype(int)
    p2 = _candidates()[best].fit(X.loc[tr], y2[tr]).predict_proba(X.loc[te])[:, 1]
    r1, r2 = test(hit, prob[ranked[1]][2]), test(hit, rule[te])
    table(pd.DataFrame([
        ("Mẫu huấn luyện, kiểm tra", f"{vn(len(tr))}, {vn(len(te))}"), ("Tỷ lệ tồn chậm trong mẫu", f"{vn(y.mean() * 100, 1)}%"),
        ("Mô hình chọn theo PR-AUC CV", best), ("PR-AUC test, KTC 95% bootstrap", f"{vn(average_precision_score(y[te], p), 3)} ({vn(ci.low, 3)} đến {vn(ci.high, 3)})"),
        (f"McNemar với {ranked[1]}: đúng riêng từng bên, p", f"{r1[0]}, {r1[1]}, {r1[2]}"),
        ("McNemar với quy tắc 180 ngày: đúng riêng từng bên, p", f"{r2[0]}, {r2[1]}, {r2[2]}"),
        ("Quy tắc 180 ngày, toàn mẫu: số bắt được, số báo", f"{vn((rule & y).sum())}, {vn(rule.sum())}"),
        ("Hàng tồn chậm cả chuỗi, phần nằm trong mẫu", f"{vn(s.sku['slow'].sum())}, {vn(y.sum())}"),
        ("Nhãn nửa cuối năm: tỷ lệ lớp, PR-AUC, ROC-AUC", f"{vn(y2.mean() * 100, 1)}%, {vn(average_precision_score(y2[te], p2), 3)}, {vn(roc_auc_score(y2[te], p2), 3)}"),
    ], columns=["Chỉ tiêu", "Giá trị"]), "3_34_phan_lop_kiem_dinh")
    imp = permutation_importance(model, X.loc[te], y[te], scoring="average_precision", n_repeats=20, random_state=SEED, n_jobs=1)
    imp = pd.DataFrame({"Đặc trưng": [(NUMERIC | CATEGORICAL)[c] for c in X], "Giảm PR-AUC": imp.importances_mean, "SD": imp.importances_std})
    imp = imp.sort_values("Giảm PR-AUC", ascending=False)
    table(imp, "3_35_phan_lop_dac_trung", show=False)

    fig, (a, b, c) = figure("Phân lớp mặt hàng tồn chậm: đường precision-recall, ma trận nhầm lẫn và độ quan trọng đặc trưng", 1, 3, size=(19, 6.4),
                            width_ratios=[4, 3, 4])
    for name, col in zip(ranked, (ACCENT, NAVY, LIGHT, "#7A7672")):
        pr, rc, _ = precision_recall_curve(y[te], prob[name][1])
        a.plot(rc, pr, color=col, lw=2.2, label=f"{name} ({vn(average_precision_score(y[te], prob[name][1]), 2)})")
    a.axhline(y[te].mean(), color=GRAY, lw=1.6, label=f"Tỷ lệ lớp ({vn(y[te].mean(), 2)})")
    a.plot(recall_score(y[te], rule[te]), precision_score(y[te], rule[te]), "X", color=INK, ms=12, label="Quy tắc 180 ngày")
    a.set(xlabel="Recall", ylabel="Precision", ylim=(0, 1.03), xlim=(0, 1), title="Precision-recall (PR-AUC)")
    fig.legend(*a.get_legend_handles_labels(), loc="outside lower center", ncols=6, fontsize=13)
    cm = pd.DataFrame(confusion_matrix(y[te], hit), index=["Không", "Tồn chậm"], columns=["Không", "Tồn chậm"])
    sns.heatmap(cm, annot=cm.map(vn), fmt="", cmap=SEQ, cbar=False, ax=b, linewidths=2, annot_kws={"size": 20})
    b.set(xlabel="Dự báo", ylabel="Thực tế", title=f"{best}, ngưỡng {vn(t.set_index('Mô hình').loc[best, 'Ngưỡng (CV)'], 2)}")
    b.tick_params(length=0, rotation=0)
    v = imp.iloc[::-1]
    c.barh(v["Đặc trưng"], v["Giảm PR-AUC"], xerr=v["SD"], color=BLUE, height=0.65, error_kw=dict(ecolor=INK, lw=1.4))
    c.set(xlabel="Mức giảm PR-AUC khi xáo trộn", title="Độ quan trọng")
    for ax in (a.xaxis, a.yaxis):
        ax.set_major_formatter(AutoTicks())
    c.xaxis.set_major_formatter(AutoTicks())
    save(fig, "3_15_phan_lop_ton_cham")


def _best_cut(y: pd.Series, p: np.ndarray) -> float:
    """Ngưỡng xác suất cho F1 cao nhất, tính trên dự báo ngoài fold của tập huấn luyện."""
    pr, rc, cut = precision_recall_curve(y, p)
    return float(cut[np.argmax((2 * pr * rc / np.maximum(pr + rc, 1e-12))[:-1])])


def _score(y, p, pred) -> tuple:
    prob = (average_precision_score(y, p), roc_auc_score(y, p), brier_score_loss(y, p)) if p is not None else (np.nan,) * 3
    return *prob, precision_score(y, pred, zero_division=0), recall_score(y, pred), f1_score(y, pred), balanced_accuracy_score(y, pred)
