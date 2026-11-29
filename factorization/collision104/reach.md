# Which modular collisions can actually split an input?

Across 462 ordinary synthetic 72–104-bit semiprimes, the nine-pair base-2 search with 2,048 positions per pair can split exactly **one**. It already has an integer-square solution. Even granting an exact answer for free on this input and paying only the recorded direct MPQS time on every miss gives **1.00075×**. A separate bound applies across the population of 104-bit products of independently sampled 52-bit primes. The probability that the same search has any local modular collision is at most **1.5592%**, including primes where 2 has small multiplicative order. [Exact census](../results/collision104-reach-summary.tsv) · [Population bound](reach_population.md)

## Local orders and saturation

Set N=pq, where p<q are distinct odd primes. For an ordered pair (a,b), let M=⌈2√(abN)⌉. The stage seeks a common prime factor of N and 2^(aN+b−M)−2^j. Harvey uses the underlying exponent congruence in his deterministic factorization algorithm. Checking this particular finite rectangle in base 2 does not inherit the complexity guarantee of the full algorithm. [Harvey’s algorithm](https://doi.org/10.1090/mcom/3658) · [Harvey and Hittmeir’s subsequent algorithm](https://doi.org/10.1090/mcom/3708)

Write u and v for the respective orders of 2 modulo p and q. The collision indices modulo p are exactly j ≡ aq+bp−M (mod u), since aN+b−aq−bp=(p−1)(aq−b). Modulo q they are j ≡ ap+bq−M (mod v). Let x and y be the two least nonnegative residues. When x and y differ, the first proper gcd occurs at min(x,y). If x=y, the first collision has gcd N. When u≠v, the next collision, at x+min(u,v), then has a proper gcd. If x=y and u=v, all modular collisions have gcd N.

A saturated single-term gcd can still recover a factor. The code tests whether (M+j)²−4abN is a square and extracts a gcd of a resulting integer factor of abN. In this study p and q exceed ab. A proper square split therefore has M+j=rp+sq for positive r,s with rs=ab. The two primes must fall on opposite sides of the factorization of abN. Checking these finite sums among simultaneous collisions, together with the first proper-gcd index, gives the exact first accepted j. Checking factors on all stored nodes of a saturated product, down to single terms as necessary, preserves this reach. The oracle checks every one of the 3,300 native method/input decisions, including 66 localized witnesses. [Oracle and direct small-modulus test](reach.py) · [Tested native stage](stage.c)

The order witnesses cover 1,320 distinct input prime labels. The stored recursive certificate contains 4,788 primes including all auxiliary divisors. For each odd t it supplies the factorization of t−1 and a witness of order t−1 modulo t. Induction from 2 and Lagrange's theorem establish primality. Each claimed order d of 2 is independently verified by checking 2^d=1 and 2^(d/ℓ)≠1 modulo t for every prime ℓ dividing d. PARI supplies factorizations for generating the certificate. The verifier requires only Python's integer arithmetic. [Complete recursive certificates](../results/collision104-reach-orders.tsv)

## Opportunity and complete time

| Oriented pairs | Positions per pair | Ordinary splits / 462 | Splits outside all integer-square windows | Speed if all hits cost zero |
|---:|---:|---:|---:|---:|
| 9 | 2,048 | 1 | 0 | 1.00075× |
| 43 | 65,536 | 5 | 0 | 1.00404× |
| 43 | 16,777,216 | 59 | 0 | 1.05756× |
| 647 | 65,536 | 21 | 0 | 1.01730× |
| 647 | 16,777,216 | 184 | 3 | 1.21838× |

The first nine pairs are sorted by (ab,a,b), with a,b≤8 and gcd(a,b)=1. There are 43 such ordered pairs, and 647 when the coefficient bound rises to 32. The final column is a finite-sample ceiling with the original measured classical-scored MPQS time on every miss. With all 647 orientations even this free-search model requires at least 42,114,977,949 positions per pair for 10×, or 84,417,943,840 for 20×. These thresholds are weighted quantiles of the exact earliest hits. They grant every orientation at zero cost. Priming the base by raising it to lcm(1,…,256) lowers each local order d to d/gcd(d,lcm(1,…,256)); with nine pairs at 2,048 positions this increases coverage from one to eight and gives a free-stage ceiling of 1.00559×. [Per-input minima](../results/collision104-reach-inputs.tsv) · [All schedules and time-weighted quantiles](../results/collision104-reach-summary.tsv)

On the fresh corpus, nine pairs and 2,048 positions split zero of 132 ordinary pairs and zero of 66 spread pairs. They split all 132 products with deliberately constructed quadratic-irrational factor ratios, each outside every integer-square window of this portfolio. These successes already occur in the model which replaces both base-2 orders by the full group orders p−1 and q−1. The special construction sets aq+bp−M close to an integer multiple of p−1. [Fresh certified inputs](../results/collision104-inputs.tsv) · [Benchmark protocol](bench_protocol.md)

## An exact arithmetic comparator for the constructed ratios

For a full-order wrap t at a label p, the target obeys M+j=(b−t)p+aN/p+t. Hence (b−t)p²−(M+j−t)p+aN=0. For a=b=1 and t=2 the equation simplifies to q−p=M+j−2. If d=M+j−2, the identity d²+4N=(p+q)² permits an input-only search using exact integer square roots. For an odd input, d≡N−1 (mod 4). The implemented progression for z=d/2 sieves z²+N modulo 128, 3, 5, 7, 11, 13 and 17 with reusable 64-position bit masks. When s²=z²+N, the factors are s−z and s+z. The initialization costs 7,372 bytes of shared tables and state on the measured build. [Difference search](form.c) · [Independent complete enumeration and boundary checks](form_check.c) · [Optimized and sanitizer ledger](../results/collision104-reach-form-check.txt)

On the 66 smaller-offset products the specialized sieve took 7.932 µs for complete factorization at 128 positions, compared with 9.388 µs for a full 128-term modular product on one pair. On the 66 larger-offset products at 2,048 positions the respective figures were 8.002 and 19.743 µs. Direct trial division of the analytically predicted p interval gave 7.941 and 8.304 µs. All solvers receive only N and the same public choice of family. [Complete benchmark results](../results/collision104-bench-summary.tsv)

## Reproduction

From this directory, run the following commands. The order certificate is already stored. The optional generation step needs gp with its dynamic libraries configured.

```sh
python3 -B reach.py check
python3 -B reach.py audit
python3 -B reach.py inspect
python3 -B reach.py summary
python3 -B reach.py certify --gp "$PARI_PREFIX/bin/gp" > /tmp/collision-orders.tsv
cc -std=c11 -O3 -Wall -Wextra -Werror form.c form_check.c -lm -o /tmp/collision-form-check
/tmp/collision-form-check ../results/collision104-inputs.tsv
cc -std=c11 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all form.c form_check.c -lm -o /tmp/collision-form-san
/tmp/collision-form-san ../results/collision104-inputs.tsv
```
