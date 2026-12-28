from __future__ import annotations

import numpy as np
import networkx as nx
from typing import Dict

DEVICE_CVSS = {
    "legacy_hmi":       9.8,
    "protocol_gateway": 9.4,
    "ip_camera":        7.5,
    "printer":          6.5,
    "wireless_ap":      5.0,
}

DEVICE_ZONE_REACHABILITY = {
    "legacy_hmi":       {"A": 0.95, "B": 0.40, "C": 0.15},
    "protocol_gateway": {"A": 0.85, "B": 0.90, "C": 0.35},
    "ip_camera":        {"A": 0.30, "B": 0.50, "C": 0.20},
    "printer":          {"A": 0.20, "B": 0.45, "C": 0.25},
    "wireless_ap":      {"A": 0.10, "B": 0.15, "C": 0.20},
}

BREAKER_ZONE = {
    0: "A", 1: "A", 2: "A", 3: "B", 4: "B",
    5: "B", 6: "B", 7: "C", 8: "C", 9: "C",
}

IEEE39_LINES = [
    (1, 2),  (1, 39), (2, 3),  (2, 25),  (3, 4),  (3, 18),
    (4, 5),  (4, 14), (5, 6),  (5, 8),   (6, 7),  (6, 11),
    (7, 8),  (8, 9),  (9, 39), (10, 11), (10, 13),(13, 14),
    (14, 15),(15, 16),(16, 17),(16, 19), (16, 21),(16, 24),
    (17, 18),(17, 27),(21, 22),(22, 23), (23, 24),(23, 36),
    (25, 26),(26, 27),(26, 28),(26, 29), (28, 29),
]

BREAKER_FROM_BUS = {
    0: 2,  1: 6,  2: 10, 3: 19, 4: 20,
    5: 22, 6: 23, 7: 25, 8: 29, 9: 1,
}

def build_cyber_physical_graph() -> nx.Graph:

    G = nx.Graph()

    G.add_node("attacker", kind="external")
    G.add_node("it_network", kind="cyber")
    G.add_edge("attacker", "it_network", weight=0.1)

    for dev, cvss in DEVICE_CVSS.items():
        G.add_node(f"dev_{dev}", kind="cyber")

        G.add_edge("it_network", f"dev_{dev}", weight=1.0 / (cvss + 1.0))

    G.add_node("plc", kind="cyber_physical")
    for dev in DEVICE_CVSS:
        max_reach = max(DEVICE_ZONE_REACHABILITY[dev].values())
        G.add_edge(f"dev_{dev}", "plc", weight=1.0 / (max_reach + 0.01))

    for bus_num in range(1, 40):
        G.add_node(f"bus_{bus_num}", kind="physical")
    for f, t in IEEE39_LINES:

        G.add_edge(f"bus_{f}", f"bus_{t}", weight=1.0)

    for brk in range(10):
        from_bus = BREAKER_FROM_BUS[brk]
        G.add_node(f"brk_{brk}", kind="physical")

        G.add_edge("plc", f"brk_{brk}", weight=1.0)

        G.add_edge(f"brk_{brk}", f"bus_{from_bus}", weight=0.5)

    return G

def compute_cpbc_scores() -> Dict[int, float]:

    G = build_cyber_physical_graph()
    bc = nx.betweenness_centrality(G, weight="weight", normalized=True)
    scores = {b: float(bc.get(f"brk_{b}", 0.0)) for b in range(10)}

    vals = list(scores.values())
    lo, hi = min(vals), max(vals)
    if hi > lo:
        scores = {k: (v - lo) / (hi - lo) for k, v in scores.items()}
    return scores

if __name__ == "__main__":
    scores = compute_cpbc_scores()
    print("CPBC scores (Umunnakwe et al. 2021):")
    for b, s in sorted(scores.items(), key=lambda x: -x[1]):
        print(f"  Breaker {b}: {s:.4f}")
