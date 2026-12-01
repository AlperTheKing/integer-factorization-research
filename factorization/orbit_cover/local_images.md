# How sparse is a normalized residue image?

Fix a nonconstant Laurent law $F(P)$ with exponents in $[-s,r]$ and $L=r+s\ge1$. Its coefficients may depend on $N$. Fix a unit class $P=j+mt$ with $\gcd(j,m)=1$ and integral coefficients locally at the primes dividing $m$. At a prime $\ell\mid m$ put

$$
v=\min_{t\in\mathbb Z}v_\ell(F(j+mt)-F(j)),\qquad
f(t)=\frac{F(j+mt)-F(j)}{\ell^v}.
$$

Thus $f(0)=0$, $f$ takes $\ell$-integral values, and some value is a unit. For every $e\ge1$, let $S_e$ be the set of residues modulo $\ell^e$ attained by $f(t)$ as $t$ ranges over all integers. At small primes the period in $t$ can exceed $\ell^e$ after normalization.

**Local bound.** For fixed $L$, $|S_e|/\ell^e$ is bounded below by a positive constant depending only on $L$, uniformly in $F,j,m,\ell,e$. When $\ell>2L$ one can take $1/(2L)$. This concerns the full modular image of a class; intersecting with a short real interval or imposing other independent relations changes the question.

Put $Q(t)=(1+(m/j)t)^s$ and $H=Qf$. Then $Q\in\mathbb Z_\ell[t]$, $Q\equiv1\pmod\ell$, and $H$ is an integer-valued polynomial of degree at most $L$ with $H(0)=0$. The binomial-coefficient expansion of an integer-valued polynomial has integral coefficients, by finite differences at $0,\ldots,L$. Thus $L!H\in\mathbb Z_\ell[t]$.

For $\ell>2L$, $H$ already has integral coefficients. Its reduction is nonconstant because one input gives zero and another gives a unit. The reduced derivative is a nonzero polynomial of degree at most $L-1$. Consequently at least $\ell-L+1$ residue classes are regular. They occupy at least $(\ell-L+1)/L$ distinct values. At a regular preimage Hensel lifting applied to $H-yQ$ realizes every lift of its value, for arbitrary $y$ in the corresponding residue class. This proves the large-prime estimate.

For $\ell\le2L$, write $D=L!$, $h=v_\ell(D)$, $U=DH$ and $g=U/Q=Df$. Some coefficient of $U$ has valuation at most $h$ because $H$ has a unit value. In the integral Taylor series $g(t)=\sum g_k t^k$ at zero there is an index $1\le k\le L$ with $v_\ell(g_k)\le h$. Otherwise every coefficient of $U=Qg$ would have larger valuation. A coefficient of $g'$ thus has valuation at most $h+\lfloor\log_\ell L\rfloor$. Since $Q(0)=1$, the polynomial $V=U'Q-UQ'=Q^2g'$ has some coefficient with valuation at most the same bound. Indeed $1/Q^2$ has integral Taylor coefficients. The degree of $V$ is at most $2L-1$.

For a degree-$d$ polynomial, the minimum valuation of its values at $0,\ldots,d$ is at most the minimum coefficient valuation plus $v_\ell(d!)$, again by finite differences. Therefore at some integer $t_0$ the derivative $g'(t_0)=V(t_0)/Q(t_0)^2$ has finite valuation $b$ with

$$
 b\le B_{\ell,L}=h+\lfloor\log_\ell L\rfloor+v_\ell((2L-1)!).
$$

All Taylor coefficients of $g$ at $t_0$ are integral. On $t=t_0+\ell^{b+1}z$, subtract $g(t_0)$ and divide by $\ell^{2b+1}$. The resulting convergent power series reduces to a unit times $z$ and has unit derivative everywhere. Hensel lifting gives the full ball $g(t_0)+\ell^{2b+1}\mathbb Z_\ell$ in the image of $g$. Dividing by $D$ gives a ball of at least the same measure in the image of $f$. Integer $t$ are dense and $f$ is continuous, so every residue of this ball occurs at an integer. Hence $|S_e|/\ell^e\ge\ell^{-(2B_{\ell,L}+1)}$ for all $e$. The finitely many primes up to $2L$ give a positive constant depending only on $L$. The constants here are lower bounds; they need not approximate the actual densities.

## Combining prime powers

