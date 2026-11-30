# Fresh-process results for the frozen ECM schedule

All 432 independently spawned children returned the two expected factors, and all 864 A4 v2 verdicts had status 2. The panel contains 18 generated numbers, one from each confirmation seed, width and input population. The table gives the mean of each input’s three-run median. Peak memory is the largest child RSS across the 54 observations in each row.

| Workers | Method | Complete process, ms | Internal request, ms | Process CPU, ms | Mean case-median RSS, MiB | Maximum RSS, MiB |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Trained ECM order | 77.35 | 69.87 | 76.58 | 7.77 | 10.98 |
| 1 | Full native prelude + signed sieve | 79.80 | 72.39 | 79.04 | 7.97 | 11.19 |
| 1 | Signed sieve | 93.77 | 86.35 | 93.00 | 7.93 | 9.61 |
| 1 | General TIFA | 82.19 | 76.07 | 81.36 | 10.28 | 23.27 |
| 2 | Trained ECM order | 50.34 | 42.30 | 83.09 | 8.00 | 11.56 |
| 2 | Full native prelude + signed sieve | 50.78 | 42.81 | 85.25 | 8.17 | 11.64 |
| 2 | Signed sieve | 59.43 | 51.64 | 101.00 | 8.26 | 10.19 |
| 2 | General TIFA | 51.49 | 45.15 | 87.77 | 10.60 | 24.23 |

The full hybrid took 1.032 times the trained process time at one worker and 1.009 times at two. The corresponding general TIFA ratios were 1.063 and 1.023. The fastest observed method varied with width. General TIFA had the lowest mean at 144 bits, the full native prelude at 168 bits, and the trained schedule at 192 bits, at both worker caps. Each width contains six cases.

Process lifetime includes executable and DSO loading, any policy file read, per-process initialization, factorization, both A4 calls, output, and exit. The operating-system file cache was uncontrolled. These descriptive comparisons apply to the measured inputs. The training cost is reported in the separate schedule study.

Run `python3 cold.py --analyze-only` to recompute the full width and population breakdown from `cold_calls.tsv.gz`. `cold_summary.tsv` holds all 128 summary cells. The selection and rotation are in `cold_protocol.md`, with the binary and source hashes in `cold_pins.json`.
