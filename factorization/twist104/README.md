# Choosing a curve and its quadratic twist from the input

Let $f(x)=x(x^2+5x+1)$. Over a good odd prime $p$, the quadratic character of $f(x)$ determines which of the two quadratic twists contains a point with coordinate $x$, provided $f(x)$ is a unit. The Montgomery ladder uses the same arithmetic on their shared x-coordinate line. The order of the resulting point controls the opportunity to extract a factor. Both curve arithmetic and choosing ECM curves for favorable group orders are established techniques. [Montgomery curves and their arithmetic](https://arxiv.org/abs/1703.01863) · [Barbulescu et al., Finding ECM-friendly curves](https://arxiv.org/abs/1202.4285)

## A two-start rule depending only on the residue of the input

With base point $x=2$, we have $f(2)=30$. The ratios $f(x)/30$ at $-24/5,-3,-2$ are respectively $-4/625,1/2,1/3$. Their square classes are therefore $-1,2,3$. For a prime coprime to 210 the base point and the first two alternatives reach both twists exactly when the prime is outside the class 1 modulo 8. Using all three alternatives reaches both exactly when the prime is outside the class 1 modulo 24. This follows from the supplementary laws of quadratic reciprocity for $-1,2$ and the character of 3 modulo 12.

For an input $N=pq$ with distinct good odd primes, first use $x=2$. Then use the first of those three alternatives whose associated Jacobi character at $N$ is negative. Use $-24/5$ if they are all positive. For every eligible $N$ outside the class 1 modulo 24, this costs a residue lookup and guarantees that the second point changes twists at exactly one of the two unknown primes. If $N$ is 1 modulo 24, this fixed set of characters cannot distinguish the two primes, since all three have the same sign at both.

Each starting point has infinite order on its rational twist. Write $b y^2=f(x)$ with $b=30,-30,15,10$ for the four starts in order. Set $X=bx,Y=b^2y$ to get $Y^2=X^3+5bX^2+b^2X$. Then $U=9X+15b,V=27Y$ gives an integral short Weierstrass model. The doubled coordinates $U(2P)$ for starts 1, 2 and 4 are $1881/4$, $2725209/16$ and $681/4$. For start 3, $U(4P)=24215049/107584$. Rational torsion would make these coordinates integral by Lutz–Nagell. This rules out small rational torsion as an explanation for the observed behavior. [Arithmetic verification](fixed_starts.py) · [Milne, Elliptic Curves, Lutz–Nagell theorem](https://www.jmilne.org/math/Books/EC2.pdf)

Of 66 independently generated balanced 72–104-bit semiprimes, the residue rule changed twist at exactly one factor on 62, at both on three, and at neither on one. The four fixed starts collectively visited both twists at both factors on 51 inputs and at one factor on the other 15. At $B_1=128$ both policies split the same one input. At $B_1=64$ neither split an input. The successful second-stage test had residual point order 359, equal to $30\times12-1$. [Residues and split counts](fixed_starts.tsv) · [Point choices, witnesses and fallback weighting](coverage_summary.tsv)

## Counting the opportunity at every possible starting coordinate

The stage first forms $Q=[M]P$ for $M=\operatorname{lcm}(1,\ldots,B_1)$. Its baby indices are 1, 7, 11 and 13. Its giant indices are $30i$ for $2\le i\le51$. Over a good prime, two finite coordinates coincide precisely when their points are equal up to sign. Infinity at a normalized endpoint is also an opportunity. The extra tests for $Q$ or $[30]Q$ equal to $(0,0)$ are covered because they imply respectively $[30]Q=O$ or $[60]Q=O$. Consequently every local opportunity is represented exactly by an order of $Q$ dividing one of 1, 30, a baby index, a giant index, or a giant index plus or minus a baby index. This gives 629 distinct positive orders. Simultaneous local events can still yield a trivial gcd over the composite.

For a twist group with invariant factors $n_1\mid n_2$, the image of multiplication by $M$ has invariants $h_i=n_i/\gcd(n_i,M)$; each image point has $K=\gcd(n_1,M)\gcd(n_2,M)$ preimages. Exactly $\gcd(t,h_1)\gcd(t,h_2)$ image points have order dividing $t$. Subtracting counts at proper divisors gives the number of image points of each eligible order. Multiply the sum by $K$, then subtract the rational two-torsion including infinity. Among the remaining points, each finite coordinate occurs exactly twice. Summing both twists gives the uniform distribution on coordinates with nonzero cubic value. The computation cross-checks exhaustive enumeration on 780 small group and exponent combinations. [Counting code](random_starts.py) · [Local group invariants](local_groups.tsv)

For each recorded input, grant a choice of curve and grant an independent choice of its more favorable twist at each prime, even though the algorithm cannot see those primes. Once the signs are chosen, draw the point uniformly within those signs, independently at both primes and on successive attempts. If the best attainable local-event probability for one attempt is $s_i$, the probability of still requiring the ordinary sieve after $k$ attempts is at least $(1-s_i)^k$. Weight these misses by the measured direct MPQS time on the same input. Giving all attempts, decisions and successful factorizations zero time yields an upper bound on the speed ratio of expected complete times under this sampling model. The model covers uniform unit coordinates and the specified checkpoint schedule. Prescribed nonuniform rational starting points have separate direct tests. Thresholds use outward-rounded arithmetic. [Inputs and primary costs](../results/allrelations104-prefix-raw.tsv) · [Replication costs](../results/allrelations104-prefix-replication-raw.tsv)

Across two generic curves and nine Suyama curves, the most favorable per-input curve and local twist choices gave the following ceilings on the 66 inputs. The last column gives a *necessary* number of free independent trials for the model's speed ceiling to reach 10×. Additional trials would still have to be computed and their gcds tested in an implementation. [All policies and counts](random_starts.tsv) · [Suyama curves and rational-point checks](local.md)

| First-stage bound | One free trial | Four free trials | Minimum free trials for 10× |
|---:|---:|---:|---:|
| 64 | 1.001× | 1.003× | 32,953,833 |
| 128 | 1.043× | 1.051× | 6,232,565 |
| 256 | 1.075× | 1.080× | 6,116,494 |
| 512 | 1.178× | 1.179× | 1,506,576 |

The prescribed rational starting points gave a separate check. Across the nine Suyama curves, at least one start actually recovered a proper divisor on 0, 3, 5 and 11 of 66 inputs at bounds 64, 128, 256 and 512. Even free selection of a successful prescribed start at bound 512, followed by the measured classical sieve on all misses, would give at most 1.084× on this panel. [Actual composite gcds](suyama_pool.py)

## Complete single-thread measurements

On a disjoint panel of 132 balanced products, direct classical MPQS averaged 231.721 µs per complete factorization. The two-start residue policy followed by the same MPQS took 263.635 µs at bound 64 and 274.367 µs at 128. The two-curve upstream Edwards control split two inputs early and averaged 256.457 µs. All 103,488 complete calls produced the certified prime factors. These are scalar C measurements on one host. [Times, memory and reproduction](service.md) · [Finite coverage and independent checks](coverage.md)

After generating the local group tables, reproduce the counts with the following commands from the repository root.

```sh
cd factorization/twist104
python3 -B random_starts.py local_groups.tsv ../results/adic104-bench-inputs.tsv \
  ../results/allrelations104-prefix-raw.tsv ../results/allrelations104-prefix-replication-raw.tsv \
  --additional-groups suyama_groups.tsv --events coverage_candidates.tsv --bounds 64 128 256 512
```
