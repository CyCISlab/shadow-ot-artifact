# Verification: stability under the camera+gateway runs

## Status
The 242 camera+gateway (no-HMI) runs **remain part of the full study**
(3,777 runs, 31 effective compositions). They are reported, not removed.
This folder documents a **verification run** that re-derives the headline
results with those 242 runs excluded, to show the conclusions do not depend
on them. It does not change any reported count or table.

## Why these runs behave as they do
In the impact stage every trip is issued through a single device,
`primary_device = compromised_devices[0]`, and devices are compromised in a
fixed order in which `ip_camera` precedes `protocol_gateway`. So when a camera
and a gateway are present without an HMI, the camera takes the trip slot and the
gateway is not exercised. This is a property of the single-device trip mechanism
described in the threat model, and it is why the camera+gateway pairing shows a
measured interaction. These runs are part of the model's behaviour, so they are
kept in the reported data.

## What the verification shows
Re-run with:

    python3 verify_exclude_242.py ../research_results

| Quantity | Full study | Verification (excl. 242) |
|---|---|---|
| Runs | 3,777 | 3,535 |
| Effective compositions | 31 | 27 |
| Attack-success span | 0.0%–94.4% | 0.0%–94.4% |
| 18 reachable compositions (ranking set) | unchanged | unchanged |

All 242 excluded runs are 0%-success (gated) runs, so none is in the 18
reachable compositions used for the ranking comparison. The composition gate,
the ranking result (Jaccard@5 0.614 and the baseline margins), the two-stage,
detection-lead, and named-technique findings, and all IEEE 118-bus results are
therefore identical with or without them.

`excluded_runs.csv` lists the 242 runs; `composition_success_excl242.csv` gives
per-composition success on the 3,535-run verification subset.

## Reported numbers that stay as in the submitted draft
- 3,777 runs; 31 effective compositions.
- The separated reachability table, including the `protocol_gateway` row at
  n = 722 (the 242 runs remain in its denominator).
- The camera+gateway interaction / monotonicity result, which is a genuine
  measured consequence of the single-device trip mechanism.

## Open item unchanged by any of this — the "94.4%" label
The 94.4% / 72-run cell is labelled `legacy_hmi+printer+protocol_gateway` in the
text and `ip_camera+legacy_hmi+printer` in the appendix. These are two grouping
conventions (pinned composition vs effective device set), both pointing at a
genuine 0.944 cell but not the same 72 runs. Pick one convention and use it
consistently.
