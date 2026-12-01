# A two-dimensional projection of the rank-three factoring lattice

For each unit residue $j\bmod m$, consider one quadratic polynomial from the Gao–Feng–Hu–Pan lattice. Over a fixed real interval $c\sqrt N\le P\le\sqrt N$, its relevant quotient has the form $(AP+B+CN/P)/m^2$. The coefficients $(A,C)$ run through the determinant-$m$ lattice already used by Harvey and Hittmeir. This gives both an upper bound and a counting obstruction. Every residue has a nonzero pair of height at most $\sqrt m$, while a pair of height at most $m^{1/2-\delta}$ exists for at most $m^{1-2\delta+o(1)}$ residues, for fixed $0<\delta<1/2$.

## Original construction and exact projection

In Gao–Feng–Hu–Pan, Algorithm 4.3 and Lemma 4.4, $N=pq$, $cN^\beta<p\le N^\beta$ for a constant $0<c<1$, $1/3\le\beta\le1/2$, and the lemma uses $72<m<N^{(1-\beta)/2}/2$. Take $\gcd(m,N)=1$, $j\in(\mathbb Z/m\mathbb Z)^*$, $1\le j\le m$, and $X=\lfloor N^\beta/m\rfloor$. Write $s$ for an integer inverse of $m\bmod N$, and $t=(ms-1)/N$. Unscaling the last two coordinates of their basis (4.1) gives the polynomial lattice

$$
\mathcal H_j=\{\lambda N+\mu f(z)+A f(z)^2:\lambda,\mu,A\in\mathbb Z\},
\qquad f(z)=z+js.
$$

