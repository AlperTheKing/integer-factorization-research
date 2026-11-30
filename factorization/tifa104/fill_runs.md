# Two changes to the scalar TIFA 0.5.2 relation collector

On 132 previously unseen, ordinary balanced semiprimes of 72–104 bits, stock TIFA 0.5.2 took 197.056 µs per integer and the expanded 0.5.2 package took 181.343 µs. Changing the smoothness test in the expanded package reduced the time to 180.115 µs, a further 1.00682× in this measurement. All 132 individual medians favored this candidate over stock. The joint fill and smoothness candidate took 181.267 µs. [Certified inputs](fill_runs-inputs.tsv) · [Scalar summaries](fill_runs-summary.tsv) · [Raw calls](fill_runs-cases.tsv.gz)

| Scalar version | µs per integer | Stock / version | Expanded / version (95% paired interval) |
|---|---:|---:|---:|
| Stock 0.5.2 | 197.056 | 1.0000 | |
| Expanded 0.5.2 | 181.343 | 1.0866 | 1.0000 |
| Group sieve primes by hit count | 181.021 | 1.0886 | 1.0018 (0.9999–1.0037) |
| Weight the smoothness product | 180.115 | 1.0941 | 1.0068 (1.0050–1.0086) |
| Apply both changes | 181.267 | 1.0871 | 1.0004 (0.9985–1.0024) |

## Source and arithmetic

A self-initializing quadratic sieve looks for polynomial values that factor over a small prime base, then solves for products that are squares. In the prior instrumented expanded package, filling the score array used 42.1% of the narrow panel's runtime and screening or keeping relations used 14.6%. We tested two changes independently on the released 0.5.2 base. [Upstream comparison](release052.md) · [Profile](phase_budget.md)

* In a half-interval of width w, a root modulo p always paints floor(w/p) score bytes and can paint one more. The sorted primes with the same quotient form a contiguous run. A 32-bit entry per prime stores the end of the run for quotients 0 through 15. Each run dispatches once to a constant-length Rust loop. The last potential contribution, the omitted coefficient primes, and the reflection for negative coordinates follow the existing score rules. Full-length runs need no additional prime-index array. An independent signed-coordinate loop matched **88,999,542 active bytes** across 12,433 half-intervals. The larger specialized code gave no clear gain over the expanded control. [Rust source](fill_runs.rs) · [Exact byte counts](fill_runs-oracle.tsv)
* For a one-word odd candidate, increasing the small-prime multiplicities in the base product can replace six modular squarings with three. The cofactor after removing all base primes is identical and the weighted product costs more to reduce. The exponent reduction is due to Christine Swart as described by Bernstein. [Derivation, scope and 117,258 arithmetic checks](smooth_power.md)

## Timing and reproduction

All five arms received the same balanced hint and the same official tuning grid. On an Apple M5 Max each call used one software thread with the project’s generic scalar Rust and C kernels. Ten rotated and reversed orders put each arm in each position twice. The table uses the ratio of arithmetic means of per-input wall-time medians. The intervals resample within each of 33 bit widths and are unadjusted for multiple comparisons. Each of the 6,600 scalar calls recovered both certified factors without a fallback. [Frozen executables and seeds](fill_runs-freeze.json) · [Process totals](fill_runs-runs.tsv)

Process batches included startup, transfers and exit. Six workers divided **independent integers** among them. Stock completed the 132-input batch in a median 16.120 ms and the weighted version in 15.878 ms. Timing variation was substantial across the ten batches. A single fresh worker took 30.688 and 28.536 ms respectively. [Individual batches](fill_runs-batches.tsv) · [Throughput](fill_runs-throughput.tsv) · [Four separate peak-RSS samples per arm](fill_runs-rss.tsv)

Build matching upstream and expanded 0.5.2 services, then build the weighted archive and the fixed-count kernel. Supply the helper with a new output directory and a distinct output prefix. The separately launched default-policy services in the later root-product experiment use the same native headers and driver with TIFA's general hint. [Stock build](release052_build.py) · [Expanded 0.5.2 library](release052_package.md) · [Weighted build](smooth_power_build.py)

~~~sh
python3 -B fill_runs_build.py "$stock052" "$expanded" "$driver_balanced" "$gmp" "$flint" "$mpfr" "$fill" --power8 "$weighted/libtifa-smooth-power.a"
python3 -B fill_runs_study.py "$upstream_balanced" "$fill/control" "$fill/fixed" "$weighted/service" "$fill/both" "$fill/checked" "$grid/siqs.tuning" "$libpari" "$prefix"
~~~

The original timing harness and the freeze are preserved in commit 3ec8bff. Its separate memory phase stopped when the host denied the process timer access to a system clock setting. The five timed executables, inputs and all elapsed observations were already recorded. The current harness uses the project's wait4 helper for peak RSS. Its RSS-only mode matched the frozen executable hashes and regenerated products before collecting the separate memory samples. An initial attempt to load PARI for certification also stopped before any timings. The saved freeze identifies the working PARI library. [Current harness](fill_runs_study.py) · [Timing-time harness](https://github.com/AlperTheKing/integer-factorization-research/blob/3ec8bff/factorization/tifa104/fill_runs_study.py)
