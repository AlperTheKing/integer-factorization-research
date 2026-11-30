# Which prime divisors can the fixed Lucas grids separate?

On the 384 historical training products, 112 bounded two-base tests together could split 127 products. Their union split 83 of 96 products with a 20-bit prime, 32 of 96 with a 26-bit prime, 12 of 96 with a 32-bit prime, and none of the 96 balanced products. Even a selector told which test would succeed, charged zero for that success and zero for all unsuccessful tests, could reduce the measured general-search time by at most a factor of **1.05322** on this mixture if every miss still uses retained TIFA. These counts use the known prime factors to investigate a fixed catalog. [Per-input witnesses and hit masks](geometry-inputs.tsv) · [All widths and strata](geometry-summary.tsv)

| Allowed tests | Ladders in catalog | Distinct grids | Products split | Extra beyond seven CADO probes | Free successful search ceiling |
|---|---:|---:|---:|---:|---:|
| Eight endpoints, one field | 8 | 0 | 13 | 0 | 1.00147× |
| Eight endpoints, four fields | 8 | 0 | 16 | 0 | 1.00180× |
| Original two-base grid | 2 | 1 | 31 | 0 | 1.00404× |
| Four disjoint pairs, one field | 8 | 4 | 44 | 1 | 1.00729× |
| One pair in each of four fields | 8 | 4 | 53 | 0 | 1.00761× |
| Every pair from eight bases in one field | 8 | 28 | 77 | 2 | 1.01285× |
| Every within-field pair in four fields | 32 | 112 | 127 | 8 | 1.05322× |
| Seven established CADO probes | — | — | 208 | 0 | 1.14313× |
| CADO and all 112 grids | — | — | 216 | 8 | 1.16841× |

The cost of the strongest reference matters. The 127 grid hits account for 9.462 ms of 187.253 ms of aggregate search time because the expensive balanced inputs all survive. For the catalog union $H$ and the recorded per-input median retained-search cost $t_i$, the upper bound on the ratio is $\sum_i t_i/\sum_{i\notin H}t_i$. It applies to ordered subsets of the catalog that complete misses using that same per-input cost. Adding identical nonnegative final A4 validation cost to both full services further reduces the ceiling. A method that changes the search on survivors needs a separate measurement. [Recorded search-only costs](../cofactor_strategy/follow-train-calls.tsv.gz) · [Measured CADO outcomes](../cofactor_strategy/study-training.tsv.gz)

## Exact signatures

For each field parameter $D$ in $(-1,-2,-3,5)$, use the rational norm-one points $u_a=(a+\sqrt D)/(a-\sqrt D)$. Choose the first eight positive even $a\ge2$ for which $|a^2-D|$ introduces a prime absent from $2D$ and the norms already used in that field. This rule depends on small ordinary integers alone. For $D=-1$ it gives $(2,4,6,8,10,12,14,16)$. The two points in each diverse-field pair are respectively $(2,4),(2,6),(2,4),(4,6)$. One-field disjoint pairs are consecutive entries. Set $M=\operatorname{lcm}(1,\ldots,96)$ and grid width $b=12$ throughout. Every measured prime is odd and coprime to every chosen denominator.

