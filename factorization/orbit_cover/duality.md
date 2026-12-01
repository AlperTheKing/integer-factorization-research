# Pairing factor residues and the cost of covering both orientations

Let $N=pq$ for distinct primes, $m\ge2$ with $\gcd(m,N)=1$, and assume the smaller factor lies in $[c\sqrt N,\sqrt N]$ for a public $0<c<1$. The involution $j\mapsto Nj^{-1}\pmod m$ pairs the possible residues of the two factors. One member of each orbit suffices for coverage if its factor is allowed to lie anywhere in $[c\sqrt N,\sqrt N/c]$. The discussion below quantifies the cost of that extended range in the continuous model for the quotient. It concerns the number of modular residue classes and candidate indices. Elapsed time also depends on constructing the vectors, the modular exponentiations and the shared search.

## A common translation under coefficient exchange

In the [rank-three projection](../ratio_cover/projection.md), each vector $(A,C)$ at residue $j$ satisfies $NC\equiv Aj^2\pmod m$. Write $G(P)=AP^2+BP+CN$. For $x\equiv j\pmod m$ define

$$
B_j(A,C)=-Ax-CN x^{-1}\pmod{m^2}.
$$

Any lift $x$ is a unit modulo $m^2$. Replacing it by $x+mz$ changes $Ax+CNx^{-1}$ modulo $m^2$ by $mz(A-CNx^{-2})$, which vanishes by the vector congruence. This is the unique translation modulo $m^2$ for which $G(j)\equiv0\pmod{m^2}$ and $2Aj+B\equiv0\pmod m$.

