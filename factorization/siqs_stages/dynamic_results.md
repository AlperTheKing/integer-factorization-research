# Assigning each new factorization to the next free worker

Giving the next integer in queue order to the first available worker increased measured throughput on both 32-input batches. Every solver benefited in five of six input orders on each batch. For paired fill the median matched static/FIFO wall-time ratio was 1.105 on M/N and 1.185 on O/P. The same scheduling change also helped stock TIFA and the previously retained implementation. Each comparison used four persistent single-thread processes, including startup and full output validation, with identical input pipes and scheduling code. [Frozen protocol](dynamic_protocol.md) · [Every batch](dynamic_waves.tsv)

| Batch | Scalar algorithm | Fixed round robin, inputs/s | Next free, inputs/s | Within-block static/FIFO time, median [range] |
|---|---|---:|---:|---:|
| M/N | Stock TIFA | 87.45 | 102.28 | 1.111 [0.957–1.558] |
| M/N | Retained package | 88.15 | 103.32 | 1.113 [0.957–1.537] |
| M/N | Paired fill | 88.96 | 103.48 | 1.105 [0.956–1.498] |
| O/P | Stock TIFA | 55.93 | 66.73 | 1.193 [0.932–1.534] |
| O/P | Retained package | 56.30 | 66.90 | 1.200 [0.926–1.529] |
| O/P | Paired fill | 57.15 | 67.04 | 1.185 [0.914–1.477] |

The rates divide 32 by each configuration's median elapsed time. The ratios first pair runs sharing an input order and then take their median. The range is the observed minimum and maximum across six blocks. On the original M/N orders, paired fill took a median of 359.70 ms with fixed assignment and 309.25 ms with next-free assignment. Its earlier cost-only projections for those orders were 333.0 and 283.5 ms, respectively. [All paired ratios](dynamic_ratios.tsv) · [Measured rates and CPU](dynamic_summary.tsv) · [Earlier projection](queue_balance.tsv)

All 72 batches returned the expected prime factors and multiplicities for all 2,304 requests. Each output also underwent independent product reconstruction. There were 12,024 A4 calls, zero fallbacks and zero timeouts. For paired fill, median cumulative worker CPU on M/N was 685.7 ms under fixed assignment and 686.9 ms under next-free assignment. On O/P it was 1,092.8 and 1,095.5 ms. The corresponding maximum sums of worker RSS peaks were 72.53 and 76.75 MiB on M/N and 100.59 and 105.20 MiB on O/P. The sum can include shared pages and worker peaks reached at different times. [Per-worker resource records](dynamic_workers.tsv) · [Timestamped assignments and outputs](dynamic_rows.tsv.gz)
