# Shadow OT — Reproducibility Artifact

Public release for the paper *Beyond the Asset Inventory: Breaker Criticality
Under Shadow OT in Smart Grids* (Y. Alrowaili, N. Saxena, A. Brighente,
M. Conti). It contains the co-simulation testbed, every run log, and the
analysis behind each table and figure in the paper.

## Repository layout
- `research_results/` — all run logs, reachability tables, ranking and
  robustness outputs, and the IEEE 118-bus data behind every table and figure.
- `testbed/` — Docker device references and a simulated PLC, wired together by
  `docker-compose.yml`. Six containers: five Shadow-OT device classes plus the
  PLC. **Redacted:** default credentials, command-execution endpoints, and
  vendor identifiers are removed (see `testbed/README.md`).
- `baselines/` — reference implementations of the two static baselines
  (CPBC and the graph-convolution score) used in the ranking comparison.
- `verification/` — a verification run excluding the 242 camera+gateway
  (no-HMI) runs, showing the headline results are stable. The 242 runs remain
  part of the full study; nothing here changes a reported count or table.

## Notes
- The testbed is redacted so the release carries no credentials, exploit
  payloads, or instructions for attacking a real device; it preserves only the
  service surfaces the cyber federate uses to measure reachability.
- `research_results/raw_results_20260421_143911.json` is the full factorial run
  log (~27 MB). If GitHub's web upload rejects it, push with `git` or Git LFS
  (`git lfs track "*.json"`), or use the two-part split and merge with:
  ```python
  import json
  a = json.load(open("raw_results_20260421_143911_part1of2.json"))["0.0"]
  b = json.load(open("raw_results_20260421_143911_part2of2.json"))["0.0"]
  json.dump({"0.0": a + b}, open("raw_results_20260421_143911.json", "w"))
  ```