Normalize the difference globally by its maximal common divisor supported on primes of $m$. At each $\ell\mid m$ this scales the locally normalized image by a unit. For any modulus $K$ supported on these primes, its global image is the product of the local images by the Chinese remainder theorem. To realize a tuple of residues, select one integer witness per prime. Continuity makes each desired residue constant on a sufficiently small congruence neighborhood of that witness; CRT then supplies a simultaneous integer. Consequently the proportion of residues covered modulo $K$ is at least

$$
 c_L (2L)^{-\omega(m)}
$$

for some $c_L>0$, with the small-prime factors absorbed into $c_L$. As $m$ grows this bound is $m^{-o(1)}$. If $m$ is polynomially bounded in $N$, sieving solely by these complete modular images admits no fixed power-of-$N$ density reduction. This allows subpower savings. Stănică's preprint obtains such a saving from translated quadratic images at many auxiliary primes while retaining the $1/5$ leading exponent. [Stănică, *Improved deterministic integer factorization by quadratic-image sieving*](https://arxiv.org/abs/2611.06580)

## Exact binary example for the parity lift

For the linear law $F(P)=AP+CN/P$, let $m$ be even, $A,j,N$ odd, and assume $CN\equiv Aj(j+m)\pmod{2m}$. Then $d=(Aj^2-CN)/m$ is odd. The exact progression gives an integral local index $f_2(t)=(F(j+mt)-F(j))/(2m^2)$. On just the even inputs it satisfies

$$
 f_2(2z)=\frac{z(d+2Ajz)}{j(j+2mz)} .
$$

The denominator is a unit and the rational function of $z$ reduces to $z$ modulo 2 with unit derivative. Hensel lifting at the residue of any specified value therefore gives **every** element of $\mathbb Z_2$. Thus this odd-coefficient parity lift admits all normalized binary indices even though its raw spacing doubles. The result is compatible with the measured increase in surviving square tests after adding the parity constraint. Timings also include changes in selected coefficients, class order at early exit and other modular filters. [Exact lift](lifts/README.md) · [Matched scalar measurements](bench/README.md)

### What the divided square test actually retains

When $v_2(m)=1$ and $A,C,N$ are odd, put $B=ACN$. Locally the possible sums are $S=x+B/x$ for odd units $x$. With $S=2s$ the divided discriminant is $(s^2-B)/(m/2)^2$, so multiplication by the odd square in the denominator leaves square feasibility unchanged. On the ordinary $m^2$ progression $s$ ranges uniformly over the odd classes for $B=1\bmod4$ and the even classes otherwise. For the real benchmark, inputs may stop during a partial period. The following fractions concern a complete binary period.

| $B\bmod8$ | Square test modulo 64 | Modulo 256 | Modulo 1024 | Limit over powers of two |
|---:|---:|---:|---:|---:|
| 1 | 1/4 | 1/8 | 3/32 | 1/12 |
| 5 | 1/4 | 1/4 | 1/4 | 1/4 |
| 3 or 7 | 1/2 | 1/2 | 1/2 | 1/2 |

For $B=3,7\bmod8$, $s^2-B$ is odd and it suffices that it be 1 modulo 8. For $B=5\bmod8$, the valuation is exactly two, so from modulus 32 onward the condition is $s^2=B+4\bmod32$. Exactly a quarter of odd $s$ qualify. For $B=1\bmod8$, divide $s$ by a binary square root of $B$ and write the result as $\sigma+2^v z$, with $\sigma\in\{-1,1\}$, $v\ge2$ and $z$ odd. The difference of its square and one is $2^{v+1}z(\sigma+2^{v-1}z)$. The odd part ranges uniformly over odd units since the difference of two such polynomial values is their argument difference times a unit. With both signs included the mass at $v$ among odd inputs is $2^{1-v}$. For the limit, $v$ must be odd and one quarter of those odd parts qualify, giving $\sum_{v=3,5,\ldots}2^{1-v}/4=1/12$. The exceptional two exact square roots have measure zero. Finite moduli also accept zero discriminants modulo that power and impose fewer upper digit conditions. The implementation enumerated every odd $B$ for each of the three finite columns. Coordinate sumset cardinalities for these modular hyperbolas were published by Bower, Evans, Luo and Miller. [Theorem 3.3](https://arxiv.org/abs/1212.2930) · [Finite check](lifts/verify.rs)
