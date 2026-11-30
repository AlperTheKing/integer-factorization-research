# Generating early SIQS relations by smooth-divisor progressions

The fastest of three tested sparse generators preserved the known early splits on 38 of 40 generated 80-bit semiprimes. It took 26.644 µs per input just to generate its bitmap and admitted 95.0% of the available positions. Complete combined TIFA 0.5.2 took 83.979 µs on the same inputs. Even granting these three implementations all later phases for free, their measured complete-to-filter ratios ranged from 1.23× to 3.15×. The results apply to these bounded two-large-prime windows on the Apple M5 Max. [Matched timings](sparse_divisor-time-summary.tsv) · [Input-specific ranks and costs](sparse_divisor-frontier.tsv) · [Underlying windows and independent split certificates](square_tail.md)

## Arithmetic

For a native SIQS half let $F(x)=A(dx)^2+2Bdx+C$ and let $S_y(x)$ denote the product of all prime powers in $|F(x)|$ whose primes are in the native factor base and at most $y$. A candidate is any physical coordinate satisfying $S_y(x)\ge T$. This is an input-only criterion. The original relation uses $AF(x)$, with the factor $A$ common to every coordinate in the polynomial. The residual cutoff and classifiers used to evaluate candidates follow the corresponding discovery and follow-up two-large-prime studies. Factoring selected residuals, peeling singleton columns, testing all signed square dependencies and verifying the actual nontrivial gcd determine the first productive prefix offline. The independent prime factors check the answer. [Arithmetic verifier](sparse_divisor_study.py) · [Signed rank and gcd implementation](square_tail.py) · [Pomerance on sieves and partial relations](https://math.dartmouth.edu/~carlp/PDF/paper52.pdf)

Let $D$ range over positive integers supported on these primes, with $D\ge T$ and $D/p_{\min}(D)<T$. A coordinate qualifies exactly when $D\mid F(x)$ for at least one such $D$. For necessity, repeatedly remove a prime from $S_y(x)$ while retaining a divisor at least $T$. The resulting divisor is minimal for divisibility. Its largest proper divisor is obtained by removing its least prime. Sufficiency follows immediately. Every minimal $D$ can be generated exactly once by adjoining prime factors in decreasing order, ending when the product first reaches $T$. Different minimal divisors can select the same physical coordinate.

We compute the polynomial roots modulo prime powers and combine coprime periods by the Chinese remainder theorem. For a half of width $w$, a physical class with step $m$ and start $r<w$ incurs exactly $1+\lfloor(w-1-r)/m\rfloor$ individual hits. The instrumented implementation also counts root tests, lifts, modular inverses, CRT joins, classes missing the interval, and repeated hits. Direct valuation extraction by ordinary trial division verifies the resulting membership bitmap at every physical coordinate. [Reference polynomial and instrumented sparse enumeration](sparse_divisor.rs) · [Per-input event counts before normalization](sparse_divisor-frontier.tsv)

## An obstruction on the eight discovery windows

For an integer quadratic the gcd of its values over the integers equals the gcd of $F(0),\Delta F(0),\Delta^2 F(0)$. The integer Newton expansion proves one direction and the first three values prove the other. All 75 discovery and 480 follow-up halves have fixed divisor exactly 8. In particular $8\mid S_y(x)$ for every $y\ge2$. At $y=127,T=16$, input `bd447586ea3cfb4abab9` retained 566 bounded rows. Their signed parity kernel had dimension one and its sole nonzero dependency had a trivial gcd. For every $2\le y\le127$ and every $T>8$ the admissible rows on this input are a subset of those 566: increasing $y$ can only increase $S_y$ and its values are multiples of eight. Consequently **no uniform $y,T$ in that range can save even one position while keeping all eight discovery splits**. Thresholds through 8 admit every position. This argument depends on the archived windows and class of rows. [All 384 discovery case/rule results](sparse_divisor-discovery.tsv)

The initial 48-rule grid chose the fewest unique physical candidates among rules with the maximum number of discovery splits. It consequently chose $y=13,T=2$ under the declared tie break and admitted all positions in the follow-up. We then fixed three informative borderline rules from the discovery data before evaluating their follow-up ranks. One gives the widest nontrivial superset in the obstruction. The other two minimize candidates subject to at least seven or six discovery splits. [Initial selection](sparse_divisor-freeze.json) · [All-position follow-up](sparse_divisor-holdout.tsv) · [Three fixed alternatives](sparse_divisor-frontier-freeze.json) · [Follow-up driver](sparse_divisor_frontier.py)

| Maximum prime, threshold | Early discovery splits | Early follow-up splits | Candidates over 2,880,000 positions | Candidates through first split or cap | Distinct bounded rows over all 40 windows |
|---|---:|---:|---:|---:|---:|
| 127, 16 | 7/8 | 38/40 | 2,735,624 | 1,902,094 | 35,015 |
| 61, 64 | 7/8 | 37/40 | 2,247,308 | 1,611,531 | 33,652 |
| 127, 512 | 6/8 | 36/40 | 1,652,176 | 1,210,214 | 32,356 |
| Exhaustive bounded class | 8/8 | 38/40 | 2,880,000 inspected | 2,001,397 inspected | 35,161 |

The final column counts qualifying rows that can enter elimination. The candidate column includes every coordinate emitted by the filter, including ones later rejected. For the strictest rule the unnormalized enumerator visited CRT classes 5,297,760 times to emit 1,210,214 distinct candidates through the charged stops. The follow-up used the existing 40-case panel on which the overall two-prime success count was already known. The three filters' coordinate decisions and ranks were subsequently evaluated on it.

## Costs with fixed-divisor normalization

The scalar Rust implementation divides the polynomial by its fixed divisor 8 and tests the smooth part against $T/8$. The normalized quadratic is integer-valued and is stored in its Newton basis. Its values modulo an odd $q$ have period $q$. For an even prime power its period divides $2q$, or $q$ when the second difference is even. Substitution into the Newton expansion verifies these period bounds. The enumerator lifts prime-power roots, joins their periods and projects the negative half from the positive half’s classes. A reusable 33,280-byte table of 64-bit masks marks short progressions a word at a time. Longer progressions set individual bits. Each half needs a membership bitmap of at most 752 bytes, in addition to the input-specific CRT classes and retained output. The timed generator provides only the union bitmap. Subsequent iteration, cofactor tests, elimination, square roots, and fallback on every missed factor would add costs. [Paid and prepared generators](sparse_divisor_norm.rs)

| Maximum prime, threshold | Complete TIFA, µs | Root setup, CRT and bitmap, µs | Complete / paid, paired 95% interval | Bitmap with classes supplied, µs |
|---|---:|---:|---:|---:|
| 127, 16 | 83.979 | 26.644 | 3.152 (3.037–3.278) | 15.547 |
| 61, 64 | 83.979 | 34.321 | 2.447 (2.318–2.593) | 24.865 |
| 127, 512 | 83.979 | 68.164 | 1.232 (1.162–1.309) | 37.470 |

Every filter received its input-specific base, native 0.5.1 trajectory, and exact productive stopping point for free. On missed cases it received the complete twelve halves. The paid version forms its own modular roots and CRT classes and shares them across the two signs of a polynomial. The prepared version also receives these classes for free. A byte-for-byte comparison against the independently checked unnormalized enumerator matched all 6,228,719 Boolean decisions across the three sets of charged prefixes. All timed results additionally had verified membership counts and position sums. Fourteen rounds used all seven rotations and their reversals. Times are means of per-input medians. Confidence intervals resample the 40 matched inputs 4,000 times. All 560 timed complete control calls returned both certified factors without fallback. [Timing procedure](sparse_divisor_time.py) · [Predeclared settings](sparse_divisor-time-freeze.json) · [All 3,920 time observations](sparse_divisor-times.tsv)

## Reproduction

Run in this directory using the scalar 0.5.2 combined balanced service, shared tuning grid, FLINT cofactor oracle and the raw residual generator described in the early-window study. The two raw streams can be regenerated from published coefficients. Use an empty output directory for the freezes.

~~~sh
rustscalar() {
  rustc --edition 2021 -C opt-level=3 -C target-cpu=generic \
    -C no-vectorize-loops -C no-vectorize-slp "$@"
}
rustscalar square_tail.rs -o /tmp/raw80
rustscalar sparse_divisor.rs -o /tmp/union80
rustscalar sparse_divisor_norm.rs -o /tmp/norm80
python3 -B -c 'import square_tail; print(square_tail.load()[2],end="")' | /tmp/raw80 --all-narrow > /tmp/discovery-rough
gzip -dc square_tail-stage-native.txt.gz | /tmp/raw80 --all-narrow > /tmp/followup-rough
out=/tmp/sparse-divisor-results
for action in discover freeze holdout
do
  rough=/tmp/discovery-rough
  if [ "$action" = holdout ]; then rough=/tmp/followup-rough; fi
  python3 -B sparse_divisor_study.py "$action" /tmp/union80 "$oracle" "$rough" "$out" || exit
done
for action in freeze verify
do
  python3 -B sparse_divisor_frontier.py "$action" /tmp/union80 "$oracle" /tmp/followup-rough "$out" || exit
done
for action in freeze verify measure
do
  python3 -B sparse_divisor_time.py "$action" /tmp/norm80 /tmp/union80 "$base" "$grid" "$out" || exit
done
~~~
