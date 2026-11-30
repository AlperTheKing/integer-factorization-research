# Merging cofactor certificates on one number

The third sample includes 160 fresh products from two independent seeds, 256 through 8,192 bits and all four generation families. Each complete duration includes the two-worker communication when applicable, the real A4 v2 decisions, residual factorization if needed, and reconstruction of the complete factor list. The driver compares the returned result against separately proved labels. [Frozen design](merge_protocol.md) · [Distinct inputs](merge_panel.json) · [Binary identities and frozen roster](merge_pins.json)

| Worker cap | Method | Complete, µs | Extraction, µs | Process CPU, µs | A4, µs | Peak MiB |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Input-only square/carry selector | 57.60 | 20.79 | 57.24 | 31.82 | 4.19 |
| 1 | Original interval | 76.03 | 39.11 | 75.66 | 31.90 | 4.20 |
| 1 | Merged interval | 76.03 | 39.07 | 75.74 | 31.89 | 4.33 |
| 1 | Archived serial carry | 44.51 | 7.83 | 44.17 | 31.76 | 3.81 |
| 2 | Input-only square/carry selector | 69.19 | 29.25 | 82.05 | 34.22 | 4.19 |
| 2 | Original interval | 74.64 | 33.63 | 89.02 | 35.40 | 4.28 |
| 2 | Merged interval | 73.47 | 31.92 | 87.12 | 35.88 | 4.28 |
| 2 | Archived serial carry | 44.47 | 7.84 | 44.16 | 31.66 | 3.78 |

Each entry apart from RSS is the arithmetic mean of the 160 per-input five-rotation medians. RSS is the maximum observed process peak over five resident blocks for that method and cap. The scalar merged endpoint calls the same original dynamic library as the scalar control. Its near-equality check measures run-to-run variability on the host with the small dispatch cost. The two-worker methods compare different ways to compose the partial results on the same integer. [Means by width and family](merge_summary.tsv) · [CPU and elapsed scaling](merge_scaling.tsv)

| Cap | Reference divided by merged | Clock | Ratio | Paired 95% interval | Merged wins |
|---:|---|---|---:|---:|---:|
| 1 | Original interval | wall | 1.0000 | 0.9978–1.0022 | 82/160 |
| 1 | Archived serial carry | wall | 0.5854 | 0.5755–0.5955 | 47/160 |
| 1 | Input-only square/carry selector | wall | 0.7575 | 0.7484–0.7660 | 53/160 |
| 1 | Original interval | extract | 1.0010 | 0.9991–1.0029 | 78/160 |
| 1 | Archived serial carry | extract | 0.2005 | 0.1977–0.2037 | 54/160 |
| 1 | Input-only square/carry selector | extract | 0.5321 | 0.5201–0.5434 | 59/160 |
| 2 | Original interval | wall | 1.0160 | 1.0097–1.0222 | 115/160 |
| 2 | Archived serial carry | wall | 0.6053 | 0.5958–0.6147 | 0/160 |
| 2 | Input-only square/carry selector | wall | 0.9418 | 0.9310–0.9525 | 81/160 |
| 2 | Original interval | extract | 1.0536 | 1.0434–1.0627 | 138/160 |
| 2 | Archived serial carry | extract | 0.2456 | 0.2412–0.2505 | 0/160 |
| 2 | Input-only square/carry selector | extract | 0.9163 | 0.8941–0.9378 | 107/160 |

All 6,400 measured requests and 1,600 warm-ups returned the complete expected factorization. The formal requests performed 408,720 A4 decisions, including 1,600 rejected composite tails whose factors were subsequently recovered and tested. The warm requests made 103,080 A4 decisions. The unadjusted paired intervals resample complete inputs within seed, width and family. [Paired ratios across all strata](merge_ratios.tsv) · [Individual calls](merge_calls.tsv.gz) · [Process blocks](merge_blocks.tsv)
