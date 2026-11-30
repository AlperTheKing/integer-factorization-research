# Portable Yamaquasi Auto and PARI on the 96–128-bit mixed-shape panel

The width-only policy from the earlier race experiment averaged **446.244 µs** per complete factorization on the 288 mixed-shape products. Retained TIFA with two requested threads averaged **459.938 µs**, portable single-thread Yamaquasi Auto **2,152.655 µs**, and single-thread PARI **2,203.842 µs**. The paired 95% intervals for reference time divided by policy time were 1.012–1.048, 4.359–5.338 and 4.544–5.359, respectively. Retained TIFA used less processor time than the width policy. The strongest wall-time margin in this rotation against retained TIFA is about 3%. The width policy also uses the same two-thread TIFA routine for all 128-bit inputs. [Full table](race_extra-summary.tsv) · [Paired comparisons](race_extra-ratios.tsv)

| Solver | All inputs, wall µs | All inputs, process CPU µs | 96-bit inputs, wall µs |
|---|---:|---:|---:|
| Earlier width-only policy | 446.244 | 735.800 | 141.310 |
| Retained TIFA, two threads | 459.938 | 670.240 | 171.501 |
| Race with worker donation | 468.246 | 872.884 | 149.625 |
| Race | 482.868 | 835.352 | 139.357 |
| Yamaquasi Auto, one thread | 2,152.655 | 2,150.434 | 611.160 |
| PARI, one thread | 2,203.842 | 2,202.137 | 711.317 |
| Yamaquasi Auto, two workers requested | 254,685.343 | 508,793.238 | 1,484.071 |

At 96 bits, the fastest measured arm depended on the smaller prime. Retained TIFA led at 20 bits with 22.909 µs, the race led at 26 bits with 71.895 µs, two-worker Yamaquasi led at 32 bits with 136.018 µs, and the race led on balanced inputs with 257.715 µs. The width-only policy and race both execute the original race at 96 bits; differences between these two timings include run variation. Two-worker Yamaquasi also led for the 128-bit products with a 32-bit prime at 449.337 µs. Each cell has 24 inputs. The independent verifier checked the product and certified factor labels for all 8,064 returned pairs and reproduced the aggregated timings. [All twelve cells and rankings](race_extra-strata.tsv) · [Verification script](race_extra_check.py)

## Why the two-worker Yamaquasi mean is large

The tail is concentrated on difficult inputs for its initial ECM stage. Across the 24 balanced 128-bit inputs, the mean of the two-worker per-input medians was 2.913 s. The largest individual median was 15.920 s on the input in hexadecimal `8cf9958764028c539d6fa2c30874adb5`. The one-thread median for that same input was 12.662 ms. Across all widths, 37 of the 288 two-worker per-input medians exceeded 100 ms and 17 exceeded one second. All requests finished and all returned correct factors. [Raw observations](race_extra-calls.tsv.gz)

