# Coverage limits for individual difference-of-squares tests

Consider a list of $B$ prescribed pairs $(k,j)$, with positive multipliers and nonnegative offsets. On input $N$, each pair tests whether $S^2-4kN$ is a square for $S=\lceil 2\sqrt{kN}\rceil+j$, and uses the resulting gcd. Choose two distinct primes uniformly from $[X,2X]$ and take their product. If $k\le X^C$ for fixed $C$ and a positive fraction of the products are to split as $X$ grows, the list needs at least $X^{2/3-o(1)}$ tests. The offsets at a multiplier may be sparse and arbitrarily far from the first candidate. The result bounds discoveries from the listed tests, including an optional $\gcd(k,N)$. It leaves the computation used to construct input-specific lists outside this model.

Lehman already used a Farey-type partition to obtain a deterministic $O(N^{1/3})$ elementary-operation factoring algorithm. Hart's one-line search changes the multiplier, with a practical highly composite multiplier and heuristic cubic-root behavior. The lower bound below concerns the size of a fixed list of individual square tests on ordinary balanced products. It does not establish a general factoring lower bound. McKee searches a two-variable quadratic form with square-divisibility constraints. Hittmeir groups candidates via orders and a time–space tradeoff, and Harvey and Hittmeir obtain a rigorous bound with exponent $1/5$ by further algebraic search. Those procedures can test candidates collectively. [Lehman](https://doi.org/10.1090/S0025-5718-1974-0340163-2) · [Hart, §§2–6](https://doi.org/10.1017/S1446788712000146) · [McKee](https://doi.org/10.1090/S0025-5718-99-01133-3) · [Hittmeir](https://arxiv.org/abs/2006.16729) · [Harvey and Hittmeir](https://arxiv.org/abs/2105.11105)

## The height intervals and the two-center gap

Write $N=pq$ with $p<q$, and first suppose $\gcd(k,N)=1$. At a square hit the two positive integers $(S-D)/2$ and $(S+D)/2$, where $D^2=S^2-4kN$, have product $kN$. A proper gcd occurs precisely when they separate $p$ and $q$. Thus some factorization $k=ab$, with the prime assignment chosen appropriately, gives $S=ap+bq$. Define

$$
\Delta=ap+bq-2\sqrt{kN}=(\sqrt{ap}-\sqrt{bq})^2,\qquad
u=\log(q/p),\quad c=\log(a/b).
$$

Then $j=\lfloor\Delta\rfloor$ and $\Delta=2\sqrt{kN}(\cosh((u-c)/2)-1)$. In particular the first $m$ offsets cover $|u-c|<2\operatorname{arcosh}(1+m/(2\sqrt{kN}))$. The earlier [finite-corpus study](../hyper104/coverage.md) used this identity with a sum of interval lengths to allocate consecutive offsets. Its allocation ignored overlapping intervals.

For two centers $a/b<c'/d$ there is an exact certificate for the gap between them. Put $\theta=\sqrt{q/p}$. The square root of the height at the first center is $N^{1/4}|\sqrt a-\theta\sqrt b|/\sqrt\theta$. It increases between the centers, while the corresponding expression for the second decreases. They are equal at $\theta_*=(\sqrt a+\sqrt{c'})/(\sqrt b+\sqrt d)$. The largest value of their smaller height is consequently

