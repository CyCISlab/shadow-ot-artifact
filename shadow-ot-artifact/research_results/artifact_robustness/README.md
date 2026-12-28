# Robustness checks on the IEEE bus study

This folder holds the analyses that answer 
the main (IEEE 39-bus) study: whether a threshold was tuned, whether the
aggregation rule was chosen to flatter the result, whether the reachability
table encodes the compositions it is scored against, how uneven the attack
targeting was, and whether a reported limitation was found systematically.

## Files

### `data/`

| File | Contents |
|---|---|
| `epsilon_sweep.csv` | Top-k fidelity at seven values of the floor, from 0 to 0.5, with how many breakers each value actually floors. Metrics are identical from 0 to 0.30. |
| `aggregation_comparison.csv` | Jaccard and recall at k = 3, 5, 7 under noisy-OR, maximum, mean, and clipped sum. |
| `aggregator_rank_sets.csv` | The top-k breaker sets each rule selects, showing the rules are *not* rank-equivalent: at k = 3 noisy-OR selects a second set on the device-rich compositions. |
| `targeting_distribution.csv` | Realised trips per breaker, share of all trips, and which incident playbooks name each breaker as a candidate target. |
| `targeting_robustness.csv` | Fidelity on all runs, with the score-weighted playbook excluded, and restricted to the five least-targeted breakers. |
| `heldout_summary.csv` | Full-matrix vs leave-one-composition-out fidelity per method, with whether each method consumes the matrix at all. |
| `heldout_per_composition.csv` | Per composition: held-out scores, the mean absolute change in the score, the full-vs-held-out rank correlation, and whether the top-5 changed. |
| `robustness_summary.csv` | One row gathering the held-out and stability statistics, including the 50%-subsample check. |
| `monotonicity_pairs.csv` | All ten device-type pairs against their strongest single type, with Fisher p-values and a verdict per pair. |