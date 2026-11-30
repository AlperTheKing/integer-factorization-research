# Certified point orders on the two Montgomery twists

On 66 public products of two primes we computed the actual orders at both prime factors for 4,488 curve/start combinations. The 4,092 integer cases use $A=5$, $x=2,\ldots,31$ and $A=9$, $x=2$. The other 396 cases use $A=5$ and $x=-24/5,-3,-2$. The known factors enter only into this diagnostic. [Public input manifest](../results/adic104-bench-inputs.tsv) · [Integer starts](local_orders.tsv) · [Rational starts](local_rational.tsv)

For $f(x)=x(x^2+Ax+1)$ and $B=f(x)\ne0$, the point $(x,1)$ lies on $By^2=f(x)$. Over the prime field, $X=Bx$ and $Y=B^2y$ transform this equation to $Y^2=X^3+ABX^2+B^2X$. All choices of $B$ in one nonzero square class give isomorphic curves. We counted both groups with PARI, once using $B=1$ and once using a nonsquare, and checked their cardinalities sum to $2(p+1)$. The Hasse bound was checked on every pair. All 4,488 selected public points have nonzero $f(x)$. [Local point generator](local_orders.py) · [PARI elliptic curve documentation](https://pari.math.u-bordeaux.fr/dochtml/html/Elliptic_curves.html)

For every reported point order $o$, an independent integer Montgomery ladder verifies $[o]P=O$ and $[o/\ell]P\ne O$ for each prime divisor $\ell$ of $o$. A second table gives the finite abelian group $\mathbb Z/n_1\mathbb Z\times\mathbb Z/n_2\mathbb Z$ for every prime, both choices of $A$, and both twists. Each $n_1$ divides $n_2$ and $p-1$. Each product $n_1n_2$ agrees with the counted cardinality and each observed point order divides $n_2$. Of the 528 groups, 267 are cyclic. [Group invariants](local_groups.tsv) · [PARI group calculation](local_groups.py)

For $B_1=64,128$, write $M=\mathrm{lcm}(1,\ldots,B_1)$, and $s=o/\gcd(o,M)$. The point $[M]P$ has order $s$. For $2\le i\le51$ and $j\in\{1,7,11,13\}$, the two projective $x$ coordinates of $[30iM]P$ and $[jM]P$ coincide exactly when $s$ divides $30i-j$ or $30i+j$. We tested every determinant on both schedules, yielding 1,795,200 independent comparisons with the divisibility prediction. The ledgers give the count of vanishing determinants, four flags for zero $X$ or $Z$ after $[M]$ and $[30M]$, and the Montgomery $x$ of $[o/2]P$ for even $o$. These are prime-local events. The complete composite-modulus service has its own gcd, denominator and batch rules.

## Suyama ECM parameters

For the nine fixed choices $\sigma=6,7,8,9,10,11,12,13,9/4$, let $u=\sigma^2-5$, $v=4\sigma$, $x=(u/v)^3$ and

$$A=\frac{(v-u)^3(3u+v)}{4u^3v}-2.$$

These are the Suyama Montgomery coefficients and starting point described by the GMP-ECM authors. The prescribed point lies on the twist $B=f_A(x)$ as above. PARI's rational `ellorder` certifies infinite order for all nine starts. Each rational-rank certificate also exhibits a good prime where the independently verified reduction has order greater than 12. Reduction takes a torsion point to a torsion point of dividing order, while Mazur's theorem bounds rational torsion point orders by 12. Thus the prescribed twists all have positive rank over $\mathbb Q$. [GMP-ECM authors' paper](https://members.loria.fr/PZimmermann/papers/ecm-submitted.pdf) · [Zimmermann's Suyama formulas](https://members.loria.fr/PZimmermann/talks/ecm.pdf) · [Mazur, Theorem 8](https://www.numdam.org/item/PMIHES_1977__47__33_0.pdf) · [Nine rank certificates](suyama_rational.tsv)

The nine prescribed starts give 1,188 good reductions over the 132 public prime factors and 2,376 group structures across both local twists. Every prescribed twist cardinality is divisible by 12. Within each prime, all nine $A$ values and all nine $j=256(A^2-3)^3/(A^2-4)$ values are distinct. The $j$ values also differ from the two fixed comparator curves. For every starting point, exact products and primality tests establish its order factorization. Independent Montgomery multiplications verify its exact order and every tested endpoint, including 475,200 second-stage determinant comparisons. At the prescribed starts, the determinant grid had zero local hits with $B_1=64$ and three with $B_1=128$. These counts describe those determinants alone. [Both local groups](suyama_groups.tsv) · [Prescribed orders and residuals](suyama_orders.tsv)

The group ledger labels curves by a stable string such as `s11` or `s9/4` and also records the actual $A\bmod p$, $j\bmod p$, status and parameter used. All public rows used their requested parameter. The generator can represent bad denominators, singular curves, zero starting-point twist coefficients or duplicate curves by recording a fallback parameter selected in order from 14. As an arithmetic fixture, $p=31,\sigma=6$ makes $u=0$ and the original denominator vanish. At $\sigma=14$ the two twist cardinalities are 24 and 40 by direct enumeration, agreeing with PARI. [Suyama generator](suyama_local.py)

## Free choice among the nine prescribed starts

For each of the 66 semiprimes, allow a selector to see which of the nine prescribed starts will split it. Charge zero for selection and ECM, then charge the input's historical classical MPQS median on each miss. Those medians sum to 15,250,289.5 ns over the panel. We checked every one of the 2,376 attempts by computing gcds over the semiprime and compared the result against the order-divisibility test at its two prime factors. No attempt hit both primes. The baby and giant indices stay fixed across the four bounds. [Pooling and gcd check](suyama_pool.py) · [Historical fallback medians](coverage_policies.tsv)

| $B_1$ | Inputs split / 66 | Successful starts / 594 | Fallback time on misses (ns) | Zero-cost speed ceiling |
|---:|---:|---:|---:|---:|
| 64 | 0 | 0 | 15,250,289.5 | 1.0000× |
| 128 | 3 | 3 | 14,977,893.5 | 1.0182× |
| 256 | 5 | 5 | 14,842,289 | 1.0275× |
| 512 | 11 | 14 | 14,078,268.5 | 1.0833× |

## Reproduce

Supply a PARI shared library and the public manifest. PARI's reported finite-field orders are cross-checked using Python integer arithmetic.

```sh
cd factorization/twist104
python3 -B local_orders.py "$LIBPARI" ../results/adic104-bench-inputs.tsv "$OUT/local_orders.tsv" "$OUT/local_rational.tsv"
python3 -B local_groups.py "$LIBPARI" ../results/adic104-bench-inputs.tsv > "$OUT/local_groups.tsv"
python3 -B suyama_local.py "$LIBPARI" ../results/adic104-bench-inputs.tsv "$OUT"
python3 -B suyama_pool.py
```
