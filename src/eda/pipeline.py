"""Chạy trọn quy trình EDA trên CSV gốc.

Đầu ra: bảng CSV → ``report/table``, hình PNG/SVG → ``report/figure``,
báo cáo tổng hợp → ``report/pdf/EDA_bao_cao.pdf``.

Trình tự (hình tổng quan): Chất lượng → Phân phối → Đặc trưng → Tương quan → Khuynh/mùa.
Thống kê kiểm soát (đếm, đối soát, mô tả) dùng toàn bộ nguồn; kiểm định và hình dùng mẫu
reservoir với hạt giống cố định (ghi trong run_info.csv).
"""
from __future__ import annotations

import platform
import time
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

import duckdb
import pandas as pd

from . import correlation, distribution, features, figures, preprocess, report, trend
from .config import SOURCES, Kind, RunConfig
from .io import connect, raw_view, register_source, sample
from .quality import formats, linkage, missing, outliers, rules, screens, types

STEPS = ("quality", "distribution", "features", "correlation", "trend")

MEASURES: dict[str, tuple[str, ...]] = {
    "sales": ("SalesQuantity", "SalesDollars", "SalesPrice", "ExciseTax", "Volume"),
    "purchases": ("Quantity", "Dollars", "PurchasePrice"),
    "vendor_invoice": ("Quantity", "Dollars", "Freight"),
    "begin_inventory": ("onHand", "Price"),
    "end_inventory": ("onHand", "Price"),
    "purchase_prices": ("Price", "PurchasePrice", "Volume"),
}
GROUP_COMPARE = {"sales": ("SalesDollars", "Store"), "purchases": ("Dollars", "Store"),
                 "vendor_invoice": ("Freight", "VendorNumber")}
OUTLIER_SETS = {"sales": ("SalesQuantity", "SalesDollars"), "purchases": ("Quantity", "Dollars"),
                "vendor_invoice": ("Quantity", "Dollars", "Freight")}
# Chuỗi thời gian: (bảng, cột ngày, thước đo, đơn vị hiển thị)
SERIES = (("sales", "SalesDate", "SalesDollars", "USD/ngày"),
          ("sales", "SalesDate", "SalesQuantity", "đơn vị/ngày"),
          ("purchases", "ReceivingDate", "Dollars", "USD/ngày"),
          ("purchases", "ReceivingDate", "Quantity", "đơn vị/ngày"))


