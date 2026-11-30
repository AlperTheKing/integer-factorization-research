# Cost of constructing an unused CADO strategy

Deferring CADO's full default strategy until an explicit default request reduced the median startup and exit time for an empty expanded-plan process from **580.51 ms to 8.12 ms**. Solving three cohorts of 144 numbers on one process per cohort took **260.57 ms** in total with the corrected initialization, versus **1,977.45 ms** with the original initialization. The per-input searches used essentially the same amount of CPU, **232.61 and 232.44 ms** summed over the batch. This isolates a startup cost in the integration. [No-input comparisons](data/lazy-startup.tsv) · [Complete batch runs](data/lazy-runs.tsv)

| Arm | 1 process, products/s | 4 processes, products/s | Paired 4/1 scaling | Median individual-process peak RSS, MiB (1 / 4) |
|---|---:|---:|---:|---:|
| Original expanded plan | 218.5 | 221.8 | 1.016× | 11.29 / 11.14 |
| Expanded plan with deferred default setup | 1,657.9 | 3,869.9 | 2.333× | 6.90 / 6.69 |
| Retained TIFA | 1,736.2 | 4,298.3 | 2.478× | 5.95 / 5.75 |
| YAFU smallauto plus retained completion | 1,012.4 | 2,652.1 | 2.624× | 4.83 / 4.68 |

Throughput divides 432 by the median complete batch time across four repetitions. Paired speed ratios use per-repetition wall times. The corrected plan delivered **7.583×** the original plan's throughput at one process, and **17.463×** at four. Against retained TIFA its throughput ratio was **0.953×** (range 0.949–0.960) and **0.901×** (0.876–0.909), respectively. These ranges cover four repeated batches on the same 432 synthetic inputs. They describe run variability on this machine. Individual peak RSS is reported separately for each worker and width. [Complete summary](data/lazy-summary.tsv) · [Per-process peak memory and validated output hashes](data/lazy-shards.tsv)

For the no-input experiment, the runner starts, loads the complete three-width plan and its providers, reads EOF, and exits. Each of the four arms ran four times in paired orders. The median empty-run times were 5.59 ms for retained TIFA and 5.55 ms for smallauto. The approximate saving of 572.39 ms per expanded-plan startup, multiplied by the three width cohorts, accounts for 1,717.16 ms of the observed 1,716.87 ms single-process batch difference. These measurements use warm files on this host. Native provider setup is repeated in each solver process.

This follow-up uses the same modulus list, per-repetition input permutations, cohort widths, worker partitions, comparator configurations and timing boundaries as the [initial batch experiment](batch.md). It repeats the controls after correcting initialization. All 13,824 timed factorizations passed the exact product and independent label checks. The 240 validated shard digests match the original experiment. In a separate 432-input differential run, every pair of factors, winning stage and prefix-hit flag agreed between the eager and deferred versions. The fitted reference policy is byte-identical to the expanded policy. [Exact stage-level comparison](data/lazy-winners.tsv) · [Follow-up pins](data/lazy-freeze.json) · [Driver](lazy_batch.py)

To reproduce after the primary and original batch runs, use `python3 -B lazy_batch.py data --library /path/to/libfaculbench.dylib` with the associated lazy-build and lazy-check manifests in its directory. Use `python3 -B lazy_batch.py data --summarize` to recompute the table from the archived raw measurements.
