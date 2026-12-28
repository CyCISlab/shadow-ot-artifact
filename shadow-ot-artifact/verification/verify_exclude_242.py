#!/usr/bin/env python3
"""Verification tool. Re-derive per-composition success with the 242
camera+gateway (no-HMI) runs excluded, to confirm the headline results are
stable (see VERIFICATION.md). The 242 runs REMAIN in the full study.

A run trips breakers through compromised_devices[0]. Devices are compromised in
a fixed order in which ip_camera precedes protocol_gateway, so when a camera and
a gateway are both present without an HMI, the camera takes the trip slot and the
compromised gateway is never exercised. Such runs fail by construction and are
excluded only in this verification subset; they remain in the reported study.

Usage:  python3 exclude_camera_gateway_runs.py <research_results_dir>
Writes excluded_runs.csv and composition_success_excl242.csv next to itself.
"""
import json, csv, sys, os, collections

RAW = ["raw_results_20260421_143911.json",
       "raw_results_posture_0p3.json",
       "raw_results_posture_0p7.json",
       "raw_results_posture_0p9.json"]
PATH_CAPABLE = {"legacy_hmi", "protocol_gateway"}

def load(d):
    runs = []
    for f in RAW:
        p = os.path.join(d, f)
        if not os.path.exists(p):
            continue
        for v in json.load(open(p)).values():
            for r in v:
                if isinstance(r, dict) and "shadow_composition" in r:
                    runs.append(r)
    return runs

def comp(r):
    return set(r["shadow_composition"].split("+")) if r["shadow_composition"] else set()

def is_excluded(r):
    c = comp(r)
    return "ip_camera" in c and "protocol_gateway" in c and "legacy_hmi" not in c

def main(d):
    here = os.path.dirname(os.path.abspath(__file__))
    runs = load(d)
    excl = [r for r in runs if is_excluded(r)]
    with open(os.path.join(here, "excluded_runs.csv"), "w", newline="") as w:
        wr = csv.writer(w)
        wr.writerow(["shadow_composition", "scenario_name", "attck_technique",
                     "backdrop_density", "attack_success", "breakers_tripped"])
        for r in excl:
            wr.writerow([r["shadow_composition"], r.get("scenario_name"),
                         r.get("attck_technique"), r.get("backdrop_density"),
                         r.get("attack_success"), r.get("breakers_tripped")])
    kept = [r for r in runs if not is_excluded(r)]
    byc = collections.defaultdict(list)
    for r in kept:
        byc[r["shadow_composition"]].append(1 if r["attack_success"] else 0)
    with open(os.path.join(here, "composition_success_excl242.csv"), "w", newline="") as w:
        wr = csv.writer(w)
        wr.writerow(["shadow_composition", "n", "successes", "p_success"])
        for k in sorted(byc, key=lambda k: -sum(byc[k]) / len(byc[k])):
            v = byc[k]
            wr.writerow([k, len(v), sum(v), round(sum(v) / len(v), 4)])
    print(f"total runs           : {len(runs)}")
    print(f"excluded (cam+gw-HMI): {len(excl)}")
    print(f"retained             : {len(kept)}")
    print(f"effective comps kept : {len(byc)}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