$$
H_*=\sqrt N\,\frac{(bc'-ad)^2}
 {(\sqrt{bc'}+\sqrt{ad})^2(\sqrt a+\sqrt{c'})(\sqrt b+\sqrt d)}.
$$

Testing offsets $0,\ldots,\lfloor H_*\rfloor$ at both associated multipliers covers that closed gap. For Farey neighbors $bc'-ad=1$. Additional centers may lower the required heights further. The formula gives an exact upper certificate for any chosen adjacent pair, including non-Farey pairs.

## Choosing a menu from public size information

Assume the factor-range promise $X\le p,q\le2X$ is part of the input class. The public product bounds the ratio by

$$
1\le q/p\le R(N)=\min\{N/X^2,4X^2/N\}.
$$

There is a natural quantitative design rule. For independently uniform *real* factors on $[X,2X]$, ordered increasingly, the coordinate change $(N,u)\mapsto(\sqrt N e^{-u/2},\sqrt N e^{u/2})$ has absolute Jacobian $1/2$. Conditional on product $N$, $u$ therefore has constant density on $[0,\log R(N)]$. For a list of candidate tests $(k,j)$ one can clip all their height intervals to this support, merge overlaps, and measure their union. On a discrete semiprime there is just one true factor ratio. The continuous distribution supplies a design score that admits an independent check on actual prime products.

For a specified finite candidate dictionary, greedily take the next *individual* test having the largest additional uncovered measure. A test covers the union of at most $2\tau(k)$ intervals, where $\tau(k)$ counts divisors. Their endpoints follow by inverting the height at $j$ and $j+1$. Under equal per-test cost and arbitrary independent offsets, $B$ greedy choices obtain at least $1-(1-1/B)^B$ of the largest union measure any $B$ choices in the dictionary can obtain. Indeed, after each choice the optimal $B$ sets collectively cover at least the outstanding gap, so at least one contributes a $1/B$ fraction of it. Precomputation, deviations of prime distributions and the differing costs of producing multipliers all enter any runtime comparison. The guarantee concerns the stated geometric objective. [Classical maximum-coverage guarantee, Nemhauser, Wolsey and Fisher](https://doi.org/10.1007/BF01588971)

## An upper bound for every fixed sparse menu on prime inputs

Let $P_X$ denote the number of primes in $[X,2X]$ and let $m_k$ be the count of different chosen offsets at multiplier $k$. Duplicate tests can be dropped, so $\sum_k m_k\le B$. For each split $k=ab$ and one assignment of $p,q$, fix the prime appearing with the smaller coefficient. Denote the other variable prime by $w$, its coefficient by $v=\max(a,b)\ge\sqrt{k}$, and the fixed term by $A$. The height is $(\sqrt A-\sqrt{vw})^2$. On each of its at most two monotone branches, at $X\le w\le2X$ and $\Delta>0$ the inverse derivative satisfies

$$
\left|\frac{dw}{d\Delta}\right|=\frac{\sqrt w}{\sqrt{v\Delta}}
 \le \frac{\sqrt{2X}}{k^{1/4}\sqrt{\Delta}}.
$$

The selected offsets correspond to a union of $m_k$ disjoint intervals $[j,j+1)$. The integral of the decreasing function $\Delta^{-1/2}$ on that union is at most $2\sqrt{m_k}$. The singularity at zero is integrable. Summing both branches, admissible real $w$ have total length at most $4\sqrt{2X}\,k^{-1/4}\sqrt{m_k}$ and occupy at most $2m_k$ intervals. Counting every integer in those intervals bounds the number of eligible primes by that length plus $2m_k$. Reversing the prime assignment is already accounted for by summing over all $\tau(k)$ ordered divisor pairs when the two primes are drawn as an ordered distinct pair.

Suppose $k\le X^C$. Any one $k$ has at most $C$ distinct prime divisors in $[X,2X]$. Thus the fraction of pairs sharing a prime with any multiplier is at most $2CB/P_X$. The preceding count gives the explicit upper bound

$$
\Pr(\mathrm{split})\ \le\ \frac{2CB}{P_X}
 + \frac{4\sqrt{2X}\sum_k \tau(k)k^{-1/4}\sqrt{m_k}
               +2\sum_k\tau(k)m_k}{P_X-1}.
$$

Hölder's inequality bounds the first sum by $B^{3/4}(1+C\log X)^4$. To see this, use exponents 4 and $4/3$, $\sum m_k^{2/3}\le B$, and $\sum_{k\le X^C}\tau(k)^4/k\le(1+C\log X)^{16}$. The last inequality follows from $\tau(k)^4\le d_{16}(k)$, where $d_{16}$ counts ordered factorizations into sixteen slots. At each prime, four chosen divisor exponents define sixteen bins indexed by subsets of the four divisors. Put each unit of the prime exponent in the bin for the subset of divisor exponents reaching that unit. The four exponents are recoverable from the bin counts. Finally sum $1/(x_1\cdots x_{16})$ over all $x_i\le X^C$. The second sum is at most $B\max_{k\le X^C}\tau(k)=BX^{o(1)}$ by the elementary divisor bound.

Using $P_X\sim X/\log X$ yields

$$
\Pr(\mathrm{split})\ \ll_C\
 \frac{B^{3/4}(1+\log X)^5}{\sqrt X}
 + B X^{-1+o(1)}.
$$

In particular $B\le X^{2/3-\epsilon}$ gives a vanishing split fraction for every fixed $\epsilon>0$. The same conclusion holds if an input chooses between $X^{o(1)}$ such lists, by bounding their union, or if a list is drawn randomly independently of the primes, by conditioning on it. An arbitrary number of input-dependent choices, candidate sieving with growing moduli, or sharing arithmetic across many tests requires a separate cost analysis. At a fixed $X$ the explicit finite inequality may exceed one. Measurements or exact finite enumeration are needed to assess practical constants.

This converse also covers a common residue filter. For each fixed column $(k,r)$, start at $s_0=\lceil2\sqrt{kN}\rceil$ and inspect the $r$th admissible $s\ge s_0$, with admissibility determined solely by $(N\bmod W,s\bmod W)$ for that $k$. Empty residue classes can be skipped. The raw offset $s-s_0$ then depends only on $(N\bmod W,s_0\bmod W)$, so at most $W^2$ preassigned offsets contain all possible tests for this column, even for large $r$. Therefore $B$ columns are contained in a static raw menu of size at most $BW^2$. For $W=X^{o(1)}$, a nonvanishing split fraction still requires $B\ge X^{2/3-o(1)}$. This includes the fixed mod-64 and mod-256 wheels in the word-size experiments and any subpolynomial number of public size bins. A growing modulus $W=X^c$ with fixed $c>0$, sieving with genuinely additional public information, or batched evaluation is outside this exponent conclusion.

## A matching static upper exponent

The balancing step in Lehman's method also provides a single preassigned list covering the whole input class. Fix an integer $Q\ge2$, and for every $k\le2Q^2$ include the offsets

$$
0\le j\le \left\lfloor \frac{X}{2Q^2\sqrt k}\right\rfloor.
$$

To prove coverage, use the pigeonhole form of Dirichlet approximation on $R=q/p\in[1,2]$. Some $1\le b\le Q$ and integer $a$ satisfy $|a-bR|\le1/Q$. Since $1/Q<1$, this forces $b\le a\le2b$, hence $k=ab\le2Q^2$. Dividing $a,b$ by their gcd preserves the inequality. By the arithmetic–geometric mean inequality,

$$
\Delta=\frac{p(a-bR)^2}{(\sqrt a+\sqrt{bR})^2}
\le\frac{p}{4Q^2\sqrt{kR}}
\le\frac{X}{2Q^2\sqrt k}.
$$

The corresponding offset is included. For large $X$ and $Q$ of order $X^{1/3}$ both $a$ and $b$ lie below the prime factors, so the resulting gcd splits the product. Summing the number of tests and using $\sum_{k\le K}k^{-1/2}\le2\sqrt K$ gives at most $2Q^2+\sqrt2 X/Q$ comparisons. Taking an integer $Q$ asymptotic to $X^{1/3}/\sqrt2$ gives $(3+o(1))X^{2/3}$. This schedule covers every distinct-prime pair in the interval. Combined with the probability bound it fixes the optimal exponent in this restricted test-count model. The constants in the two bounds do not match.

## A thinner guaranteed schedule from the multiplication table

Keep only

$$
\mathcal K_Q=\{ab:1\le b\le Q,\ b\le a\le2b,\ \gcd(a,b)=1\}.
$$

The reduced Dirichlet witness above belongs to this set. As an elementary boundary case, $Q=1$ also works by taking $b=1$ and $a$ the nearest endpoint of $[1,2]$. To guarantee a proper gcd it suffices to require $2Q<X$. For $z\ge 2$, products $ab\le z$ in this set have $a\le\sqrt{2z}$ and $b\le\sqrt z$. Each thus occurs in the multiplication table of side $\lfloor\sqrt{2z}\rfloor$. Ford's upper bound for the number of distinct entries gives, uniformly in $Q$ for large $z$,

$$
F_Q(z)=\#\{k\in\mathcal K_Q:k\le z\}\ll z/L(z),\qquad
L(z)=(\log z)^\delta(\log\log z)^{3/2},\quad
\delta=1-\frac{1+\log\log 2}{\log 2}.
$$

With $K=2Q^2$, partial summation gives $\sum_{k\in\mathcal K_Q}k^{-1/2}\ll\sqrt K/L(K)$. Indeed the contribution from $k\le\sqrt K$ is $O(K^{1/4})$, and $L(t)\gg L(K)$ on $\sqrt K\le t\le K$. Hence all the included prefixes contain

$$
B\le F_Q(K)+\frac{X}{2Q^2}\sum_{k\in\mathcal K_Q} k^{-1/2}
\ll \frac{Q^2+X/Q}{L(Q)}
\ll \frac{X^{2/3}}{(\log X)^\delta(\log\log X)^{3/2}}
$$

individual tests when $Q\asymp X^{1/3}$. This is a guaranteed improvement in the full length of a reusable list. For a single input the construction described below still visits $\Theta(Q^2)$ adjacent pairs. As $X\to\infty$, even the pruned schedule belongs to the cubic-root exponent class for $N\asymp X^2$. Its logarithmic saving is consistent with the static lower bound. [Ford, *Integers with a divisor in (y,2y]*](https://arxiv.org/abs/math/0607473)

## Exact local widths and their verification

Enumerate the reduced Farey neighbors $a/b<c/d$ of order $Q$ in $[1,2]$. They satisfy $bc-ad=1$ and their mediant $t/h=(a+c)/(b+d)$ has $h>Q$. Assign the left half of this gap, through the mediant, to $a/b$ and the right half to $c/d$. For a center $a/b$ and a permitted ratio $R=q/p$, the height is $p(\sqrt a-\sqrt{bR})^2$. Because $q\le2X$, it is at most $2X(\sqrt{a/R}-\sqrt b)^2$. This bound is attained for real factors when $q=2X$, since $1\le R\le2$ then implies $p=2X/R\in[X,2X]$. Moving from a center toward either edge of its cell increases this expression. Its maximum on each assigned half-gap is therefore attained at $R=t/h$. As $|ah-bt|=1$ for either neighbor, rationalization gives the exact half-gap height

$$
H(a,b;t,h)=\frac{2X}{t(ah+bt+2\sqrt{abth})}.
$$

For each $k$ merge the prefixes $0\le j\le\lfloor H\rfloor$ over all its incident half-gaps by taking their largest endpoint. Include the two endpoints $1/1$ and $2/1$, each with only its interior neighbor. The construction also works for $Q=1$, for which there is just the gap $[1,2]$. Every admissible factor ratio is in an assigned half-gap, and $S=ap+bq$ at its witness is captured since $j=\lfloor\Delta\rfloor$. Its recoverable factors are $ap,bq$, with $a,b< p,q$. The new widths satisfy the global Dirichlet bound multiplier by multiplier because $|a-bR|\le 1/h<1/Q$ on an assigned half-gap. The two-center crossover earlier in this note also gives a valid partition. The mediant construction makes every integer endpoint easy to certify.

For exact arithmetic, a nonnegative integer $j$ satisfies $j\le H$ exactly when $D=2X-jt(ah+bt)\ge0$ and $D^2\ge4(jt)^2abth$. The Rust implementation corrects a floating estimate until these two exact integer comparisons certify both boundaries. Its Farey recurrence visits each neighbor pair once. It uses a scratch array of $2Q^2+1$ 32-bit entries and stores one 8-byte pair per distinct $k$ in the returned schedule. The arrays coexist briefly. The setup is independent of $N$ and depends on the public range $X$, so all inputs in that range can reuse the same schedule. [Rust builder and extractor](guarantee/menu.rs)

| Factor bits | Dense Dirichlet tests | Reduced products, global widths | Exact Farey-cell tests | Stored table |
|---:|---:|---:|---:|---:|
| 20 | 17,078 | 2,891 | 1,601 | 7,784 bytes |
| 24 | 108,481 | 17,619 | 9,813 | 48,144 bytes |
| 28 | 692,568 | 108,523 | 60,583 | 297,064 bytes |
| 30 | 1,744,383 | 269,338 | 150,779 | 738,760 bytes |

These are entire list lengths in the same individual-test model. Early exit, residue filtering, setup and arithmetic costs influence elapsed time. At 30-bit factors the scratch array occupies 2,645,004 bytes and the recorded diagnostic construction took 3.9 ms. Across seven smaller dyadic layers, every one of 13,356 distinct-prime products was split by calling the extractor with just $N$ and the public table. The largest exhaustive layer had $X=1024$, 9,316 products, a median of 13 tests, and a maximum of 29 against a guaranteed budget of 30. Separate checks cover $Q=1$ and recompute every sampled rational cell endpoint directly from the original square equation at integer boundary factors. The published FLINT, YAFU and Edwards comparisons use their own implementations and appear in the benchmark directory. [Counts and setup diagnostics](guarantee/counts.tsv) · [Comparison protocol](bench/protocol.md)

Lehman's original proof already uses adjacent determinant-one fractions and a mediant dissection, with a product cutoff $ab\le r$ instead of a denominator cutoff. It credits Lawrence for targeting rational approximations to the factor ratio. Hart and Harich use the same balancing idea. Harich's implementation ranks favored small factors, scales the selected indices by 105 and precomputes square roots. Another implementation learns multiplier frequencies from semiprimes. Neumann explicitly applies greedy maximum coverage to the remaining corpus after each multiplier. The results above concern a proven width for each reduced-product cell, a Ford bound on the resulting total list length, and a converse for arbitrary static offsets. A priority claim for these corollaries requires a wider search. [Lehman, §§1–4](https://doi.org/10.1090/S0025-5718-1974-0340163-2) · [Harich's smooth-multiplier scoring](https://github.com/ThiloHarich/factoring/blob/master/src/main/java/factoring/hart/HartSmoothMultiplier.java) · [Training on semiprimes](https://github.com/ThiloHarich/factoring/blob/master/src/main/java/factoring/hart/test/HartTraining.java) · [Neumann's marginal-coverage generator](https://github.com/TilmanNeumann/java-math-library/blob/master/src/test/java/de/tilman_neumann/jml/factor/hart/HartMultiplierChainGenerator.java) · [Two-multiplier Hart implementation](https://github.com/TilmanNeumann/java-math-library/blob/master/src/main/java/de/tilman_neumann/jml/factor/hart/HartFast2Mult.java)
