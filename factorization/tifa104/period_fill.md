# An exact periodic initialization for TIFA's SIQS score array

Replacing the first active sieve progressions with a repeating score pattern increased complete one-thread factorization time on both fresh panels of 132 balanced 72–104-bit semiprimes. Under the general input hint, elapsed time rose from **211.763 to 233.967 µs** on panel A and from **213.194 to 237.155 µs** on panel B. An exact count explains why few ordinary primes fit in one small period. On the measured halves a single period that repeats at least four times can represent at most **5.362%** of all native scoring hits, even with free optimal prime selection. [Timed calls](period_fill-cases.tsv.gz) · [Per-input combinatorial bounds](period_fill-limits.tsv)

| Panel and hint | Stock, µs | Combined, µs | Reset only, µs | Period, µs | Combined / period, paired 95% interval |
|---|---:|---:|---:|---:|---:|
| A, general | 229.179 | 211.763 | 212.161 | 233.967 | 0.9051 (0.9012–0.9090) |
| B, general | 231.402 | 213.194 | 214.898 | 237.155 | 0.8990 (0.8957–0.9021) |
| A, balanced | 197.491 | 180.666 | 180.703 | 202.394 | 0.8926 (0.8894–0.8960) |
| B, balanced | 195.872 | 178.107 | 179.723 | 202.410 | 0.8799 (0.8769–0.8830) |

The combined control uses the existing scalar sieve, packed factor-base product and weighted smoothness test. The reset-only control moves the threshold reset from the scan to the next fill and keeps all individual prime progressions. The period variant uses the same read-only scan and initializes the existing array in place. Both candidate paths restore ordinary behavior for sieve configurations outside the single-chunk, unbucketed Rust path. [Complete intervals and win counts](period_fill-summary.tsv) · [Baseline implementation](root_product_study.md)

## Score construction

Let $w$ be the physical width of the half. Starting at TIFA's first sieved prime, skip primes dividing the leading coefficient and retain the longest active prefix whose prime product $P$ is at most $w/4$. From the initial uniform threshold, build the pattern for one prime at a time. To add $p$, first extend the existing $P$ bytes periodically to $Pp$ bytes. Then subtract the ordinary log weight at the two current roots modulo $p$. On the negative half, physical residue $r$ becomes $p-1-r$. A repeated root receives two subtractions, using the same byte wrap as the native fill. Repeat the resulting pattern across the physical array, including a partial last period, then apply the unmodified Rust scorer to every remaining prime. No additional tile allocation is required. A partially consumed half resumes from the native scan cursor.

Induction on the included prime list shows that each constructed prefix equals the threshold minus the sum of the selected root contributions at every position. The final extension therefore yields the same score array after the remaining primes are applied. TIFA commonly skips the lowest 10 or 14 factor-base entries at these widths. Its first actual scoring prime ranged from 7 to 157 on these traces. A previous Kleinjung MPQS experiment rotates a pre-existing tiny-prime tile when the leading coefficient stays fixed. Here the period is constructed inside each TIFA half, uses only currently scored primes and retains no state for the next polynomial. The earlier TIFA valuation experiment instead introduced extra scores from skipped prime powers. [Rust initializer](period_fill.rs) · [Kleinjung presieve](../period104/native.md) · [Earlier valuation score](valuation_fast.md)

## Limit on a single repeatable prime bundle

For an active odd prime $p$, let $f_p$ be its byte contribution as a function on the residues modulo $p$. The checker verifies that $f_p$ is nonconstant, including when the roots coincide. For a set $S$ of distinct active primes, the function $F(x)=\sum_{p\in S}f_p(x\bmod p)$ takes values modulo 256. Its smallest positive period on the integers is exactly $\prod_{p\in S}p$.

The product is a period. Conversely suppose $h$ is a period. By the Chinese remainder theorem hold all input residues fixed except the coordinate at $p$. The equation $F(x+h)-F(x)=0$ implies $f_p(t+h)-f_p(t)$ is a constant $c$ independent of $t$. If $p$ does not divide $h$, summing over one cyclic traversal gives $pc=0$ modulo 256. Odd $p$ is invertible there, hence $c=0$, and the translation generates every residue, forcing $f_p$ to be constant. This contradiction holds for each $p$.

