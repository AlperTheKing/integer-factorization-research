# Collisions among intermediate Montgomery ladder points

Testing the intermediate points in a binary Montgomery ladder can split an integer missed by the usual endpoint and second-stage tests. A 29-bit example below exhibits this effect. On 66 public balanced 72–104-bit semiprimes and nine Suyama curves per input, all intermediate-point hits were already found by the existing tests on the same curve. [Counts by first-stage bound](summary.tsv) · [Certified local point orders](../twist104/suyama_orders.tsv)

## When a pair yields a factor

Let $N=pq$ with distinct odd primes of good reduction and let $P$ denote a point on the local curve or its quadratic twist at each prime. For each retained index $i$, the ladder supplies a projective coordinate $(X_i:Z_i)$ for $[i]P$. Include infinity as $(1:0)$. Suppose each representation has at least one nonzero coordinate at each prime. For the local order $o$, the determinant $X_i Z_j-X_j Z_i$ vanishes precisely when $i\equiv j$ or $i\equiv -j\pmod o$. Indeed, the x-coordinate identifies exactly the two points $Q,-Q$, including their coincidence at two-torsion and at infinity. Thus a pair yields a proper gcd if and only if exactly one of the two local partitions of the index set identifies that pair. Comparing the two partitions decides whether any such pair exists.

With known local orders, a map from the smaller of $i\bmod o$ and $-i\bmod o$ to its first input position labels each partition in one pass. The first disagreement supplies a distinguishing pair. This linear scan is an offline diagnostic. It uses the prime factors' local orders. An online implementation testing every pair explicitly pays for the cross-products and their gcds or batched products. Differential scalar multiplication and second-stage comparisons of x-coordinates have an established literature. [Montgomery, *Speeding the Pollard and Elliptic Curve Methods of Factorization*](https://doi.org/10.1090/S0025-5718-1987-0866113-7) · [Brent, Kruppa and Zimmermann, *FFT extension for algebraic-group factorization algorithms*](https://maths-people.anu.edu.au/~brent/pd/rpb264.pdf)

## A constructive example

Use Suyama parameter 6 and $M=\operatorname{lcm}(1,\ldots,64)$. For $N=404{,}773{,}261=20{,}149\cdot20{,}089$, both curves have 20,028 points. The respective point orders are 3,338 and 5,007. Stage one leaves order 1,669 on both sides. The ordinary continuation with babies 1, 7, 11, 13 and giants $30i$, $2\leq i\leq51$, returns a miss. Both 2 and 125,177 occur as actual intermediate ladder indices. The second index is congruent to 2 modulo 5,007 and is incongruent to both signs of 2 modulo 3,338. Their projective coordinates modulo $N$ are $(236105483:338428097)$ and $(136496820:170295586)$. The cross-product has residue 363,209,120 and reveals the factor 20,089. The code verifies both group sizes by counting points, certifies the point orders and repeats the gcd from the composite input. [Arithmetic verification](reach.py)

## Coverage on the public semiprimes

Each first-stage scalar is $M=\operatorname{lcm}(1,\ldots,B_1)$. Start with 0, 1 and 2 and retain both registers after each bit, discarding duplicate integer indices. Each curve uses the same 200 second-stage baby–giant comparisons plus the endpoint and normalization tests from the archived service. Bounds 256 and 512 use the same continuation with larger scalars. The table counts distinct inputs reached by at least one of the nine starts. [Control implementation](../twist104/coverage.py) · [Nine-start baseline](../twist104/suyama_pool.py)

| $B_1$ | Stored points | Distinct pairs | Raw X/Z bytes | Ladder hits / 66 | Ordinary hits / 66 | Additional hits |
|---:|---:|---:|---:|---:|---:|---:|
| 64 | 181 | 16,290 | 5,792 | 0 | 0 | 0 |
| 128 | 368 | 67,528 | 11,776 | 0 | 3 | 0 |
| 256 | 727 | 263,901 | 23,264 | 2 | 5 | 0 |
| 512 | 1,487 | 1,104,841 | 47,584 | 4 | 11 | 0 |

Raw storage assumes two 128-bit words per point and excludes temporaries. The ordinary continuation tests 200 baby–giant pairs per curve. On the first start alone, $\sigma=6$, the ladder yielded zero hits at each bound and the ordinary method yielded 0, 1, 1 and 1. All 3,282,444 prime-local coordinates from the 2,376 curve-and-bound runs were valid. Their actual field-coordinate equality partitions agreed with the signed-order partitions throughout. At $B_1=512$, granting free complete answers on every input reached by any of the nine curves would yield at most 1.083250× the direct MPQS throughput on this panel when misses pay their measured MPQS cost. The study measured coverage and reused the archived MPQS timings. [Measured reference costs](../twist104/coverage_policies.tsv)

From this directory, use `python3 -B reach.py --witness` to reproduce the small example. Use `python3 -B reach.py --validate` to reproduce the public summary and validate every local coordinate, or add `--cases` to print the individual recovered factors, indices and cross-determinants.
