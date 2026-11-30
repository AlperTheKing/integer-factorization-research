# Polynomial families and their roots in the self-initializing quadratic sieve

A polynomial family changes how often the sieve pays for initialization. If its leading coefficient A has q distinct splitting prime factors, one A supplies up to 2^(q−1) polynomials through Gray-code updates. A shorter family samples another A sooner and pays for its initial roots more often. We compared both sides of this trade-off on balanced products of independently proved primes at 198, 202 and 206 bits.

Reusing reciprocal columns with the usual nine-prime coefficient gave the lowest mean complete factoring time in all six width-by-worker cells on the 18-input root-setup panel. The elapsed times averaged **394.49 ms with one worker and 216.87 ms with two**. The unmodified root calculation in the same solver took **418.78 and 233.47 ms**. Standard msiqs took **434.90 and 238.42 ms**, and balanced TIFA took **487.46 and 265.34 ms**. [Complete times and peak memory](root_measure_summary.tsv) · [Paired comparisons](root_measure_ratios.tsv)

On **12 independently generated confirmation inputs**, the same fixed configuration took **389.98 and 215.16 ms**. Standard msiqs took 430.00 and 239.96 ms, corresponding to **9.31% and 10.34% less elapsed time**. Against the earlier nine-prime implementation the reductions were 6.85% and 6.86%. The selected method finished sooner on all 12 products at both budgets against both controls. Peak resident memory reached 20.45 and 23.56 MiB for the new method, 18.52 and 19.11 MiB for the old nine-prime solver, and 15.28 and 13.80 MiB for stock. The method selection used only the preceding panel. [Frozen transfer rule](transfer_protocol.md) · [Confirmation and intervals](transfer_results.md) · [Time and memory by width](transfer_summary.tsv)

## Measurements

Each timed request starts with the composite and a worker budget. The clock includes input-dependent initialization, relation collection, factor extraction, exact multiplication of the returned pair, and two A4 v2 prime-first checks at a false-accept target of 2⁻¹²⁸ per tested composite. The driver compares the pair with separately proved PARI labels outside the solver. One and two workers refer to a single factorization. The two-worker configuration counts the calling thread in its worker budget. [Verification bridge](../pairproof/a4_bridge.c) · [Widened driver and boundary checks](../early_square/benchmark_runner.py)

The first panel varies q from 6 through 10 and compares three prospective rules for selecting A, ordinary msiqs and balanced TIFA. Each proposed selector considers up to eight eligible native candidates. The first minimizes distance from the native target, the second ranks by the mean real logarithmic norm plus the exact local loss at the chosen primes, and the third also moves the proposal center. The q9 reference is the previous deferred-reconstruction solver. The raw evidence contains 810 independently checked family selections from 6,480 proposals before timing. [Design](protocol.md) · [Theoretical calculation](theory.md) · [Scalar Rust scores](family_score.rs) · [Selector checks](choose_check.json)

The second construction reuses complete columns of modular inverses across families. The fixed-modulus product inversion and a Bézout identity give the ordinary roots and all Gray-code displacements from small-word arithmetic. Selected primes still use their native special-root formulas. The scalar Rust implementation owns a bounded cache for each polynomial generator. No input-specific table is precomputed before the timer. [Derivation and exhaustive finite-field checks](root_math.md) · [Rust implementation](root_table.rs) · [C integration and differential check](root_native.h)

### Family size and coefficient selection

| Family policy | One worker, ms | Two workers, ms |
|---|---:|---:|
| Six primes | 705.37 | 407.30 |
| Seven primes | 556.47 | 306.68 |
| Eight primes | 481.24 | 262.31 |
| Nine primes, previous solver | 446.86 | 244.26 |
| Ten primes | 446.20 | 250.48 |
| Nine primes, closest of eight proposals | 448.85 | 242.89 |
| Nine primes, real and local score | 443.21 | 243.51 |
| Nine primes, shifted proposal center and same score | 445.23 | 246.70 |
| Original msiqs | 460.94 | 255.11 |
| Balanced TIFA | 502.55 | 271.61 |

