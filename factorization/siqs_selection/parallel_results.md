# Independent-factorization throughput

The fitted 176-bit cofactor rule had the highest observed median throughput of the four arms in both batches at one and two resident processes. With two processes it completed 62.71 integers/s on Q/R and 35.72 integers/s on S/T, compared with 61.74 and 34.90 for the mainline terminal solver. The median paired throughput advantage over mainline was 1.020× and 1.015× respectively. Each process used a single internal worker. [Four-block results](parallel_summary.tsv) · [Paired rate ratios](parallel_ratios.tsv)

| Batch | Terminal provider or rule | One process, integers/s | Two processes, integers/s | Paired scaling | Maximum sum of two worker RSS peaks, MiB |
|---|---|---:|---:|---:|---:|
| Q/R | Combined TIFA | 47.28 | 60.39 | 1.276× | 52.73 |
| Q/R | Threshold 176 | 48.08 | 62.71 | 1.317× | 33.22 |
| Q/R | Embedded msiqs | 47.17 | 62.18 | 1.315× | 28.81 |
| Q/R | Mainline msiqs | 46.74 | 61.74 | 1.321× | 29.77 |
| S/T | Combined TIFA | 28.53 | 33.83 | 1.184× | 64.38 |
| S/T | Threshold 176 | 29.72 | 35.72 | 1.198× | 34.16 |
| S/T | Embedded msiqs | 29.22 | 35.09 | 1.201× | 28.63 |
| S/T | Mainline msiqs | 29.04 | 34.90 | 1.198× | 29.64 |

For the threshold rule, the paired two-process scaling ranged from 1.032× to 1.690× across the four Q/R queue orders and 1.133× to 1.217× on S/T. The two workers each retained their assigned round-robin queue through completion. The rates include launching a process for its whole queue and validating the outputs. RSS is the sum of process peaks measured by the OS, which can occur at different times. [Wave clocks](parallel_waves.tsv) · [Individual workers](parallel_workers.tsv)

Across the 64 complete waves, 96 processes returned all 1,792 expected factorizations, with 9,216 A4 calls and zero PARI completions. Each output vector and its product were checked against the independent prime labels. These are batch-throughput measurements on 56 distinct ordinary integers and fixed process budgets. They measure the throughput of independent jobs; splitting the work of an individual hard number requires its own comparison. [Original rows and factor vectors](parallel_rows.tsv.gz) · [Verification](parallel_audit.json) · [Frozen design](parallel_protocol.md)
