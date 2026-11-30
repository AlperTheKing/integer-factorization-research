# Complete SIQS factorizations with transposed modular-inverse root setup

The preregistered q7 comparison improved from **521.02 to 425.42 ms** with one worker and **290.88 to 244.31 ms** with two on 18 new balanced semiprimes. The paired native/Rust ratios were **1.2247×** and **1.1906×**. All 18 input medians favored Rust at both worker caps. Despite the gain within q7, q7 Rust took longer than the previous unmodified q9 on this panel. [Frozen primary and secondary contrasts](root_panel_protocol.md)

The prespecified exploratory **q9 Rust** arm had the lowest observed overall mean, **394.49 ms** at one worker and **216.87 ms** at two. Against standard positive-multiplier msiqs, its measured speed ratios were **1.1024×** and **1.0994×**, with all 18 paired medians favoring q9 Rust at each cap. Against the previous unmodified q9, the respective ratios were **1.0616×** and **1.0765×**. It also gave the lowest of the ten fixed-method means in each of the three widths at both worker caps. These are observations on the prospectively sampled 198-, 202- and 206-bit balanced products. [Complete width breakdown](root_measure_summary.tsv) · [All prespecified paired comparisons](root_measure_ratios.tsv)

| Method | One worker, ms | Two workers, ms | CPU one/two, ms | Peak block RSS one/two, MiB |
|---|---:|---:|---:|---:|
| q6 native | 654.10 | 371.95 | 653.57 / 672.07 | 18.66 / 16.31 |
| q6 Rust | 471.81 | 280.46 | 471.40 / 481.49 | 21.41 / 23.56 |
| q7 native | 521.02 | 290.88 | 520.59 / 531.15 | 18.91 / 16.59 |
| q7 Rust | 425.42 | 244.31 | 425.06 / 431.04 | 21.55 / 23.91 |
| q8 native | 453.01 | 248.54 | 452.64 / 463.33 | 18.52 / 16.81 |
| q8 Rust | 402.85 | 227.29 | 402.50 / 409.05 | 21.22 / 23.52 |
| q9 native | 418.78 | 233.47 | 418.39 / 431.50 | 18.72 / 19.23 |
| q9 Rust | 394.49 | 216.87 | 394.17 / 401.69 | 20.56 / 23.72 |
| Standard msiqs | 434.90 | 238.42 | 434.44 / 440.90 | 15.38 / 14.03 |
| Balanced TIFA | 487.46 | 265.34 | 487.07 / 494.84 | 52.47 / 50.92 |

| Reference time divided by candidate time | One worker, paired 95% interval | Two workers, paired 95% interval |
|---|---:|---:|
| q7 native / q7 Rust | 1.2247 (1.2217–1.2275) | 1.1906 (1.1824–1.1975) |
| q9 native / q7 Rust | 0.9844 (0.9785–0.9900) | 0.9556 (0.9479–0.9637) |
| Standard msiqs / q7 Rust | 1.0223 (1.0145–1.0297) | 0.9759 (0.9698–0.9820) |
| q6 native / q6 Rust | 1.3864 (1.3791–1.3925) | 1.3262 (1.3205–1.3315) |
| q8 native / q8 Rust | 1.1245 (1.1216–1.1271) | 1.0935 (1.0872–1.0999) |
| q9 native / q9 Rust | 1.0616 (1.0586–1.0643) | 1.0765 (1.0660–1.0864) |
| Standard msiqs / q9 Rust | 1.1024 (1.1004–1.1043) | 1.0994 (1.0900–1.1090) |
| Balanced TIFA / q9 Rust | 1.2357 (1.1779–1.3052) | 1.2235 (1.1655–1.2951) |

The measured q9 Rust implementation trades memory for elapsed time. It used up to 20.56 and 23.72 MiB of peak resident memory in the one- and two-worker blocks; q9 native used 18.72 and 19.23 MiB. The q9 Rust one/two-worker wall ratio was 1.8190 (1.8086–1.8288), with 1.9% more total CPU time at two workers. Its 64-column cache is private to each polynomial generator. Disjoint differential checks compared 405,551,172 native and Rust table words, including corrections for later Gray-code polynomials and forced fallback recovery. The performance panel measured only the 64-column implementation. [Worker scaling](root_measure_scaling.tsv) · [Arithmetic and fallback checks](root_native.md) · [Kernel and geometry](root_math.md)

All 1,080 timed and 180 warm-up factorizations matched independently PARI-proved labels and passed the exact product check. Both A4 v2 prime-first decisions at the 2⁻¹²⁸ target passed on every request, including 2,160 status-2 verdicts on measured factors. The two seed groups supplied 48 new prime factors across the measured and warm-up products. The generator excluded the 75 previously archived matching-width products and their 150 prime labels. Each arm had three rotations on 18 inputs. All complete means use a single fixed method across widths. Confidence intervals use 5,000 paired bootstrap draws stratified by width and seed, with no multiple-comparison adjustment. [New input and labels](root_panel_inputs.tsv) · [Coverage](root_measure_coverage.tsv) · [Checked raw calls](root_measure_calls.tsv.gz)

Run `python3 root_measure_analysis.py` to regenerate intervals and summaries and `python3 root_measure_check.py` to audit raw lines, all 2,520 measured and warm-up A4 outcomes, and the paired point estimates. Timings are reproducible with `root_measure.py --freeze` and `--run` after rebuilding the fixed implementations, supplying the recorded policy-evidence paths and choosing a fresh scratch directory. [Original process output](root_measure_raw.jsonl.gz) · [Source and binary pins](root_measure_pins.json)
