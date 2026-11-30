# Small values and forced divisibility in quadratic sieves

For a real quadratic of positive discriminant, there is a sharp bound on the total length available for sampling small absolute values. For an integral quadratic, extracting a forced divisor along a simple-root progression preserves the discriminant and reduces the remaining root density at each forced odd split prime. These statements apply separately to each polynomial. Neither provides a factorization time bound.

In MPQS, a relation can arise from $(a x+b)^2-kN=aQ(x)$. The discriminant of $Q(x)=a x^2+2bx+(b^2-kN)/a$ is $4kN$. Half-discriminant coordinates instead give $Q(x)=a x^2+bx+(b^2-kN)/(4a)$ of discriminant $kN$ when the coefficients are integral. In the formulas below $D$ always denotes the discriminant of the displayed quadratic. Classical discussions optimize the magnitude of the polynomial over a centered interval and account for modular roots in estimating smoothness. [Silverman, *The Multiple Polynomial Quadratic Sieve*](https://doi.org/10.1090/S0025-5718-1987-0866119-8) · [Zimmermann, *Tiny MPQS*](https://members.loria.fr/PZimmermann/talks/tiny-mpqs.pdf) · [Murphy, *Polynomial Selection for the Number Field Sieve Integer Factorisation Algorithm*](https://maths-people.anu.edu.au/~brent/pd/Murphy-thesis.pdf)

## Number of positions below an absolute threshold

**Theorem 1.** Let $Q(x)=Ax^2+Bx+C$, $A>0$, $D=B^2-4AC>0$, and $T\ge 0$. Then

$$
\#\{x\in\mathbb Z: |Q(x)|\le T\}\ \le\ 4\sqrt{2}\,T/\sqrt D+2.
$$

Consequently any selection of $K\ge3$ distinct integer positions has a value of magnitude at least $(K-2)\sqrt D/(4\sqrt 2)$. The selection can consist of disjoint intervals or depend on the values already seen.

**Proof.** For $T>0$ write $e=4AT/D$ and $z=(2Ax+B)/\sqrt D$. The permitted range is $\max(1-e,0)\le z^2\le 1+e$. Its preimage in $x$ is a union of at most two intervals of total length

$$
\frac{4T}{\sqrt D}\,
\frac{\sqrt{1+e}-\sqrt{\max(1-e,0)}}{e}.
$$

For $0<e\le1$ the last fraction equals $2/(\sqrt{1+e}+\sqrt{1-e})$ and increases to $\sqrt2$. For $e\ge1$ it equals $\sqrt{1+e}/e$ and decreases from $\sqrt2$. A closed interval of length $L$ contains at most $L+1$ integers. For $T=0$ the quadratic has at most two roots. This proves both claims.

The continuous coefficient is attained at $4AT=D$. For $Q(x)=x^2-2h^2$ and positive integer $h$, taking $T=2h^2$ gives exactly the integers $-2h,\ldots,2h$. The predicted maximum length is exactly $4h$, proving that the leading coefficient is sharp even for irreducible integral quadratics. The additive two cannot be uniformly reduced when square discriminants are admitted, since $x(x-1)$ has two integer zeros at $T=0$. These two examples test different parts of the bound.

If only $0\le Q(x)\le T$ counts, the length is $(4T/\sqrt D)/(\sqrt{1+e}+1)\le 2T/\sqrt D$. For $-T\le Q(x)\le 0$ the length is at most $4T/\sqrt D$, using $(1-\sqrt{\max(1-e,0)})/e\le1$. Each of these one-sided counts allows the same additive two for the integer endpoints. Both signs can contribute square relations when the sign is recorded in the parity matrix.

For the homogeneous experiment $Q_v(u)=a u^2+2bvu+cv^2$ with $v\ge1$ and $D_0=b^2-ac>0$, the discriminant at fixed $v$ is $4D_0v^2$. Across denominators $1\le v\le V$, the number of pairs with $|Q_v(u)|\le T$ is bounded by $2\sqrt2\,T H_V/\sqrt{D_0}+2V$, where $H_V=\sum_{v=1}^V1/v$. Restricting to primitive $(u,v)$ preserves the upper bound. The earlier implementation counted the exact integer bands on its finite recorded polynomials. This corollary also covers unbounded choices of $u$ and gives the explicit dependence on $v$. [Earlier geometry and finite counts](../homogeneous104/README.md)

## Normalization on one modular progression

**Theorem 2.** Let $Q$ have integer coefficients and positive discriminant $D$. For integers $m\ge1,r$ such that $m\mid Q(r)$ define

$$
F(y)=\frac{Q(r+my)}m=Am y^2+Q'(r)y+Q(r)/m .
$$

Then $F$ is integral and has discriminant $D$, by the identity $Q'(r)^2-4A Q(r)=D$. Theorem 1 therefore gives the same bound on the number of positions below $T$ for each normalized progression separately. Sampling all eligible progressions can increase their combined count. Its cost and possible duplicate relations must also be considered.

For a prime $p$, let $R_{p^j}(G)$ be the number of roots of $G$ modulo $p^j$ for $j\ge1$. If $p\nmid m$, the coordinate map $y\mapsto r+my$ is a bijection modulo $p^j$ and $m$ is a unit, so $R_{p^j}(F)=R_{p^j}(Q)$. Suppose each prime dividing $m$ is odd and coprime to $2AD$. For such a prime, $r$ is a simple split root of $Q$ modulo $p$ since $Q'(r)^2\equiv D\not\equiv0\pmod p$. The second root is distinct. The reduction of $F$ is linear with nonzero slope $Q'(r)$ modulo $p$. Each simple root lifts uniquely through every power: adding $t p^j$ changes the next base-$p$ digit of the polynomial value by the unit derivative times $t$. Hence

$$
R_{p^j}(Q)=2,\qquad R_{p^j}(F)=1\qquad (p\mid m,\ j\ge1).
$$

For a uniformly random $p$-adic argument the mean valuation equals $\sum_{j\ge1} R_{p^j}/p^j$. At each forced prime the mean contribution to the remaining small-prime logarithm therefore decreases by $\log(p)/(p-1)$, independently of its exponent in $m$. This comparison concerns the residual polynomial after the division by $m$. The original values in the selected class carry the extra known divisor $m$.

For any finite prime set and positive caps $e_p$, take inputs uniformly modulo $\prod_p p^{e_p}$. The Chinese remainder theorem makes the capped prime valuations independent across primes. The preceding root counts order the marginal tail probabilities at every level up to each cap. Coupling each marginal by the same uniform quantile then gives coordinatewise stochastic domination of the residual valuations of $F$ by those of $Q$. In particular an increasing function of the capped valuations has no larger mean for $F$. This result concerns a complete period. Bias from selecting a short interval, an absolute-size band or a collection of different polynomials requires its own analysis.

For example $Q=x^2+x-4$ has discriminant 17. Its two roots modulo 13 are 5 and 7. Choosing $m=13,r=5$ gives $F(y)=13y^2+11y+2$. Its unique root modulo 13 is 1. Through each higher power of 13 the root counts stay two and one. At every odd or even prime other than 13 the counts agree.

## How much extra fixed content can one progression have?

**Corollary.** Suppose $Q$ is primitive and $D>0$ is odd and squarefree. Let $h$ be the positive gcd of $Q(r+my)$ over all integer $y$, for arbitrary $m\ge1,r$. If $m$ is even, $h\mid m$. If $m$ is odd, $h\mid 2m$. In particular extracting all fixed content from a single progression can reduce its discriminant relative to $D$ by at most a factor of four. For an integer-valued quadratic with half-integral coefficients Theorem 1 still applies.

For the proof put $f(y)=Q(r+my)$. The identity $f(y)=f(0)+y(f(1)-f(0))+\binom y2(2Am^2)$ gives

$$
h=\gcd\bigl(Q(r),\ mQ'(r)+Am^2,\ 2Am^2\bigr).
$$

If an odd $p\nmid m$ divided $h$, the primitive quadratic would vanish on all residues modulo $p$, which is impossible for a nonzero polynomial of degree at most two since $p\ge3$. If $p\mid m$ and $p\nmid D$, then either $p\nmid Q(r)$ or $Q'(r)$ is a unit. In the second case the middle entry has valuation exactly $v_p(m)$. If $p\mid m$ and $p\mid D$ and $p\mid Q(r)$, then $Q'(r)\equiv0\pmod p$. Also $p\nmid A$, since otherwise $p$ would divide $A,B,C$. From $4A Q(r)=Q'(r)^2-D$ and $v_p(D)=1$ we get $v_p(Q(r))=1\le v_p(m)$. At 2, $D$ odd makes $B$ and $Q'(r)$ odd. For even $m$ the middle entry has valuation exactly $v_2(m)$. For odd $m$, if $A$ is odd the last entry has valuation one, and if $A$ is even the middle entry is odd. This proves the divisibility. The discriminant of $f/h$ is $D(m/h)^2$.

The example with $D=17,m=13,r=5$ attains $h=26$, since $F(y)$ is always even and $F(0)=2$. The squarefree condition matters. For $Q=x^2+x-11$, whose discriminant is 45, taking $m=3,r=1$ gives $Q(1+3y)=9(y^2+y-1)$. The odd fixed divisor 9 exceeds the stride 3.

## Relevance to the factor search

The window experiment already used selected real intervals and a special 2-adic branch. The discriminant identity above includes its affine change of variable, while the simple odd-prime valuation count does not govern its exceptional prime 2. The prime-power experiment counted actual relations, dependencies and earliest useful gcds for recorded runs. These theorems instead quantify how many small absolute values a single discriminant permits and how its local valuation law changes under a forced progression. A size bound alone gives neither a smoothness probability nor a probability of a useful independent congruence. [Window and stride study](../window104/README.md) · [Prime-power study](../adic104/README.md)

A relevant independent reference implementation for future complete-output comparisons is Jacobsen’s portable TinySIQS128, whose stated scope includes 72–104-bit inputs. Its normal entry point returns a proper divisor on success and has distinct probable-prime and failure returns. This source review supplies no common-host timing or ranking. [Upstream implementation and interface](https://github.com/danaj/msiqs/tree/9aae19efead320e4848464997c29c5fea3baaef4/embedded)
