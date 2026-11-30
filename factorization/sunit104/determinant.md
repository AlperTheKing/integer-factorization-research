# Can any combination of nearby linear relations produce a square?

On each of 80 balanced semiprimes, we tested every primitive pair with $1\le v\le4$ and $0<|d|\le4096$. Put $u=Nv+d$. Each pair gives the congruence $ud\equiv d^2\pmod N$. **None of the 80 inputs had any nonempty subset of these rows whose signed integer product was a square.** The count includes all primes without a smoothness bound and allows subsets of arbitrary size. It applies to the stated finite box and panel. The enumerator recovered actual factors on separately constructed controls. [Fixed protocol](determinant_protocol.md) · [Per-input results](box-cases.tsv.gz) · [Source](box_search.rs)

## Why the calculation covers every prime

The $21{,}846$ primitive signed pairs for each input have distinct rational values $d/v$. For distinct pairs put $u_i=Nv_i+d_i$. A prime that divides $u_i$ and $u_j$ must divide the nonzero integer

$$v_i u_j-v_j u_i=v_i d_j-v_j d_i.$$

With $v_i\le V$ and $|d_i|\le D$, its absolute value is at most $2VD$. Every prime $p>2VD$ can therefore divide at most one numerator. It divides none of the $d_i$. If its exponent in its sole numerator is odd, the corresponding row cannot participate in a square. The proof also explains why reducing the pairs to lowest terms matters.

The program sieves the intervals of possible numerators by every prime through $2VD=32{,}768$ and divides out its full powers. A row survives exactly when the remaining integer is an exact square. For each discarded row at least one of its odd prime exponents supplies a coordinate unique to that row. These coordinates are distinct across discarded rows. Consequently the full signed matrix rank equals **the number of discarded rows plus the rank of the surviving rows**. The signed parity matrix on the surviving rows uses only primes through $2VD$. This yields the exact nullity of the original matrix without factoring the large remaining integers.

For surviving rows, write $|ud|=s^2\prod_{p\in J}p$, with $J$ its odd prime coordinates. The elimination carries $s$, the sign, and the left square root $|d|$ modulo $N$. When two rows share a coordinate $p$, their product adds a factor $p$ to the stored square root. A zero parity vector gives a checked congruence $x^2\equiv y^2\pmod N$ and an actual $\gcd(x-y,N)$ attempt. Repeating a row an even number of times can only multiply the ratio of the two roots by a global sign on these unit inputs. The main panel is coprime to every nonzero $d$. [Signed elimination and integer square checks](box_search.rs)

## Full-panel result

| Product bits | Inputs | Primitive pairs | Rows surviving private-prime elimination | Rank of survivors, summed separately per input | Square dependencies | Native factors |
|---|---:|---:|---:|---:|---:|---:|
| 72–104 | 40 | 873,840 | 90 | 90 | 0 | 0 |
| 112–128 | 40 | 873,840 | 0 | 0 | 0 | 0 |

At 72, 80, 88, and 96 bits, respectively 74, 13, 2 and 1 rows survived. At each of the six larger widths none survived. The full matrix on **every individual input** has rank 21,846. Dropping rows, trying a different subset order or raising a smoothness bound within the same box cannot yield a positive integer square dependency here. A further calculation combined the box with the entire observed native SIQS stream. Even after including all native prime coordinates, the surviving linear rows remained independent modulo the native row space on every input. This also rules out a mixed square at any subset of the observed native rows. Other forms or input classes may have different behavior. [Full-stream proof and ranks](mixed_prefix.md)

In a separate direct check, a Python oracle fully factored every numerator and offset on nine 24–32-bit products in a smaller box. Its full ranks and nullities agreed with the Rust determinant calculation. Three constructed inputs each yielded a real split. For example $2900^2=8{,}409{,}991+9$ and the resulting gcds are 2897 and 2903. All six unconditioned inputs in that small check had zero dependencies. A further 338 exact arithmetic comparisons covered overflow cases, signed offsets and square roots crossing 128-bit product boundaries. [Standalone verifier](verify_box.py) · [Small input results](verify-box.tsv)

## Scalar complete factorization time

| Tested width group | Expanded TIFA mean µs | Full box followed by TIFA mean µs | Box scan alone mean µs |
|---|---:|---:|---:|
| 72–104 | 202.415 | 1,323.590 | 1,099.798 |
| 112–128 | 1,501.289 | 2,625.310 | 1,120.304 |

Both arms used the same expanded TIFA library, balanced hint, tuning policy and final prime-pair checks. The box arm always scans the fixed box to count all dependencies. No early stop would change its work on this panel. All 960 complete outputs agreed with the labels. The table averages all six single-thread repetitions on an Apple M5 Max. Every miss was timed through the return of both factors. The process-wide prime and coprimality tables were built inside the first timed call per process. Median peak resident memory across six processes was 5.20 MiB for the reference and 5.34 MiB with the box. The harness read hex input, emitted row counts and factored each number serially. The common interval excludes process startup and output formatting. [Timing summary](box-summary.tsv) · [Memory](box-memory.tsv) · [Frozen hashes](box-freeze.json)

For single-row splits the known prime labels give exact minima even if one bound is removed. The larger bounded smooth-pair search and the complementary-divisor search use different restrictions. [Singleton minima and witnesses](single_row.md) · [Combined full SIQS stream](mixed_prefix.md) · [Combined quarter-prefix ranks](mixed_box.md) [Smooth box](box_oracle.md) · [Complementary divisors](complement.md)

With the library paths from the previous experiment, run from the repository root.

~~~sh
python3 -B factorization/sunit104/box_build.py /tmp/box-service
python3 -B factorization/sunit104/box_study.py /tmp/box-service /tmp/box-results
python3 -B factorization/sunit104/verify_box.py /tmp/box-check.tsv
~~~
