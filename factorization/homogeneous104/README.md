# Searching primitive rational points with one MPQS factor base

We tested whether sharing a factor base and its modular roots across several denominators yields the first useful congruence of squares earlier. On 66 balanced semiprimes of 72–104 bits, four native polynomials with denominators 1 through 16 produced a factor on 15 inputs when every integer cofactor was factored in advance. Continuing the ordinary single-denominator sieve for the same number of positions produced a factor on 25. The two schedules used the same admission rule for this comparison. [Factor and position records](../results/homogeneous104-replay-summary.tsv)

For a native MPQS polynomial take $D=kN$, $A>0$ and $C=(B^2-D)/A$. Define $Y=Au+Bv$ and $Q=Au^2+2Buv+Cv^2$. The identity $Y^2-Dv^2=AQ$ supplies the square congruence. Each ordinary modular root of the affine polynomial scales by $v$ at primes coprime to $v$. We keep primitive coordinates to exclude scalar multiples. The recorded sieve uses the ordinary interval at $v=1$ and the two narrow root intervals at higher denominators. MPQS and primitive-coordinate sieving have established antecedents. The experiment concerns these choices of intervals, order and shared arithmetic. [Geometry and exceptional primes](geometry.md) · [Silverman, The multiple polynomial quadratic sieve](https://doi.org/10.1090/S0025-5718-1987-0866119-8) · [Pollard, The lattice sieve](https://doi.org/10.1007/BFb0091538)

### Complete factorization

On a separate panel of 132 balanced 72–104-bit semiprimes, using denominators 2 through 4 for the first polynomial took 248.883 µs per complete factorization. Extending the ordinary integer interval by the same nominal number of positions took 250.606 µs. Continuing the unextended online collector took 241.852 µs. Increasing the denominator bound to 16 for the first four polynomials raised the time to 373.653 µs. The ordinary direct classical and stock builds took 269.488 and 282.833 µs respectively. Each of the 19,008 timed calls returned the correct factors. The additional denominators reduced the number of native polynomials processed, but checking their relations consumed that saving. [Complete measurements and reproduction](service.md) · [Timings, uncertainty and workspace](service_summary.tsv)

### Visiting the smallest norms first

For a cutoff $T ≥ 0$, the condition $|Q| ≤ T$ is equivalent to

```text
max(0, D v² − A T) ≤ (A u + B v)² ≤ D v² + A T .
```

Taking the ceiling of the square root on the left and the floor on the right gives at most two integer intervals in $Y$. Intersecting the corresponding intervals in $u$ with the recorded bands counts all positions below the cutoff. Ties are ordered by polynomial, denominator and coordinate. This gives the exact position of a prospective hit without sorting the containing rectangle. All allocated positions count toward the rank, including nonprimitive positions. No label or factor information enters the priority.

The table reports complete-prefix results on the same 66 inputs. Every position's prime factors were available to the offline dependency solver. Position totals cover exactly the inputs solved by the bounded homogeneous schedule.

| Largest denominator | Homogeneous hits | Native hits within equal per-input caps | Band order, positions on hits | Smallest norms first, positions on hits | Native continuation, positions on those inputs |
|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 0 | — | — | — |
| 4 | 5 | 19 | 115,738 | 115,516 | 82,681 |
| 16 | 15 | 25 | 487,261 | 460,787 | 302,006 |

The norm priority improved on band order for 12 of the 15 successful inputs at $v ≤ 16$. Ordinary native continuation reached a factor earlier on each of the 15. On the other 51 the true stopping point exceeds the allocated cap. Even allowing success immediately after each miss, the native stopping count divided by the candidate count is at most 3.124 on every one of these 66 inputs for this order and depth. This position bound applies to the four chosen polynomials on this panel and grants the solver the full factorization of every primitive norm. [Per-input norm ranks](../results/homogeneous104-norm-order.tsv) · [Native primary controls](../results/allrelations104-unrestricted.tsv) · [Replication controls](../results/allrelations104-unrestricted-replication.tsv)

A second solver independently checked all 66 decisions at the largest denominator bound by enumerating and ranking the physical sites directly. It recovered all 15 exact stopping positions. [Independent certificate](../results/homogeneous104-replay-norm-crt.tsv) · [Band-order comparison and verification](replay.md)

To reproduce the norm order, first generate the two public streams using the [geometry check](geometry.md), then run the following command.

```sh
python3 -B factorization/homogeneous104/norm_order.py \
  /tmp/asal-homogeneous104/105211.txt /tmp/asal-homogeneous104/105223.txt \
  --manifest factorization/results/adic104-bench-inputs.tsv \
  --native factorization/results/allrelations104-unrestricted.tsv \
           factorization/results/allrelations104-unrestricted-replication.tsv \
  --output /tmp/homogeneous-norm-order.tsv
```
