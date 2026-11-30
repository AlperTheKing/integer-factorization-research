# Signed multiplier selection in mainline SIQS

This experiment transfers the signed multiplier rule from TIFA to Dana Jacobsen’s mainline msiqs. Each factorizer receives a 144-, 168- or 192-bit integer. A resident Rust driver multiplies the two returned factors, compares their product with the input, and tests each factor with the pinned A4 v2 release in prime-expected mode. All three operations are inside the wall and process CPU timers. PARI independently proves the ground-truth factors during panel generation. An A4 probable-prime decision has a worst-case false-acceptance target of $2^{-128}$ per composite tested. The ledger preserves both A4 verdicts. [A4 adapter](../pairproof/a4_bridge.c) · [Common driver](../wider_sign/runner.md) · [Panel and labels](panel.md)

The signed rule can choose a negative multiple of the input when the distribution of small-prime factors of the resulting polynomials compensates for their larger size on the real line. The native sieve changes the arithmetic at two. For discriminants congruent to one modulo eight, the normalized polynomial is divisible by four at every sieve position. Its quarter-moment credit is 2.2252649200 natural-log units. Substituting the previous, unconditioned credit would change the selected multiplier on 9 of the 60 unfiltered benchmark inputs. The model predicts a choice of multiplier. Total factorization cost also depends on which relations are found, how many can be joined, and when a dependency splits the integer. [Derivation](theory.md) · [Independent selector and exact checks](theory_check.py) · [Mainline integration](native.md)

The prospective panel contains 60 ordinary balanced semiprimes, 36 additional balanced semiprimes on which the rule selected a negative multiplier, and 24 products with a smaller prime one third of the input width. Negative predictions occurred in 47 of 384 unfiltered background draws. Every input appears in the same comparison groups for every method. The original two-sieve-worker msiqs uses one additional coordinator thread. The modified strict two-thread pool runs one sieve worker on the caller and one in a child thread. Probes confirmed both performed polynomial work concurrently. [Predeclared protocol](protocol.md) · [Thread accounting](thread_pool.md) · [Msieve release and build](msieve.md)

## Complete factorization time

The primary comparison completed **7,920 of 7,920** timed factorizations without recovery. All 15,840 returned statuses were A4 probable prime and all returned factors matched the independently proved labels. Values below are mean per-input median times in milliseconds. Each row compares the quarter-moment implementation with the fastest fixed control on the entire indicated group. A ratio above one favors the new implementation. The intervals resample paired inputs within seed and width. [Full timing ledger](calls.tsv.gz) · [All controls by width and seed](summary.tsv) · [Paired intervals](ratios.tsv)

| Inputs | Count | Threads | Signed quarter | Fastest strict control | Control ms | Control / quarter (95% interval) |
|---|---:|---:|---:|---|---:|---:|
| Balanced, unfiltered | 60 | 1 | 88.26 | Matched stock msiqs | 90.23 | 1.022 (1.002–1.048) |
| Balanced, unfiltered | 60 | 2 | 49.35 | Matched stock msiqs | 51.74 | 1.049 (1.027–1.075) |
| Balanced, negative selected | 36 | 1 | 90.22 | Signed quarter TIFA | 95.24 | 1.056 (1.036–1.075) |
| Balanced, negative selected | 36 | 2 | 50.84 | Signed quarter TIFA | 52.78 | 1.038 (1.014–1.060) |
| Smaller prime one third of width | 24 | 1 | 87.16 | General TIFA | 73.41 | 0.842 (0.465–1.209) |
| Smaller prime one third of width | 24 | 2 | 48.89 | General TIFA | 40.78 | 0.834 (0.467–1.191) |

At 144 bits on unfiltered balanced inputs, signed quarter TIFA completed requests in **7.13 ms** versus **8.51 ms** for the transferred rule with one thread. At 168 bits the two took **40.73** and **40.94 ms**. At 192 bits the transferred rule took **215.32 ms** and the fastest strict fixed control took **219.94 ms**. Across all three widths, granting ordinary msiqs two sieve workers and a third coordinating thread gave **49.19 ms** against **49.35 ms** with two total threads for the transferred rule (ratio 0.997, interval 0.978–1.021). On the negative-selected group, the transferred rule also had the lowest mean when the extra coordinator was permitted. [Width-specific and additional-thread controls](ratios.tsv)

