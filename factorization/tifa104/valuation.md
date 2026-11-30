# Counting small prime powers before SIQS selects survivors

The standard byte sieve skips several small factor-base primes. Can their known divisibility improve its choice of candidates? On 132 balanced 72–104-bit development inputs, an early correction for powers of two and three reduced the number of tested candidates by **5.85%** and marked positions by **2.28%**. Constructing the thresholds directly increased the complete factorization time from 204.669 to 233.965 µs per input. A separate implementation that evaluated the correction only at possible crossings also increased time. Both experiments used the merged, single-thread balanced service as the control. [Development inputs](../reference104/replication-inputs.tsv) · [Paired dense implementation and further tests](valuation_fast.md)

| Single pass over the 132 inputs | Standard merged sieve | Corrected thresholds |
|---|---:|---:|
| Marked positions | 115,050,360 | 112,431,870 |
| Half intervals | 9,171 | 8,964 |
| Candidates passed to batch testing | 122,112 | 114,963 |
| Batches | 712 | 667 |

For the doubled-coordinate SIQS polynomial write \(F(x)=4ax^2+4bx+c\). With odd \(a,b\) and \(8\mid c\), every value is divisible by eight. For each position form the score

\[
S(x)=\min(v_2(F(x)),8)-3+w_3(x),\quad
w_3(x)=\begin{cases}3&9\mid F(x),\\2&3\mid F(x),\ 9\nmid F(x),\\0&3\nmid F(x).\end{cases}
\]

Zero gets each capped maximum. Translating \(x\) by 64 adds a multiple of 256 to \(F(x)\), and translating by 9 adds a multiple of 9. The full score therefore has period 576. From the native threshold \(T\), the design uses \(T+\operatorname{round}(\overline{S})-S(x)\), clipped to [1,126], with the mean over one period. Negative-half index \(i\) represents \(x=-1-i\). The experiment applies the heuristic to single-chunk, non-bucketed sieves with at most 256 base primes and at least two skipped primes, for the doubled-coordinate polynomial with multiplied modulus at most 112 bits. The standard factorization stage verifies every output. [Rust thresholds and oracle](valuation.rs) · [Build and counters](valuation_build.py)

The sparse variant leaves the original initial bytes in memory. Any byte whose high bit could become set after the bounded signed correction is checked against its exact adjusted score. This costs extra operations during the full scan. Its paired times were **202.973 versus 271.270 µs**. The direct and sparse comparisons ran in separate sessions. All 4,224 timed calls returned both reference factors with zero fallback. An additional test compares resumed scans with directly initialized bytes for both signs, including byte wrap-around and clipped thresholds. [Packed filter](valuation_sparse.rs) · [Sparse build](valuation_sparse_build.py) · [Direct timings](valuation-direct-dev-cases.tsv) · [Sparse timings](valuation-sparse-dev-cases.tsv)

Build either experiment using the same component directories as the [merged service](tail_holdout.md). The development timing and separate untimed counters can then be reproduced from the project root.

~~~sh
python3 -B factorization/tifa104/valuation_build.py "$TIFA_BUILD" "$TAIL_BUILD" "$SCAN_BUILD" "$FILL_BUILD" \
  "$DIRECT" "$GMP" "$FLINT" "$MPFR"
python3 -B factorization/tifa104/valuation_sparse_build.py "$TIFA_BUILD" "$TAIL_BUILD" "$SCAN_BUILD" "$FILL_BUILD" \
  "$SPARSE" "$GMP" "$FLINT" "$MPFR"
python3 -B factorization/tifa104/bench.py time "$MERGED_BUILD/service-balanced" "$DIRECT/service" \
  factorization/reference104/replication-inputs.tsv "$OUT/direct"
python3 -B factorization/tifa104/bench.py time "$MERGED_BUILD/service-balanced" "$SPARSE/service" \
  factorization/reference104/replication-inputs.tsv "$OUT/sparse"
"$DIRECT/counts" < factorization/reference104/replication-inputs.tsv
"$DIRECT/base-counts" < factorization/reference104/replication-inputs.tsv
~~~
