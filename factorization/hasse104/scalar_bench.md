# Factoring through a single class-polynomial value

For a semiprime and a selected elliptic curve, a gcd can recover one prime factor from a single value of a class polynomial. We evaluated the product defining that value directly. At the invariant $J=0$, we certified its signed integer cube root before reducing modulo the input. This preserves the gcd on squarefree inputs and reduces the precision needed to identify the integer. The selector used only the input modulus. [Factor criterion](cm_value.md) · [Class invariant and proof](class_roots.md) · [Rust implementation](class_direct.rs) · [Certified arithmetic](class_arb.c)

## Measured cost at 12–20 bits

The table gives elapsed milliseconds per number, averaged across per-input medians. We sampled two independent seeds at 12, 14, 18 and 20 bits, giving equal weight to each width and each of the two invariant groups. Inputs whose first eligible model has a valid class-value split were selected in advance. All four timed methods returned both prime factors on every input. The three class-value methods received the same preselected $J$ for free. The general FLINT factorizer received only $N$. [Frozen protocol](scalar_protocol.md) · [Panel generator](bench_inputs.py) · [512 timed calls](scalar_cases.tsv)

| Inputs | Whole class polynomial | Direct product | Direct with cube root when eligible | FLINT complete factorization | Whole polynomial / compact |
|---|---:|---:|---:|---:|---:|
| All 16 | 585.920 | 523.197 | 118.633 | 0.000478 | 4.94× |
| 8 with $J=0$ | 1,061.721 | 950.611 | 141.193 | 0.000487 | 7.52× |
| 8 with other $J$ | 110.119 | 95.784 | 96.072 | 0.000469 | 1.15× |

The 95% paired resampling intervals for the whole-polynomial/compact ratio were 4.26–5.41 over the panel and 7.00–8.78 for $J=0$. Each resample draws inputs within bit-width and invariant strata. Each cell has two cases. The interval describes sensitivity to the particular cases in this balanced panel. The direct/compact ratio was 6.73 at zero and 1.00 elsewhere. The benchmark evaluates one $J$ per discriminant. A workload evaluating multiple $J$ values can reuse the polynomial construction. [Analysis script](analyze_scalar.py)

All 256 paired direct/compact calls certified the integer on the first attempt. The eight cube-root inputs used 675–18,805 bits of working precision, versus 1,961–56,350 bits for their direct products. Each of the other eight inputs used identical precision in the two paths. The FLINT polynomial API hides its internal precision choice. [Counts, invariants and accepted precisions per input](scalar_precision.tsv)

