# Complete two-large-prime factoring from one or several polynomials

On 40 new 80-bit balanced semiprimes, a multipolynomial Rust probe recovered both factors of 21 inputs before exhausting its budget. A monic probe with the same factor base, outside-prime policy and coordinate budget split none. The multipolynomial service took **588.68 µs per input** including completion of the remaining cases by the existing library. The existing library alone took **85.99 µs** and stock TIFA **96.12 µs**. The probes generated all coefficients, roots, relations, dependencies and factors from the input number. [Input manifest](monic_twoside-inputs.tsv) · [Paired observations](monic_twoside-cases.tsv.gz)

| Service, balanced hint and one thread | Earlier 40 inputs, µs | Fresh 40 inputs, µs | Splits by probe, earlier / fresh |
|---|---:|---:|---:|
| Stock TIFA 0.5.2 | 95.16 | 96.12 | — |
| Retained TIFA-based library | 87.09 | 85.99 | — |
| Monic polynomial, then retained library | 544.39 | 527.80 | 2 / 0 |
| Square leading coefficients, then retained library | 585.09 | 588.68 | 23 / 21 |

The earlier 40 inputs were also used in the TIFA trajectory study. This is a separate relation source. The earlier 38/40 result used TIFA's polynomials, multiplier and base, under a different budget. In the experiment above, the two Rust probes share all of those choices apart from the polynomial family and its associated projections. Trials of three monic and five multipolynomial inputs from the earlier panel preceded freezing the final executables. The 40 new inputs were generated after the freeze. [Earlier trajectories](square_tail.md) · [Frozen settings](monic_twoside-freeze.json)

## Construction

For an odd 80-bit input choose the unique odd integer $k$ between 1 and 7 with $kN=1\pmod 8$. The monic source visits odd integers on alternating sides of $\sqrt{kN}$. For the second source choose a prime $a=3\pmod 4$ for which $kN$ is a nonzero square. Lift a square root modulo $a$ to a root modulo $a^2$, and take an odd representative $b$ close to zero. Then
$$
u=b+2a^2j,\qquad F(j)=\frac{u^2-kN}{4a^2}=a^2j^2+bj+\frac{b^2-kN}{4a^2}.
$$
The monic source fits the same identity with $a=1$ and $b$ the first odd integer strictly above the square root. For $a>1$, equating the approximate magnitudes at the middle and endpoint of a symmetric interval of radius $W$ gives $a^4\approx kN/(2W^2)$. Starting at an odd candidate within two integers of this real target, the solver takes successive eligible primes. It uses $W=6{,}144$ and at most six polynomials. Both probes process blocks of 1,536 positions and paint at most 48 blocks, or 73,728 positions per input. Square leading coefficients and two-large-prime relations are established quadratic-sieve techniques. [Silverman's multiple-polynomial quadratic sieve](https://doi.org/10.1090/S0025-5718-1987-0866119-8) · [Lenstra and Manasse](https://doi.org/10.1090/S0025-5718-1994-1250773-9) · [Earlier single-cofactor square-root intervals](../cfrac104/norm-protocol.md)

The scalar sieve divides out all primes up to 16,384 at their polynomial roots. The base contains 2 and the first 96 eligible odd primes. A row qualifies if every prime divisor of $|F|$ was removed and at most two outside primes have odd exponent. The two outside indices define an edge with a sentinel vertex for a missing index. Forest paths combine labels by XOR. Closing an edge gives a cycle whose outside valuations are even; elimination on the remaining native parity bits includes the sign. A dependency therefore gives a positive square $Y^2=\prod F(j)$. Setting $X=\prod |u|$ gives $X^2\equiv(Y\prod 2a)^2\pmod N$. At each dependency the driver checks the positive integer square exactly, checks the modular identity, and tries the gcd. A proper factor and its cofactor must both pass the same primality checks as in the control. These polynomial families and the online graph are a practical experiment, with no claim of an asymptotically improved factoring algorithm. [Scalar Rust solver](monic_twoside.rs) · [Exact GMP extraction](monic_twoside_bridge.c)

## Verification and costs

All 2,560 timed calls returned the two certified factors, with no external FLINT recovery. The retained TIFA library handled the unsuccessful probes inside the timed call. For the 160 independent diagnostic runs, a separate checker reconstructed all **64,099 qualifying rows**, including outside-prime identities and every valuation parity, then recomputed all **86 dependencies** with ordinary Gaussian elimination and signed integer square roots. It recovered the same first productive row in every stream. For the first input in each panel and family it also classified **294,912 coordinates** by direct gcd with the product of the small primes and exact division, reproducing the complete eligible sets. [Verification ledger](monic_twoside-verification.tsv) · [Independent checker](monic_twoside_check.py)

The outputs report means of per-input medians over eight sequential, position-balanced arm orders on one Apple M5 Max. The table of paired ratios uses 4,000 input resamples per panel. In the raw observations the control prefix status is encoded as −1 per call because no prefix is present. Constants for input-independent primes and modular arithmetic were generated at build time. Both probes pay for input-specific roots and dynamic storage. Median peak process RSS across four launches on the new panel was 3.53 MiB for stock, 3.57 MiB for retained, 4.27 MiB for monic and 4.32 MiB for multiple. The measured services include GMP and FLINT already linked by the reference harness. [Summary and intervals](monic_twoside-summary.tsv) · [Process peak RSS](monic_twoside-rss.tsv)

Run these commands from this directory with the retained archive, general dependencies and balanced driver from the existing build. Use unused output directories. [Reference build](root_product_study.md) · [Study driver](monic_twoside_study.py)

~~~sh
python3 -B monic_twoside_build.py "$stock" "$archive" "$driver" "$flint" "$gmp" "$mpfr" "$build"
for phase in freeze measure summarize memory; do
  python3 -B monic_twoside_study.py "$phase" "$build" "$stock_service" "$grid" "$pari" "$results" || exit
done
python3 -B monic_twoside_check.py "$build" "$grid" "$results"
~~~
