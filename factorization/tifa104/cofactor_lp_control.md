# Cost of enabling native single-large-prime matching throughout the narrow grid

On the **24 inputs whose configuration changed**, always allowing single-large-prime matches raised mean factorization time from **96.780 to 104.320 µs**, a **7.79% increase**. At 72, 80 and 88 bits the slower configuration won on 3 of 24 inputs. On the full 40-input panel the increase was **1.60%**. The control compares entire executions of one frozen TIFA binary. It includes the costs of detecting, retaining and matching residuals and any work saved by their extra relations. It cannot apportion the net difference among these steps. [Detailed summary](cofactor_lp_control-summary.tsv) · [Certified joint-panel inputs](joint_holdout-inputs.tsv)

| Bits | Inputs | Official grid µs | LP enabled µs | Grid time / LP time | Paired 95% interval | LP-enabled wins |
|---|---:|---:|---:|---:|---:|---:|
| 72 | 8 | 59.932 | 65.182 | 0.91946 | 0.85611–0.97924 | 2 |
| 80 | 8 | 87.877 | 96.807 | 0.90776 | 0.88662–0.92836 | 0 |
| 88 | 8 | 142.529 | 150.971 | 0.94408 | 0.91521–0.97111 | 1 |
| 96 | 8 | 278.531 | 277.107 | 1.00514 | 0.99902–1.01059 | 7 |
| 104 | 8 | 483.320 | 478.912 | 1.00921 | 1.00378–1.01563 | 6 |
| All five | 40 | 210.438 | 213.796 | 0.98429 | 0.97770–0.99056 | 16 |

The official grid already enables the option at 96 and 104 bits. On these 16 identical-setting controls, the measured ratio was 1.00772 (1.00349–1.01188). That 0.77% discrepancy measures variation within this timing session. It also illustrates the limits of the intervals, which resample inputs and do not account for systematic session effects. The 24 changed inputs gave a ratio of 0.92772 (0.90669–0.94785). [Native parameter lookup at every width](cofactor_lp_control-probe.tsv) · [Official grid](tune-grid.tuning)

Both arms used the same expanded balanced-input executable, arithmetic and single-thread settings. We copied the official grid and changed only its `use_large_primes` field from zero to one on the six applicable grid rows. A native TIFA probe checked all seven loaded parameters for all 33 integer widths in both arms. Eight paired passes alternated engine order in fresh processes and used identical reversed/rotated input orders. Every one of the 640 outputs matched both certified prime labels. No fallback ran. Each number in the timing columns is the mean of per-input eight-run medians, and ratios retain paired 4,000-resample bootstrap intervals within width. [Frozen settings](cofactor_lp_control-freeze.json) · [Run receipts](cofactor_lp_control-runs.tsv) · [Per-input timings](cofactor_lp_control-cases.tsv.gz)

Run the following in the study directory with the expanded BALANCED service, the native tuning [probe](tune_probe.c) and fresh output paths. Preparation writes each table in a separate native runtime tuning directory. [Control driver](cofactor_lp_control.py)

~~~sh
python3 -B cofactor_lp_control.py prepare "$EXPANDED" "$PROBE" "$OUT/tables" "$OUT/control"
python3 -B cofactor_lp_control.py time "$EXPANDED" "$PROBE" "$OUT/tables" "$OUT/control"
~~~
