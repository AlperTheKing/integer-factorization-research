# PARI's default factoring engine on the joint 80-input panel

With both programs given only the integer, expanded TIFA returned a verified complete factorization in **231.472 µs** on average for the 72–104-bit products and **1,721.051 µs** for the 112–128-bit products. PARI 2.19.1's default `factorint(N,0)` took **732.599 µs** and **4,508.574 µs**. All 80 paired input medians favored TIFA. Ten widths contributed eight previously published, balanced semiprimes each. Reusing the joint panel makes the program comparison paired. [Per-width statistics](pari-paired-summary.tsv) · [Certified inputs](joint_holdout-inputs.tsv)

| Product bits | Inputs | PARI time / expanded TIFA time | 95% paired bootstrap interval | Median peak RSS, PARI / TIFA |
|---|---:|---:|---:|---:|
| 72–104 | 40 | 3.165× | 3.022–3.319 | 7.156 / 5.320 MiB |
| 112–128 | 40 | 2.620× | 2.533–2.719 | 7.188 / 5.516 MiB |

An untimed run using PARI's own trace showed that its default policy reached the self-initializing multiple-polynomial quadratic sieve (MPQS) on **all 80 inputs**. Every trace ended that search with the verified factors. The release source explains the route. On a 64-bit build, `squfof` immediately returns for integers of at least 2⁴⁶. The first ECM stage declines inputs below 140 bits on this platform. Pollard–Brent ran before MPQS and produced no split in this census. The table measures the costs of this entire policy, including preliminary work. The relevant release files are `src/basemath/ifactor1.c` (the gates in `squfof` and `ellfacteur`, then `ifac_crack` lines 2843–2870) and `src/basemath/mpqs.c` (`mpqs`, line 1640). [Per-input routes](pari-paired-routes.tsv) · [PARI 2.19.1 source and published checksum](https://pari.math.u-bordeaux.fr/download.html) · [PARI factoring policy](https://pari.math.u-bordeaux.fr/dochtml/html-stable/Arithmetic_functions.html#factorint)

## Protocol

Both services used one software thread on an Apple M5 Max. PARI's library was rebuilt from the official source tarball using its single engine and GMP kernel, with Clang loop and SLP vectorization disabled. The expanded TIFA archive used its existing scalar Rust and C kernels. Both services linked the same installed GMP and FLINT libraries, whose own machine-code choices apply. TIFA used its ordinary `TIFA_FACTOR_RANDOM` API setting at every width. Its fixed narrow-width SIQS grid had previously been trained on 350 separate balanced products. TIFA used built-in parameters on the wider inputs. PARI used its built-in parameters throughout. Neither solver received the two prime labels or a balance flag. This is a comparison of these configured implementations on one machine. [Build adapters](pari_build.py) · [TIFA tuning protocol](tune.md) · [Public package build](fast_build.py)

One shared driver timed the API call, result processing, an exact 128-bit multiplication and a deterministic single-word primality check of each factor. The driver checked expected labels outside the timer. PARI initialized its stack and prime table once per process with `factor_add_primes=0`; it retained its default `factor_proven=0` setting, and the common primality checks proved both returned factors. The TIFA and PARI arms were each first in four of eight passes; input order changed between passes and was identical in the two arms. Each pooled entry is the arithmetic mean of 40 per-input, eight-pass wall medians. The intervals use 4,000 paired input resamples within exact width. All 1,280 timed calls matched both certified factors, with zero fallbacks. Four additional fresh, serial processes per arm and group measured whole-process high-water RSS via macOS `wait4`. All 640 RSS-run outputs matched. [Frozen hashes](pari-paired-freeze.json) · [Raw per-input observations](pari-paired-cases.tsv.gz) · [Process runs](pari-paired-runs.tsv) · [Peak memory](pari-paired-rss.tsv)

Previous PARI timings here used smaller word-sized inputs and a different 104-bit residual-factorization workload. This directly measures the default policy on the joint panel. Both Jacobsen msiqs implementations and stock TIFA already have joint-panel controls. Other open-source comparisons have distinct contracts. For example, FLINT exposes `qsieve_factor` directly for a known composite that is not a perfect power and documents that returned factors can be composite. Comparing it as an ordinary complete factorizer requires handling that contract and verifying all outputs. [Word-sized PARI control](../word56/README.md) · [Residuals](../batch104/README.md) · [msiqs on the joint panel](msiqs.md) · [FLINT's SIQS API](https://flintlib.org/doc/qsieve/index.html)

## Reproduction

Check the PARI 2.19.1 release tarball against SHA-256 `419553b11ff8c3ecb8e9031b7d91d7cee003a5d721e685fcb499565c96fe2943`. With absolute existing GMP, MPFR and FLINT prefixes, run these three commands in the extracted PARI directory on the recorded platform. The second and third commands run sequentially so generated headers exist before installation.

```sh
env CC=clang CFLAGS='-fno-vectorize -fno-slp-vectorize' ./Configure --prefix="$PARI_PREFIX" --with-gmp="$GMP_PREFIX" --without-readline --graphic=none
make -j8 -C Odarwin-aarch64 install-lib-sta
make -C Odarwin-aarch64 install-include
```

From this study directory, supply the stock build tree, the expanded production archive, the library prefixes, a new build directory and a new result prefix. Use the published grid copied to a directory under its native filename `siqs.tuning`. The harness records binary hashes, validates all factorizations and emits timings, a separate memory panel and routes. The measured TIFA archive had SHA-256 `39f5a38d4b80e9045eb7a5b568989b691b31f3f6ef4f4f6334b923a4c801ea54`; the local static PARI archive had SHA-256 `bf9659ca44d7e30402f7ab1c00b59289c69934a1c6ca052480a7163d008ee66f`. Rebuilding under another toolchain can change the binary hashes. [Measurement and verification code](pari_paired.py) · [Narrow grid](tune-grid.tuning)

```sh
python3 pari_build.py "$TIFA_STOCK_TREE" "$JOINT_ARCHIVE" "$PARI_PREFIX" "$FLINT_PREFIX" "$GMP_PREFIX" "$MPFR_PREFIX" "$NEW_BUILD"
python3 pari_paired.py "$NEW_BUILD" "$GRID_DIR/siqs.tuning" "$NEW_RESULT_PREFIX"
```
