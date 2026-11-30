# Testing the scalar TIFA package at 112–128 bits

On 40 fresh balanced semiprimes, stock TIFA averaged 1,918.605 µs per factorization and the three-kernel package averaged 1,891.170 µs. This gives a **1.01451× speed ratio**, with a paired 95% interval of 1.00605–1.02345. The earlier 72–104-bit matched balanced comparison measured 1.11073×. The present input set has eight products at each of five widths. At 120, 124 and 128 bits, each width-specific interval includes equal performance. [Earlier experiment](tail_holdout.md) · [Summary](ext-summary.tsv) · [Raw observations](ext-cases.tsv)

| Bits | Stock µs | Three kernels µs | Stock / three kernels | Paired 95% interval | Input wins out of 8 | Actual factor-base length |
|---:|---:|---:|---:|---:|---:|---:|
| 112 | 1,007.831 | 976.302 | 1.03229 | 1.01640–1.05191 | 7 | 310 |
| 116 | 1,399.958 | 1,366.365 | 1.02459 | 1.00520–1.04526 | 6 | 355 |
| 120 | 1,646.120 | 1,622.013 | 1.01486 | 0.99212–1.03778 | 5 | 400 |
| 124 | 2,407.091 | 2,378.721 | 1.01193 | 0.99791–1.02721 | 5 | 400 |
| 128 | 3,132.023 | 3,112.451 | 1.00629 | 0.98940–1.02643 | 4 | 400 |

Each input entered SIQS once, with one sieve chunk and bucket processing disabled. The Rust fill requires at most 256 factor-base entries. All 40 inputs therefore ran the original sieve fill, while the merged scanner and candidate batching remained available. A separate untimed diagnostic observed the actual selection predicate in each allocated sieve and returned both certified factors. These observations identify which code could run. They do not quantify the individual scanner and batching contributions. [Per-input sieve diagnostics](ext-sieves.tsv) · [Selection predicate](fill_build.py)

Both arms used the built-in parameters, the balanced-semiprime hint, one TIFA thread and one FLINT thread. The scalar stock archive and the three previously measured Rust kernels were reused. The earlier measurement driver accepted up to 104 bits and stored at most 27 hexadecimal digits. The extended driver accepts up to 128 bits and 32 hexadecimal digits. Relinking both earlier executables with their original drivers and filenames reproduced the two original SHA-256 digests byte for byte. [Driver changes and diagnostic build](ext_build.py) · [Original freeze](tail-holdout2-balanced-freeze.json)

Seeds 112789 and 112799, the sampling and timing program, and the three extended binaries were frozen before generating inputs. Within seed and width, four independent streams draw uniform odd integers of exactly half the requested width. PARI `isprime` certifies each accepted prime. The generator retries pairs until they are distinct and their product has the requested width. Eight paired rounds alternated engine order and reversed and rotated the common input order. Every one of the 640 factorizations returned both certified factors without a FLINT fallback. The tabulated times average eight-run median wall times over inputs. Intervals use 4,000 paired resamples of inputs within width and describe panel variation on this machine. [Frozen protocol](ext-freeze.json) · [Certified inputs](ext-inputs.tsv) · [Harness](ext_study.py) · [Run receipts](ext-runs.tsv)

To repeat the measurement from the study directory, supply the same component builds and libraries used for the earlier comparison. The following commands use a fresh output directory and prefix. The timing command regenerates and certifies the input manifest and compares it byte for byte before benchmarking. Use `generate` after `freeze` when first creating an independent manifest in a checkout with no previous copy of the same inputs.

~~~sh
python3 -B ext_build.py "$TIFA_BUILD" "$MERGED_BUILD" "$TAIL_BUILD" "$SCAN_BUILD" "$FILL_BUILD" \
    "$GMP" "$FLINT" "$MPFR" "$EXT_BUILD"
python3 -B ext_study.py freeze "$EXT_BUILD" "$OUT/ext" "$LIBPARI"
cp ext-inputs.tsv "$OUT/ext-inputs.tsv"
python3 -B ext_study.py time "$EXT_BUILD" "$OUT/ext" "$LIBPARI"
python3 -B ext_study.py trace "$EXT_BUILD" "$OUT/ext" "$LIBPARI"
python3 -B ext_study.py summarize "$EXT_BUILD" "$OUT/ext" "$LIBPARI"
~~~