For $r$ full copies in a half of width $w$, an ordinary-prime bundle with this global period must satisfy $\prod p\le\lfloor w/r\rfloor$. A separate observer records both actual roots through their signed hit counts and checks that the active factor-base entries are distinct increasing odd primes and that no included weight vanishes. It enumerates every subset meeting each product bound, and maximizes the total number of ordinary scoring hits per half. The number of prime contributions includes both hits at coincident roots and hits of different primes on the same byte.

| Required full copies | Halves admitting two or more primes | Halves admitting three or more | Maximum covered hits over all halves | Share of 97,348,585 hits |
|---:|---:|---:|---:|---:|
| 1 | 14,043 | 21 | 7,850,845 | 8.065% |
| 2 | 2,959 | 16 | 5,812,213 | 5.971% |
| 4 | 603 | 16 | 5,219,696 | 5.362% |
| 8 | 85 | 0 | 5,021,832 | 5.159% |

Of the 24,958 actual halves, the four-copy implementation included one prime in 24,355, two in 587, and three in 16. The tabulated maxima allow the prime subset to vary freely per half. They bound the native progressions representable in one global residue pattern at each stated size. Two independently chosen four-copy patterns together could cover at most twice the one-pattern optimum per half, or 10,439,392 hits (10.724%) across these inputs, even if they were free to combine. This is an upper bound that allows the optima to overlap. Reuse of a much longer precomputed pattern across polynomials or a coincidence only on a finite interval requires a different analysis. Hit counts alone do not determine time. [Independent subset enumerator](period_fill_limits.py) · [Observed period sizes](period_fill-oracle.tsv)

## Verification, memory and reproduction

The source-coordinate oracle started from an independent uniform threshold and repainted both roots of every active prime directly. It matched **89,480,304 positive-half and 88,442,370 negative-half bytes** over both panels. The isolated Rust tests cover wrapped scores, skipped and coincident roots, signed halves, incomplete periods and untouched slack. The packaged CLI passed 132 general panel cases, 14 general API controls and five invalid inputs. All 20 registered upstream C tests passed, including worker and retry cases.

Each timed observation included complete factorization and verification of the two prime factors, using an identical grid and release 0.5.2 native library dependencies. The scalar Rust build disabled both LLVM vectorizers. Its periodic copy uses unaligned scalar 64-bit reads and writes, and its constant fill uses the host's memory-set routine. The eight frozen binaries ran in a full set of four position rotations and reversals at each hint. Every one of 16,896 calls returned both certified factors without external fallback. The table reports means of per-input wall-time medians; percentile intervals resample within each width. Across four fresh whole-process readings per arm on panel A the median general peak was 5.719 MiB for combined and 5.734 MiB for period, and balanced peaks were 4.602 and 4.625 MiB. [Settings and hashes](period_fill-freeze.json) · [Panel A](period_fill-a-inputs.tsv) · [Panel B](period_fill-b-inputs.tsv) · [Process checks](period_fill-runs.tsv) · [RSS readings](period_fill-rss.tsv)

Supply the configured scalar stock release tree, combined and expanded archive directories, the directory of both drivers, the GMP, FLINT and MPFR installation prefixes, the official grid file and a loadable PARI shared library. Use fresh paths for each build and result prefix. The first local freeze used an unrelocated PARI library and stopped before any inputs or measurements were written. The final freeze uses the relocated library documented by the checksum. The native builder also produces the ordinary factorization CLI.

~~~sh
python3 -B period_fill_build.py "$stock" "$combined" "$expanded" "$drivers" "$gmp" "$flint" "$mpfr" "$build"
for step in freeze trace measure summary memory; do
  python3 -B period_fill_study.py "$step" "$build" "$grid/siqs.tuning" "$pari" "$prefix" || exit
done
python3 -B period_fill_limits.py "$stock" "$combined" "$expanded" "$drivers/driver-balanced.c" \
  "$gmp" "$flint" "$mpfr" "$grid/siqs.tuning" "$limits"
cmp "$limits/period_fill-limits.tsv" period_fill-limits.tsv
python3 -B fast_check.py "$build/tifa-fast"
python3 -B upstream_tests.py "$stock" "$build/libtifa-period.a" "$gmp"
~~~
