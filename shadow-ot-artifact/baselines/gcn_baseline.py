from __future__ import annotations

import numpy as np
import networkx as nx
from typing import Dict

from cpbc_baseline import build_cyber_physical_graph, DEVICE_CVSS

def _engineer_node_features(G: nx.Graph) -> np.ndarray:

    nodes = list(G.nodes())
    n = len(nodes)
    features = np.zeros((n, 3), dtype=float)

    clustering = nx.clustering(G)

    for i, node in enumerate(nodes):
        if node == "attacker":
            features[i, 0] = 1.0
        elif node.startswith("dev_"):
            dev = node.replace("dev_", "")
            features[i, 0] = DEVICE_CVSS.get(dev, 0.0) / 10.0

        features[i, 1] = float(clustering.get(node, 0.0))
        features[i, 2] = G.degree(node)

    if features[:, 2].max() > 0:
        features[:, 2] /= features[:, 2].max()

    return features, nodes

def _symmetric_normalised_adjacency(G: nx.Graph) -> np.ndarray:

    nodes = list(G.nodes())
    n = len(nodes)
    idx = {node: i for i, node in enumerate(nodes)}
    A = np.zeros((n, n), dtype=float)
    for u, v, data in G.edges(data=True):
        w = float(data.get("weight", 1.0))

        similarity = 1.0 / (w + 1e-6)
        A[idx[u], idx[v]] = similarity
        A[idx[v], idx[u]] = similarity

    A = A + np.eye(n)
    deg = A.sum(axis=1)
    d_inv_sqrt = 1.0 / np.sqrt(np.maximum(deg, 1e-12))
    D_inv_sqrt = np.diag(d_inv_sqrt)
    return D_inv_sqrt @ A @ D_inv_sqrt

def _relu(x: np.ndarray) -> np.ndarray:
    return np.maximum(0.0, x)

def compute_gcn_scores() -> Dict[int, float]:

    G = build_cyber_physical_graph()
    features, nodes = _engineer_node_features(G)
    A_hat = _symmetric_normalised_adjacency(G)

    H1 = _relu(A_hat @ features)
    H2 = _relu(A_hat @ H1)

    raw = {}
    for i, node in enumerate(nodes):
        if node.startswith("brk_"):
            brk_id = int(node.split("_")[1])
            raw[brk_id] = float(np.linalg.norm(H2[i]))

    vals = list(raw.values())
    lo, hi = min(vals), max(vals)
    if hi > lo:
        return {k: (v - lo) / (hi - lo) for k, v in raw.items()}
    return {k: 0.0 for k in raw}

if __name__ == "__main__":
    scores = compute_gcn_scores()
    print("GCN-inspired critical component scores (Li et al. 2025 lineage):")
    for b, s in sorted(scores.items(), key=lambda x: -x[1]):
        print(f"  Breaker {b}: {s:.4f}")
