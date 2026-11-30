# Formal differential coefficients at a composite index

The proposed gcd uses a classical congruence for coefficients of the invariant differential of an elliptic curve. It can expose a prime divisor of the input. The computational question is how to obtain one coefficient at index comparable to the input, with its residue characteristics hidden. The sources below establish the congruence and algorithms under other input models. They give no measured acceleration for this composite-index calculation.

## Local factor criterion

Let $f(u)=u^3+au+b$ and let $p,q>3$ be distinct good primes. For odd $m$ put $h_m(t)=[x^{m-1}]f(x+t)^{(m-1)/2}$, with integer $t$. In characteristic $p$, the polynomial for $m=pq$ is the product of $f(x+t)^{(p-1)/2}$ and $f(x^p+t^p)^{(q-1)/2}$. The second factor has exponents divisible by $p$. The first has degree $3(p-1)/2<2p-1$, so only its degree $p-1$ contributes to the desired coefficient. Furthermore, translation preserves that coefficient modulo $p$. For degrees $p$ through $3(p-1)/2$, the factor $\binom{i}{p-1}$ in the translation formula vanishes modulo $p$. Thus

$$h_{pq}(t)\equiv h_p(0)h_q(t^p)\pmod p,\qquad
h_{pq}(t)\equiv h_q(0)h_p(t^q)\pmod q.$$

If $p$ is supersingular and $q$ ordinary, the gcd with $pq$ is $p$ exactly when $h_p(t)\not\equiv0\bmod q$. For $f=u^3-u$, the unshifted prime coefficient vanishes at $p\equiv3\bmod4$. For $p\equiv1\bmod4$ it equals $(-1)^{(p-1)/4}\binom{(p-1)/2}{(p-1)/4}$. For $f=u^3+1$ it vanishes at $p\equiv2\bmod3$ and otherwise equals $\binom{(p-1)/2}{(p-1)/3}$. These identities follow by expanding the binomial.

## Identification in the literature

Write $g(x)=f(x+t)/x^2=x+c+d/x+e/x^2$, where $c=3t$, $d=f'(t)$ and $e=f(t)$. Let $H(z)=\sum_{k\ge0}h_{2k+1}(t)z^k$. Choose the inverse branch $g(w)=1/z$ with $w\sim 1/z$. The constant-term formula gives $H(z)=g(w)/(w g'(w))=-z w'(z)/w$. On the elliptic curve $y^2=f(x+t)$ take the local parameter $u=-x/y$. Then $z=u^2$, $x=w(z)$ and

$$\frac{dx}{2y}=-\frac{u}{2x}dx=H(u^2)\,du.$$

Consequently $h_m(t)$ are the odd-index coefficients of the invariant differential in the chosen parameter. For coprime $p,m$ at a good prime, the Atkin–Swinnerton-Dyer congruences give $h_{pm}(t)\equiv a_p h_m(t)\bmod p$ with $a_p=p+1-\#E(\mathbb F_p)$. Sadek states the coefficient congruences in Corollary 2.1, and Honda gives their formal-group background. Coster and van Hamme obtained stronger congruences for Legendre polynomials using complex multiplication. [Sadek, Corollary 2.1](https://doi.org/10.1017/S0004972715000295) · [Honda, Theorem 5](https://www.i-repository.net/contents/osakacu/sugaku/111F0000002-00502-5.pdf) · [Coster and van Hamme](https://ir.cwi.nl/pub/1600/1600D.pdf)