Each duration is the mean of 18 per-input median complete times. All 1,080 formal calls and 180 warm-ups returned the expected factors. The nine-prime ordinary family beat the seven-prime family on every input at both worker budgets, even though the seven-prime family used 4.6% fewer sieve positions in the separate diagnostic sample. Against a fixed nine-prime baseline, the seven-prime implementation would have to remove 19.7% of its complete one-worker time and 20.4% of its two-worker time just to draw level on this sample. Ranking eight proposals by the real and local score gave a 1.0082× one-worker ratio against the previous solver (unadjusted paired 95% interval 1.0020–1.0140). The corresponding two-worker ratio was 1.0031× (0.9939–1.0116). On this panel the two A4 checks together took 0.101 ms for the nine-prime control at either worker count, around 0.023% and 0.041% of complete time. [Full first-panel report](results.md) · [Per-arm wall, CPU, verification and memory](results_summary.tsv) · [Paired intervals](results_ratios.tsv) · [Worker scaling](results_scaling.tsv) · [Raw records](bench_raw.jsonl.gz)

### Reusing reciprocal columns

Reducing root setup was most valuable when each family had fewer polynomials over which to spread the cost. At seven primes, the prespecified comparison of ordinary to transposed setup gave a complete-time ratio of 1.225× with one worker (paired 95% interval 1.222–1.227) and 1.191× with two (1.182–1.198). The old nine-prime solver still finished sooner than this improved seven-prime configuration. At nine primes the isolated root change gave ratios of 1.062× (1.059–1.064) and 1.077× (1.066–1.086). Against stock msiqs, which also differs in how it finds square dependencies, the ratios were 1.102× (1.100–1.104) and 1.099× (1.090–1.109). [Design](root_panel_protocol.md) · [All width and worker ratios](root_measure_ratios.tsv)

All 1,080 formal requests and 180 warm-ups returned the expected factors. The nine-prime Rust method's maximum block RSS was 20.56 MiB with one worker and 23.72 MiB with two. For the old nine-prime solver these figures were 18.72 and 19.23 MiB, and for standard msiqs they were 15.38 and 14.03 MiB. In separate correctness checks the new and original initializers agreed across 811,069,605 table cells at two cache capacities. All 12 deliberately forced fallbacks recovered the expected factors. [Peak memory and nested timings](root_measure_summary.tsv) · [Validation including special primes and fallback](root_native.md) · [Raw blocks](root_measure_raw.jsonl.gz)

The nine-prime configuration's one-to-two-worker speed ratio was 1.819× (1.809–1.829) with 1.9% more process CPU. All timing intervals resample inputs within seed and width on this arm64 macOS machine. Separate measurements at other sizes and on other hardware would be needed to assess portability of these ratios. [Second panel and full comparison against all ten arms](root_measure_results.md) · [Parallel scaling](root_measure_scaling.tsv)

### Cost of checking each factor with A4

Across both panels' 36 formal products, the 72 individually proved prime factors were 99, 101 or 103 bits. With identical GMP operands already in memory, checking both factors took a mean pair median of **72.48 µs for A4 v2 prime-first**, **72.83 µs for default-order A4**, **117.23 µs for eight SQFT3 rounds** and **235.75 µs for 64 Miller–Rabin rounds**. All methods used the same nominal per-composite false-accept target. All rejected each of the 36 original composite products in the separate negative controls. The paired interval for the ratio of default A4 to prime-first spans one. The complete factorization clocks above include two actual prime-first decisions. Their nested times can differ from the standalone prepared-operand measurements. [Verifier design and clock boundaries](verifier_protocol.md) · [Per-panel and per-width intervals](verifier_summary.tsv) · [Negative controls](verifier_controls.tsv)

## Reproduction

Build the previous deferred solver and common A4-enabled runner following the linked study. Build the fixed families, verify their geometry, build the three eight-proposal selectors and run their independent selector check. The two timing protocols define the external references, fixed source hashes, corpus, command-line arguments and output columns. The Apple arm64 builds target the generic CPU and disable loop and SLP vectorization in the new Rust kernels. [Previous solver](../early_square/README.md) · [Family providers and diagnostic work counts](native.md) · [Selector builder](choose_build.py) · [Rust root-library builder](root_kernel_build.py)

To check the standalone algebra and the archived timing evidence from this directory, run the following commands. The evidence checks use the Python standard library and the saved data.

```sh
python3 -B root_math.py
python3 -B results_check.py
python3 -B root_measure_check.py
```

After preparing the previous study's pinned native dependencies on macOS, rebuild the providers in this order.

```sh
python3 -B family_build.py
python3 -B native_check.py
python3 -B choose_build.py fit8 alpha8 tilt8
python3 -B choose_check.py
python3 -B root_kernel_build.py
python3 -B root_build.py
python3 -B root_check.py
```
