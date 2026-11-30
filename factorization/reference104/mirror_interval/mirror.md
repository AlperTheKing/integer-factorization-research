# Matching large-prime roots inside one SIQS half-interval

For eight archived 120-bit synthetic balanced semiprimes, a distance filter reduced the time to enumerate the same large-prime coordinate pairs from 4.260 ms to 3.758 ms per input. These pairs accounted for 53.40% of repeated prime occurrences in the measured band. The eight 80-bit inputs gave a 2.113 ms to 1.806 ms reduction and 35.66% coverage. This measures one relation-collection operation on archived polynomial trajectories. [Input polynomials](../../tifa104/square_tail-halves.tsv) · [Raw operation counts](mirror-counts.tsv) · [Timing summary](mirror-summary.tsv)

## Two restrictions on a pair

Write $F(x)=(Adx+2B)dx+C$, $D=B^2-AC=kN$, and $m=Ad$. For an odd prime $p>W$ with $p\nmid m$, two distinct coordinates in a half-interval of $W$ consecutive integers have different residues modulo $p$. If both are roots, their difference identity gives

$$0\equiv F(x)-F(y)=d(x-y)\big(m(x+y)+2B\big)\pmod p.$$

The root sum must be $-2B/m\pmod p$. Index a positive half by $x=i$, and a negative half by $x=-1-i$, with $0\leq i<W$. The least positive representative of the sum of the two physical indices modulo $p$ must be at most $2W-3$. This follows since the sums of two distinct indices range from 1 to $2W-3$. The test can skip a modular square-root lookup when that range contains no representative.

There is also a test shared across shifted polynomials with the same $m$. From $(mx+B)^2=D+AF(x)$, the two roots are $(-B\pm r)/m$, where $r^2=D\pmod p$. Writing $h=2r/m\bmod p$ with $0\leq h<p$, a pair in the interval requires $0<\min(h,p-h)<W$. This condition is independent of $B$ and of the sign of the half. Both conditions are necessary filters. Exact enumeration projects the two roots and tests that they both occur in the interval. Double roots supply no pair. Each measured leading coefficient and $d$ has all its prime divisors below the half-width. The known two-root structure and the use of repeated external primes in MPQS are classical. [Silverman, *The Multiple Polynomial Quadratic Sieve*](https://doi.org/10.1090/S0025-5718-1987-0866119-8) · [Lenstra and Manasse, *Factoring with Two Large Primes*](https://doi.org/10.1090/S0025-5718-1994-1250773-9)

## Exact counts

The cap is 131,071 at both widths. The direct scan caches the square root for each prime per modulus and the modular inverse per slope. The diagnostic sum-first scan delays a square-root lookup until the first admissible sum. The gap scan keeps both direct caches and one distance per slope and prime. All three produced the identical ordered list of prime, half and both physical coordinates. The direct scan also confirmed divisibility by substitution at every hit. An independent direct enumeration inside the unit test covers 80 small polynomial and interval combinations, including both signs, repeated roots and $d=2$. [Scalar source and test](mirror.rs)

| Bits | Width | Halves | Direct / sum-first square-root calls | Direct / sum-first inverses | Direct / sum-first / gap projected prime–half pairs | Matched pairs | All repeated occurrences |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 80 | 6,000 | 75 | 91,744 / 77,473 | 45,848 / 91,744 | 429,371 / 126,556 / 126,634 | 22,560 | 126,523 |
| 120 | 30,000 | 392 | 72,048 / 72,048 | 72,066 / 108,081 | 1,766,142 / 1,354,478 / 1,356,332 | 419,887 | 1,572,666 |

An occurrence is a coordinate and a dividing prime in the band $W<p\leq 131071$. The last column counts occurrences whose prime hit at least twice anywhere in that modulus's archived trajectory. Two times the matched-pair count gives the numerator of the coverage fraction. Occurrences can arise at even prime valuations. A parity dependency additionally requires suitable rows with all their columns cancelling.

## Scalar time and space

The timing implementation constructs the splitting-prime list for each modulus and caches the inverse and normalized root shift per slope. Its sum test uses an already projected center, after splitting-prime detection. The gap policy omits inadmissible entries when building the slope list. All four arms start with identical prime and trajectory inputs, build and release their modulus-specific tables inside the timer and hash the same ordered coordinate pairs. The table gives means of per-input median wall times in eight rotated rounds, after one warmup. Input preparation and the common prime list are outside timing. Machine-wide idle time was unmeasured. The capacity figures describe the vectors of splitting primes and slope entries. [Timing kernel](mirror_time.rs) · [All 512 timed results](mirror-times.tsv) · [Paired input bootstrap](mirror_summary.py)

| Bits | Direct, µs | Gap, µs | Sum, µs | Both, µs | Direct / gap, paired 95% | Median vector capacity direct / gap |
|---:|---:|---:|---:|---:|---:|---:|
| 80 | 2,112.635 | 1,806.333 | 2,189.289 | 1,823.893 | 1.170 (1.140–1.196) | 160 / 88 KiB |
| 120 | 4,260.422 | 3,758.091 | 4,713.125 | 4,032.169 | 1.134 (1.121–1.145) | 256 / 160 KiB |

Each timing covers the whole archived prefix even if a sufficient dependency might become available earlier. The experiment charges neither polynomial construction nor full matrix and factor recovery. These data quantify the value of the distance test for the specified local-pair output.

## Reproduction

Run from this directory. The published measurements used arm64 and rustc 1.100.1 with one thread, generic CPU targeting and both LLVM auto-vectorizers disabled.

~~~sh
rustc --edition=2021 -C opt-level=3 -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp --test mirror.rs -o /tmp/mirror-check
/tmp/mirror-check
rustc --edition=2021 -C opt-level=3 -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp mirror.rs -o /tmp/mirror-interval
/tmp/mirror-interval 131071 < ../../tifa104/square_tail-halves.tsv | cmp - mirror-counts.tsv
/tmp/mirror-interval 131071 --time < ../../tifa104/square_tail-halves.tsv > /tmp/mirror-times.tsv
python3 mirror_summary.py /tmp/mirror-times.tsv
~~~
