# The rank-three quotient and all higher local digits

The rank-three lattice of Gao, Feng, Hu and Pan and the residue-known Harvey–Hittmeir lattice give the same family of baby indices, up to a vector-dependent integer shift. This is an algebraic statement about their candidate exponents. The two papers choose their vectors, parameter ranges and collision procedures differently. Gao et al. obtain their exponent-one-fifth estimate for balanced semiprimes, and Stănică gives a deterministic general bound with an improved secondary factor. [Gao et al., §4, Proposition 4.5](https://arxiv.org/html/2512.19076v1#S4) · [Harvey and Hittmeir](https://arxiv.org/abs/2105.11105) · [Stănică, §3, Lemma 3.4 and Theorem 3.13](https://arxiv.org/html/2611.06580v1#S3)

## Exact quotient

Fix $m>1$, $1\le j<m$, $\gcd(j,m)=\gcd(N,m)=1$. Set $\lambda\equiv j/m\pmod N$ and $D(t)=j+mt$. Gao's unscaled coefficient lattice is
$$
L=\langle N,t+\lambda,(t+\lambda)^2\rangle_{\mathbb Z}
=\{F\in\mathbb Z[t]_{\le2}: F(-\lambda)\equiv0\pmod N\}.
$$
The equality follows by expanding in powers of $t+\lambda$. For $F=At^2+Bt+C$ define $H=jB-mC$ and $R=(Aj^2-mH)/N$. The last quantity is integral since $m^2 F(-j/m)$ vanishes modulo $N$. The map $F\mapsto(R,A)$ has image exactly
$$
L_j=\{(R,A)\in\mathbb Z^2: A j^2\equiv R N\pmod m\}.
$$
Given such a pair, form $H=(Aj^2-RN)/m$ and solve $jB-mC=H$ using coprimality. The resulting quadratic belongs to $L$. Solutions differ by $kD(t)$. In particular the kernel is $\mathbb Z D$.

With $P=j+mt$, direct expansion gives the rational identity
$$
m^2\frac{F(t)}{P}=A P+R\frac{N}{P}+(mB-2Aj).
$$
For the true divisor $P$ the left side is Gao's index multiplied by $m^2$. The canonical Harvey–Hittmeir residue $\tau\equiv RN/j+A j\pmod{m^2}$ satisfies $\tau\equiv2Aj-mB\pmod{m^2}$. Thus the two integer indices differ by a known integer incorporating the chosen interval origin. This establishes the equivalence without knowing a divisor of $N$. It identifies a common search space for future comparisons and leaves the known leading complexity exponent unchanged.

The metric also descends explicitly. Let $X>0$, $v=(C,BX,AX^2)$ and $d=(j,mX,0)$. Squared distance to the real line through $d$ is $X^2H^2/(j^2+m^2X^2)+A^2X^4$. The lattice of $(H,A)$ has index $N$ in $\mathbb Z^2$ because $Aj^2-mH\equiv0\pmod N$ and $m$ is a unit there. Therefore the covolume after scaling to the projected metric equals $NX^3/\sqrt{j^2+m^2 X^2}$. Two-dimensional Gauss reduction finds a nonzero projected vector of length at most $\sqrt{2/\sqrt{3}}$ times the square root of that covolume. A lift can be centered along $d$ to within $\|d\|/2$ of the ideal real component. This calculation is specific to this coefficient lattice. [Direct checks of the map, inverse and metric](lift_quotient.py) · [Check receipt](lift_quotient.json)

## Constant digits represent an affine recoding

Let $g$ be supported on primes dividing $m$. Then $j$ is a unit modulo $g$. The coefficient conditions $A\equiv H\equiv0\pmod g$ are equivalent to $F\equiv kD\pmod g$ as polynomials, with $k=C/j\pmod g$. Once $F-kD=gF_0$ is divided coefficientwise by $g$, the result $F_0$ still belongs to $L$, since $\gcd(g,N)=1$ and evaluation at $-\lambda$ commutes with division by this unit modulo $N$. Thus the flat sublattice is $\mathbb Z D+gL$, and $F(t)/D(t)=k+gF_0(t)/D(t)$ exactly. In the rank-two quotient the flat sublattice is $g(L/\mathbb Z D)$, of index $g^2$. It contributes no new coordinate information beyond the already available $F_0$.

For odd primes the polynomial condition is also necessary for $F(t)/D(t)$ to be constant as a function modulo $g$: evaluate $F(t)-kD(t)$ at $t=0,1,-1$ and use invertibility of two. This last implication assumes $g$ is odd.

## All digits at one regular odd prime

Let $\ell\mid m$ be odd, $\ell\nmid b$ and $b j^2\equiv aN\pmod m$ in the Harvey–Hittmeir notation. In $\mathbb Z_\ell$ there is a unique $u^2=aN/b$ with $u\equiv j\pmod\ell$. Writing $e=v_\ell(m)$, Hensel uniqueness also gives $u\equiv j\pmod{\ell^e}$, so $v=(u-j)/m$ is integral locally. Omit the constant interval origin from the baby index and denote it by $I$. The rational identity $aN/P+bP-2bu=b(P-u)^2/P$ yields
$$
I(t)-I(v)=\frac b u\frac{(t-v)^2}{1+(m/u)(t-v)}.
$$
For $d=m/u$ define $z(x)=x(1+dx)^{-1/2}$, choosing the root congruent to one modulo $\ell$. This is an isometry. If $v_\ell(x-y)=s$, the unit multipliers at $x,y$ differ by a multiple of $\ell^{s+1}$, as follows by subtracting their squares and dividing by their unit sum. Then $v_\ell(z(x)-z(y))=s$. Thus $z$ permutes every finite quotient, and the complete arithmetic image for $t\bmod \ell^h$ is exactly one translate of $(b/u)S_h$, where $S_h$ is the set of squares modulo $\ell^h$, including zero. The actual divisor, if present, supplies one admissible $t$. Additional input information could restrict the domain of $t$. The local normal form is an explicit instance of the established nondegenerate $\ell$-adic Morse phenomenon. [Cluckers and Herremans, p-adic Morse lemma](https://rcluckers.perso.math.cnrs.fr/prints/smf-bull-herr.pdf) · [Earlier prime-power modular-hyperbola counts](https://arxiv.org/abs/1212.2930)

Equivalently on the Gao side, subtract $C/j$ from $F(t)/D(t)$ and divide out the common $\ell$-power of $A$ and $B-mC/j$. The remaining quotient has numerator $A't^2+B't$ with at least one coefficient a unit. When $A'$ is nonunit, reduction modulo $\ell$ is a bijective linear function and Hensel lifting makes it a bijection at every depth. When $A'$ is a unit, the derivative numerator $mA't^2+2jA't+jB'$ has a unique simple root $r$ locally. Subtracting the function value at $r$ makes the numerator exactly $A'(t-r)^2$, giving the same isometry. The identically constant case $A=H=0$ belongs to the trivial line.

Writing $s_h=|S_h|$, valuation counting gives
$$
s_h=1+\frac{\ell-1}{2}\sum_{k=0}^{\lfloor(h-1)/2\rfloor}\ell^{h-2k-1},
\qquad \lim_{h\to\infty}\frac{s_h}{\ell^h}=\frac{\ell}{2(\ell+1)}.
$$
Even exact knowledge of the leading square class gives a positive limiting local density. The additional digits cannot each halve the search space.

## Largest universally forbidden set under translations

To cover both leading-coefficient square classes after separate computable translations, maximize the complement of $S_h\cup(d+\eta S_h)$ over the relative translation $d$, where $\eta$ is a fixed nonsquare unit. Put $L_0=\ell^{h-1}$ and $T=s_{h-2}$ for $h\ge2$, with $s_0=1$ and $T=1$ also at $h=1$. Exactly $T$ squares lie over zero mod $\ell$. Every nonzero square class contains all its lifts by Hensel's lemma.

For unit $d$ put $c=\chi(d)$ and $c'=\chi(-d)$. The forbidden count is exactly
$$
L_0(\ell-1+c-c')/4+
\bigl(\mathbf1_{c'=1}+\mathbf1_{c=-1}\bigr)(L_0-T).
$$
The first term counts the full lifts of the field complement, by Stănică's two-character sum. The second term counts the additional forbidden values over $0,d$, respectively, when the other image fails to cover the residue class. When $\ell\mid d$, both images together cover all units, so at most $L_0$ values can be forbidden.

At $h=1$ the maximum is Stănică's $(\ell-\chi(-1))/4$. For $h\ge2$ the exact maximum is
$$
\begin{cases}
(\ell+3)L_0/4-T,&\ell\equiv1\pmod4,\\
(\ell+5)L_0/4-2T,&\ell\equiv3\pmod4.
\end{cases}
$$
For the second line a nonsquare $d$ is optimal, since $L_0>2T$. For the first line every unit $d$ attains the stated maximum. Both dominate the nonunit upper bound. For example modulo $9$ the optimum forbids four out of nine classes. Lifting the optimal field pattern with its same square relative shift forbids only three. [Finite quotient counts](lift_sizes.tsv)

The optimal allowed fraction is $3/4+O(1/\ell)$ uniformly in $h$. Under Stănică's selection $y<\ell\le B$ with $y=(2+\varepsilon)B/\log B$, partial summation and $\pi(x)\ll x/\log x$ give $\sum_{y<\ell\le B}1/\ell=O(\log\log B/\log B)=o(1)$. Consequently all deeper digits together can improve the first-digit density product by at most $1+o(1)$ on that band, even before charging for the higher CRT period. More generally, even a perfectly aligned single square class contains at least $\ell^{h-1}(\ell-1)/2$ units. For a product modulus of size $N^{O(1)}$ its combined density is therefore at least $3^{-\omega(M)}=N^{-o(1)}$, using the elementary factorial lower bound on a product of distinct primes. These density bounds concern this family of local filters. They do not bound searches using new correlations between residues or a different index construction.

The finite check verified 96,526 true-index values in 216 fixtures (including prime-power auxiliary moduli), every shift at 31 prime powers and 13,801 translated image unions. A separate integer calculation verified the quotient and its metric on 20,500 coefficient vectors, 14,924 inverse pairs and 1,696 representatives with forced constant digits. [Local check and source hashes](lift_check.json) · [Lattice check and source hash](lift_quotient.json)