At $j=1728$, $t=1$, one obtains $g=x+3+2/x$, $H(z)=(1-6z+z^2)^{-1/2}$, and $h_{2k+1}=P_k(3)=D_k$, the central Delannoy number. This is also the generalized central trinomial coefficient $[x^k](x^2+3x+2)^k$. Digit recursions for such coefficients use a specified prime radix. [Sun on $T_k(3,2)$](https://arxiv.org/abs/1008.3887) · [Henningsen and Straub, Corollary 3.1](https://arminstraub.com/downloads/pub/generalized-lucascongruences.pdf)

## An obstruction for constant-coefficient methods

Over **every field $K$ of characteristic zero or greater than three**, for every shift $t\in K$ and every squarefree short Weierstrass cubic as above, $H(z)$ is algebraic and nonrational.

To verify the constant-term formula used above, put $F(v)=1+cv+dv^2+ev^3$ and substitute $z=v/F(v)$, so $v=1/w$. The series $F(v)/(F(v)-vF'(v))$ times $dz/z$ equals $dv/v$. Taking the residue after multiplying by $z^{-k}$ gives $[v^k]F(v)^k=\operatorname{CT}g(x)^k=h_{2k+1}(t)$. The substitution has invertible linear coefficient. The resulting formula $H(z)=g(w)/(w g'(w))$ proves algebraicity.

If $H$ were rational, then $xg'(x)=R(g(x))$ for some $R\in K(X)$. The only possible poles of $xg'(x)$ are poles of $g$ itself. A finite pole of $R$ would have a preimage under $g$ over the algebraic closure, giving a pole at a point where $g$ was finite. Hence $R$ is polynomial. At infinity $g(x)\sim x$ and $xg'(x)\sim x$, so $R(X)=X+C$. Comparing the coefficients of $x^{-1}$ and $x^{-2}$ forces $2d=3e=0$. Then $t$ would be a multiple root of $f$, a contradiction.

This excludes every finite constant-coefficient recurrence with invertible leading coefficient that holds for all sufficiently large indices, including an output coordinate of powers of a fixed finite matrix. It applies modulo a composite with a prime of good reduction greater than three by reduction to that prime. It also rules out one fixed finite algebra with a linear output map that reproduces all coefficients by ordinary powers. An index-dependent algorithm, a recurrence with polynomial coefficients or an identity for the single diagonal case “modulus $N$, index $(N-1)/2$” remains possible.

## How folding changes the gcd

For $x^m=\epsilon$, with $\epsilon=\pm1$, the constant coefficient in the quotient is $\sum_j\epsilon^j[x^{jm}]g(x)^k$. When the characteristic does not divide $m$, this also equals $m^{-1}\sum_{\xi^m=\epsilon}g(\xi)^k$ in a splitting field. At $k=(pq-1)/2$ the local terms are $g(\xi)^{(p-1)/2}g(\xi^p)^{(q-1)/2}$ modulo $p$. Supersingularity forces the desired unfurled coefficient to vanish at $p$. The extra coefficients indexed by nonzero multiples of $m$ also enter the folded sum.

For instance take $N=35$, $f=u^3-u$ and $t=1$. The exact $D_{17}=1{,}425{,}834{,}724{,}419$ is $14\bmod35$, exposing 7. Folding modulo $x^2-1$ gives $(6^{17}+0^{17})/2\equiv3\bmod35$. Folding modulo $x^2+1$ gives $\operatorname{Re}((3+i)^{17})=217{,}252{,}608\equiv13\bmod35$. Both folded gcds are 1.

A second input at the same shift defeats every $1\le m\le16$ and both signs. For $N=54{,}227=211\cdot257$, $D_{105}\equiv101$ and $D_{128}\equiv2\bmod257$. The local formula gives $D_{27113}\equiv0\bmod211$ and $202\bmod257$, hence $17{,}935\bmod N$ and gcd 211. Of the 32 folded gcds, 31 equal 1. The remaining one equals $N$, because $m=1,\epsilon=-1$ evaluates at $x=-1$ and $g(-1)=0$. In PARI/GP the following checks the two small coefficients, the CRT computation, and all 32 quotient rings directly.

~~~gp
N=211*257;
D(k)=sum(j=0,k,binomial(k,j)*binomial(k+j,j));
print([D(105)%257,D(128)%257,lift(chinese(Mod(0,211),Mod(D(105)*D(128),257)))]);
for(m=1,16,forstep(e=-1,1,2,v=Mod(Mod(1,N)*(x+3+2*e*x^(m-1)),x^m-e);d=gcd(N,lift(polcoef(lift(v^((N-1)/2)),0)));if(d!=1,print([m,e,d]))))
~~~

The example fixes the curve and shift. Other shifts can produce other folded residues. The nonrationality argument concerns exact reproduction of an entire coefficient sequence.

## Multiplication on the elliptic curve

The multiplication map $[N]$ also distinguishes formal group heights if enough coefficients are available. Let $\ell\mid N$. In characteristic $\ell$, the first nonzero degree of $[\ell](u)$ is $\ell$ for an ordinary elliptic curve and $\ell^2$ for a supersingular one. The series $[N/\ell](u)$ has nonzero linear coefficient, so composition preserves this first degree. All coefficients of $[N](u)$ at degrees below $\min(p,q)$ therefore vanish modulo $N$. Any direct evaluation at the identity in a power-series ring truncated below that threshold gives the identical zero result at both factors. [Tate on the height and Hasse invariant, p. 184](https://gdz.sub.uni-goettingen.de/download/pdf/PPN356556735_0023/PPN356556735_0023.pdf)

For a supersingular reduction the $\ell$-division polynomial is a nonzero constant when the index equals the residue characteristic $\ell$. Using the available composite index $N$ yields a different map. For example, on the trace-zero reduction over $\mathbb F_p$ the points satisfy $(p+1)P=O$, hence $[pq]P=[-q]P$. If $q>p+1$, a nonidentity rational point survives multiplication by $N$, even at this supersingular prime. An evaluated division polynomial therefore has no automatic zero there from supersingularity. [González, Theorem 3.2](https://upcommons.upc.edu/handle/2117/350608)

## Available coefficient algorithms

Bostan, Gaudry and Schost accelerate products of matrices with polynomial entries using baby and giant steps. Their paper treats integer factorization and the Cartier–Manin calculation as separate applications of matrix products. The latter uses a specified characteristic. Harvey and Sutherland achieve average polynomial time by computing Hasse–Witt data simultaneously for primes through a given bound. A hidden single characteristic changes both the input and the available amortization. [Bostan, Gaudry and Schost](https://doi.org/10.1137/S0097539704443793) · [Harvey and Sutherland](https://arxiv.org/abs/1402.3246)

Bostan, Caruso, Christol and Dumas obtain logarithmic dependence on the target index for algebraic series over a perfect field of known characteristic $p$, with a dependence on $p$ that their randomized prime-field algorithm reduces to quasi-linear in $\sqrt p$. Substituting composite $N$ for the characteristic loses the Frobenius identity used by the algorithm. For example, the Delannoy recurrence $(k+1)D_{k+1}=3(2k+1)D_k-kD_{k-1}$ also needs its denominator handled. Its first noninvertible positive denominator modulo $N$ directly reveals the smallest prime factor when reached sequentially. This observation gives a trial-division stopping rule. We found no input-only fast composite-index coefficient evaluation or complete factoring benchmark for this gcd in the cited work. [Bostan, Caruso, Christol and Dumas](https://arxiv.org/abs/1806.06543)
