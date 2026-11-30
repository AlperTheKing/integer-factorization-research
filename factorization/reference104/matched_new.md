# Mainline msiqs and Rust square-rulerpack on 72–104-bit products

On 132 fresh, balanced semiprimes, the retained TIFA 0.5.2 build returned both prime factors in **214.335 µs** per input on one thread. Stock TIFA was the closest tested reference at **232.629 µs**. The main development edition of msiqs took **307.307 µs**, its embedded edition **305.473 µs** and Rust square-rulerpack 0.3.0 **5,030.307 µs**. The retained build's speed ratios against stock and mainline msiqs were **1.085×** and **1.434×**. The larger **23.47×** comparison applies specifically to square-rulerpack on these 22–32-digit inputs. [Input manifest](matched_new-inputs.tsv) · [Individual measurements](matched_new-cases.tsv.gz) · [Paired estimates and width subgroups](matched_new-summary.tsv)

| Complete one-thread factoring, µs | TIFA grid trained on other numbers | Packaged defaults throughout |
|---|---:|---:|
| Stock TIFA 0.5.2, general API | 232.629 | 243.840 |
| Retained TIFA, general API | **214.335** | **221.918** |
| Mainline msiqs, serial library | 307.307 | 307.103 |
| Embedded msiqs, serial library | 305.473 | — |
| square-rulerpack 0.3.0, Rust library | 5,030.307 | 4,978.534 |

The second comparison used the same certified numbers in a separate measurement. All arms received an empty tuning directory, so stock and retained TIFA used their compiled parameters. The retained build was 1.099× as fast as stock (paired 95% interval 1.092–1.105), 1.384× as fast as mainline msiqs (1.346–1.424) and 22.434× as fast as square-rulerpack (21.330–23.622). Mainline msiqs won on three individual inputs in this comparison. With the host grid, the retained build had the lowest median on all 132 inputs against both additional references. [Default-policy protocol](matched_new-defaults-freeze.json) · [Default-policy estimates](matched_new-defaults-summary.tsv) · [Default-policy observations](matched_new-defaults-cases.tsv.gz)

## Rank at each measured width

The retained TIFA build had the lowest mean at each of the 33 widths in both comparisons. Each width contains four fresh integers. In the trained-grid run, stock TIFA won on one 73-bit and one 78-bit integer. All other individual wins went to the retained build. Embedded msiqs placed third at 32 widths. At 95 bits mainline msiqs placed third (401.135 against 401.375 µs). Square-rulerpack placed fifth throughout. The packaged-default repeat put the retained build first at every width and on 129 inputs. Mainline msiqs won individual cases at 79, 97 and 104 bits. It placed second on average at 104 bits in that repeat. [Complete ordering, both policies and all per-input win counts](matched_new-ranks.tsv) · [Derivation from raw paired calls](matched_new_ranks.py)

