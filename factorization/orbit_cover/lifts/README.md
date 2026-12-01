# An extra binary digit and a limit on full-interval polynomial searches

Suppose that a possible divisor is in the unit class $P=j\pmod m$ and $N$ is a unit modulo $m$. A congruence valid on this whole class applies in particular at a true divisor. For even $m$ the linear form $F(P)=AP+CN/P$ is constant **modulo $2m^2$** on the class if and only if

$$
CN\equiv A j(j+m)\pmod {2m}.
$$

This gives a coefficient lattice of determinant $2m$. The usual $m^2$ construction uses the determinant-$m$ lattice $CN\equiv A j^2\pmod m$. Doubling any vector in the old lattice gives one in the new lattice that represents exactly the same normalized search width. Other vectors in the new lattice can improve the width. This is an integer-valued polynomial effect: $t(t-1)$ is always even. Hyperbolic sieving and restrictions on the possible baby indices are established techniques. Stănică's recent quadratic-image preprint treats odd auxiliary primes and sparse translated baby sets. The result here concerns the spacing of a single integer progression. [Harvey and Hittmeir, Proposition 3.3](https://arxiv.org/abs/2105.11105) · [Hittmeir's hyperbolic sieve](https://doi.org/10.1016/j.jnt.2023.02.010) · [Stănică](https://arxiv.org/abs/2611.06580)

## Exact stride of a linear form

For $P=j+mt$ the difference, multiplied by the unit $jP$, is

$$
jP(F(P)-F(j))=mt(D+Ajmt),\qquad D=Aj^2-CN.
$$

For even $m$ this is divisible by $2m^2$ on every lift precisely when $D+Ajm=0\pmod {2m}$. Use $t=1$ for necessity. For sufficiency subtract $mt(D+Ajm)$: the remainder is $Ajm^2 t(t-1)$. The expression remains valid when $j$ is replaced by another representative. The matrix defining the coefficients has index $2m$ since $N$ is a unit modulo $2m$.

Write $[v]_m$ for the largest positive divisor of the nonzero integer $v$ supported on primes dividing $m$. A nonconstant primitive pair has $\gcd(A,C)=1$. Taking the gcd of the polynomial at $t=1,2$ gives its fixed divisor on all integer $t$ by second finite differences. The **largest** valid stride supported on primes of $m$ is therefore

$$
M_*=m[\gcd(D+Ajm,2Ajm)]_m,\qquad M_*\mid 2m\gcd(D,m).
$$

For the divisibility bound, at a prime of $m$ dividing $A$, $D$ is a unit by primitivity. At every other prime use $\gcd(D+Ajm,Ajm)=\gcd(D,Ajm)$ and the invertibility of $Aj$. For odd $m$, $M_*=m\gcd(D,m)$. Partial lifts at odd primes are already representable via the ordinary $m^2$ lattice if nonprimitive coefficient pairs are allowed: scale the form by $m^2/M_*$, preserving width in units of the stride. For even $m$, a common step $2m^2$ likewise accommodates every maximal primitive stride. This explains why comparing a partial-lift implementation with a full-lift implementation that discards nonprimitive vectors would overstate its contribution.

In a fixed real interval $P/\sqrt N\in I\subset(0,\infty)$ of positive length, a centrally symmetric width ball in coefficient space has area proportional to the square of its radius. Passing from determinant $m$ to $2m$ enlarges the width certified by Minkowski by $\sqrt2$, and the stride doubles. Thus the *universal Minkowski certificate* for normalized width improves by $\sqrt2$. The change for the shortest vector in a particular class can differ. For $m=60$, across the 512 pairs of unit classes $(N\bmod120,j\bmod60)$, the mean normalized widths on $I=[1/2,1]$ were 0.000450559 for ordinary selection, 0.000366089 when retaining its selected vector and using its available extra bit, and 0.000303756 after selecting a vector for the new lattice. The last result is a factor of 1.205 smaller than the parity-aware control. Widths are expressed in units of $\sqrt N$. The experiment enumerates the coefficient boxes in its protocol. Its use of both endpoints and the possible stationary point includes the whole real interval; the tabulated widths are rounded floating-point values. [Protocol](protocol.md) · [All small moduli](counts.tsv) · [End-to-end measurements](../bench/README.md)

## Why increasing the polynomial degree is difficult

Take any integer polynomial in the two factors and reduce it using $PQ=N$. After dropping a known constant it has the form

$$
F(P)=\sum_{k=1}^r a_k P^k +\sum_{k=1}^s c_k (N/P)^k .
$$

Let $L=r+s$, $b=\max(r,s)$ and $X=\sqrt N$. Remove zero leading coefficients. We allow either sum to be empty. The degrees are bounded by a constant independent of $N$. For a law of common content $d$ that is constant modulo $M$, divide its coefficients by $d$ and use modulus $M/\gcd(M,d)$. This can only decrease its normalized width, so it suffices to study primitive laws. Coefficients and the choice of law may depend on $N$ and on the residue class.

**Fixed divisor.** If a primitive $F$ is constant modulo $M$ on *all* integer lifts of $j\pmod m$, and the primes of $M$ divide $m$, then $M\mid L!m^L$. All denominators are units in these congruences. Put $H(P)=j^s P^s(F(P)-F(j))$, an integer polynomial of degree at most $L$. At any prime of $m$, some nonconstant Laurent coefficient is a unit, and its corresponding coefficient of $H$ at a degree other than $s$ remains a unit since both $j$ and $N$ are units. Translation by $j$ preserves this property of the coefficient gcd. All values of $H(j+mt)$ are divisible by $M$. In its Newton expansion in $\binom{t}{k}$ the coefficients are integer finite differences and hence multiples of $M$. On multiplying by $L!$, every ordinary coefficient is divisible by $M$. Writing $H(j+z)=\sum_k h_k z^k$ gives $M\mid L!h_k m^k$ for all $k$. At each prime of $M$ choose a unit $h_k$ and use $k\le L$. This proves the bound. It is an application of the classical fixed-divisor argument to the factor hyperbola. [Earlier work on the cubic case in this project](../../quadratic_images/curved.md)

**Real width.** On a fixed positive-length interval $u=P/X\in I$, the functions $u^k,u^{-k}$ for the indicated nonzero degrees together with 1 are linearly independent. On their finite-dimensional span modulo constants the oscillation is a norm equivalent to the maximum coefficient norm. A coefficient of degree $b$ is a nonzero integer and after scaling has magnitude at least $X^b$. Consequently $\operatorname{osc}_I F/M\gg_{I,L} X^b/m^L$. This statement allows cancellation between any of the terms.

**Cost model.** Consider searches that represent at least a fixed positive fraction of the unit classes, charge one entry per represented class, and charge for the largest **dense interval of consecutive candidate indices** for any represented class. Use one fixed-width real band per class. The same reasoning holds if each entry covers at most a bounded number of classes, with that factor in the constants. If the total of these charges is $T$, then $m\le T^{1+o(1)}$ by the lower bound on Euler's totient. If even one class uses a degree $b\ge2$, the preceding width bound yields

$$
T\ \ge\ X^{b/(L+1)-o(1)}\ \ge\ X^{b/(2b+1)-o(1)}\ \ge\ X^{2/5-o(1)} .
$$

For $b=2$ this gives the exponent $1/5$ in $N$. For larger fixed degrees it is stricter. The degree-three-coefficient example $aP+cQ+dQ^2$ has $b=2,L=3$, which already costs $X^{1/2-o(1)}$ on a single band with arbitrary valid stride. This bound on full-interval coverage is compatible with smaller exponents predicted when the real interval is subdivided.

If every represented law is linear, allow any supported stride, including a different one in each class. Let $g=\gcd(Aj^2-CN,m)$. The previous bounds give $H=\max(|A|,|C|)\ll_I Tmg/X$. For fixed $g\mid m$ put $U_g=K_I Tmg/X$ for a suitable constant $K_I$. If $U_g<1$ there are no pairs. Otherwise there are $O(U_g^2)$ possible signed primitive pairs, including the coordinate axes. Modulo $g>1$ both $A$ and $C$ must be units since $j,N$ are units and $\gcd(A,C)=1$. Therefore $j^2\equiv CN A^{-1}\pmod g$ gives at most $g^{o(1)}$ unit roots and at most $(m/g)g^{o(1)}$ classes modulo $m$; for $g=1$ use the trivial $m$. Summing over divisors bounds the fraction of all unit classes that can qualify by $(Tm/X)^2m^{1+o(1)}$. Positive coverage forces $T\ge X/m^{3/2+o(1)}$. Together with $m\le T^{1+o(1)}$ this again gives $T\ge X^{2/5-o(1)}=N^{1/5-o(1)}$.

The separate covering argument extends the exponent bound to adaptive shorter bands when each connected interval is charged. Dense intervals, compression by complete modular images and sparsity in an actual short range are distinct models. None of the bounds proves a general factoring lower bound. [Adaptive intervals and varying strides](../subintervals.md) · [Local images](../local_images.md) · [Earlier exact lattice projection](../../ratio_cover/projection.md) · [Quadratic-image comparisons](../../quadratic_images/README.md)

The Rust audit checked 62,480 primitive law and residue configurations against additional integer lifts, the fixed-divisor bound, and the linear maximal-stride identity. Run the following from this directory.

```sh
rustc --edition=2021 -O -C overflow-checks=yes -D warnings verify.rs -o /tmp/orbit-stride-check
/tmp/orbit-stride-check | diff - counts.tsv
```
