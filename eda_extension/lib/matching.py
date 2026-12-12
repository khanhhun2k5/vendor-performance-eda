"""Ghép một-một hóa đơn ↔ PO trong từng cụm xung đột (E173–E174).

Mục tiêu từ điển (lexicographic): (1) tối đa số cặp, (2) tối thiểu Σ|lệch PODate|.
Cài bằng linear_sum_assignment với chi phí cạnh = |lệch|, cạnh không tồn tại = M
(M > Σ mọi |lệch| trong cụm ⇒ mọi nghiệm tối ưu có số cặp tối đa).
Tính duy nhất: với mỗi cạnh đã chọn, cấm cạnh đó và giải lại; nếu đạt cùng
(số cặp, tổng lệch) ⇒ tồn tại nghiệm tối ưu khác ⇒ cụm "chưa xác định".
"""
from __future__ import annotations

import networkx as nx
import numpy as np
from scipy.optimize import linear_sum_assignment


def _solve(inv, po, cost_edges, forbid=None):
    n, m = len(inv), len(po)
    total = sum(abs(c) for c in cost_edges.values())
    M = total + 1.0
    C = np.full((n, m), M * 10)  # không cạnh
    for (i, j), c in cost_edges.items():
        if forbid is not None and (i, j) == forbid:
            continue
        C[inv.index(i), po.index(j)] = abs(c)
    r, k = linear_sum_assignment(C)
    pairs = [(inv[a], po[b]) for a, b in zip(r, k) if C[a, b] < M * 10]
    cost = sum(abs(cost_edges[p]) for p in pairs)
    return pairs, len(pairs), cost


def assign_clusters(edges: dict[tuple[str, str], float]) -> tuple[list[dict], list[dict]]:
    """edges: (inv_id, po_id) -> lệch ngày có dấu. Trả về (cặp được chọn, thông tin cụm)."""
    g = nx.Graph()
    for i, j in edges:
        g.add_edge(("I", i), ("P", j))
    chosen, clusters = [], []
    for cid, comp in enumerate(nx.connected_components(g)):
        inv = sorted(x[1] for x in comp if x[0] == "I")
        po = sorted(x[1] for x in comp if x[0] == "P")
        ce = {(i, j): edges[(i, j)] for i in inv for j in po if (i, j) in edges}
        pairs, k, cost = _solve(inv, po, ce)
        unique = True
        if len(ce) > len(pairs):  # còn cạnh thay thế ⇒ thử cấm từng cạnh
            for p in pairs:
                _, k2, c2 = _solve(inv, po, ce, forbid=p)
                if k2 == k and abs(c2 - cost) < 1e-9:
                    unique = False
                    break
        clusters.append({"cluster": cid, "n_inv": len(inv), "n_po": len(po), "n_edges": len(ce), "n_pairs": k,
                         "total_abs_days": cost, "unique_optimum": unique})
        for i, j in pairs:
            chosen.append({"inv_id": i, "po": j, "cluster": cid, "signed_days": ce[(i, j)], "cluster_unique": unique})
    return chosen, clusters
