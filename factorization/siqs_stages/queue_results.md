# Throughput on 32 uniform integers

All 36 batches returned the expected complete factorizations. There were 1,152 verified requests, 5,220 A4 checks, zero fallbacks and zero timeouts. The measurements charge worker startup, shutdown and independent verification. Each four-worker batch assigns eight inputs to each process by position in the shuffled queue. [Protocol](queue_protocol.md) · [Raw batch measurements](queue_waves.tsv) · [Every checked factorization](queue_rows.tsv.gz)

| Scalar algorithm | One worker, inputs/s | Four workers, inputs/s | Paired one-to-four speedup, median [range] | Highest sum of four worker RSS peaks |
|---|---:|---:|---:|---:|
| Stock TIFA | 48.18 | 87.72 | 1.823 [1.582–2.218] | 72.70 MiB |
| Retained scalar package | 48.84 | 88.83 | 1.817 [1.574–2.129] | 72.84 MiB |
| Paired fill | 50.73 | 88.53 | 1.742 [1.554–2.106] | 72.50 MiB |

Rates use the median wall time over all six complete batches for each configuration. Stock time divided by paired-fill time within each block was 1.056 on one worker (range 1.040–1.083) and 1.021 on four (0.993–1.039). The four-worker medians for retained and paired fill differ by 0.3 input/s, and their order changes across blocks. Retained divided by paired fill had a median of 1.021 and a range of 0.985–1.033 when each pair shared the same input order. The range gives the observed minimum and maximum. [Configuration summary](queue_summary.tsv) · [All six paired ratios](queue_ratios.tsv) · [Worker CPU and RSS](queue_workers.tsv)

An offline projection treats each single-worker native time as the fixed cost of an indivisible job. Any four-worker schedule then takes at least the greater of the longest job and one quarter of total work. The same 196-bit input, `m-196-3`, set this bound in all 18 arm–block combinations and took 37.9–40.3% of serial work. The median ideal throughput ceilings were 128.3, 129.1 and 128.7 inputs/s for stock, retained and paired fill, respectively. Using the six frozen orders, the median projected static makespans were 341.5, 336.0 and 333.0 ms. Assigning the next job in queue order to the next free worker yielded projected medians of 288.4, 283.4 and 283.5 ms. Both projections omit startup, shutdown, validation overhead and contention. Dynamic queue performance remains unmeasured. [All 18 projections](queue_balance.tsv) · [Bound and scheduling calculation](queue_balance.py)
