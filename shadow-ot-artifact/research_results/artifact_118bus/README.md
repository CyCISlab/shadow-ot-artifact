# IEEE 118-bus generalisation — data and analysis

This folder contains every result reported in the paper's larger grid (IEEE 118-bus)

The 118-bus study is a **scoped replication**, not a second full study. Its
purpose is to check that the measurement procedure and the composition-conditioned
score still behave as claimed when the grid, the breaker set, and the physical
prior are all re-derived from a different case. The 39-bus study remains the
primary evidence for the ranking claim.

## Files

### `data/`

| File | Rows | Contents |
|---|---|---|
| `runs_118.csv` | 1,799 | One row per valid run: composition, devices present, playbook, technique, success, breakers tripped, load shed, collapse flag. The base record everything else is derived from. |
| `composition_gating_118.csv` | 6 | Attack success per pinned composition with Wilson 95% intervals and mean load shed. |
| `reachability_matrix_118.csv` | 85 | The re-derived 5 x 17 reachability table `p_hat(b\|d)`, with run counts, trip counts, and Wilson intervals per cell. |
| `ranking_fidelity_118.csv` | 4 | The headline ranking comparison — this is the paper's 118-bus results table. |
| `ranking_per_composition_118.csv` | 18 | The same comparison broken out per reachable composition and per k, with Spearman rho and p-values. |
| `method_scores_118.csv` | 34 | Per-breaker scores for each method under each reachable composition, for auditing the rankings directly. |
| `bootstrap_118.csv` | 2 | Paired bootstrap improvement in Jaccard@5 over each baseline, with 95% intervals. |
| `breaker_config_118.csv` | 17 | Breaker to generator-bus mapping, generator MW, `s_phys`, raw single-trip load shed in MW, tercile tier, and network zone. |
| `topology_118_edges.csv` | 186 | The transmission topology used to build the baselines: 177 lines and 9 two-winding transformers. |

## Scope and limitations

- Only two of the six pinned compositions are reachable, and both are
  single-type. The reachability aggregation over several simultaneously
  reaching device types is therefore not exercised on this grid.
- The composition gate is resolved on the cyber side, so its reproduction here
  is evidence about the threat model rather than about grid size. The ranking
  comparison on the 17-breaker set is what tests the score at larger scale.
- Load shed saturates on this case once any control path is reached, so
  consequence-weighted metrics discriminate poorly here and are not reported.
- Full per-run logs, the testbed, and the 39-bus study are in the main artifact
  bundle; this folder covers only the 118-bus subsection.
