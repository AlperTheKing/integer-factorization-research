# Binary sections and factorial normalization for the central Delannoy number

At the shift $t=1$ of $y^2=x^3-x$, the coefficient of interest is $D_k$ at $k=(N-1)/2$, where $\sum D_kz^k=H(z)=(1-6z+z^2)^{-1/2}$. Three possible evaluation schemes have distinct obstructions. The first two concern representing a sequence at arbitrary indices. The third concerns the precision lost in a proposed normalization at the actual target index. [Derivation and small gcd examples](prior_art.md)

## Degree after reading low binary digits

Let $m=2^e$, $0\le r<m$, and $H_{m,r}(z)=\sum_{n\ge0}D_{mn+r}z^n$. Put $A=3+2\sqrt2$, $B=3-2\sqrt2$ and $\beta=A/B=A^2$. Work over an algebraically closed field $K$ of characteristic zero or odd characteristic greater than three. If $\beta^m\ne1$, then $H_{m,r}(x^m)$ has degree **exactly $2^m$ over $K(x)$**.

Indeed, for a primitive $m$th root $\zeta$ the roots-of-unity filter gives

$$
H_{m,r}(x^m)=\frac{x^{-r}}m\sum_{j=0}^{m-1}
\frac{\zeta^{-jr}}{\sqrt{(1-A\zeta^jx)(1-B\zeta^jx)}}.
$$

The square roots are the formal branches with constant term 1. The $m$ radicands have disjoint pairs of simple zeros. Zeros in the two different orbits could agree only if $A/B$ were an $m$th root of unity. A product of a nonempty subset of the radicands thus has a simple zero and cannot be a square in $K(x)$. Their independent square classes give a multiquadratic extension of degree $2^m$, with every choice of signs an automorphism. The reciprocals of the displayed square roots are linearly independent over $K(x)$: changing just one sign in a proposed relation isolates its coefficient. Thus only the identity fixes the displayed sum, whose weights are all nonzero. Its degree equals the full extension degree.

The condition holds in characteristic zero because $A/B>1$ under the real embedding. It also holds at **every supersingular prime $p>3$ for this curve**. If $p\equiv7\bmod8$, then $2$ is a square modulo $p$ and $\beta=A^2$ has order dividing the odd number $(p-1)/2$. If $p\equiv3\bmod8$, then $A^p=B=A^{-1}$ and $\beta$ has order dividing $(p+1)/2$, whose 2-adic valuation is one. Since $\beta+\beta^{-1}=34$, the equality $\beta=1$ would require $p\mid32$ and $\beta=-1$ would require $p\mid36$. In both cases the order of $\beta$ has an odd divisor greater than one.

After $e$ binary sections, an exact expression for the remaining generating function using field arithmetic and square roots requires at least $2^e$ square-root adjunctions, even after the input variable $x=z^{1/m}$ and all algebraic constants are supplied. This follows because $s$ quadratic adjunctions give degree at most $2^s$. It applies to every residue $r$, including the low bits selected by a particular $N$. It bounds materializing the whole remaining section. It gives no general lower bound for selecting its one desired coefficient.

The same geometry provides a cheap, narrower test. The branch orbits meet at a prime precisely when $\beta^m=1$. For $m=2^e$ compute $S_0=34$, $S_{e+1}=S_e^2-2$ and $\gcd(S_e-2,N)$. This is a Lucas order test. In the mixed case it can expose an ordinary factor whose local $\beta$ has power-of-two order. For $54{,}227=211\cdot257$ it gives 257 at $e=5$, although all 32 folded tests in the earlier example missed. Trying $e=0,\ldots,55$ yielded zero proper factors on the 132 published replication products. [Inputs](../reference104/replication-inputs.tsv) · [Prior Lucas comparisons](../collision104/shift.md)

## A fixed digit machine

Fix a good prime $p>3$. The generating series modulo $p$ is algebraic and nonrational: $1-6z+z^2$ has two distinct roots. Christol's theorem makes $(D_k\bmod p)_{k\ge0}$ a $p$-automatic sequence. If a finite-state machine could generate it by reading $k$ in a multiplicatively independent integer base $b\ge2$, Cobham's theorem would force the sequence to be ultimately periodic. An ultimately periodic sequence has rational generating series. For fixed $N=pq$ with distinct good primes, at least one of $p,q$ is multiplicatively independent of any proposed base $b$. Reducing a putative output modulo that prime rules out such a machine for the entire sequence modulo $N$. This includes a fixed number of residue registers updated from one digit to the next. A scheme using growing storage, or returning only $D_{(N-1)/2}$ for each $N$, has different requirements. [Christol, Kamae, Mendès France and Rauzy](https://www.numdam.org/item/10.24033/bsmf.1926.pdf) · [Cobham](https://doi.org/10.1007/BF01746527)

## Precision of the factorial normalization

The polynomial-coefficient recurrence for $D_k$ has denominator $k+1$. Define $a_k=k!D_k$. Then $a_0=1$, $a_1=3$ and

$$a_{k+1}=3(2k+1)a_k-k^2a_{k-1}.$$

It is easy to lose the desired residue by dividing at the end. For any unknown integer $u$, the data $k!u\bmod N^s$ uniquely determine $u\bmod N$ exactly when

$$s> \max\big(v_p(k!),v_q(k!)\big).$$

Indeed, two possible values of $u$ differ by a multiple of $N^s/\gcd(N^s,k!)$. They must agree modulo $N$ precisely when this quotient is divisible by $N$. At $k=(pq-1)/2$, already $\lfloor k/p\rfloor=(q-1)/2$ and $\lfloor k/q\rfloor=(p-1)/2$. Additional information specific to $D_k$ could constrain $u$ independently.

On the 132 archived inputs, summing the integer quotients $\sum_{j\ge1}\lfloor k/p^j\rfloor$ and $\sum_{j\ge1}\lfloor k/q^j\rfloor$ gives a minimum required $s$ of 29,934,871,735 and a maximum of 2,237,307,638,092,395. For a dense full-width residue, even the smallest case requires at least 265,671,986,649 bytes using $\lceil(\operatorname{bits}(N)-1)s/8\rceil$. Computing $D_k$ itself as a full integer also costs at least $k\log_2 3$ bits, since the term $3^k$ occurs in the constant term of $(x+3+2/x)^k$. [Certified input values](../reference104/replication-inputs.tsv)

If the recurrence runs sequentially with inversions, the first nonunit denominator equals $\min(p,q)$. Testing products of consecutive denominators before that point gives the classical interval-product factorization method. Its scalar products suffice. For scale, the oracle block length $\lceil\sqrt{\min(p,q)}\rceil$ ranges from 187,527 to 62,738,930 in these cases, while $\lceil\sqrt{k}\rceil$ ranges from 34,373,156,462 to 2,831,573,203,110,911. These are block lengths for square-root product evaluations. They are neither measured times nor general lower bounds. [Bostan, Gaudry and Schost](https://specfun.inria.fr/bostan/publications/BoGaSc07.pdf)