| Bits | Retained µs | Stock µs | Mainline msiqs µs | Stock / retained | Mainline / retained | Retained individual wins of 4 |
|---:|---:|---:|---:|---:|---:|---:|
| 72 | 72.58 | 77.10 | 109.84 | 1.062 | 1.513 | 4 |
| 73 | 56.98 | 60.63 | 116.48 | 1.064 | 2.044 | 3 |
| 74 | 72.40 | 76.89 | 112.37 | 1.062 | 1.552 | 4 |
| 75 | 96.52 | 105.18 | 121.70 | 1.090 | 1.261 | 4 |
| 76 | 100.14 | 105.91 | 134.58 | 1.058 | 1.344 | 4 |
| 77 | 89.66 | 99.31 | 135.93 | 1.108 | 1.516 | 4 |
| 78 | 88.25 | 92.07 | 157.70 | 1.043 | 1.787 | 3 |
| 79 | 111.68 | 117.35 | 153.13 | 1.051 | 1.371 | 4 |
| 80 | 109.30 | 125.07 | 161.90 | 1.144 | 1.481 | 4 |
| 81 | 121.04 | 131.88 | 190.66 | 1.089 | 1.575 | 4 |
| 82 | 92.88 | 102.60 | 188.92 | 1.105 | 2.034 | 4 |
| 83 | 128.85 | 140.81 | 196.03 | 1.093 | 1.521 | 4 |
| 84 | 150.43 | 169.16 | 238.95 | 1.125 | 1.589 | 4 |
| 85 | 133.80 | 150.78 | 199.22 | 1.127 | 1.489 | 4 |
| 86 | 133.32 | 145.47 | 198.70 | 1.091 | 1.490 | 4 |
| 87 | 177.31 | 190.69 | 258.79 | 1.075 | 1.460 | 4 |
| 88 | 164.19 | 178.12 | 247.02 | 1.085 | 1.504 | 4 |
| 89 | 176.68 | 199.54 | 269.24 | 1.129 | 1.524 | 4 |
| 90 | 199.12 | 220.99 | 317.80 | 1.110 | 1.596 | 4 |
| 91 | 219.62 | 244.17 | 356.19 | 1.112 | 1.622 | 4 |
| 92 | 199.60 | 214.15 | 311.42 | 1.073 | 1.560 | 4 |
| 93 | 226.32 | 248.95 | 364.27 | 1.100 | 1.610 | 4 |
| 94 | 229.94 | 251.54 | 345.15 | 1.094 | 1.501 | 4 |
| 95 | 277.42 | 306.60 | 401.13 | 1.105 | 1.446 | 4 |
| 96 | 306.50 | 330.00 | 446.95 | 1.077 | 1.458 | 4 |
| 97 | 332.67 | 363.93 | 447.14 | 1.094 | 1.344 | 4 |
| 98 | 309.98 | 339.59 | 451.38 | 1.096 | 1.456 | 4 |
| 99 | 414.31 | 434.67 | 520.28 | 1.049 | 1.256 | 4 |
| 100 | 383.31 | 427.77 | 581.19 | 1.116 | 1.516 | 4 |
| 101 | 450.90 | 479.96 | 553.12 | 1.064 | 1.227 | 4 |
| 102 | 415.71 | 436.26 | 549.68 | 1.049 | 1.322 | 4 |
| 103 | 476.33 | 520.25 | 630.85 | 1.092 | 1.324 | 4 |
| 104 | 555.35 | 589.38 | 673.43 | 1.061 | 1.213 | 4 |

An earlier crossover involved Jacobsen’s **TinySIQS128 and the classical Kleinjung MPQS**. On the independent replication, Tiny averaged 608.519 µs and classical MPQS 624.421 µs for the pooled 96–104-bit group. The earlier experiment made no claim about a precise integer bit width where those two implementations exchange rank on every input. Neither was the retained TIFA package. An older TIFA comparison also recorded one 124-bit input where embedded GMP msiqs won, while the TIFA variant still had the lowest mean among the eight inputs at that width. [Kleinjung/TinySIQS128 crossover](tiny.md) · [Older four-engine panel](../tifa104/msiqs.md)

## Factoring policies

Dana Jacobsen's mainline msiqs and the separately maintained embedded package share an author and repository. Our earlier benchmark covered the embedded sources. This study calls the mainline six-argument `gmp_siqs` entry point, pins commit `9aae19ef` of November 29, 2026, requests one thread and retains the default trial division and size-based policy. At these sizes the mainline table contains smooth-only and single-large-prime bands. We also measured the previous embedded build on the new panel. Its time was 0.6% lower than mainline in this sample. [Mainline interface](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.h) · [Policy table](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c) · [Earlier two-edition study](../tifa104/msiqs.md)

