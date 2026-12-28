This directory is the **public release** of the Docker testbed described in
the paper *When Shadow OT Opens the Breaker Path: Composition-Conditioned Criticality in Smart Grid*. It contains six containers — five Shadow-OT device-class
references and a simulated PLC — wired together by `docker-compose.yml`.


## Repository layout (anonymised release)
- `research_results/` — all run logs, reachability tables, ranking and
  robustness outputs, and the IEEE 118-bus data behind every table and figure.
- `testbed/` — redacted Docker device references (credentials, command-execution
  endpoints, and vendor identifiers removed; see `testbed/README.md`).
- `baselines/` — reference implementations of the two static baselines
  (CPBC and the graph-convolution score) used in the ranking comparison.
- `verification/` — a verification run excluding the 242 camera+gateway
  (no-HMI) runs, showing the headline results are stable. The 242 runs remain
  part of the full study; nothing here changes a reported count or table.

This release is anonymised for double-blind-style review: it contains no author
names, affiliations, emails, or private credentials.
