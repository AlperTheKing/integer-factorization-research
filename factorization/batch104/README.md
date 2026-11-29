# Complete factorization of 72-, 88- and 104-bit integers

Each run uses 128 synthetic integers of each size from each of two populations with three fresh seeds. One population samples the entire interval of the specified bit length uniformly. The other multiplies three independently sampled primes of balanced widths and conditions on the product's bit length. Each method receives only the inputs and returns all prime factors and multiplicities. These three fixed-width experiments use disjoint seed sets and each covers 2,304 inputs. A separate mixed-width holdout uses batches of 256. All batches run on one thread. The reported time is wall time per input for that batch. [Protocol](../PROTOCOL.md) · [Harness](bench.c)

## Removing small factors in batches

Use a fixed product P of all primes through 65521. Reducing P modulo each input n locates its squarefree small-factor support by gcd. Decode that support, remove remaining multiplicities and fully factor the remaining cofactor. The comparisons change how P is reduced and which library finishes the cofactor. FLINT's native trial comparator also extracts factors through the full cutoff. Bernstein describes the use of product/remainder trees for this type of computation and the scaled remainder technique. [Scaled remainder trees](https://cr.yp.to/arith/scaledmod-20040820.pdf) · [How to find smooth parts of integers](https://cr.yp.to/factorization/smoothparts-20040510.pdf) · [Implementation](batch.c)

For each modulus m in a balanced product tree let t = bitlength(m) + 3. The scaled root stores floor(2^t (P mod m)/m). A child gets the parent's approximate fraction times its sibling's modulus modulo 1, truncated to its own precision. On the circle, measure the directed distance from the approximation to the exact fraction in units of 1/m. Multiplying by the sibling changes the modulus from M to m = M/sibling, preserving this error in residue units modulo m. Each truncation adds less than 1/8. At most eight truncations occur on the path through 128 leaves, so the total error stays strictly below one residue unit. Upward rounding at the leaf therefore recovers the exact residue modulo m even if the approximation crossed zero. This implementation uses GMP full products and truncation. Bernstein also describes more efficient middle products. The C regression compared 95,042 leaf residues per implementation against direct GMP remainders and exercised 14,171 wraps at zero. [Regression](check_tree.c)

| Population | Bits | Faster native | Ordinary tree | Scaled tree | Supplied small factors |
|---|---:|---:|---:|---:|---:|
| Uniform | 72 | 80.64 | 73.85 | 74.33 | 71.91 |
| Uniform | 88 | 247.73 | 234.15 | 233.74 | 229.61 |
| Uniform | 104 | 639.93 | 629.59 | 629.53 | 635.36 |
| Three primes | 72 | 139.64 | 135.34 | 130.61 | 126.86 |
| Three primes | 88 | 592.59 | 591.73 | 588.37 | 586.28 |
| Three primes | 104 | 1991.93 | 1970.10 | 1990.74 | 1991.96 |

Cells give the median across seeds of median µs/input. On each seed and population the same library won the native, ordinary and scaled comparisons. The last column supplies the exact small factors and times that library's remaining work in a separate diagnostic. Its time ranged from 93.7% to 105.5% of the ordinary tree's full time. Across the three uniform seeds, the ratio of native to ordinary-tree time fell from 1.060–1.092 at 72 bits to 1.011–1.016 at 104 bits. All 1,152 three-prime products reached the residual backend unchanged. [Nine methods, residual counts and diagnostic timings](../results/batch104-full.tsv)

## Using a distribution to choose an ECM target

