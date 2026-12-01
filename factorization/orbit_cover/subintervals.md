# A coverage bound with adaptive subintervals and varying strides

Write $X=\sqrt N$. Consider a fixed real band $I_0=[c,1]$, $0<c<1$, in the normalized variable $u=P/X$. Suppose a search covers at least a fixed fraction $\delta>0$ of the product of the uniform measure on unit residues $j\bmod m$ and normalized Lebesgue measure on $I_0$. Each entry specifies a residue, a connected interval inside $I_0$, a nonconstant integer Laurent law in $P,Q=N/P$, and a congruence stride. Entries can depend on $N$, overlap and use different intervals, laws, or strides for the same class. Assume $m\ge2$ and $\gcd(m,N)=1$.

Let $G$ count the entries and let $W\ge1$ bound the number of consecutive quotient indices in the dense envelope of any entry. The search covers all integer indices in the image of the assigned real interval, allowing integer rounding at both ends. An interval of length $\ell$ contains at least $\ell-1$ integers, so its unrounded width in index units is at most $W+1$. A bounded number of residue/interval incidences per charged entry changes only constants. If one global shift supplies several separately assigned disconnected intervals, they are counted separately here.

For every fixed maximum degree, positive coverage in this model requires

$$
\max(G,W)\ \ge\ X^{2/5-o(1)}=N^{1/5-o(1)}.
$$

The measure uses all real positions within the specified band for every class. It gives no distribution theorem for the unique factors of a given input, no restriction on sparse sets of indices, and no bit-complexity lower bound for general factoring. [Fixed-band argument and exact linear strides](lifts/README.md)

## A long interval must carry substantial coverage

Put $\Phi=\varphi(m)$ and $h=\delta |I_0|\Phi/(2G)$. Positive coverage needs $G\ge\delta\Phi$, so $h\le |I_0|/2$. All entries shorter than $h$ together cover at most $\delta/2$ of the product measure, even counting overlaps multiple times. Thus at least $\delta/2$ is covered by intervals of length at least $h$.

Fix $\epsilon>0$. We prove that $G,W\le X^{2/5-\epsilon}$ cannot hold along a sequence with $X\to\infty$. The inequality $\Phi\ge m^{1-o(1)}$ gives $m\le X^{2/5-\epsilon+o(1)}$, and $m/\Phi=X^{o(1)}$ also covers bounded $m$. Each long interval contains at least $Xh/m-O(1)\gg X^{1-o(1)}/G$ consecutive values of $P$ in its assigned residue class. This quantity tends to infinity. Any prescribed fixed number of consecutive lifts is therefore available for checking a local stride. The proof below needs no congruence assumption at points outside the interval.

## Scaling a polynomial on a short interval

For a positive represented integer $P$, a stride $M\ge1$ has prime divisors supported on those of $m$. Every lift $P\equiv j\pmod m$ is then a unit modulo $M$. On all lifts inside the cell we require $F(P)\equiv B\pmod M$ for some integer $B$, with

$$
F(P)=\sum_{i=1}^r a_iP^i+\sum_{i=1}^s b_i(N/P)^i .
$$

Constant translations are absorbed in $B$. We may take the nonconstant integer coefficients to have collective gcd one. If $F=dF_0$ with $d>0$, constancy modulo $M$ gives constancy of $F_0$ modulo $M/\gcd(M,d)$ by comparing every lift to the first. The normalized width of the primitive law is then at most the original one. Here $r,s$ are the actual highest exponents on their respective sides (zero if that side is absent), and $t=\max(r,s)$. The fixed degree assumption bounds $L=r+s$ by a constant. Set $D(P)=P^s(F(P)-B)$. At any prime dividing $m$, at least one coefficient of $D$ is a unit. Indeed $N$ is a unit, the positive- and negative-power coefficients occupy disjoint powers of $P$, and $-B$ occupies power $s$ only.