FLINT's native factorization averaged 0.478 µs with independent call timers. A second control timed 32 groups of 65,536 consecutive factorizations over the same 16 inputs. The warmed throughput was 37.53 ns per call, with a median group average of 34.81 ns. Individual latencies in the first comparison include timer granularity and effects of alternating with the much longer class-value calls. All 2,097,152 outputs in the throughput control matched the two expected primes. [Grouped timing samples](flint_batch.tsv) · [Distribution](flint_batch_summary.tsv) · [FLINT's word-size factoring methods](https://flintlib.org/doc/algorithms/number-theory/factoring-word.html)

Fresh processes running a single method at a time gave 563.954 ms for the whole polynomial, 511.246 ms for the direct product and 115.300 ms for the cube-root implementation. The isolated whole-polynomial/compact ratio was 4.89×, close to the interleaved value of 4.94×. Peak process RSS was 271.78, 34.39 and 37.66 MiB respectively. The native FLINT factorizer peaked at 2.63 MiB. These are complete process peaks with resident libraries included. [Isolated elapsed times and RSS](scalar_memory.tsv)

## Larger inputs and reference selection

On 132 frozen balanced 72–104-bit semiprimes, a full six-order comparison of three single-thread scalar implementations measured 252.238 µs for TIFA 0.5.1, 316.217 µs for Kleinjung MPQS and 335.095 µs for TinySIQS128. All 2,376 calls returned both certified primes. The corresponding budgets to improve tenfold and twentyfold over the fastest measured average are 25.224 µs and 12.612 µs per complete factorization. [Complete reference comparison](tifa.md) · [Existing MPQS comparisons at small widths](https://members.loria.fr/PZimmermann/talks/tiny-mpqs.pdf)

A further paired AB/BA experiment ran the project’s complete scalar Rust MPQS alongside TIFA. Across four repetitions of each of the 132 inputs, Rust averaged 1,717.330 µs, TIFA averaged 242.640 µs and TIFA was faster on all 132 input medians. The ratio was 7.08× across the panel and 8.49× at 100–104 bits. All 1,056 complete outputs were correct. [Matched raw observations](tifa-rust-cases.tsv) · [Process runs](tifa-rust-runs.tsv)

With equal external worker counts on the 132-input batch, the median complete Rust wall time fell from 227.974 ms with one worker to 47.358 ms with six. TIFA went from 38.033 to 12.340 ms. Process launch and output transport were included for both engines. TIFA completed the six-worker batch 3.84× faster. This comparison distributes independent inputs among workers. [Throughput results and protocol](throughput.md) · [All 16 measured batches](throughput.tsv)

A separate interleaved experiment measured only the first 1,024 leading coefficients in the current CM form scan. That step consumed 677.658 µs on average. MPQS and TinySIQS128 factored the same inputs completely in 322.888 and 346.107 µs in that run. On the 100–104-bit subset, the first step averaged 681.247 µs and the two complete references took 729.573 and 713.495 µs. The present implementation has no complete CM timing at these widths. We do not convert its early scan into an estimated whole runtime. [Width breakdown, verification and raw data](prefix.md)

There is also a size obstacle independent of the form scanner. For $D=-4N$, Cai's Theorem 1.1 bounds the natural logarithm of the cube root's absolute value below by $\sqrt{|D|}/60$ at $J=0$. For the positive square root at $J=1728$, the bound is $\sqrt{|D|}/5$. Both hypotheses on $|D|$ hold throughout the large panel. Even the smallest of the resulting lower bounds on the byte lengths is **291,852,691 bytes** on the 72 cube-root cases and **5,875,289,865 bytes** on the 30 square-root cases. These figures apply to materializing the exact integer in ordinary dense binary representation. They leave open algorithms that compute a residue modulo $N$ directly. The square-root formula was checked separately and was outside the timed small-panel implementation. [Theorem 1.1](https://arxiv.org/pdf/2003.07204) · [Reproducible integer lower bounds](class_bounds.py) · [Square and cube identities](class_roots.md)

## Reproduction

The machine used an Apple M5 Max, macOS 27.2.1, Apple Clang 21.0.0 and rustc 1.100.1. The single-thread class-value driver links to the same installed FLINT 3.7.0-dev build in every arm. Its Rust kernels and C adapter disable compiler loop and SLP vectorization. Shared arithmetic libraries retain their installed configuration. Thread CPU clock resolution was 42 ns. The paired benchmark warms each method once per input, then balances time-order position across eight repetitions. The timed region includes form generation or polynomial construction, evaluation with all retries, gcd and complementary factor. Both direct methods certified every run at the initial precision. [Benchmark driver](class_bench.rs) · [FLINT revision](https://github.com/flintlib/flint/tree/7ba1360cd9a71a7a3e226c267dd713ab30e1d410)

Run from the repository root with FLINT, GMP and MPFR installed. Set the three prefix variables to their corresponding installation prefixes.

~~~sh
src=factorization/hasse104
clang -std=c11 -O3 -fno-vectorize -fno-slp-vectorize -Wall -Wextra -Werror \
  -I"$FLINT_PREFIX/include" -I"$GMP_PREFIX/include" -I"$MPFR_PREFIX/include" \
  -c "$src/class_arb.c" -o /tmp/hasse104-arb.o
rustc --edition=2021 -D warnings -C opt-level=3 -C target-cpu=generic \
  -C no-vectorize-loops -C no-vectorize-slp -C link-arg=/tmp/hasse104-arb.o \
  -L "native=$FLINT_PREFIX/lib" "$src/class_bench.rs" -o /tmp/hasse104-bench
python3 -B "$src/bench_inputs.py" > /tmp/hasse104-panel.tsv
/tmp/hasse104-bench < /tmp/hasse104-panel.tsv > /tmp/hasse104-runs.tsv
python3 -B "$src/analyze_scalar.py" /tmp/hasse104-runs.tsv
/tmp/hasse104-bench --precision-panel < /tmp/hasse104-panel.tsv
/tmp/hasse104-bench --flint-batch < /tmp/hasse104-panel.tsv
python3 -B "$src/scalar_memory.py" /tmp/hasse104-bench /tmp/hasse104-panel.tsv
python3 -B "$src/class_bounds.py"
~~~