For an integer near 2^b with all factors above 2^16, model the smallest prime factor's logarithm s with density proportional to ω(b/s−1)/s² on [16,b/2]. Here ω is the Buchstab function. One derivation uses the leading rough-number count and subtracts the primes. With v=b/s, the resulting survivor count for composites is proportional to vω(v)−1. Since (vω(v))′=ω(v−1) for v>2, u=v−1 has modeled density proportional to ω(u). Invert the cumulative integral with a 1/256 grid, and round the predicted median bit size upward. The model approximates a finite dyadic population by its upper logarithmic endpoint. The sieve also selects residuals from many original input widths. The error and performance of that approximation are measured below. [Fan's rough-number estimates](https://arxiv.org/abs/2306.03347) · [Numerical implementation](buchstab.c)

The predicted bit lengths at b = 65, 72, 80, 88, 96 and 104 are 23, 23, 24, 25, 25 and 26. YAFU's scalar Edwards implementation maps these to just two parameter levels. The experiment includes both levels as fixed comparators and also tests three higher levels. Lenstra's ECM running time depends on the hidden factor size. Selecting curves by the median factor size optimizes a different criterion from the expected time to complete all splits. YAFU has also published code for conditional factor-size priors and cost-based ECM scheduling. [Lenstra](https://annals.math.princeton.edu/1987/126-3/p09) · [Pinned YAFU Bayes implementation](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/ecm_bayes.c#L42-L113) · [Pinned scalar Edwards implementation](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/gmp-ecm/tinyecm_edw.c#L516-L551)

| Population | Bits | Fastest tested method on each seed, µs/input | Buchstab with FLINT fallback, µs/input | Buchstab time / best fixed Edwards time |
|---|---:|---:|---:|---:|
| Uniform | 72 | 8.99–21.84 | 57.00–92.89 | 2.65–10.33 |
| Uniform | 88 | 93.38–133.07 | 183.85–488.51 | 1.58–3.67 |
| Uniform | 104 | 342.91–361.38 | 444.89–460.70 | 1.19–1.27 |
| Three primes | 72 | 23.92–26.04 | 23.93–26.71 | 1.00–1.03 |
| Three primes | 88 | 66.15–80.98 | 75.96–88.82 | 1.09–1.15 |
| Three primes | 104 | 482.10–523.04 | 1719.80–2027.67 | 3.15–3.88 |

The fastest tested method varies by seed. The ranges in the third column use hindsight across twelve measured methods. The final column compares paired times within each seed. The uniform 104-bit panels contained 81, 84 and 83 initial composite residuals above 64 bits. Their predicted median factor width was 25 bits on each seed, against actual medians of 24, 25 and 24. The balanced 104-bit three-prime population had 34-bit least factors and a 26-bit prediction throughout. On those 384 inputs, Edwards default split 383 of the original two-word composites in its first ECM call. Buchstab split 273. All recursive calls combined required 7 native FLINT fallbacks with the default and 298 with the model. [All twelve timings and forecasts](../results/batch104-ecm.tsv) · [Separate untimed split counts on the same inputs](../results/batch104-ecm-profile.tsv)

## Switching to Kleinjung MPQS

YAFU's small-number factorization code chooses an Edwards target of floor(bitlength/3)−2 above 64 bits, then uses Kleinjung's multiple-polynomial quadratic sieve (MPQS) on a miss. We measured that switch with our common small-factor front end, proven-prime checks and identical single-word finish. The scope of the comparison is this established strategy under matched conditions. All returned parts are copied, checked by exact division and recursively factored. Powers are detected before the sieve. The alternative tries one, four or sixteen Edwards curves at upstream level B1=125 and B2=3125, then calls the same MPQS. The fixed-curve hook rebuilds the modular context on each call. Upstream curves start with five table entries and continue with the GKL family. [YAFU factor_tiny](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/autofactor.c#L2852-L2872) · [Kleinjung's small-number sieve interface](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/kmpqs/kmpqs.h#L20-L53) · [Policy and prefix](qs_policy.c) · [Sieve adapter](qs.c)

| Population | Bits | Four curves + MPQS | YAFU size rule + MPQS | Edwards default + MPQS |
|---|---:|---:|---:|---:|
| Uniform | 72 | 13.01 | 14.38 | 13.89 |
| Uniform | 88 | 58.66 | 79.55 | 74.12 |
| Uniform | 104 | 209.18 | 244.79 | 225.02 |
| Three primes | 72 | 26.39 | 24.45 | 25.84 |
| Three primes | 88 | 117.86 | 72.00 | 75.38 |
| Three primes | 104 | 785.83 | 449.73 | 461.52 |

Cells are the median of three per-seed medians in µs/input. At 88 bits, the four-curve rule placed first among 13 methods on all uniform seeds. On 104-bit uniform inputs, sixteen curves won twice and four curves won once. For equal weights across the nine uniform panels, sixteen curves averaged 94.00 µs, four averaged 94.71 µs and YAFU's size rule averaged 111.67 µs. The three balanced primes gave a different ordering. YAFU's rule averaged 182.03 µs and four curves averaged 307.43 µs. YAFU's rule won all three 104-bit three-prime panels. Its sieve context was warmed in 1.815 ms in the timed process. In a separate initialization test the allocator reported an increase of 2,434,464 bytes in use and resident process memory grew by 1,409,024 bytes. Both allocations are additional to the shared tree. [All 13 methods](../results/batch104-qs.tsv)

## Holdout covering all widths from 72 to 104

Two fixed rules were implemented before drawing any holdout data. The width-only rule gives each two-word composite four Edwards curves through 96 bits, or sixteen above 96, then calls MPQS. Kleinjung switches sieve implementations at that boundary. The second rule uses that width choice if the initial gcd with the small-prime product exceeded one. With gcd one it instead takes YAFU’s size-based ECM route. This uses information already obtained during factorization. Each procedure receives the integer alone, and the width-only choice is reevaluated on each remaining composite.

The holdout contains 768 uniform integers and 768 three-prime products. Each input's width was sampled uniformly from 72 through 104. Each table cell is the arithmetic mean of three equal-size panel medians in µs/input. The paired entries give the initial measurement and a complete fresh-process repeat on the same inputs. The 50:50 column weights the times of the two measured populations equally. This is a derived workload, with each constituent population timed in its own batch.

| One fixed policy across the workload | Uniform | Three primes | 50:50 |
|---|---:|---:|---:|
| FLINT | 305.99 / 307.02 | 1005.09 / 940.48 | 655.54 / 623.75 |
| PARI | 267.25 / 267.38 | 930.55 / 899.80 | 598.90 / 583.59 |
| YAFU size rule + MPQS | 94.44 / 93.62 | 154.55 / 150.60 | 124.49 / 122.11 |
| Edwards default + MPQS | 98.09 / 97.85 | **150.37 / 143.80** | 124.23 / 120.82 |
| Four curves + MPQS | 72.14 / 72.18 | 239.38 / 233.24 | 155.76 / 152.71 |
| Sixteen curves + MPQS | 79.57 / 80.66 | 171.73 / 164.59 | 125.65 / 122.62 |
| Prefix chosen by residual width | **69.55 / 68.14** | 192.82 / 177.46 | 131.19 / 122.80 |
| Choose route after observing a small factor | 72.26 / 73.22 | 165.19 / 150.22 | **118.72 / 111.72** |

On uniform inputs the fixed four-curve control took 1.037× and 1.059× the width-only time. On the 50:50 weighting, Edwards default + MPQS, the fastest fixed control, took 1.046× and 1.081× the time of the rule using the observed small factor. The same rule compared with the faster general library (PARI) gave ratios of 5.044× and 5.224×. On balanced three-prime inputs the primorial gcd was one in every case. The small-factor-aware rule therefore executed YAFU’s size policy on every input in that population. On the first seed its initial elapsed time was 19.0% higher than that equivalent route. On repetition those two times differed by 1.8% on that seed and by at most 1.8% over all three. This observed variability limits precision for small differences. The 10–20× target against a strong matched specialized comparator remains open. [Holdout timings and width histograms](../results/batch104-mixed.tsv) · [Complete repeat](../results/batch104-mixed-repeat.tsv)

## Verification and resources

FLINT proposes a factorization. The verifier checks prime multiplicities by exact division down to 1 and verifies every distinct prime. Below 2^64 it implements the deterministic twelve-prime-base Miller–Rabin test. Above that it recursively certifies all factors of p−1, verifies the complete product and uses GMP to check a Pocklington witness for each distinct prime divisor. The witness search caps at base 257. An inconclusive proof aborts the measurement. Every timed result must match the independent verified factor/exponent list. Prime certification of the reference and comparisons with the reference run outside the clocks. Both native libraries' factoring routines are configured for proven factors. [Verifier](proof.c) · [Deterministic word primality bound](https://doi.org/10.1090/mcom/3134) · [Backends](back.c)

The experiments use Apple clang 21.0.0 on arm64, FLINT 3.7.0-dev at 7ba1360cd9a71a7a3e226c267dd713ab30e1d410, PARI 2.19.1 and GMP 6.3.0. FLINT and PARI use one thread. Other work was active on the host, with load averages around 9–11. Wall and thread CPU samples are retained for every method. The fixed tree workspace starts at 48,793 allocated/owned bytes and ended at 70,105 bytes in the nine-method run. The ECM run ended at 66,729 bytes. This metric counts explicit tree tables, GMP object headers and owned limbs. Additional allocations include internal library data, scratch space, the PARI stack of 16 MiB, the 64 KiB verification cache, and a 40-byte ECM model filled using about 22 KiB of temporary stack. Cold setup is recorded in each raw file. All performance tables refer to warm batch throughput. [Bench configuration](bench.c) · [Preregistered comparisons](../PROTOCOL.md)

## Reproduce

Set FLINT_PREFIX, PARI_PREFIX, GMP_PREFIX and, when needed, MPFR_PREFIX to their installation prefixes. Set YAFU_SRC to an unmodified checkout at aa04cda61605377f0bc1ea12c167d45aa9ebe0d0. Run the following in this directory. Both helpers compile the upstream C files from that checkout. The MPQS build requests the scalar kernels. Configure the dynamic library search path for the selected libraries if they are outside the system defaults. For each program the defaults include the three frozen seeds and 128 inputs per panel.

```sh
sh build.sh tree /tmp/asal-factor-bench
sh build.sh ecm /tmp/asal-factor-bench
sh build.sh profile /tmp/asal-factor-bench
sh build.sh qs /tmp/asal-factor-bench
sh build.sh mixed /tmp/asal-factor-bench
/tmp/asal-factor-bench/tree > /tmp/tree.tsv
/tmp/asal-factor-bench/ecm > /tmp/ecm.tsv
/tmp/asal-factor-bench/profile > /tmp/ecm-profile.tsv
/tmp/asal-factor-bench/qs > /tmp/qs.tsv
/tmp/asal-factor-bench/mixed > /tmp/mixed.tsv
cc -std=c11 -O3 -DBATCH104_CHECK_TREE -I"$GMP_PREFIX/include" batch.c check_tree.c \
   -L"$GMP_PREFIX/lib" -lgmp -o /tmp/check-batch-tree
/tmp/check-batch-tree
```

The input hashes use FNV-1a over 16 little-endian bytes per integer. Each raw timing field contains wall or thread CPU nanoseconds for a complete 128-input pass. Dividing the median of those pass values by 128 reproduces the reported per-input median. The number of cyclic rotations equals the number of contestants in the given build. [Build script](build.sh) · [Pinned ECM objects](build_ecm.sh) · [Pinned scalar MPQS archive](build_qs.sh)