On $L+1$ consecutive lifts $P=x+mz$ in a long cell, the integer polynomial $D(x+mz)$ vanishes modulo $M$. Thus $M$ divides all its forward differences through order $L$ at the first lift. Newton interpolation in the binomial basis implies that all coefficients of $L!D(x+mz)$ are divisible by $M$. Substituting $z=(P-x)/m$ and multiplying by $m^L$ gives $M\mid L!m^L$ by the local unit coefficient above. This is the arithmetic-progression case of the fixed-divisor bound. [Bhargava, *Generalized Factorials and Fixed Divisors*](https://www.sciencedirect.com/science/article/pii/S0022314X9892220X)

Let $I$ be any long assigned interval and $v\in I$. The polynomial
$u^s(F(Xu)-F(Xv))$ has degree at most $L$ and magnitude at most $\operatorname{osc}_I F(X\cdot)$ on $I$. Interpolate on $L+1$ equally spaced points of $I$. The numerator coefficients in each Lagrange basis polynomial are $O_L(1)$ because $I\subset[c,1]$; its denominator has magnitude at least $(h/L)^L$. Consequently each coefficient has magnitude at most $O_L(h^{-L})\operatorname{osc}_I F(X\cdot)$. One coefficient corresponding to an actual outer exponent has magnitude at least $X^t$, independently of the subtraction at power $s$. Thus

$$
W+1\ \gg_{c,L}\ \frac{X^t h^L}{m^L}
\ \ge\ X^{t-o(1)}G^{-L}.
$$

If $t\ge2$ then $L\le2t$ and $t/(L+1)\ge2/5$. Under the assumed bounds on $G,W$, even one such nonlinear long interval is impossible for sufficiently large $X$. The constants are uniform up to the fixed maximum degree.

## Linear intervals and the distribution of their centers

It remains to bound the union of the long linear cells. Write $F(Xu)=X(Au+C/u)$ with primitive integers $(A,C)\ne(0,0)$. For each eligible class define $g=\gcd(Aj^2-CN,m)$. The [linear fixed-divisor calculation](lifts/README.md) gives $M\mid2mg$. This calculation needs just three consecutive lifts inside the cell: with base lift $x$, the difference $F(x+mz)-F(x)$ multiplied by $x(x+mz)$ is $mz(Ax^2-CN+Axmz)$. Here $\gcd(Ax^2-CN,m)=g$. Thus on a long cell

$$
\operatorname{osc}_I (Au+C/u)\le R_g=2(W+1)mg/X.
$$

For **every** $u$ in a long cell there are constants depending only on $c$ such that

$$
|A|,|C|\le H_g=K_c R_g/h^2,\qquad |Au^2-C|\le D_g=K_c R_g/h .
$$

Choose a subinterval of length $h$ containing $u$. The secant slope of $Av+C/v$ between two points $v,w$ is $A-C/(vw)$. The two adjacent half-interval slopes have magnitude at most $2R_g/h$; their difference is $C$ times $h$ divided by the product of the three points. This gives the stated height bound for $C$, then for $A$. By the mean-value theorem the derivative at one point of this interval has magnitude at most $R_g/h$. The bound for $C$ controls the change in the derivative, since its derivative is $2C/v^3$ and $v\ge c$. Multiplication by $u^2$ gives the second assertion.

For any $H\ge1,D>0$ the integrated count below holds for integer pairs other than $(0,0)$:

$$
\int_c^1\#\{(A,C): |A|,|C|\le H,\ |Au^2-C|\le D\}\,du\ \ll_c HD .
$$

For $D\ge1$, at a given $u,A$ there are at most $2D+1$ values of $C$. For $D<1$, $A=0$ contributes nothing. For each nonzero $A$, only $O(|A|)$ choices of $C$ can occur anywhere in the band. For each such $C$, monotonicity and $|2Au|\ge2c|A|$ bound the allowed length by $O_c(D/|A|)$. This integrated estimate avoids paying a rounding term for every pair in every possible short interval.

For one primitive pair with $g\mid Aj^2-CN$, at most $R_2(g)m/g$ classes are possible, where $R_2(g)$ counts the unit square roots of one modulo $g$. For $g>1$, both coefficients must be units modulo $g$, so the claim follows by solving $j^2\equiv CNA^{-1}\pmod g$. For $g=1$, use the bound $m$. Also $R_2(g)\le2^{1+\omega(g)}=m^{o(1)}$ for unbounded $m$. If $H_g<1$ there are no nonzero pairs. Summing the integrated estimate over $g\mid m$, then normalizing by $\Phi |I_0|$, bounds the product measure of the entire long linear union by

$$
\frac{O_c(1)}{\Phi}\sum_{g\mid m} \frac m g R_2(g)H_gD_g
\ \ll_{c,\delta}\ \frac{(W+1)^2m^{3+o(1)}}{X^2 h^3}
\ \le\ \frac{(W+1)^2 G^3}{X^{2-o(1)}} .
$$

Here $\sum_{g\mid m}gR_2(g)\le m^{1+o(1)}$ and $m/\Phi=X^{o(1)}$. The bound is $o(1)$ if both costs are at most $X^{2/5-\epsilon}$. The long intervals had to cover at least $\delta/2$, which proves the claimed obstruction even when the cells mix linear and nonlinear laws. Taking one global dense baby table can share its cost between entries; the argument charges only the largest width and the number of entries.
