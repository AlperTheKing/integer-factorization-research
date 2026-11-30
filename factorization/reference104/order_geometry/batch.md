# End-to-end throughput at one and four scalar processes

Across four complete batches on the same 432 synthetic numbers, retained TIFA processed **1,718 products/s** at one process and **4,261 products/s** at four. The expanded plan processed **219 and 222 products/s**. The reference plan contains exactly the same stages as the expanded plan at all three widths. The two rows repeat the same computation under different schedule-file names. [Four paired measurements per arm](data/batch-runs.tsv) · [Verified outputs and memory per worker](data/batch-shards.tsv)

| Arm | 1 process, products/s | 4 processes, products/s | Median paired scaling (range) | Median per-process peak RSS, MiB (1 / 4) |
|---|---:|---:|---:|---:|
| Retained general TIFA | 1,718.3 | 4,261.5 | 2.52× (2.43–2.56) | 5.98 / 5.75 |
| YAFU smallauto plus retained completion | 1,010.5 | 2,690.1 | 2.67× (2.51–2.87) | 4.83 / 4.69 |
| Trained reference sequence | 217.9 | 221.8 | 1.02× (1.02–1.02) | 11.25 / 11.09 |
| Expanded sequence | 218.5 | 221.7 | 1.02× (1.01–1.02) | 11.27 / 11.19 |

Throughput divides 432 by the median batch time. Scaling uses the median of four paired one-process/four-process time ratios. The range shows all four repetitions on these same inputs. Individual wait4 peak resident sizes describe each solver process. The limited number of repeats measures run variability on this machine. [Machine-readable summary](data/batch-summary.tsv)

At one process the expanded plan spent a median **233.1 ms** of aggregated process CPU in its timed requests but took **1,977.0 ms** wall time for all three width cohorts. Retained TIFA recorded **230.6 ms** within requests and **251.4 ms** for the complete batch. The CADO bridge initializes its full 103-method upstream default strategy along with the bounded probes when the CADO provider loads. The schedule loader examines the complete width table, so processes for the 128-bit cohort also prepare CADO even though that width's fitted rule uses only smallone. The clock charges initialization, process retirement, temporary-file I/O and validation. The separate follow-up measured startup directly and deferred the unused construction. [Corrected throughput](lazy_batch.md) · [Original CADO plan setup](../cofactor_strategy/facul_bridge.cpp) · [Full fitted plan](data/expanded.plan)

Three generated panels each supplied 144 distinct inputs. Each repetition supplies the same shuffled 144 inputs per width to every arm. Widths run consecutively to use the historical tuning directory at 96 bits and native parameters thereafter. One solver process handles each shard of a width, and all its processes then retire. With four workers each receives 36 inputs of that width. Both factors pass A4 in every complete request. The coordinator checks their exact product, the two independent prime labels and the per-shard output digest. All 13,824 requested factorizations matched, with 240 per-process RSS records and the same verified shard digest across arms. The width partition and 432-input workload affect the results.

Run `python3 -B batch.py data` in a fresh study output directory after fitting, with the pinned solver dependencies in place. To recompute the summary from the archived run records, use `python3 -B batch.py data --summarize`. [Driver](batch.py) · [Batch settings and hashes](data/batch-freeze.json) · [Study protocol](protocol.md)
