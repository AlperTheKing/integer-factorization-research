# A local magnitude threshold for the SIQS sieve

The preset gave **no measured aggregate gain** on the 132-input development panel. The frozen balanced control averaged 203.277 µs and the magnitude variant 205.545 µs. Their speed ratio was 0.98897×, with a width-stratified 95% bootstrap interval of 0.97719–1.00293. The candidate won 51 of 132 input medians. Ratios for 96–104 and 100–104 bits were 0.98796× and 0.99851×. All 2,112 timed factor pairs were correct with zero FLINT fallbacks. The preset did not advance to the independent panel. [All eight paired passes](magnitude-dev-cases.tsv) · [Process walls and executable pins](magnitude-dev-runs.tsv)

| Counter from a separate untimed pass | Merged balanced control | Magnitude variant |
|---|---:|---:|
| Candidate slots processed | 122,112 | 131,411 |
| Smoothness-testing groups | 712 | 763 |
| Shortened groups | 124 | 125 |
| Empty shortened groups | 0 | 0 |

The magnitude rule increased candidate processing by 7.62%. Across the eight fresh service launches per arm, the median total process wall went from 32.631 ms to 33.006 ms.

The baseline is the merged scanner, fill and tail collector using the public balanced-input hint. This development ablation changes the starting byte of the sieve while keeping the same intervals, primes and candidate verifier. Its one preset uses 512-position blocks and allows a signed threshold offset of at most three. [Baseline study](tail_holdout.md) · [Earlier MPQS interval study](../window104/README.md)

Write $Q(y)=ay^2+2by+c$ for the reduced SIQS polynomial. If the logged part of its factorization contributes $S$ bits, the estimated logarithm of the remaining cofactor is $\log_2|Q(y)|-S$. This motivates changing the native threshold by an additive difference of logarithms. For a block whose midpoint corresponds to $y$, the offset is the nearest integer to $\log_2(|Q(y)|/(2|c|/3))$, clipped to $[-3,3]$. In TIFA's quadratic sieve with target $a\simeq\sqrt{2kN}/M$ and negligible $b/\sqrt{kN}$, $|Q|/|c|$ follows roughly $|2u^2-1|$ for normalized $u$ in $[0,1]$. Its median is $\sqrt{7}/4\simeq0.6614$. We fixed the nearby simple scale $2/3$ before measuring. In the doubled-coordinate polynomial, TIFA halves the target $a$ and evaluates at $y=2x$. The heuristic uses the actual coefficients of each polynomial.

The Rust implementation computes one midpoint approximation per block, using the binary exponent after scaling by $\sqrt{2}$ to avoid a logarithm call. On the negative side coordinate zero of the array represents $x=-1$. Initially zero polynomial values get the minimum offset. For $c=0$ use the original threshold. Surviving positions are sent to the same exact smoothness and factor checks. The method changes the candidate stream and the number of polynomials processed. Its thresholds are heuristic and do not certify smoothness.

The adjusted fill runs once per fresh half interval, and only when the existing single-chunk Rust filler applies and $kN$ is at most 112 bits. Thus the original downstream 140-bit filter that reconstructs scores from the uniform threshold is outside the changed regime. The scanner continues to restore the uniform base byte. When the sieve is already clean, initialization rewrites only blocks with a nonzero offset. All other regimes use the baseline. The unit tests compare the inexpensive exponent computation with logarithms and check positive and negative coordinates, doubled and ordinary stride, clean and dirty buffers, partial final blocks and untouched bytes beyond the interval. [Rust implementation](magnitude.rs) · [Build adapter](magnitude_build.py)

From the experiment directory, start with the same component builds used for the frozen merged control. A fresh output prefix preserves all eight passes. The optional diagnostics flag also links two executables that count the candidates tested.

~~~sh
python3 -B tifa104/magnitude_build.py "$TIFA_BUILD" "$TAIL_BUILD" "$SCAN_BUILD" "$FILL_BUILD" \
    "$MAG_BUILD" "$GMP" "$FLINT" "$MPFR" --diagnostics
python3 -B tifa104/bench.py time "$MERGED_BUILD/service-balanced" "$MAG_BUILD/service" \
    reference104/replication-inputs.tsv "$OUT/magnitude-dev"
python3 -B tifa104/bench.py summarize "$OUT/magnitude-dev-cases.tsv"
~~~