Single-thread external controls on the unfiltered group included ordinary upstream msiqs at **94.99 ms**, general TIFA at **118.94 ms**, FLINT direct QS at **192.66 ms**, PARI at **268.96 ms**, and Msieve 1.53 at **317.74 ms**. A stock-mathematics rebuild using the same integration as the experimental arm took **90.23 ms**. The latter is the baseline for the mathematical change. Both stock builds run their serial collector at one thread. The timing difference between the builds has no established cause. The new candidate's median block peak RSS was 6.44 MiB with one thread and 6.97 MiB with two. These are resident-process measurements on one Apple M5 Max with the project’s scalar build flags and the installed GMP arithmetic. Host load was sampled without exclusive CPU reservation. [Binaries and source hashes](measurement-pins.json) · [Process CPU and memory](resources.tsv)

## Rust selector

The Rust selector generates and ranks both signs inside actual SIQS calls, reusing accumulated scores for surviving candidates. The factorization engine still uses the C/GMP sieve and matrix routines. Rust reproduced the native multiplier, factor-base size and refinement choice on all 801 generated moduli and 54 threshold fixtures. A supplemental comparison ran the same 120 timed inputs under four fixed implementations, two worker budgets and three new rotations. All **2,880** factorizations returned the independently known factors and passed both A4 checks. The experiments share inputs; the second run compares implementations of the frozen rule. [Rust source and validation](rust.md) · [Supplemental protocol](rust_protocol.md) · [Individual calls](rust-calls.tsv.gz)

| Inputs | Threads | Rust quarter, ms | C quarter, ms | Matched stock msiqs, ms | Signed quarter TIFA, ms |
|---|---:|---:|---:|---:|---:|
| Balanced, unfiltered | 1 | 87.17 | 87.77 | 90.42 | 95.48 |
| Balanced, unfiltered | 2 | 48.69 | 49.41 | 50.88 | 53.16 |
| Balanced, negative selected | 1 | 88.97 | 89.96 | 104.71 | 94.95 |
| Balanced, negative selected | 2 | 49.92 | 50.79 | 58.35 | 52.85 |
| Smaller prime one third of width | 1 | 86.06 | 86.49 | 89.02 | 91.94 |
| Smaller prime one third of width | 2 | 47.95 | 48.75 | 50.03 | 52.23 |

On the negative-selected inputs the speed ratio over signed quarter TIFA was **1.067** with one thread (paired 95% interval 1.047–1.086) and **1.059** with two (1.033–1.081). The supplemental comparison omitted general TIFA, which had the lowest mean on the asymmetric inputs in the broader primary comparison. The two-thread supplemental run also omitted unmodified msiqs with its additional coordinator. [All supplemental intervals and widths](rust-ratios.tsv) · [Build and binary hashes](rust-measurement-pins.json)

## Cost of checking the two factors

A separate resident Rust measurement on all 120 inputs timed the two A4 calls together, with the factors already available in GMP. Nine passes gave **72.97 µs** for the pair, compared with **88.63 ms** for the entire one-thread signed quarter-moment factorization and **49.70 ms** for the two-thread operation. The separately measured validation time corresponds to **0.082%** and **0.147%** of those complete times respectively. At 144 bits the corresponding shares were 0.81% and 1.26%. All end-to-end measurements above charge both real decisions directly. [Validation timings, statuses and independent proofs](a4_cost_results.md)

## Reproduction on the measurement host

Build the [shared Rust driver and pinned A4 v2](../wider_sign/runner.md), the TIFA controls from the [prior wider comparison](../wider_sign/README.md), the [mainline msiqs builds](native.md) and [Msieve 1.53](msieve.md). With the pinned tools at the paths documented by each builder, run the following commands from this directory. The benchmark accepts explicit library paths and resumes completed blocks in its scratch directory. Results use per-input medians of three rotations. The analysis resamples moduli within each seed and width. [Timing and interval definitions](analysis.md)

```sh
python3 -B panel.py --replay
python3 -B benchmark.py /private/tmp/qs-mainline-measure-01
python3 -B analyze.py
```

For the supplementary studies, follow the [Rust selector build](rust.md) and the [A4-only measurement instructions](a4_cost_protocol.md). Run `python3 -B rust_comparison.py /private/tmp/qs-mainline-rust-run-01` and `python3 -B rust_results.py` to reproduce the Rust comparison. Each timing campaign was run sequentially.