class Run:
    def __init__(self, cfg: RunConfig, con: duckdb.DuckDBPyConnection | None = None,
                 log: Callable[[str], None] = print):
        self.cfg, self.log = cfg, log
        self.con = con or connect()
        self.tables: dict[str, list[pd.DataFrame]] = {}
        self.files: list[Path] = []
        self.content = report.ReportContent(
            "Khám phá dữ liệu nguồn — bán hàng và tồn kho",
            f"CSV gốc tại {cfg.raw_dir.name}/, kỳ {cfg.period[0]} → {cfg.period[1]}, "
            f"mẫu {cfg.sample_rows:,} dòng, hạt giống {cfg.seed}")
        self._samples: dict[str, pd.DataFrame] = {}
        self._daily: dict[tuple[str, str], pd.DataFrame] = {}

    # ---------------------------------------------------------------- tiện ích
    def add(self, name: str, df: pd.DataFrame | dict | list) -> pd.DataFrame:
        if isinstance(df, dict):
            df = pd.DataFrame([df])
        elif isinstance(df, list):
            df = pd.DataFrame(df)
        self.tables.setdefault(name, []).append(df)
        return df

    def table(self, name: str) -> pd.DataFrame:
        return pd.concat(self.tables.get(name, [pd.DataFrame()]), ignore_index=True)

    def show(self, section: str, title: str, df: pd.DataFrame, note: str = "") -> None:
        """Đưa bảng (đã chọn cột) vào báo cáo PDF."""
        if len(df):
            self.content.tables.append(report.TableItem(section, title, df, note))

    def fig(self, fig, name: str, section: str, title: str | None = None) -> None:
        paths = figures.save_figure(fig, self.cfg.figure_dir / name)
        self.files += paths
        png = next((p for p in paths if p.suffix == ".png"), None)
        if png is not None:
            self.content.figures.append(report.FigureItem(section, title or name, png))

    def finding(self, section: str, text: str) -> None:
        self.content.findings.setdefault(section, []).append(text)

    def sources(self):
        return [SOURCES[s] for s in self.cfg.sources]

    def has(self, *names: str) -> bool:
        return all(n in self.cfg.sources for n in names)

    def sample(self, name: str) -> pd.DataFrame:
        if name not in self._samples:
            self._samples[name] = sample(self.con, name, self.cfg.sample_rows, self.cfg.seed)
        return self._samples[name]

    def daily(self, table: str, date_col: str) -> pd.DataFrame:
        """Tổng hợp cửa hàng × ngày cho mọi thước đo — một lần quét mỗi bảng."""
        key = (table, date_col)
        if key not in self._daily:
            ms = sorted({m for t, d, m, _ in SERIES if (t, d) == key})
            self._daily[key] = trend.daily_store_frame(self.con, table, date_col, ms, *self.cfg.period)
        return self._daily[key]

    def write(self) -> list[Path]:
        self.cfg.table_dir.mkdir(parents=True, exist_ok=True)
        paths = []
        for name, parts in self.tables.items():
            p = self.cfg.table_dir / f"{name}.csv"
            pd.concat(parts, ignore_index=True).to_csv(p, index=False, encoding="utf-8-sig")
            paths.append(p)
        return paths

    # ---------------------------------------------------------------- 1. chất lượng
    def register(self) -> None:
        for s in self.sources():
            register_source(self.con, s, self.cfg.raw_dir, max_rows=self.cfg.max_rows)

    def quality(self) -> None:
        th = self.cfg.thresholds
        for s in self.sources():
            self.log(f"[1] chất lượng, {s.name}")
            self.add("0_preprocess_log", preprocess.preprocess_log(self.con, s, raw_view(s)))
            prof = self.add("1_1_missing_profile", missing.missing_profile(self.con, s))
            self.add("1_1_missing_rows", missing.row_missing_distribution(self.con, s))
            self.add("1_1_missing_patterns", missing.missing_patterns(self.con, s))
            for _, r in prof[prof["n_missing"] > 0].iterrows():
                pvals = []
                for g in s.group_by:
                    if g == r["column"]:
                        continue
                    tab, test = missing.missing_by_group(self.con, s, r["column"], g)
                    self.add("1_1_missing_by_group_test", test)
                    self.add("1_1_missing_by_group", tab[tab["n_missing"] > 0])
                    if pd.notna(test["p_value"]):
                        pvals.append(test["p_value"])
                        if test["p_value"] < th.alpha:
                            self.fig(figures.missing_by_group_plot(
                                tab, g, f"{s.name}.{r['column']} thiếu tập trung theo {g}"),
                                f"1_1_missing_{s.name}_{r['column']}_by_{g}", "1")
                num = s.names(Kind.QUANTITY, Kind.MONEY, Kind.MEASURE)
                if r["column"] in num and len(num) >= 2:
                    p_little = missing.little_mcar(self.sample(s.name)[num])
                    self.add("1_1_little_mcar", {"source": s.name, "column": r["column"], "p_value": p_little})
                    if pd.notna(p_little):
                        pvals.append(p_little)
                d = missing.decide_missing(r["column"], r["missing_rate"],
                                           ignorable=bool(r["allowed_by_dictionary"]),
                                           randomness_p=min(pvals) if pvals else None, th=th)
                self.add("1_1_missing_decision", {"source": s.name, **d.as_dict()})
            self.add("1_2_types", types.type_check(self.con, s, types.sniffed_types(self.con, s, self.cfg.raw_dir)))
            summ, ev = screens.run_schema(self.con, formats.format_sql(s), formats.format_schema(s),
                                          source=s.name, stage="1.3 định dạng", batch_rows=self.cfg.batch_rows)
            self.add("1_3_format_screen", summ)
            self.add("error_events", ev)
            self.add("1_3_date_conventions", formats.date_conventions(self.con, s))
            self.add("1_3_text_variants", formats.text_variants(self.con, s))
            for stage, schema in (("1.4 hợp lệ", rules.validity_schema(s, self.cfg.period)),
                                  ("1.5 nhất quán", rules.consistency_schema(s))):
                summ, ev = screens.run_schema(self.con, rules.typed_sql(s), schema, source=s.name,
                                              stage=stage, batch_rows=self.cfg.batch_rows)
                self.add("1_4_5_rule_screen", summ)
                self.add("error_events", ev)
            if s.key:
                self.add("1_6_keys", linkage.key_profile(self.con, s.name, s.key))
            self.add("1_6_duplicate_rows", linkage.duplicate_rows(self.con, s.name))
            for m in MEASURES.get(s.name, ()):
                self.add("1_7_iqr_full", outliers.iqr_fences_sql(self.con, s.name, m, th.iqr_k))
        allprof = self.table("1_1_missing_profile")
        self.fig(figures.missing_bar(allprof, "Thiếu dữ liệu tập trung ở vài cột của một số nguồn"),
                 "1_1_missing_bar", "1", "Tỷ lệ ô thiếu theo cột")
        self._linkage()
        self._outliers()
        self._quality_report(allprof)

    def _linkage(self) -> None:
        start, end = self.cfg.period
        self.log("[1.6] liên kết và đối soát")
        if self.has("purchase_prices", "sales"):
            self.add("1_6_orphans", linkage.orphan_check(self.con, "sales", ["Brand"], "purchase_prices", ["Brand"]))
            self.add("1_6_fanout", linkage.join_fanout(self.con, "sales", ["Brand"], "purchase_prices", ["Brand"]))
        if self.has("purchase_prices", "purchases"):
            self.add("1_6_orphans", linkage.orphan_check(self.con, "purchases", ["Brand"], "purchase_prices", ["Brand"]))
        if self.has("begin_inventory", "end_inventory"):
            for a, b in (("begin_inventory", "end_inventory"), ("end_inventory", "begin_inventory")):
                self.add("1_6_orphans", linkage.orphan_check(self.con, a, ["InventoryId"], b, ["InventoryId"]))
                self.add("1_6_orphans", linkage.orphan_check(self.con, a, ["Store", "Brand"], b, ["Store", "Brand"]))
        if self.has("purchases", "vendor_invoice"):
            ms = ["Quantity", "Dollars"]
            rec = linkage.reconcile(self.con, linkage.INVOICE_VS_PURCHASES_LEFT,
                                    linkage.INVOICE_VS_PURCHASES_RIGHT, ["VendorNumber", "PONumber"], ms)
            self.add("1_6_invoice_vs_purchases_summary", linkage.reconcile_summary(rec, ms))
            self.add("1_6_invoice_vs_purchases_issues", rec[rec["status"] != "khớp"])
        for tbl, col in (("sales", "SalesDate"), ("purchases", "ReceivingDate")):
            if self.has(tbl):
                gaps = linkage.calendar_gaps(self.con, tbl, col, start, end)
                self.add("1_6_calendar_gaps", gaps.assign(table=tbl, column=col))
        if self.has("begin_inventory", "end_inventory", "purchases", "sales"):
            bal = linkage.inventory_balance(self.con, start, end)
            bal["Store"] = bal["InventoryId"].str.split("_").str[0]
            self.add("1_6_inventory_balance_by_store", linkage.locate_differences(bal, "unexplained_qty", ["Store"]))
            cov = bal.groupby(["has_begin", "has_end"]).agg(
                n=("InventoryId", "size"), abs_unexplained=("unexplained_qty", lambda x: x.abs().sum())).reset_index()
            self.add("1_6_inventory_balance_coverage", cov)

    def _outliers(self) -> None:
        th = self.cfg.thresholds
        for name, cols in OUTLIER_SETS.items():
            if not self.has(name):
                continue
            self.log(f"[1.7] bất thường, {name}")
            smp = self.sample(name)
            self.add("1_7_univariate_sample", outliers.outlier_summary(smp, cols, th).assign(source=name))
            flags = outliers.mahalanobis_flags(smp, cols, log=True, alpha=th.mahalanobis_alpha,
                                               random_state=self.cfg.seed)
            self.add("1_7_mahalanobis", {"source": name, "columns": "+".join(cols),
                                         "n": int(flags["d2"].notna().sum()), "n_flag": int(flags["flag"].sum()),
                                         "critical_d2": flags.attrs.get("critical_d2")})
            if flags["d2"].notna().sum() <= len(cols) + 1:
                self.log(f"[1.7] {name}: không đủ dòng đủ giá trị để tính D², bỏ qua hình")
                continue
            top = smp.join(flags).sort_values("d2", ascending=False).head(50)
            self.add("1_7_mahalanobis_top", top.assign(source=name))
            self.fig(figures.outlier_scatter(smp, cols[0], cols[1], flags["flag"],
                                             f"{name}: một số dòng tách khỏi khối chính, cần xác minh"),
                     f"1_7_scatter_{name}", "1", f"Ngoại lệ hai biến, {name}")
            self.fig(figures.chi2_plot(flags["d2"], len(cols),
                                       f"{name}: D² lệch khỏi χ²({len(cols)}) ở đuôi"),
                     f"1_7_chi2_{name}", "1", f"Chi-square plot, {name}")

    def _quality_report(self, prof: pd.DataFrame) -> None:
        pre = self.table("0_preprocess_log")
        self.show("1", "Tiền xử lý tối thiểu áp cho mục 1.4–5 (raw không đổi)", pre,
                  "Bỏ khoảng trắng, token thiếu ẩn → NULL, ép kiểu an toàn; không điền khuyết, không loại dòng.")
        miss = prof[prof["n_missing"] > 0][["source", "column", "n_null", "n_blank", "n_token", "missing_rate"]]
        self.show("1", "1.1 Cột có ô thiếu (toàn bộ CSV)", miss)
        self.show("1", "1.1 Quyết định theo Hình 1.1", self.table("1_1_missing_decision")
                  [["source", "column", "missing_rate", "mechanism", "action"]] if "1_1_missing_decision" in self.tables
                  else pd.DataFrame())
        t = self.table("1_2_types")
        self.show("1", "1.2 Ép kiểu thất bại hoặc cần lưu ý",
                  t[(t["n_cast_fail"] > 0) | (t["note"] != "")][["source", "column", "expected_type",
                                                                    "detected_type", "n_cast_fail", "note"]])
        for name, title in (("1_3_format_screen", "1.3 Vi phạm định dạng"),
                            ("1_4_5_rule_screen", "1.4–1.5 Vi phạm quy tắc hợp lệ và nhất quán")):
            f = self.table(name)
            if len(f):
                self.show("1", title, f[["source", "stage", "column", "check", "n_fail", "fail_rate"]])
        for name, title in (("1_6_keys", "1.6 Ứng viên khóa"), ("1_6_orphans", "1.6 Mất liên kết"),
                            ("1_6_invoice_vs_purchases_summary", "1.6 Đối soát hóa đơn ↔ đơn mua"),
                            ("1_7_mahalanobis", "1.7 Ngoại lệ đa biến (MCD, p < .001)")):
            if name in self.tables:
                self.show("1", title, self.table(name))
        gaps = self.table("1_6_calendar_gaps")
        if len(gaps):
            self.finding("1", "Ngày không có bản ghi: " + "; ".join(
                f"{t}.{c}: {', '.join(str(d) for d in g['missing_date'])}"
                for (t, c), g in gaps.groupby(["table", "column"])))
        top = prof.sort_values("missing_rate", ascending=False).head(1)
        if len(top) and top["missing_rate"].iat[0] > 0:
            r = top.iloc[0]
            self.finding("1", f"Thiếu nhiều nhất: {r['source']}.{r['column']} {r['missing_rate']:.1%}.")

    # ---------------------------------------------------------------- 2. phân phối
    def distribution(self) -> None:
        for s in self.sources():
            ms = MEASURES.get(s.name)
            if not ms:
                continue
            self.log(f"[2] phân phối, {s.name}")
            self.add("2_summary_full", distribution.summarize_sql(self.con, s.name, list(ms)))
            smp = self.sample(s.name)
            for m in ms:
                self.add("2_describe_sample", {"source": s.name, "column": m, **distribution.describe(smp[m])})
                a = distribution.assess_normality(smp[m], m, self.cfg.thresholds)
                self.add("2_normality", a.table().assign(source=s.name, chosen=a.chosen, conclusion=a.conclusion))
                self.fig(figures.hist_qq(smp[m], m, f"{s.name}.{m}: {a.conclusion.split('→')[0].strip()}"),
                         f"2_hist_qq_{s.name}_{m}", "2", f"Histogram và Q-Q, {s.name}.{m}")
                if a.tried:
                    best = next(t for t in a.tried if t["transform"] == a.chosen)
                    x = pd.to_numeric(smp[m], errors="coerce").dropna().to_numpy(float)
                    tx = distribution.transforms(x)[best["key"]][0]
                    self.fig(figures.hist_qq(pd.Series(tx), m, f"{s.name}.{m} sau biến đổi: kiểm tra lại hình dạng",
                                             a.chosen), f"2_hist_qq_{s.name}_{m}_transformed", "2",
                             f"Sau biến đổi {a.chosen}, {s.name}.{m}")
            if s.name in GROUP_COMPARE:
                v, g = GROUP_COMPARE[s.name]
                tab, test = distribution.group_compare(smp, v, g)
                self.add("2_group_compare", tab.assign(source=s.name, value=v, group=g))
                self.add("2_group_tests", {"source": s.name, **test})
                self.fig(figures.box_by_group(smp, v, g, f"{s.name}.{v} khác nhau giữa các {g}"),
                         f"2_box_{s.name}_{v}_by_{g}", "2", f"Boxplot theo nhóm, {s.name}.{v}")
            if len(ms) >= 2:
                self.add("2_pairwise", distribution.pairwise_structure(smp, ms).assign(source=s.name))
                self.fig(figures.pair_matrix(smp, ms, f"{s.name}: quan hệ từng cặp biến định lượng",
                                             seed=self.cfg.seed), f"2_pairs_{s.name}", "2",
                         f"Ma trận phân tán, {s.name}")
        nm = self.table("2_normality")
        if len(nm):
            orig = nm[nm["transform"] == "gốc"][["source", "column", "n", "skewness", "excess_kurtosis",
                                                 "qq_r", "material", "chosen"]]
            self.show("2", "Đánh giá tính chuẩn (Hình 5)", orig)
        if "2_group_tests" in self.tables:
            self.show("2", "So sánh theo nhóm: Levene (Brown–Forsythe) và Kruskal–Wallis", self.table("2_group_tests"))

    # ---------------------------------------------------------------- 3. đặc trưng
    def features(self) -> None:
        self.log("[3] đặc trưng")
        specs = [("sales", "VendorNo", "SalesDollars", "nhà cung cấp"),
                 ("sales", "Brand", "SalesDollars", "mặt hàng"),
                 ("sales", "Store", "SalesDollars", "cửa hàng"),
                 ("purchases", "VendorNumber", "Dollars", "nhà cung cấp")]
        for t, by, m, label in specs:
            if not self.has(t):
                continue
            par = features.concentration(self.con, t, by, m)
            idx = features.concentration_indices(par)
            self.add("3_concentration_index", idx)
            self.add("3_pareto_top", par.head(30))
            title = f"{t}: {idx['n_keys_80pct']:,}/{idx['n_keys']:,} {label} tạo 80 % {m}"
            self.fig(figures.pareto_curve(par, title, label), f"3_pareto_{t}_{by}", "3", title)
            self.finding("3", f"{title} (Gini {idx['gini']:.2f}, HHI {idx['hhi']:.3f}).")
        for t, c in (("sales", "Size"), ("sales", "Classification"), ("sales", "Store"),
                     ("purchases", "Classification")):
            if self.has(t):
                self.add("3_frequency", features.frequency(self.con, t, c))
        if "3_concentration_index" in self.tables:
            self.show("3", "Chỉ số tập trung", self.table("3_concentration_index"))

    # ---------------------------------------------------------------- 4. tương quan
    def correlation(self) -> None:
        if not self.has("sales", "purchases"):
            return
        self.log("[4] tương quan")
        lab = correlation.LABELS_VI
        frame = correlation.item_month_frame(self.con, *self.cfg.period)
        smp = frame.sample(min(len(frame), self.cfg.sample_rows), random_state=self.cfg.seed)
        mats = correlation.correlation_matrices(smp)
        dmat = correlation.distance_correlation_matrix(smp, n=min(20_000, self.cfg.sample_rows), seed=self.cfg.seed)
        pairs = self.add("4_correlation_pairs", correlation.correlation_table(smp))
        for k, m in {**mats, "dcor": dmat}.items():
            self.add(f"4_matrix_{k}", m.reset_index(names="variable"))
        nonlin = self.add("4_nonlinearity", correlation.nonlinearity_table(mats, dmat))
        part = self.add("4_partial", correlation.partial_correlations(smp))
        within = self.add("4_within_store", pd.DataFrame([
            correlation.within_store_correlation(smp, x, y)
            for x, y in (("avg_price", "sales_qty"), ("sales_qty", "purchase_qty"), ("volume_ml", "avg_price"))]
        ).dropna(subset=["r_within"]))
        self.fig(figures.corr_heatmap({"Pearson": mats["pearson"], "Spearman": mats["spearman"]},
                                      "Doanh thu, thuế và lượng bán đi cùng nhau; giá gần như độc lập với lượng",
                                      lab), "4_corr_pearson_spearman", "4", "Pearson và Spearman")
        self.fig(figures.corr_heatmap({"Kendall τ": mats["kendall"], "Distance correlation": dmat},
                                      "Distance correlation bắt thêm phụ thuộc phi tuyến", lab),
                 "4_corr_kendall_dcor", "4", "Kendall và distance correlation")
        self.fig(figures.corr_clustermap(mats["spearman"], "Các biến tách thành khối doanh số và khối giá–dung tích",
                                         lab), "4_corr_clustermap", "4", "Phân cụm ma trận Spearman")
        self.fig(figures.nonlinearity_dumbbell(nonlin, "Cặp nào phụ thuộc mạnh hơn mức Pearson cho thấy", lab),
                 "4_nonlinearity", "4", "|Pearson| so với dCor")
        if len(part):
            self.fig(figures.partial_vs_raw(part, "Kiểm soát biến nhiễu làm thay đổi độ mạnh quan hệ", lab),
                     "4_partial", "4", "Tương quan riêng phần")
        if len(within):
            self.fig(figures.within_between(within, "Quan hệ trong cửa hàng khác quan hệ gộp", lab),
                     "4_within_store", "4", "Repeated-measures correlation theo cửa hàng")
        # dẫn–trễ giữa bán và nhận hàng theo ngày
        s_sales = trend.daily_series(self.daily("sales", "SalesDate"), "SalesQuantity", *self.cfg.period)
        s_recv = trend.daily_series(self.daily("purchases", "ReceivingDate"), "Quantity", *self.cfg.period)
        if s_sales.notna().sum() > 60 and s_recv.notna().sum() > 60:
            ll = self.add("4_lead_lag", correlation.lead_lag(s_recv, s_sales))
            gr = self.add("4_granger_receipts_to_sales", correlation.granger(s_recv, s_sales))
            self.add("4_granger_sales_to_receipts", correlation.granger(s_sales, s_recv))
            best = ll.loc[ll["ccf"].abs().idxmax()]
            self.fig(figures.lead_lag_plot(ll, f"Lượng nhận và lượng bán tương quan mạnh nhất ở trễ {int(best['lag'])} ngày",
                                           "Trễ k (k > 0: nhận hàng đi trước bán k ngày)"),
                     "4_lead_lag", "4", "Tương quan chéo nhận hàng ↔ bán")
            sig = gr[gr["p_value"] < self.cfg.thresholds.alpha]
            self.finding("4", f"Granger (nhận → bán): {len(sig)}/{len(gr)} độ trễ có p < {self.cfg.thresholds.alpha}; "
                              "chỉ nghĩa là có ích cho dự báo, không phải nhân quả.")
        top = nonlin.head(1)
        if len(top):
            r = top.iloc[0]
            self.finding("4", f"Phi tuyến rõ nhất: {lab.get(r['X'], r['X'])} – {lab.get(r['Y'], r['Y'])} "
                              f"(|Pearson| {abs(r['pearson']):.2f}, dCor {r['dcor']:.2f}).")
        sig = pairs[(pairs["method"] == "spearman")]
        self.show("4", "Spearman từng cặp, p hiệu chỉnh FDR (Benjamini–Hochberg)",
                  sig.drop(columns=[c for c in ("CI95",) if c in sig.columns]))
        self.show("4", "Tương quan riêng phần", part)
        self.show("4", "Trong cửa hàng (rm_corr) so với gộp", within)

    # ---------------------------------------------------------------- 5. khuynh/mùa
    def trend(self) -> None:
        self.log("[5] khuynh hướng và mùa vụ")
        start, end = self.cfg.period
        for t, d, m, unit in SERIES:
            if not self.has(t):
                continue
            frame = self.daily(t, d)
            s = trend.daily_series(frame, m, start, end)
            if s.notna().sum() < 70:
                continue
            tag = f"{t}_{m}"
            dec = trend.decompose(s)
            seg = trend.change_points(s)
            mkr = trend.trend_test(s)
            info = {"table": t, "measure": m, "n_missing_days": int(s.isna().sum()), **mkr,
                    **trend.strength(dec), **trend.stationarity(s), **trend.weekday_test(s)}
            self.add("5_trend_tests", info)
            self.add("5_change_points", seg.assign(table=t, measure=m))
            self.add("5_daily_decomposition", dec.reset_index(names="day").assign(table=t, measure=m))
            pgm = trend.periodogram(s)
            self.add("5_periodogram_peaks", pgm[pgm["is_peak"]].nlargest(5, "power").assign(table=t, measure=m))
            wk, mo, ac = trend.weekday_profile(s), trend.monthly_profile(s), trend.autocorrelation(s)
            self.add("5_weekday_profile", wk.assign(table=t, measure=m))
            self.add("5_monthly_profile", mo.assign(table=t, measure=m))
            self.add("5_acf", ac.assign(table=t, measure=m))
            direction = {"increasing": "tăng", "decreasing": "giảm"}.get(mkr["mk_trend"], "không có xu hướng đơn điệu")
            s7 = info.get("strength_seasonal_7", 0.0)
            self.fig(figures.daily_trend(s, dec, f"{t}.{m}: {direction} trong năm, {len(seg) - 1} điểm gãy",
                                         unit, seg), f"5_daily_{tag}", "5", f"Chuỗi ngày và điểm gãy, {tag}")
            self.fig(figures.decomposition_panels(dec, f"{t}.{m}: mùa vụ tuần F_S = {s7:.2f}, xu hướng F_T = "
                                                       f"{info['trend_strength']:.2f}"),
                     f"5_mstl_{tag}", "5", f"MSTL, {tag}")
            self.fig(figures.periodogram_plot(pgm, f"{t}.{m}: chu kỳ nổi bật trong phổ Lomb–Scargle"),
                     f"5_periodogram_{tag}", "5", f"Lomb–Scargle, {tag}")
            self.fig(figures.calendar_heatmap(s, f"{t}.{m}: lịch theo ngày", unit), f"5_calendar_{tag}", "5",
                     f"Lịch nhiệt, {tag}")
            wtitle = f"{t}.{m}: {wk.loc[wk['mean'].idxmax(), 'weekday']} cao nhất tuần"
            self.fig(figures.weekday_bars(wk, wtitle, unit),
                     f"5_weekday_{tag}", "5", wtitle)
            self.fig(figures.monthly_bars(mo, f"{t}.{m}: tháng {mo.loc[mo['mean_per_day'].idxmax(), 'month'][-2:]} "
                                              "cao nhất tính theo ngày", unit), f"5_monthly_{tag}", "5",
                     f"Hồ sơ tháng, {tag}")
            self.fig(figures.acf_plot(ac, f"{t}.{m}: tự tương quan lặp theo chu kỳ tuần"), f"5_acf_{tag}", "5",
                     f"ACF, {tag}")
            if m in ("SalesDollars", "Dollars"):
                idx = trend.store_weekday_index(trend.store_day_matrix(frame, m, start, end))
                if len(idx) >= 3:
                    self.add("5_store_weekday_index", idx.reset_index(names="Store").assign(table=t, measure=m))
                    self.fig(figures.store_weekday_heatmap(idx, f"{t}: mùa vụ tuần không đồng nhất giữa các cửa hàng"),
                             f"5_store_weekday_{tag}", "5", f"Chỉ số thứ theo cửa hàng, {tag}")
            self.finding("5", f"{t}.{m}: Mann–Kendall (Hamed–Rao) {direction}, p = {mkr['mk_p']:.2g}, "
                              f"Sen {mkr['sen_change_pct_year']:+.1f} %/năm; F_S tuần {s7:.2f}; "
                              f"{info['stationarity']}.")
        if "5_trend_tests" in self.tables:
            t = self.table("5_trend_tests")
            self.show("5", "Kiểm định xu hướng, tính dừng và hiệu ứng thứ trong tuần",
                      t[[c for c in ("table", "measure", "n_missing_days", "mk_trend", "mk_p", "sen_change_pct_year",
                                     "trend_strength", "strength_seasonal_7", "strength_seasonal_30", "adf_p",
                                     "kpss_p", "friedman_p", "kendall_w") if c in t.columns]])
            self.show("5", "Điểm gãy cấu trúc (PELT)", self.table("5_change_points"))