The pinned implementation gives an explanation. After its parallel curve batch, ECM returns `Some(allfacs)` even when every curve misses and the list is empty. The serial branch returns `None` on the same event. Auto's ECM loop applies a returned list to its factor state and breaks only on `None`. An empty list leaves the unresolved composite intact, so the parallel path can start another batch on the same cofactor with new seeds instead of handing it to SIQS. This is a source-level observation, and the timing run did not instrument individual curve batches. The exceptionally large two-worker result describes this particular release and call path. The single-thread Auto results are the more informative comparison here. [Parallel and serial ECM returns](https://github.com/remyoudompheng/yamaquasi/blob/dd5868b72079cff56db12672eb454fead6c4ef55/src/ecm.rs#L256-L278) · [Auto's continuation loop](https://github.com/remyoudompheng/yamaquasi/blob/dd5868b72079cff56db12672eb454fead6c4ef55/src/lib.rs#L677-L691)

## Input and execution contracts

All seven solvers received exactly the same 288 synthetic products at 96, 112 and 128 bits. There were 24 inputs in each width and factor-size cell, distributed over two independently seeded panels. At each width the smaller prime had 20, 26, 32 or approximately half as many bits as the input. The larger prime exceeded one machine word on 192 inputs, reaching 108 bits. A separate set of 12 inputs warmed the processes. The same frozen data also served the larger donation comparison. [Inputs](race_join-inputs.tsv) · [Frozen additional comparison](race_extra-freeze.json)

Yamaquasi used the public `factor(n, Algo::Auto, &prefs)` entry point at commit `dd5868b72079cff56db12672eb454fead6c4ef55`. The Rust build used a generic AArch64 CPU target and disabled compiler loop and SLP vectorization. The `wide` dependency used its existing scalar fallback through the same 211 recorded NEON guard substitutions as the earlier portable comparison. The wrapper sets silent verbosity and requests either one or two software threads. The one-thread setting creates no Rayon pool. The two-thread setting constructs a private two-worker pool inside the call, including its setup in the timer. The caller handles serial operations and the library hands parallel ECM or SIQS work to the pool where applicable. A two-worker request does not imply that two workers remain busy for the full call. [Pinned source](https://github.com/remyoudompheng/yamaquasi/blob/dd5868b72079cff56db12672eb454fead6c4ef55/src/lib.rs) · [Portable dependency configuration](rustlib.md)

PARI 2.19.1 used its single-thread engine and the unrestricted `factorint(n,0)` API. The wrapper checks the library version, thread configuration, absence of automatic prime-table additions, and the default tentative-prime setting at startup. Each call restores the PARI stack. PARI and Yamaquasi have no backup factorizer in this test. Both return two full-width factors. The wrapper calls the race service's verifier, which checks exact divisibility and proves primality of both factors with FLINT. It requires the independently returned second factor to match the quotient. Offline, the harness also compares both full hexadecimal factors to the certified labels. [PARI factoring engine](https://pari.math.u-bordeaux.fr/dochtml/html-stable/Arithmetic_functions.html#factorint) · [API driver](race_extra.rs) · [Build and PARI bridge](race_extra_build.py)

Each width and repetition launched one resident process per arm. Each process received four warmups followed by 96 measured requests with input order matched across arms. Four rotations used two permutations and their reverses to balance early and late slots. The timer includes input conversion, the factorization API, per-input setup and the common exact checks. It excludes process startup and text I/O. Process CPU includes work from all threads. PARI's conversion of its returned factors to decimal strings through the bridge is charged. The separate RSS figures include process startup. Figures describe the shared Apple arm64 machine, these versions and the specified population. [All calls](race_extra-calls.tsv.gz) · [Process RSS](race_extra-rss.tsv) · [Stratified paired intervals](race_extra-ratios.tsv)

## Reproduction

Build the portable Yamaquasi source snapshot using the original Rust reference build, and the single-thread PARI static library used by the earlier native PARI comparison. Build the race service and its two-worker confirmation runners with their matching tuning grid. Use a fresh output directory for the extra comparison. Its build copies the source and cargo cache and works offline. The original confirmation directory supplies the inputs and frozen executable identities.

~~~sh
python3 -B race_extra_build.py "$YAMA_STUDY" "$CARGO_CACHE" "$PARI_PREFIX" "$RACE_NATIVE" "$GMP_PREFIX" "$EXTRA"
python3 -B race_extra.py freeze "$EXTRA" "$CONFIRMATION" "$RACE_STUDY" "$REFERENCE" "$GRID"
python3 -B race_extra.py measure "$EXTRA" "$CONFIRMATION" "$RACE_STUDY" "$REFERENCE" "$GRID"
python3 -B race_extra.py analyze "$EXTRA" "$CONFIRMATION" "$RACE_STUDY" "$REFERENCE" "$GRID"
python3 -B race_extra_check.py "$CONFIRMATION/race_join-inputs.tsv" "$EXTRA"
~~~
