# An operand-dependent continuation for cyclic group factoring

On 168 previously measured ordinary integers, 55 reached a 128–256-bit terminal operand. They accounted for **93.90%** of the total archived complete-request time. Three signed grids at stage-one bound 256 gave **zero proper gcds on all 55** for both fixed seeds. Granting four independent random points, perfect per-prime choices between orders $p-1$ and $p+1$, and free complete solutions on hits gives an optimistic ratio of **1.00001432×** for the operand-dependent grid on this sample. The mathematical opportunity lies in some specially related cofactors. [Frozen arithmetic protocol](math_protocol.md) · [Per-input gcds](math_gcds.tsv) · [Aggregate results](math_summary.tsv)

## Exponents covered

Write $M=\operatorname{lcm}(1,\ldots,256)$ and $K=32$. For an odd unresolved integer $n$, set $z=2^M\bmod n$ and $T=z+z^{-1}$. Define $V_j(T)=z^j+z^{-j}$. The recurrence $V_{j+1}=TV_j-V_{j-1}$ constructs consecutive traces from $V_0=2$, $V_1=T$. Use $s=n$ as the giant-step multiplier. One binary Lucas powering gives $V_s(T)$, followed by $K$ small giant and baby traces. Test $V_i(V_s(T))-V_j(T)$ for $1\le i\le K,\ 0\le j\le K$, plus $2-V_j(T)$ for $1\le j\le K$. Compare the same grid with a conventional stride of 65 and an operand-width-only odd approximation to $\sqrt 2\,2^{b-1}$. The second fixed seed uses the quadratic norm-one trace 3. Its local group has order $p-(5/p)$ for good odd $p$. The primary fixed seed 2 lies in the multiplicative group. Neither executed fixed seed uses known factors.

At a good prime divisor $p$, let $t$ be the order of $z$ there. Equality of two traces holds exactly when $t\mid is-j$ or $t\mid is+j$. Indeed, over the field containing $z$, the trace equality says that $z^{is}$ is a root of the quadratic with roots $z^j$ and $z^{-j}$. For the operand stride and $n=pc$, reducing modulo $t\mid p-\epsilon$, $\epsilon\in\{1,-1\}$, gives $n\equiv\epsilon c\pmod t$. A small signed multiple of this hidden complementary factor can therefore cause an equality even for a large $t$.

For any stride, the $K+1$ residues $0,s,\ldots,Ks$ on the circle modulo $t$ either repeat or have a cyclic gap of at most $\lfloor t/(K+1)\rfloor$. The gap gives $1\le i\le K$ and a signed $j$ in that range. In particular every $t<(K+1)^2$ produces a local collision. The conventional stride $2K+1$ covers every positive integer exponent through $2K(K+1)=2,112$ with these same pairs. The operand stride additionally tests sparse larger exponents. A useful gcd requires the vanishing pattern to differ between prime factors. Recover individual terms on saturation of their product. These statements also specify when a guaranteed local collision can still give a trivial gcd.

Lucas group factoring and baby-step/giant-step continuations have substantial prior art. Williams supplies the quadratic-group method, and Montgomery analyzes stage-two continuations for Pollard and elliptic-curve methods. Earlier project experiments tested Harvey-style oriented exponent collisions and a signed shifted factor-sum grid. The present comparison changes the stride to the actual unresolved operand and measures the surviving population behind the original front end. [Williams, 1982](https://doi.org/10.1090/S0025-5718-1982-0658227-7) · [Montgomery, 1987](https://doi.org/10.1090/S0025-5718-1987-0866113-7) · [Harvey](https://arxiv.org/abs/2010.05450) · [Earlier signed-grid comparison](../collision104/README.md)

## Positive example and independent checks

For $p=4,259$, $q=10,668,421$, $n=45,436,805,039$, the local order of $2^M$ at $p$ is $2,129$. Here $p=2\cdot2,129+1$ and $q\equiv2\pmod{2,129}$. The entry $(i,j)=(1,2)$ gives gcd 4,259. The whole comparison product has gcd one under both control strides. The same construction succeeds at a native-eligible width of 140 bits, with $p=147,573,952,589,676,414,947$, $q=5,534,023,222,112,865,560,477$. PARI proved the primality of both factors and of $(p-1)/2$. These two examples were deliberately constructed. [Exact inputs and results](math_witness.json)

The 55 eligible archived operands consisted of 50 products of two distinct primes and five products of three. For each fixed seed, stride and operand we computed the actual gcds in $\mathbb Z/n\mathbb Z$ and independently reproduced every prime-by-term hit bit from the local orders. As a separate finite check, direct enumeration in multiplicative groups and quadratic norm-one groups matched the exact probabilistic calculation on 31,560 pairs of local points, under smaller bounds giving both successful and unsuccessful comparisons. [Independent check](math_witness.py) · [Local probabilities as exact fractions](math_probabilities.tsv)

## What uniform points could change

Let $h=(p-\epsilon)/\gcd(p-\epsilon,M)$. A uniformly random starting point in the cyclic group of size $p-\epsilon$ becomes uniform in its order-$h$ image. Every $t\mid h$ occurs as its order with probability $\varphi(t)/h$. For each order form the complete bit mask of vanishing grid terms, aggregating the probabilities of orders with identical masks. On squarefree $n$, an individual term has a proper gcd if and only if some but not all local bits are set in its column. Thus a split occurs exactly when the prime-local masks differ. For independent local uniform points, if $w_p(m)$ is the probability of mask $m$, the exact split probability is $1-\sum_m\prod_{p\mid n} w_p(m)$. The analysis maximizes this number over every hidden prime's sign choice. Four independent draws give success probability $1-(1-u)^4$ for the best one-draw probability $u$. Fixed-seed outcomes are computed separately. [Implementation](math_coverage.py) · [Input provenance](math_inputs.json)

| Historical inputs | Eligible operands | Expected splits, four oracle-selected uniform attempts | Optimistic whole-service ratio, operand stride |
|---|---:|---:|---:|
| O/P, 64 | 22 | 0.00012270 | 1.00000182× |
| Q/R, 64 | 20 | 0.00000103 | 1.000000004× |
| S/T, 40 | 13 | 0.01556049 | 1.0000419× |

The baseline sum of per-input medians across these panels is 5.098 seconds. The ratio divides that sum by the expected remaining time under a favorable accounting rule. A successful split eliminates the entire original request, including already completed front-end work, and every unsuccessful probe costs zero. A probability model for uniform points supplies no guarantee for an arbitrary correlated choice of points. The probabilities also depend on the two cyclic local group orders and the chosen comparison family.

## Width of the remaining order

A second optimistic control checks every remaining order through $L=2^w$ by granting identity tests at all exponents $1,\ldots,L$. For $t\le L$ the first local hit uniquely identifies $t$, and larger orders all give one miss label. The same unequal-mask calculation is exact in this control. After four points and free completion, these are the first tested values of $w$ that permit each pooled speed ratio.

| Stage-one bound | 1.1× | 2× | 10× |
|---|---:|---:|---:|
| 256 | 44 | 64 | 78 |
| 1,024 | 41 | 56 | 78 |
| 4,096 | 39 | 56 | 78 |
| 65,536 | 18 | 48 | 78 |

The genuinely free replacement of all 55 eligible cases has a pooled ceiling of 16.38× under this credit rule. The consecutive-order model needs very large surviving orders even with no continuation cost. Sparse nonconsecutive exponents can have different collision sets, and elliptic curves can have other local group orders. [Order-cap design](math_scale_protocol.md) · [Individual panel thresholds](math_scale_thresholds.tsv) · [Full curve](math_scale.tsv)
