# Complete MPQS with continued-fraction relations inserted online

We compiled a scalar factorization service that prepends continued-fraction relations to the quadratic sieve's active relation stream. At the largest prefix, the continued fractions split 180 of 330 balanced semiprimes before the first sieve polynomial. The combined online collector split the remaining 150 during sieving. The service averaged 1,337.876 µs per complete factorization. Unmodified stock MPQS averaged 264.772 µs and classical-scored MPQS averaged 244.658 µs. Both the 198-input primary panel and the 132-input replication had the same ordering of all eight methods. [Frozen comparison](fused_bench_protocol.md) · [Per-input complete results](../results/cfrac104-fused-bench.tsv)

| Method | Primary µs | Replication µs | CF-only splits, all 330 | Native sieve polynomials used, all 330 |
|---|---:|---:|---:|---:|
| Unmodified stock MPQS | 267.346 | 260.911 | — | — |
| Classical-scored MPQS | **245.381** | **243.574** | — | — |
| Instrumented stock MPQS, collector disabled | 283.622 | 278.321 | 0 | 26,246 |
| Online collector, zero CF steps | 291.435 | 283.948 | 0 | 24,297 |
| Half-order CF, up to 256 steps | 311.779 | 304.533 | 0 | 23,984 |
| Half-order CF, up to 1,024 steps | 377.209 | 368.623 | 0 | 22,999 |
| Half-order CF, up to 4,096 steps | 629.775 | 624.968 | 32 | 19,029 |
| Half-order CF, up to 16,384 steps | 1,340.316 | 1,334.217 | 180 | 9,958 |

The longest prefix used 3,821,848 actual continued-fraction steps and admitted 261,295 of their signed norms. It also processed 61,813 accepted native sieve rows. At 72–79 bits all 80 inputs split inside the initial continued fractions; mean complete time was 356.555 µs versus 65.934 µs for classical MPQS. At 96–104 bits all 90 needed sieve rows, despite a polynomial count of 7,393 versus 11,264 for online elimination without a prefix. The corresponding complete times were 2,382.198 µs versus 505.556 µs for classical MPQS. These timings charge the per-input setup, smoothness screening, partial matching, online elimination, proper gcd and complete output. [Per-width timings and work totals](../results/cfrac104-fused-bench-summary.tsv)

The zero-prefix policy separates the price of online elimination from the continued fractions. It cut the total polynomial count by 7.4% compared with the disabled copy and cost 288.441 versus 281.501 µs per input. The unmodified stock control was also faster than the disabled copy. This estimates the combined effect of adding the per-row branches, counters and different compiled layout. The direct comparisons with untouched stock and classical MPQS retain this cost. Each method's input-level median uses six observations, preceded equally often by each of the two full native controls. [Complete driver](fused_bench.c) · [Computed ratios and paired intervals](../results/cfrac104-fused-bench-summary.tsv)

## Integration and verification

The private build copies both pinned Kleinjung kernels. Once per native attempt, it passes the ordinary factor-base primes, A pool and multiplier-prime list into the collector with their native index mapping. A complete smooth native row enters immediately before storage. An admissible single-cofactor row enters after its native large-prime hash accepts it. All other native candidates follow their original path. Signed parity retains the A factors and all repeated indices. The larger kernel uses its original 96-bit conversion of |Ax+B|. Once a proper gcd is available, the decomposition returns to its caller, which checks divisibility and writes both factors into the existing result buffers using exact division. The ordinary full entry point verifies both primes and the product and supports fallback on a native failure. All eight measured paths returned the correct factors without fallback. [Build instrumentation](fused_bench_build.py) · [Relation collector](fused.c)

The native and classical references use the same entry points as the earlier multiplier study. For all 330 inputs, the program compared complete outputs with independently certified factors on 15,840 timed calls, 2,640 warmups and 18,480 conditioning calls. All stopping data repeated across the six observations. On the 198 traced inputs, each of five caps reproduced the first productive polynomial, stop source and accepted-prefix counts from the separate offline computation. An independent native observer also checked the emitted seed events. The other 132 inputs were withheld from the fusion replay. These two seeds were previously measured in the separate quadratic-order experiment. [Independent audit](fused_check.md) · [Results of the replay checks](../results/cfrac104-fused-live-check.tsv) · [Primary inputs](../results/lp104-inputs.tsv) · [Replication inputs](../results/cfrac104-order-inputs.tsv)

The largest observed extra collector footprint was 288,706 bytes, including temporarily overlapping buffers during a resize. Input-specific storage is allocated, initialized and released on each call; active methods reuse no input-specific data. All paths have resident reusable native sieve contexts. Measurements used one arm64 thread with scalar MPQS, Apple clang 21 and the same FLINT/GMP build as the multiplier experiment. Host load averages near completion were 2.23, 2.16 and 2.16. The raw file contains wall and thread CPU times. [Workspace accounting](fused.c) · [Pinned upstream implementation](https://github.com/bbuhrow/yafu/tree/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/kmpqs)

## Reproduction

Use the source and library prefixes from the [multiplier study](../lp104/README.md). Run in this directory. The optional offline trace reconstruction and checks are described in the [independent audit](fused_check.md).

```sh
out=/tmp/asal-cfrac-fused-build
mkdir -p "$out"
python3 -B ../lp104/multiplier_build.py "$YAFU_SRC" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B fused_bench_build.py "$YAFU_SRC" "$out/native" "$out/refs" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B fused_bench_report.py ../results/lp104-inputs.tsv ../results/cfrac104-order-inputs.tsv > "$out/inputs.tsv"
"$out/native/bench" < "$out/inputs.tsv" > "$out/timing.tsv"
python3 -B fused_bench_report.py ../results/lp104-inputs.tsv ../results/cfrac104-order-inputs.tsv --timing "$out/timing.tsv" > "$out/summary.tsv"
```