For each prime $p$ of a recorded input, the norm-one group is cyclic with order $h_p=p-(D/p)$. Its image under raising to $M$ has order $s_p=h_p/\gcd(h_p,M)$. Raise explicit pairs of field coordinates to $M\bmod h_p$. Record one bit for each endpoint that is the identity and each pair $(j,k)$ for which the traces of $u_a^{jM}$ and $u_c^{kM}$ are equal. The latter condition is equivalent to equality up to inversion, using either coordinate of the split group or the field identity in the inert group. For the squarefree input $N=pq$, a proper gcd appears exactly when the two prime signatures differ. This includes saturation followed by replay of all individual terms. Consequently the OR of the resulting product-level flags gives the exact coverage of any catalog union with independent gcd checks. The numerical masks use lexicographic pair indices within each field and one bit per pair. The first test agrees with the compiled historical cross12 observations on all 384 products. The script also checks the complete grid menu by direct product-modulus gcds on the first input. [Signature and direct checks](geometry.py) · [Lucas factorization, Williams (1982)](https://doi.org/10.1090/S0025-5718-1982-0658227-7) · [Arithmetic continuations, Montgomery (1987)](https://doi.org/10.1090/S0025-5718-1987-0866113-7)

Group sizes alone give a much looser deterministic test of possibility. If $s_p=s_q=1$, all unramified points collapse at both primes and all these endpoints and grids saturate. Otherwise choose a torus point that has nonidentity $M$-th power on a side with nontrivial image, and choose $-1$ on the other side. Both points are attainable with finite local parameters: the Cayley parametrization above covers every nonidentity point, and $a=0$ gives $-1$. The Chinese remainder theorem gives one integral $a$ realizing both local choices. As $M$ is even its endpoint separates the factors. Constructing this parameter uses both prime factors. On the 384 archived inputs the test $s_p=s_q=1$ rules out none in the Gaussian field. The finite-menu masks give the stronger deterministic limit.

## Uniform-point model and composite residual orders

For this section only, draw the different points independently and uniformly from the full local norm-one groups, independently on both sides of $N$. For fixed $p,q,D$ one point gives an endpoint split with probability $(s_p+s_q-2)/(s_ps_q)$. Independent points at fixed group orders have independent endpoint results. Across inputs, however, the success probability differs. On a population with probabilities $w_i$, two independent same-field trials on the same random input have covariance $\operatorname{Var}(w_i)$. Fixed rational points require separate evaluation.

For a two-point grid, let $x,y$ be their independent uniform exponent coordinates modulo $s$. Write a grid index pair as $(ha,hc)$ with $\gcd(a,c)=1$ and $1\le h\le H=\lfloor b/\max(a,c)\rfloor$. For either sign $w=ax\pm cy$ is uniform modulo $s$ because the homomorphism is surjective. Some eligible $h$ kills $w$ exactly when the additive order of $w$ is at most $H$. The exact probability of a hit on that signed primitive ray equals

$$F_s(H)=\frac{1}{s}\sum_{t\mid s,\ t\le H}\varphi(t).$$

A local bound for some hit is $U_s=\min(1,(2s-1)/s^2+2\sum_{(a,c)}F_s(H))$, where the sum comprises all positive coprime grid index pairs. The first term is the exact union of the two endpoints. The signs and different directions can overlap. A global split requires some local hit, so independence of the two local samples bounds a single grid's probability by $1-(1-U_{s_p})(1-U_{s_q})$. Combine misses independently only for disjoint independently drawn pairs. This yields an upper bound on the expected number of inputs hit by the four matched grids.

| Model statistic summed over 384 moduli | One field | Four fields |
|---|---:|---:|
| Expected endpoint hits under uniform sampling | 12.41 | 15.00 |
| Actual fixed endpoint hits | 13 | 16 |
| Upper bound on expected hits for four grids under uniform sampling | 46.90 | 54.41 |
| Actual fixed four-grid hits | 44 | 53 |

These expectations concern the specified random-point law. The exact fixed-base counts above come from the local signatures. The four fields can switch the sign of the Legendre symbol at a prime, giving only the two possible group orders $p-1$ and $p+1$. This helps explain why additional fields can improve coverage while still missing the same expensive inputs. [Per-modulus orders and model calculations](geometry-model.tsv)

Run `python3 -B geometry.py` in this directory to regenerate the three tables from previously published training data. Run `python3 -B geometry_check.py` to check raw and grouped grid membership, exact signed-ray counts and union bounds exhaustively over group sizes 1–31 and widths 1, 2, 4 and 7. The calculations above extend the special case already counted for large prime residual orders. [Earlier large-prime count](../cofactor_strategy/cross_coverage.md) · [Exhaustive cyclic group check](geometry_check.py)