For Lars Rocha's square-rulerpack we compiled the Rust engine supplied inside the official `square-rulerpack-native` 0.3.0 source distribution. The C harness calls the public Rust `factor_completely` library function through a two-word adapter. Its scalar one-thread path sieves successive polynomial families on the calling thread. The packaged parameters at up to 30 decimal digits use a base of 150 and half-interval width of 8,192. At 31–40 digits the corresponding figures are 400 and 16,384. The 132 inputs included 16 of 31 or 32 digits. The engine can return an unresolved composite in its output list. On six inputs its direct output failed the shared complete-pair check in every repetition, so the timer includes full fallback factorization by FLINT. The other four implementations produced every pair directly. Even on the other 126 inputs, square-rulerpack averaged 4,914.213 µs and the retained build 214.141 µs in the primary run. [Official release and source archive](https://pypi.org/project/square-rulerpack-native/0.3.0/) · [Rust FFI bridge](matched_new.rs) · [Complete-call counts and fallbacks](matched_new-runs.tsv)

## Measurement and reproduction

An Apple M5 Max ran the same scalar TIFA 0.5.2 executables used in the retained throughput study. All five services received only the integer with their usual complete-output interface. The wrappers check primality and the product, normalize output order, and charge a FLINT fallback on incomplete or incorrect native output. The outer verifier used PARI-certified labels independent of every factor search. Clang loop and SLP vectorizers were disabled for the factoring kernels, including the aligned msiqs builds. Rust used a generic CPU target, neither compiler vectorizer, no SIMD crate feature and one Rayon thread. The existing native GMP/FLINT libraries retained their installed builds. Only the machines' prior TIFA grid differed between the two studies. Neither study used per-input precomputation. [Paired protocol](matched_new-freeze.json) · [TIFA tuning on separate inputs](../tifa104/tune.md) · [Per-width means](matched_new-widths.tsv) · [All eight default rotations](matched_new-defaults-runs.tsv)

The five-arm primary rotated all arms and then reversed those orders, for ten observations per arm and input. The four-arm default-only study used eight such orders. All 6,600 and 4,224 timed outputs, respectively, passed validation. The summary divides arithmetic means of per-input wall-time medians and gives paired intervals from 4,000 bootstrap samples stratified by exact bit width. Process-launch times are recorded separately. The independent Rust engine uses native multiprecision Rust arithmetic and optimized library-specific sieve policies. This comparison measures complete implementation performance on this hardware. [Complete study](matched_new_study.py) · [Default-only study](matched_new_defaults.py)

Four additional one-process runs per engine measured peak resident memory for the complete 132-input batch. Median peaks were 5.734 MiB for stock, 5.758 MiB for the retained build, 4.391 MiB for mainline msiqs, 4.344 MiB for embedded msiqs and 9.102 MiB for square-rulerpack. These figures include the executable and loaded libraries as measured by the operating system. Both msiqs editions used less peak memory than the TIFA builds. [Raw resident memory samples](matched_new-rss.tsv) · [Child-process memory check](matched_new_rss.py)

Build in empty output directories. Download the 0.3.0 source distribution from the official release and fetch the dependencies in its vendored `engine/Cargo.lock` using `cargo fetch --locked --manifest-path path/to/engine/Cargo.toml` before the offline build. The builder checks the source distribution digest and the unmodified msiqs commit. Use the two general-service TIFA binaries, the original embedded `gmp` executable and the trained grid from the linked studies. [Build and source validation](matched_new_build.py) · [TIFA binaries](../tifa104/root_product_study.md) · [Embedded build](../tifa104/msiqs_build.py)

~~~sh
python3 -B matched_new_build.py "$msiqs" "$sdist" "$gmp" "$flint" "$mpfr" "$new"
for step in freeze run summary; do
  python3 -B matched_new_study.py "$step" "$tifa" "$new" "$embedded" "$grid" "$libpari" "$results" || exit
done
for step in freeze run summary; do
  python3 -B matched_new_defaults.py "$step" "$tifa" "$new" "$results" || exit
done
python3 -B matched_new_rss.py "$tifa" "$new" "$embedded" "$grid" "$results"
~~~
