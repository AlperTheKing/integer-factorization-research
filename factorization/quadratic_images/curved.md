# Cost of adding curvature to the residue-known trace

Consider $S(P)=aN/P+bP+cP^2$ on a balanced divisor interval $P=P_0(1+u)$, with $P_0\asymp\sqrt N$ and $0\le u<1/m_0$. The auxiliary progression is $P=j+mt$ with $\gcd(jN,m)=1$. A sufficient condition for $S(P)$ to have a known residue modulo $m^3$ is
$$
-aN/j^2+b+2cj\equiv0\pmod{m^2},\qquad aN/j^3+c\equiv0\pmod m .
$$
Expand the geometric series at $j$ in the localization at $m$. The linear and quadratic terms vanish at the required precision. For every $a$ the second condition determines $c\bmod m$, and then the first determines $b\bmod m^2$, so the coefficient lattice has index exactly $m^3$.

## Determinant-only width prediction

Variation across the archimedean interval is exactly $Uu+Vu^2+Wu^3/(1+u)$, with
$$
U=-aN/P_0+bP_0+2cP_0^2,\quad
V=aN/P_0+cP_0^2,\quad W=-aN/P_0.
$$
The absolute determinant of $(a,b,c)\mapsto(U,V,W)$ is $NP_0^2$. The determinant after weighting the three coordinates by $m_0^{-1},m_0^{-2},m_0^{-3}$ is $NP_0^2m^3/m_0^6$. Using its cube root as the available short-vector scale and dividing the known index spacing $m^3$ predicts a baby-list width of order
$$
\frac{(NP_0^2)^{1/3}}{(m m_0)^2}\asymp\frac{N^{2/3}}{(m m_0)^2}.
$$
The scalar giant-list model uses $G\asymp mm_0$ up to subpower factors, for covering residue classes and width intervals. Balancing $G$ with this width gives **$N^{2/9}$**, exceeding $N^{1/5}$. The prediction uses a volume-based length estimate, a balanced full-width interval, and an exhaustive search over residue classes and intervals. It is neither a complexity lower bound nor an unconditional factoring algorithm. A volume bound alone need not select a vector with all the desired nonzero coefficients. [Original residue-known method](https://arxiv.org/abs/2105.11105) · [Two-coordinate approximation and local digit](https://arxiv.org/html/2611.06580v1#S3)

## Why the natural rational coordinate gives the same lattice

Use the lower-height integer $t=(P-j)/m$ and the cubic analogue of Gao's coefficient lattice
$$
K=\{f(t)\in\mathbb Z[t]_{\le3}:f(-j/m)\equiv0\pmod N\},
$$
with $m^{-1}$ taken modulo $N$. Write $f=ct^3+Bt^2+Ct+D$. Define
$$
b=mB-3jc,\qquad Na=-cj^3+mBj^2-m^2Cj+m^3D,\qquad k=3j^2c-2jmB+m^2C .
$$
Then $a$ is integral, and direct expansion gives
$$
m^3 f(t)/P = cP^2+bP+aN/P+k.
$$
The image triples $(a,b,c)$ obey exactly the two derivative congruences above. Conversely those congruences imply $m\mid b+3jc$ and $m^2\mid Na+cj^3-mBj^2$ for $B=(b+3jc)/m$. Coprimality of $j,m$ gives integers $C,D$ solving $-jC+mD=(Na+cj^3-mBj^2)/m^2$. The resulting $f$ belongs to $K$. Two lifts differ by an integer multiple of $j+mt$ and have baby indices differing by a known constant. An integral shift of $t$ to center its interval preserves this lattice. A fixed-degree rational polynomial taking integer values on every integer $t$ has denominators dividing its degree factorial by finite differences. This permits only a constant extra denominator at degree three. Extra arithmetic restrictions on the actual divisor could change that conclusion. [Rank-three construction at degree two](https://arxiv.org/html/2512.19076v1#S4) · [Degree-two quotient and norm](lift_theorem.md)

One obstruction to an additional low-height Laurent term can be stated without a lattice algorithm. In a fixed-degree Laurent combination of $P,Q=N/P$ with integer coefficients, mixed monomials reduce by $PQ=N$. On a full interval $P/\sqrt N\in[u_0,u_1]$ of positive fixed width bounded away from zero, bounding the supremum bounds every coefficient in its Laurent basis by a constant depending only on that interval and degree. This follows by evaluation at distinct fixed points and inversion of the resulting Vandermonde matrix. A nonzero integer coefficient of $P^r$ or $Q^r$ with $r\ge2$ therefore forces supremum of order at least $N^{r/2}$. Subtracting any constant leaves this conclusion for the nonconstant coefficients intact. This argument uses the complete real interval and says nothing about a sparse arithmetic subset. A different low-height coordinate would need extra divisibility, additional structure in the inputs, or a relation outside the fixed-degree integral Laurent family.