Put $j'=Nj^{-1}\pmod m$. Then $(C,A)$ belongs to the lattice for $j'$. Taking $y=Nx^{-1}\pmod{m^2}$ as its lift shows that $B_{j'}(C,A)=B_j(A,C)\pmod{m^2}$. Choosing the same integer representative makes the following identity exact on positive reals:

$$
AP+B+CN/P=C(N/P)+B+AN/(N/P).
$$

For each orbit choose one unit $j$. At least one of $p,q$ belongs to that residue if the orbit is the true one. If this factor is $P$, its complement is $Q=N/P$ and
$k=(AP+B+CQ)/m^2$ is an integer. Indeed $G(P)$ is divisible by $m^2$, while $P$ divides $G(P)$ and $\gcd(P,m)=1$. For a unit $\alpha\bmod N$ we have $\alpha^{m^2k}\equiv\alpha^{A+B+CN}\pmod P$, because $P\equiv1$ and $N\equiv Q\pmod{P-1}$. This also handles the case that the representative picks the larger prime. An unconditional integer candidate can be checked by solving $Az^2+(B-m^2k)z+CN=0$ and verifying any proposed divisor. A modular collision alone has to be resolved and verified by the parent search.

There are $(\varphi(m)+R_N(m))/2$ orbits, with $R_N(m)=\#\{j\in(\mathbb Z/m\mathbb Z)^*:j^2=N\pmod m\}$. This follows by counting fixed residues once and two-element orbits twice. At a fixed residue both factors have that residue and one may retain the smaller-factor range. In the other orbits a representative can label either factor.

Hittmeir explicitly proves the two simultaneous modular congruences for one exponent and searches both linear forms in the orientations of $p,q$. Harvey and Hittmeir already use $NC\equiv Aj^2\pmod m$ to choose coefficients. Gao, Feng, Hu and Pan construct a giant step for each unit $j$ in Algorithm 4.3. The orbit identity here connects these mechanisms and makes their continuous search ranges directly comparable. [Hittmeir, Lemma 4.2 and Theorem 4.3](https://publications.sba-research.org/publications/042021_Hittmeir_A%20time-space%20tradeoff%20for%20Lehman%27s%20deterministic%20integer%20factorization%20method.pdf) · [Harvey–Hittmeir, Eq. (3.6)](https://arxiv.org/abs/2105.11105) · [Gao–Feng–Hu–Pan, Algorithm 4.3](https://arxiv.org/html/2512.19076v1#S4.SS1)

## Exact width and unit-ball area

Set $h=\log(1/c)$, $P=\sqrt N e^u$, and $F(u)=Ae^u+Ce^{-u}$. For a nonfixed orbit use $-h\le u\le h$. Its quotient-index envelope has width $\sqrt N W_h(A,C)/m^2$, where $W_h=\max F-\min F$ on this interval. The two half-interval images contain the common value $F(0)$, so their union is one interval. Translation to a nonnegative index range can absorb an integer multiple of $m^2$ in $B$. Endpoints and any rounding to integer indices must be charged when comparing schedules.

Let $S=|A+C|$, $D=|A-C|$, $s=\sinh h$, $z=\cosh h$. Negating $F$ or replacing $u$ by $-u$ preserves its width, so one can work with $S\cosh u+D\sinh u$. Its maximum is at $h$. Its minimum is either at $-h$ or at the interior point satisfying $\tanh u=-D/S$. Consequently

$$
W_h(A,C)=
\begin{cases}
2Ds,& D\ge S\tanh h,\\
Sz+Ds-\sqrt{S^2-D^2},&D<S\tanh h.
\end{cases}
$$

The set $K_h=\{(A,C):W_h(A,C)\le1\}$ is bounded, convex and centrally symmetric. Convexity follows because the width is the supremum of the linear forms $F(u)-F(v)$. In the $(S,D)$ quadrant its region is exactly

$$
0\le D\le\frac1{2s},\qquad
0\le S\le \frac{z(1-Ds)+\sqrt{1-2Ds}}{s^2}.
$$

For fixed $D$ the first branch has constant width, and the second branch is increasing in $S$ beyond $D/\tanh h$. Solving its upper boundary gives the displayed positive root, including at $D=0$ and $D=1/(2s)$. Integrating over $D$ gives quadrant area $(3z/8+1/3)/s^3$. There are four signed quadrants, and $(A,C)\mapsto(A+C,A-C)$ has absolute determinant two. The area in the original plane is therefore

$$
V(h)=\operatorname{area}(K_h)=\frac{9\cosh h+8}{12\sinh^3h}.
$$

Every residue lattice has determinant $m$. Minkowski's theorem gives a nonzero vector with $W_h\le2\sqrt{m/V(h)}$ (discreteness includes equality). An axis vector has width at least $2m\sinh h$ since its nonzero coordinate is divisible by $m$. The certificate lies strictly below this axis width for all sufficiently large $m$ at fixed $h$, so the certified vector then has two nonzero coordinates.

For the ordinary smaller-factor range $-h\le u\le0$, centering it at $-h/2$ changes the coordinates to $(Ae^{-h/2},Ce^{h/2})$, a determinant-one map. Its unit ball therefore has area $V(h/2)$. The ratio of the full- to half-interval Minkowski width certificates at equal determinant is $\sqrt{V(h/2)/V(h)}$. It exceeds $2\sqrt2$ and tends to $2\sqrt2$ as $h\to0$. Indeed, for $t=\cosh(h/2)>1$,

$$
\frac{V(h/2)}{8V(h)}=\frac{t^3(9t+8)}{18t^2-1}>1,
$$

since the numerator minus the denominator equals $(t-1)(9t^3+17t^2-t-1)$. The ratio compares universal guarantees obtained from the same theorem. An individual residue lattice can have a vector well inside either bound, and its measured width can behave differently.

## A small-width counting obstruction

For $0<h\le1$, evaluating $F$ at both endpoints and at zero gives

$$
W_h\ge\max\{2D\sinh h,S(\cosh h-1)\}.
$$

In particular width at most $w$ implies $|A|,|C|\ll w/h^2$ and $|A-C|\ll w/h$. To count the classes that can have such a vector, suppose $0<H<m$, $D_0\ge0$ and bound the two coefficient magnitudes by $H$ and their difference by $D_0$. Both coordinates of a nonzero eligible vector must then be nonzero. If $g=\gcd(A,m)$, the congruence gives $g\mid C$. For $C\ne A$, there are at most $4\lfloor H/g\rfloor\lfloor D_0/g\rfloor$ possible signed pairs $(A/g,(C-A)/g)$. For each pair the congruence for $j^2\pmod{m/g}$ has at most $R_2(m/g)$ unit solutions, with at most $g$ lifts each. Here $R_2(v)$ counts the unit square roots of one modulo $v$. For the diagonal $A=C$, the same $g$ yields just the condition $j^2\equiv N\pmod{m/g}$, with at most $gR_2(m/g)$ lifts, regardless of the actual $A$. Summing over $g\mid m$, using $g\le H$ and the divisor bounds for $R_2$ in the [projection proof](../ratio_cover/projection.md), gives at most

$$
H(D_0+1)m^{o(1)}
$$

eligible residue classes. If $m^{-1+\epsilon}\le h\le1$, the area certificate is $O(\sqrt m\,h^{3/2})$. For any fixed $\eta>0$ a width $w=\sqrt m\,h^{3/2}m^{-\eta}$ gives $H\ll m^{1-\epsilon/2-\eta}$ and $HD_0\ll m^{1-2\eta}$. A vanishing fraction of the $\varphi(m)=m^{1-o(1)}$ classes can attain this smaller width. Class pairing changes that fraction by at most a factor of two. This gives the scale of the optimum up to subpolynomial factors in the one-vector continuous-envelope model. It leaves room for input-specific arithmetic, discrete candidate sets, several vectors per class, and sharing beyond the two-factor orbit.