The first polynomial singled out by Lemma 4.4 is $mz+j$. In the scaled basis its vector is $(j,mX,0)$. The lemma states that the second LLL vector has a nonzero quadratic coefficient. For the actual class $j=p\bmod m$, the input $z=(p-j)/m$ satisfies $mf(z)=p+jtN$, so $p\mid h(z)$ for every $h\in\mathcal H_j$. This is the source of the integer quotient in the algorithm. The projection below holds for any $m\ge2$ coprime to $N$, independently of these size conditions and of the order-finding step. [Gao–Feng–Hu–Pan, Eq. (4.1), Algorithm 4.3 and Lemma 4.4](https://arxiv.org/html/2512.19076v1#S4.SS1)

Write $h(z)=Az^2+bz+d$. For any real $P>0$, expansion gives

$$
\frac{m^2}{P}h\!\left(\frac{P-j}{m}\right)=AP+B+\frac{CN}{P},
\qquad B=bm-2Aj,\qquad CN=dm^2-bjm+Aj^2.
$$

To see that $C$ is integral and to describe its full range, substitute the three basis polynomials on the right. The result is

$$
C=m^2\lambda+mjt\mu+A j^2t^2N.
$$

Now $tN\equiv-1\pmod m$, so $jt$ is a unit modulo $m$. The first two terms generate $m\mathbb Z$ when $\lambda,\mu$ vary. The last term satisfies $N(Aj^2t^2N)\equiv Aj^2\pmod m$. The image of $\mathcal H_j$ is therefore exactly

$$
\Lambda_j=\{(A,C)\in\mathbb Z^2: NC\equiv j^2 A\pmod m\}.
$$

Its index in $\mathbb Z^2$ is $m$, since $N$ is invertible modulo $m$. If $A=C=0$, the equality $m\lambda=-jt\mu$ forces $\mu=km$, $\lambda=-kjt$, and $h=k(mz+j)$. Conversely every such multiple has zero image. Adding it to a polynomial shifts $h((P-j)/m)/P$ by the integer $k$, leaving its variation over $P$ unchanged. With Harvey and Hittmeir's variables $(a,b,\sigma)=(C,A,j)$, the condition on $\Lambda_j$ is exactly their Eq. (3.6). [Harvey–Hittmeir, proof of Proposition 3.3](https://arxiv.org/pdf/2105.11105#page=5)

## Width over a fixed balanced interval

For $P=u\sqrt N$, $c\le u\le1$, put $F(u)=Au+C/u$ and $H=\max(|A|,|C|)$. Let $\operatorname{osc} F=\max F-\min F$ on this *whole real interval*. Then

$$
\frac{(1-c)^2}{4}H
\ \le\ \operatorname{osc}F
\ \le\ (1-c)(1+1/c)H .
$$

For the upper bound, sum the variations of the two terms. For the lower bound, set $v=(1+c)/2$. The secant slopes on $[c,v]$ and $[v,1]$ are $s_1=A-C/(cv)$ and $s_2=A-C/v$. Both have absolute value at most $2\operatorname{osc} F/(1-c)$. Their difference gives $|C|\le 4cv\,\operatorname{osc}F/(1-c)^2$, and $A=s_2+C/v$ gives $|A|\le(2+2c)\operatorname{osc}F/(1-c)^2$. These imply the displayed lower bound.

Consequently the oscillation of $h((P-j)/m)/P$ lies between these same constants times $\sqrt N H/m^2$. The contribution of $B$ is constant. The square $[-\sqrt m,\sqrt m]^2$ has area $4\det\Lambda_j$, so Minkowski's convex body theorem gives a nonzero lattice point there. At equality this follows by applying the strict form to slightly larger squares and then using discreteness. Since $\sqrt m<m$, the congruence forces both coordinates of such a point to be nonzero. Thus every residue admits a quadratic with width $O_c(\sqrt N/m^{3/2})$.

## How many residues can do better?

For $1\le H<m$, let $J(H)$ be the set of unit residues $j\bmod m$ for which $\Lambda_j$ has a nonzero point with both coordinates in $[-H,H]$. Define $R_2(n)$ to be the number of unit square roots of 1 modulo $n$, with $R_2(1)=1$. Uniformly in the residue of the coprime integer $N$,

$$
|J(H)|\ \le\ 4H^2\sum_{g\mid m}\frac{R_2(m/g)}{g}
\ \le\ H^2 m^{o(1)}\qquad(m\longrightarrow\infty).
$$

Indeed $A,C$ must both be nonzero. Set $g=\gcd(A,m)$. The congruence implies $g\mid C$. There are at most $4\lfloor H/g\rfloor^2$ signed choices of $A/g,C/g$. The first coordinate is invertible modulo $m/g$. The equation for $j^2\bmod m/g$ has at most $R_2(m/g)$ solutions among units, since squaring is a group homomorphism. Each solution has at most $g$ lifts modulo $m$. This proves the finite bound. The Chinese remainder theorem and the prime-power counts give $R_2(n)\le 2^{\omega(n)+1}$, where $\omega$ counts distinct prime divisors. There are $m^{o(1)}$ divisors of $m$, and $2^{\omega(m)}=m^{o(1)}$, proving the asymptotic form.

For example, take $m=7$, $N=143$. The three possible values of $j^2\bmod 7$ are $1,2,4$, and $N\equiv3\pmod7$. At height 1 the congruence $3C\equiv j^2A$ requires $j^2=4$, so exactly $j=2,5$ qualify, via $(A,C)=(1,-1)$. For $j^2=1$ use $(-1,2)$, and for $j^2=2$ use $(-2,1)$. Thus the remaining classes first qualify at height 2. This example checks the projected congruence at a small modulus.

Putting $H=m^{1/2-\delta}$ gives the stated count, which is a vanishing fraction of the $\varphi(m)=m^{1-o(1)}$ unit residues. In particular, a proof using one quadratic per residue and the oscillation on a fixed-width balanced interval cannot certify a power saving over $\sqrt N/m^{3/2}$ uniformly in $j$. The statement allows an arbitrary choice of polynomial for each residue. It concerns a continuous envelope. The actual unknown factor occupies a discrete subset, and the conclusion does not cover methods sharing giant steps between several classes, dividing the interval adaptively, or changing the lattice.

## Can classes with the same short vector share the entire expression?

The projected coefficient pair can agree when two units have the same square modulo $m$. Keeping the translation term puts an additional restriction on literal reuse. Fix integers $A,B,C$ and $G(P)=AP^2+BP+CN$. This same expression is available in class $j$ precisely when

$$
2Aj+B\equiv0\pmod m,\qquad G(j)\equiv0\pmod{m^2}.
$$

Indeed these conditions are exactly integrality of the coefficients of $h(z)=G(mz+j)/m^2$. For integral $h$, evaluation at $-js$ modulo $N$ gives zero because $j-mjs$ is a multiple of $N$. Expansion in the basis $1,f,f^2$ then has constant term divisible by $N$, proving membership in $\mathcal H_j$. Shifting $B$ by a multiple of $m^2$ adds a multiple of the kernel polynomial and leaves both congruences unchanged.

In particular a fixed expression is available in at most $\gcd(2A,m)$ classes, by the first congruence alone. For odd $m$ and $\gcd(A,B,C,m)=1$, an expression available in any class has $\gcd(A,m)=1$: a prime dividing both $A$ and $m$ would divide $B$ and then $C$ by the two congruences and $\gcd(N,m)=1$. Thus it can occur in just one class. In the example $m=7$ the pair $(1,-1)$ serves both $j=2,5$, but they require different $B\bmod 7$, respectively 3 and 4. This restriction concerns equality of the entire integer expression modulo its constant quotient shift. Sharing other arithmetic between distinct expressions remains possible.
