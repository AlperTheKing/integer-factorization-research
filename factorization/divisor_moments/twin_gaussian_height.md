# The Gaussian height of an integral quaternion twin

Fix an integral quaternion $A$ of positive odd norm $N$. Write $g$ for the gcd of $N$ and the coordinates of $B\bar A$ for an integral twin $B$. The Gaussian line describing this twin has a primitive generator $u=(u_1,u_2)^t$ with height $D=|u_1|^2+|u_2|^2$. Then

$$\frac{D}{\gcd(D,2)}=\frac{N}{g}.$$

In particular, for $N=pq$ with distinct odd primes, a line giving a proper content has height $p,2p,q$ or $2q$. A search that proposes explicit primitive Gaussian lines can test $\gcd(D,N)$ before constructing the twin. This test may also find a factor from a line that does not lift. Thus one open algorithmic question is how to produce heights sharing a factor with $N$ at low cost. Merely replacing the ternary search variables by Gaussian ones leaves this question open.

The rational sphere parametrization belongs to the classical theory of Pythagorean quadruples. Here it identifies the denominator at a fixed first vector. [Frisch and Vaserstein](https://arxiv.org/abs/1106.3493) · [Kiss and Kutas on integral twins](https://arxiv.org/abs/1108.3113)

## The line and the integrality test

Put $z=a+ib$ and $w=c+ie$ for $A=(a,b,c,e)$ and represent it by

$$ M=M(A)=\begin{pmatrix}z&w\\-\bar w&\bar z\end{pmatrix},\qquad MM^*=M^*M=NI. $$

This convention respects quaternion multiplication. Orthogonality and equal norms mean that $Q=B\bar A/N$ is a pure quaternion of norm one. The Gaussian-rational matrix $iM(Q)$ is Hermitian, traceless, and has square $I$. Its positive eigenline has a primitive Gaussian generator $u$, unique up to a Gaussian unit. Conversely every Gaussian-rational line gives a rational twin, since

$$ P=uu^*/D,\qquad M(B)=-i(2P-I)M. $$

Indeed $-i(2P-I)$ represents a pure unit quaternion. The displayed formula gives Gaussian integral entries for $M(B)$ exactly when $D$ divides both entries of $2M^*u$ in $\mathbb Z[i]$. For necessity, divisibility of all entries of $2uu^*M$ implies divisibility of $2u^*M$ by multiplying by any Gaussian Bézout row $t$ with $tu=1$. Sufficiency follows by multiplication by $u$ and conjugate transpose as appropriate.

To find the reduced denominator of $2P-I$, put $C=2uu^*-DI$. No odd prime integer $r$ can divide $D$ and all entries of $C$. Otherwise it divides every entry of $uu^*$ as a Gaussian integer, contrary to $tuu^*t^*=1$. If $D$ is even, both coordinate norms must be odd because primitive Gaussian coordinates cannot both be multiples of $1+i$. Each odd norm is 1 modulo 4, so $D$ is 2 modulo 4 and $C$ is even. This proves that the reduced common integer denominator of the Hermitian entries equals $D/\gcd(D,2)$. Multiplying by $-i$ preserves this denominator. The rational quaternion $Q=B\bar A/N$ has reduced denominator $N/g$, which proves the formula for every integral twin.

## What full-modulus lattice reduction sees

The complex congruence lattice already has an orthogonal basis,

$$ \{u\in\mathbb Z[i]^2:M^*u\in N\mathbb Z[i]^2\}=M\mathbb Z[i]^2. $$

One inclusion follows from $M^*M=NI$. In the other direction $M^*u=Nv$ gives $u=Mv$. Hence its nonzero squared lengths are $N$ times sums of four squares and its minimum is exactly $N$. Dividing a lattice column by a common Gaussian factor can shorten it. At an odd squarefree norm whose prime factors are all 3 modulo 4, the two entries of each original basis column already have Gaussian gcd a unit. Indeed the norm of any common divisor must divide the column's squared length $N$, and every Gaussian prime above those rational primes has norm $r^2$.

There is also an exact cost model for trying arbitrary lines. Suppose $N=pq$ with distinct $p,q\equiv3\bmod4$, and sample independently uniform projective lines modulo $p$ and $q$. A primitive Gaussian vector reduces to a nonzero vector at either prime. Over $\mathbb F_{r^2}$ the reduction of $M^*$ has rank one, so exactly one of $r^2+1$ lines satisfies $M^*u=0$. Using the gcd of the two entries of $M^*u$ in $\mathbb Z[i]$ thus distinguishes the two primes with probability

$$\frac{1}{p^2+1}+\frac{1}{q^2+1}-\frac{2}{(p^2+1)(q^2+1)}.$$

This is a statement under the stated distribution. Sampling lines conditioned on isotropy or with correlations requires a different analysis.

## Exact finite control

For each of 13 odd norms, a scalar Rust verifier takes every four-square start with nonnegative coordinates in increasing weak order. It enumerates all admissible primitive Gaussian lines up to units, applies the divisibility test, constructs $B$, and compares the entire set to direct four-coordinate shell enumeration. All 46 starts and 1,250 twins agreed, including 776 cases with $1<g<N$. The inputs include nonsquarefree norms. These counts measure correctness only. [Rust verifier](twin_gaussian_check.rs)

~~~sh
rustc --edition=2021 -O -C overflow-checks=yes -D warnings twin_gaussian_check.rs -o /tmp/twin_gaussian_check
/tmp/twin_gaussian_check
~~~