def run(cfg: RunConfig = RunConfig(), steps: tuple[str, ...] = STEPS,
        log: Callable[[str], None] = print, pdf: bool = True) -> Run:
    t0 = time.perf_counter()
    r = Run(cfg, log=log)
    r.register()
    timing = []
    for step in steps:
        ts = time.perf_counter()
        getattr(r, step)()
        timing.append({"step": step, "seconds": round(time.perf_counter() - ts, 2)})
        log(f"[thời gian] {step}: {timing[-1]['seconds']:.1f} s")
    r.add("run_timing", pd.DataFrame(timing))
    import dcor
    import pandera
    import ruptures
    import scipy
    import sklearn
    import statsmodels
    info = {**{k: str(v) for k, v in asdict(cfg).items() if k != "thresholds"},
            **{f"threshold.{k}": v for k, v in asdict(cfg.thresholds).items()},
            "steps": ",".join(steps), "python": platform.python_version(), "duckdb": duckdb.__version__,
            "pandas": pd.__version__, "pandera": pandera.__version__, "scipy": scipy.__version__,
            "statsmodels": statsmodels.__version__, "sklearn": sklearn.__version__, "dcor": dcor.__version__,
            "ruptures": getattr(ruptures, "__version__", "?"), "seconds": round(time.perf_counter() - t0, 1)}
    info_df = r.add("run_info", pd.DataFrame({"key": list(info), "value": [str(v) for v in info.values()]}))
    paths = r.write()
    if pdf:
        r.content.run_info = info_df
        out = report.build_pdf(r.content, cfg.pdf_dir / "EDA_bao_cao.pdf")
        r.files.append(out)
        log(f"PDF → {out}")
    log(f"Tổng thời gian: {time.perf_counter() - t0:.1f} s")
    log(f"Xong: {len(paths)} bảng → {cfg.table_dir}; {len(r.content.figures)} hình → {cfg.figure_dir}")
    return r
