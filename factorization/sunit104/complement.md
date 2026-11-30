# Complementary divisors in a bounded smooth-pair search

For the 56 public semiprimes of 96–128 bits represented in the mixed panel, **no strongly 127-smooth numerator** occurred within 65,536 of $Nv$, for any $1\le v\le8$. We certified all 448 intervals by testing at most 558 complementary integers per interval. In total they contained 58,720,704 numerator positions counted with multiplicity. Only 2,848 complementary integers were possible, and none divided the required common multiple. The 192 intervals at 72, 80 and 88 bits exceeded our cap of 1,024 complements and remain unclassified by this run. [Width-by-width counts](complement-summary.tsv) · [Public inputs](../tifa104/joint_holdout-inputs.tsv)

## Exact interval test

Write $S=\operatorname{lcm}(1,\ldots,B)$. A positive integer $u$ is *strongly* $B$-smooth exactly when $u\mid S$, meaning that for every prime divisor $p$, the entire prime power $p^{\nu_p(u)}$ is at most $B$. Ordinary $B$-smoothness bounds only the primes themselves. Boneh studied strongly smooth integers in short intervals using CRT list decoding. Here we use an elementary divisor calculation. [Boneh, *Finding smooth integers in short intervals using CRT decoding*, §3](https://crypto.stanford.edu/~dabo/pubs/abstracts/CRTdecode.html)

For $0<H<X=Nv$, divisors $u$ of $S$ in $[X-H,X+H]$ correspond one-to-one to divisors $w=S/u$ in

$$
\left[\left\lceil\frac{S}{X+H}\right\rceil,\,
      \left\lfloor\frac{S}{X-H}\right\rfloor\right].
$$

Taking reciprocals gives the reversed endpoints, and the map is its own inverse. The real interval between the two unrounded endpoints has length $2HS/(X^2-H^2)$. If $X$ has at least $b$ bits, replacing $X$ with $2^{b-1}$ gives an upper bound. The number of integer candidates is at most one plus the floor of that bound. At $B=127$, $S$ has 183 bits. For $H=65,536$ the bound on the real length is below 557.679 for $b=96$, below 0.008510 for $b=104$, and below 0.000000130 for $b=112$. At 104 bits and above, at most one integer can occur. The calculation uses integer division throughout. [Exact implementation](complement.py)

For each numerator returned by the interval test, the collector forms $d=u-Nv$, requires $d\ne0$ and $\gcd(u,v)=1$, and checks ordinary $B$-smoothness of $|d|$. Every input is coprime to the prime base. Rows use the exact factor parities of the signed rational $u/d$, deduplicated up to inversion. For any parity dependency, let $A$ and $D$ be the products of its numerators and signed differences. Then $D>0$, $AD$ is an integer square, and $A\equiv D\pmod N$. The algorithm checks this equality and computes $X=\sqrt{AD}/D\pmod N$ and $\gcd(X-1,N)$. The factors used as labels enter only after this calculation. [Collector and gcd calculation](complement.py)

## Controls and scope

For the positive control $N=667$, $B=13$, $H=96$ and $1\le v\le8$, the method found five distinct relations and one dependency. Two of the relations have $(u,v,d)=(693,1,26)$ and $(2002,3,1)$. Both numerators divide $360,360$. Their ratios multiply to $231^2$, giving $\gcd(230,667)=23$ and $\gcd(232,667)=29$. In the single interval with $v=1$, an independent dense sieve found 32 ordinary smooth numerators. Eight were strongly smooth, giving three primitive smooth relations compared with twelve under ordinary smoothness.

The 24 existing 16–36-bit toy inputs used $B=19$ and $H=256$. All 192 intervals were covered and six strongly smooth numerator occurrences were found. None yielded an admitted relation. One further dense check divided every one of the 131,073 positions in the first 104-bit public input’s $v=1$ interval by all 31 ordinary base primes. The dense check found zero ordinary smooth numerators there. The other mixed-panel interval results concern the stated strong prime-power caps. These are exact search counts. [Input generator](dictionary.py) · [Summary](complement-summary.tsv)

With $v=1$ and negative $d$, the unrestricted equation is an additive representation $N=u+|d|$. Jain’s preprint gives an existence theorem for sufficiently large $N$ with an input-dependent bound for one summand and a polylogarithmic bound for the other. The summands in that theorem range over positive integers up to the input, and the guarantee concerns existence of one representation. With positive $d$ the gap between the smooth numbers is $Nv$. Published smooth-neighbor algorithms for consecutive integers address a gap of one. [Jain, *Sums of Integers with Small Prime Factors*](https://arxiv.org/abs/2611.21136) · [Conrey, Holmstrom and McLaughlin, *Smooth Neighbors*](https://aimath.org/~kaur/publications/75.pdf)

~~~sh
python3 -B sunit104/complement.py
python3 -B sunit104/complement.py --per-input
~~~
