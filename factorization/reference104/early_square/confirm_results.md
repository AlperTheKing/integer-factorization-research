# Confirmation on 18 fresh balanced semiprimes

The deferred Rust reconstruction of SIQS dependencies completed the 198-, 202- and 206-bit confirmation panel in **423.39 ms at one worker and 232.18 ms at two**. Its median request time beat each of the three fixed references on all 18 inputs at both caps. The closest reference was the matched msiqs batch solver. It took 1.0302× and 1.0529× as long, respectively. Those ratios correspond to elapsed-time reductions of 2.93% and 5.03%. [Preregistered comparison](confirm_protocol.md) · [Matched ratios by width](confirm_ratios.tsv)

| Complete method | One worker, ms | Two workers, ms | Process CPU, one / two, ms | Peak block RSS, one / two, MiB |
|---|---:|---:|---:|---:|
| SIQS with deferred Rust reconstruction | 423.39 | 232.18 | 423.04 / 439.52 | 18.48 / 19.02 |
| Matched positive-multiplier msiqs batch solver | 436.16 | 244.47 | 435.81 / 445.64 | 15.25 / 13.77 |
| Balanced-input TIFA | 497.00 | 271.56 | 496.61 / 507.69 | 52.47 / 50.98 |
| Yamaquasi 0.3.0, explicit SIQS | 1,520.63 | 851.60 | 1,519.38 / 1,559.80 | 48.20 / 51.09 |

Each number is the arithmetic mean of the 18 per-input three-rotation medians, apart from RSS which is the largest observed resident-block peak. Moving deferred from one to two workers reduced elapsed time by a factor of 1.824 (95% paired interval 1.816–1.831) and increased mean process CPU by 3.89%. The external Yamaquasi build used scalar arithmetic; its separate worker audit observed one computing caller in serial mode and exactly two concurrent workers in distinct SIQS families at the two-worker cap. [Timing breakdown and resources](confirm_summary.tsv) · [Scaling](confirm_scaling.tsv) · [External reference build and worker audit](yama.md)

| Reference time divided by deferred time | One worker, 95% paired interval | Two workers, 95% paired interval |
|---|---:|---:|
| Matched msiqs batch solver | 1.030 (1.028–1.032) | 1.053 (1.046–1.059) |
| Balanced-input TIFA | 1.174 (1.136–1.216) | 1.170 (1.129–1.213) |
| Yamaquasi SIQS | 3.592 (3.461–3.736) | 3.668 (3.544–3.803) |

All 432 timed requests and 72 warm-ups returned both separately PARI-proved labels and their exact input product. A4 v2 ran twice per request at the per-factor 2⁻¹²⁸ setting. On the timed requests all 864 decisions returned probable-prime status 2. Mean deferred A4 checking time over the two factors was 0.097 ms per request at either cap. The 72 child processes each reported actual peak RSS. The raw outcome and exit status of every block are available. [Formal results](confirm_calls.tsv.gz) · [Warm-up results](confirm_warm.tsv.gz) · [Coverage](confirm_coverage.tsv) · [Original stdout and block measurements](confirm_raw.jsonl.gz)

The panel contains six products per width on one machine and uses the three named reference implementations. Its paired intervals resample input IDs within each seed and width. The earlier panel also included a separately built upstream msiqs control; this confirmation held the matched stock binary, TIFA and the independent Yamaquasi comparator fixed. These are finite implementation comparisons over the stated balanced input population. [Input labels and exclusion audit](confirm_panel-check.json) · [Frozen source and binary identities](confirm_pins.json) · [Earlier experiment](results.md)
