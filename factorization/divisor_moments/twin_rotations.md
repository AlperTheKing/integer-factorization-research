# Orthogonal twins obtained by a signed coordinate permutation

Identify $(a,b,c,d)\in\mathbb Z^4$ with the integral quaternion $\alpha=a+bi+cj+dk$. Let $\alpha$ be uniformly distributed on the finite set of all such tuples of squared length $N=pq$, for distinct odd primes $p,q$. If $\beta$ is orthogonal to $\alpha$ and has the same squared length, $\beta\bar\alpha$ has zero scalar part. The diagnostic examined here computes the greatest common divisor of $N$ with all its coordinates. Integral twins in four dimensions have an established structural and enumerative theory. [Kiss and Kutas, *Cubes of integral vectors in dimension four*](https://arxiv.org/abs/1108.3113)

## The twelve universally orthogonal signed permutations

Among the 384 signed permutation matrices in four dimensions, precisely twelve always send a vector to an orthogonal one. Universal orthogonality says that the matrix is skew-symmetric. Its permutation must pair the four coordinate positions into two transpositions, with opposite signs on each pair. There are three pairings and four sign choices. These are exactly left or right multiplication by one of $\pm i,\pm j,\pm k$. Common sign has no effect on the gcd. A left multiple $\beta=u\alpha$ gives $\beta\bar\alpha=Nu$. A right multiple $\beta=\alpha u$ gives $\alpha u\bar\alpha$, whose content need not be divisible by the full $N$.

For an odd prime $r\mid N$, the integral quaternion algebra reduced modulo $r$ is isomorphic to two-by-two matrices over $\mathbb F_r$, with norm equal to determinant and conjugation equal to adjugation. For example, use $i=\left(\begin{smallmatrix}0&1\\-1&0\end{smallmatrix}\right)$ and $j=\left(\begin{smallmatrix}a&b\\b&-a\end{smallmatrix}\right)$ with $a^2+b^2=-1$ in $\mathbb F_r$. Such $a,b$ exist by intersecting the sets of squares and negative-one-minus-squares, each of size $(r+1)/2$. The four matrices $1,i,j,ij$ are independent since $a^2+b^2\ne0$ and $r$ is odd. The residue matrix $A_r$ of $\alpha$ has rank one, because $N$ is squarefree. Its adjugate therefore has image $\ker A_r$, a projective line. It follows that $A_r u\,\operatorname{adj}(A_r)=0$ if and only if the line $\ker A_r$ is fixed by $u$.

The ordered pair $(\ker A_p,\ker A_q)$ is exactly uniform on $\mathbb P^1(\mathbb F_p)\times\mathbb P^1(\mathbb F_q)$. To see this, if an integral quaternion $\gamma$ of the same norm has the same kernels, then $\gamma\bar\alpha=0\bmod p,q$. Thus $\gamma\bar\alpha/N$ is integral of norm one, and $\gamma=v\alpha$ for one of the eight integral units $v$. Conversely every such multiple has the same kernels. The nonempty fibers all have size eight. Jacobi's count gives exactly $8(p+1)(q+1)$ quaternions, so every one of the $(p+1)(q+1)$ possible fibers occurs. [Jacobi formula with proof](https://web.maths.unsw.edu.au/~mikeh/webpapers/paper72.pdf)

Write $s_r=2/(r+1)$ if $r\equiv1\bmod4$, and $s_r=0$ otherwise. Each pure coordinate unit satisfies $u^2=-1$ and is non-scalar. It has two distinct fixed lines exactly when $-1$ is a square in $\mathbb F_r$. The three sets of fixed lines for $i,j,k$ are disjoint. If two shared an eigenvector their nonzero eigenvalues would commute there, contradicting anticommutation in odd characteristic. The line at $r$ therefore has label $i,j,k$ with probability $s_r$ each, and no label with probability $1-3s_r$. Independence across $p,q$ gives:

* For one right-hand axis, a proper gcd is obtained with probability $s_p+s_q-2s_ps_q$.
* Trying all twelve transformations succeeds exactly when the two prime labels differ. The probability is $3(s_p+s_q)-12s_ps_q$.
* If both primes are $3\bmod4$, all twelve transformations fail for every input tuple. Trying the opposite product $\bar\alpha\beta$ interchanges the roles of left and right. Its success probability is the same. Testing both products has probability at most twice the displayed probability; independence between the two products is not used.

These counts use the uniform distribution on the full signed shell. Parity-normalized or biased samplers require their own distribution argument.

## All 384 signed permutations on ordinary balanced semiprimes

For each remaining matrix $T$, orthogonality of the proposed pair requires $Q_T(\alpha)=\alpha^\mathsf{T}T\alpha=0$ for a fixed, nonzero quadratic polynomial. In the box $|\alpha_j|\le\sqrt{2X}$, that equation has $O(X^{3/2})$ integer zeros. The elementary polynomial zero bound follows by treating a multivariate polynomial as univariate in one variable and inducting on its leading coefficient over the other coordinates. The same bound holds for the union over the 372 fixed matrices.

Among $X\le N\le2X$ there are $\gg X/(\log X)^2$ balanced distinct-prime semiprimes with both primes $3\bmod4$, by the prime number theorem in this fixed progression on $[\sqrt X,\sqrt{2X}]$. Each has at least $8X$ shell tuples. On this family the twelve universal matrices give no proper gcd. The mean fraction of successful tuples under all 384 permutations, taking uniform inputs from this population and uniform signed tuples within each input, is consequently $O((\log X)^2/\sqrt X)$. This bound charges every exceptional orthogonal pair as if it succeeded. In particular, a positive fraction of the inputs cannot sustain a fixed positive uniform-tuple success probability along an unbounded sequence of ranges. The estimate permits occasional successful exceptional pairs. It does not cover nonlinear constructions or a sampler explicitly concentrated on the exceptional loci.

## A classification that also covers biased samplers

For any signed permutation $T$, let $t=T(1)$, one of the eight integral units. Then $t^{-1}T$ fixes 1 and acts as a signed permutation of the three imaginary coordinates. After composing with conjugation if necessary, this is a proper cube rotation. Consequently
$$T(\alpha)=t h\alpha^*\bar h/H,\qquad H=\operatorname{Norm}(h),$$
where $\alpha^*$ is $\alpha$ or $\bar\alpha$ according to the orientation of $T$. One representative $h$ for each of the 24 proper cube rotations can be chosen from the following table. The rotations are distinct because conjugation by nonzero quaternions agrees only for proportional quaternions, and they preserve the coordinate axes by direct multiplication.

| Quaternion representative | Number | $H$ |
|---|---:|---:|
| $1$ | 1 | 1 |
| $i,j,k$ | 3 | 1 |
| $i\pm j,i\pm k,j\pm k$ | 6 | 2 |
| $1\pm i,1\pm j,1\pm k$ | 6 | 2 |
| $1\pm i\pm j\pm k$ | 8 | 4 |

**Orientation preserving.** The content of $T(\alpha)\bar\alpha$ at $r>3$ is determined by whether $\bar h$ preserves $\ker A_r$, as $th/H$ is invertible there. For nonscalar $h$, the characteristic polynomial discriminant of $\bar h$ is $-4$ times the squared length of its imaginary part. The three possible square classes of this discriminant are $-1,-2,-3$. All three are nonsquares at $r\equiv23\bmod24$. Thus if every prime factor is 23 modulo 24, every orientation-preserving signed permutation gives gcd $1$ for nonscalar $h$ and $N$ for scalar $h$. This holds for every tuple, even if orthogonality is waived.

**Orientation reversing.** Write $u=th$ and $v=\bar h$. The quaternion trace is twice the real part. Cayley–Hamilton, or the identity $a+\bar a=\operatorname{tr}(a)$ applied to $v\bar\alpha$, gives
$$
H\,T(\alpha)\bar\alpha
=u\left(\operatorname{tr}(v\bar\alpha)\bar\alpha-N\bar v\right).
$$
Orthogonality is equivalent to
$$
\operatorname{tr}(u\bar\alpha)\operatorname{tr}(v\bar\alpha)
=Nc,\qquad c=\operatorname{tr}(u\bar v)=\operatorname{tr}(t h^2).
$$
The finite table above gives $c\in\{0,\pm2,\pm4\}$. If $c=0$, one of the two traces on the left vanishes. When $\operatorname{tr}(u\bar\alpha)=0$, the resulting twin is $\alpha(-\bar u v/H)$; the multiplier is a pure norm-one rational quaternion with dyadic denominator. If $x^2+y^2+z^2=4^k$, then the three integers $x,y,z$ are even whenever $k\ge1$, by reduction modulo four. Descent shows the multiplier is $\pm i,\pm j$ or $\pm k$. When $\operatorname{tr}(v\bar\alpha)=0$, the twin is $(-u\bar v/H)\alpha$, another universal rotation. These cases already occur among the twelve.

If $c\ne0$ and $H=1$, both traces on the left are even, but $c=\pm2$ and $N$ is odd. For $H=2$ one has $c=\pm4$ and $u=\pm v$ by equality in Cauchy–Schwarz. The equation would imply $N$ is a square. Thus only $H=4$ remains. Both $u$ and $v$ have four entries $\pm1$. Replacing $v$ by its negative in the trace equation if needed, they have dot product two and differ at exactly one coordinate. After signs are absorbed in the coordinates, write $\alpha=(a,b,d,x)$ up to permutation and let $A=a+b+d$. The trace equation reduces to
$$
(A+x)(A-x)=N.
$$
Both factors have absolute value at most $2\sqrt N<N$ for $N>4$, so they give $p,q$ directly, with a common choice of sign and an optional exchange. In particular $|x|=(q-p)/2$. Also $a^2+b^2+d^2=N-x^2$ and $A^2=N+x^2$. Substitution in $3(a^2+b^2+d^2)-A^2$ shows that
$$
(a-b)^2+(a-b)(b-d)+(b-d)^2=M,\qquad M=N-2x^2=\frac{4pq-p^2-q^2}{2}.
$$
Thus generating a useful reversing twin outside the universal rotations already gives a difference-of-squares factorization in two integer linear forms. A nonnegative Eisenstein norm $M$ is a necessary condition. If an odd prime $r\equiv2\bmod3$ divides $z^2+zw+w^2$, it divides both $z,w$: otherwise $z/w$ would give a nontrivial cube root of unity modulo $r$. Hence such an $r$ must occur with even valuation in every positive represented $M$.

The condition also suffices for existence of an $H=4$ reversing twin that splits $N$. Suppose $M=z^2+zw+w^2$, set $A=(p+q)/2$ and $x=(q-p)/2$. Since $M=A^2-3x^2$, one has $(z-w)^2=A^2\bmod3$. Change the signs of $z,w$ together if needed so that $z+2w=A\bmod3$. Take $d=(A-z-2w)/3$, $b=d+w$ and $a=b+z$. They have sum $A$ and sum of squares $(A^2+2M)/3=N-x^2$. For $\alpha=x+ai+bj+dk$, put $h=1+i+j+k$ and $T(\alpha)=h\bar\alpha\bar h/4$. This is a fixed signed permutation. The two traces in its orthogonality equation are $2(x+A)$ and $2(x-A)$, with $c=-4$, so the pair is orthogonal. The latter trace equals $-2p$; the formula for $4T(\alpha)\bar\alpha$ gives zero modulo $p$ and a nonzero matrix modulo $q$, since $h$ is invertible and $\bar\alpha\ne0$ there. Hence the gcd is $p$. This equivalence is an existence criterion involving the unknown gap. It does not give a procedure to obtain $M$ from $N$ alone. The sign restriction $M\ge0$ also requires $q/p\le2+\sqrt3$.

**A positive-density obstruction for every signed permutation.** For $p,q\equiv23\bmod24$ the preserving cases and universal twins above cannot split. Also exclude the $H=4$ branch if $v_{11}(4pq-p^2-q^2)=1$. The unit ratio $t=p/q\bmod121$ then satisfies $v_{11}(4t-t^2-1)=1$. There are two simple roots $7,8\bmod11$, and each has exactly ten lifts that vanish to order precisely one. Thus 20 of the 110 unit ratios modulo 121 give this obstruction. For example, $N=50,233=191\cdot263$ has $M=47,641=11\cdot4,331$ with $11\nmid4,331$. None of its 405,504 signed four-square tuples yields a proper content gcd from any orthogonal signed permutation.

If $p,q$ are drawn independently from the primes in $[Y,2Y]$, with the negligible diagonal excluded, the simultaneous restrictions modulo 24 and 121 have limiting probability $1/352$ by the prime number theorem in fixed arithmetic progressions. These inputs have factor ratio at most two.

There is also an asymptotic amplification. Every fixed prime $r\equiv11\bmod12$ is inert for the Eisenstein norm. By quadratic reciprocity $3$ is a nonzero square modulo $r$, so $4t-t^2-1$ has two simple unit roots modulo $r$. Exactly $2/r$ of the unit ratios modulo $r^2$ give valuation one. For any finite list of these primes, the limiting upper density of balanced prime pairs that survive every test is the product of $1-2/r$ by CRT and the same prime number theorem. The reciprocal sum over this arithmetic progression diverges. Sending the finite cutoff to infinity after the input-size limit shows that the exceptional reversing branch can exist only on a set of prime pairs of limiting density zero. The same conclusion holds conditional on $p,q\equiv23\bmod24$, since every auxiliary $r$ is coprime to 24. In this latter class, of limiting probability $1/64$, almost every modulus admits **no** successful signed-permutation twin for **any** shell tuple. This statement concerns the chosen signed-permutation family. An independently generated orthogonal twin with more general coordinates need not arise from one of these maps.

## How many useful twins exist?

For every odd squarefree $N$ and any integral orthogonal twin pair, the failure of the single content gcd implies that the twin is universal. At $r\mid N$ both $A$ and $B$ are rank one. In bases in which $A$ has a single nonzero diagonal entry, orthogonality $\operatorname{tr}(B\operatorname{adj}A)=0$ forces the opposite diagonal entry of $B$ to vanish. Rank one forces either its off-diagonal entry above that position or its counterpart below to vanish. Intrinsically, the rulings of the rank-one quadric imply that either the kernels agree ($B\operatorname{adj}A=0$), or the images agree ($\operatorname{adj}A\,B=0$). Equivalently, the mixed coefficient of $\det(A+tB)$ vanishes, so the entire pencil consists of singular matrices. If the gcd is one, the images must agree for all $r$, and $\bar\alpha\beta/N$ is an integral norm-one pure unit. If the gcd is $N$, then $\beta\bar\alpha/N$ is such a unit. Thus every twin outside the twelve gives a proper divisor. Some of the twelve can themselves yield a proper divisor when a prime is 1 modulo four, as quantified above.

If all $r\mid N$ are $3\bmod4$, the rulings cannot both agree at any $r$. Indeed $\beta=\lambda\alpha\bmod r$ would give
$$r^2\operatorname{Norm}((\beta-\lambda\alpha)/r)=N(1+\lambda^2)$$
by norm equality and orthogonality. Since $N$ is squarefree, this would require a square root of $-1\bmod r$.

In this case every fixed $\alpha$ has exactly six twins with each possible divisor $g\mid N$ as its content gcd. To prove this, put $m=N/g$. Choose an integral quaternion $a$ of norm $m$ whose images at the primes dividing $m$ match those of $\alpha$. Such a choice exists because the same fiber argument as above, with images in place of kernels, counts eight representatives of squarefree norm $m$ for each possible tuple of lines. For $m=1$ use $a=1$. Then $b=\bar a\alpha/m$ is integral of norm $g$, and $\alpha=ab$.

For each pure integral unit $e$ put $\beta=a e b$. This is a twin and $\beta\bar\alpha=g\,a e\bar a$. At every $r\mid m$, the nonsquare $-1$ guarantees that $e$ fixes no line, so the gcd is exactly $g$. Conversely, any twin with gcd $g$ shares the kernels of $\alpha$ at primes of $g$ and its images at primes of $m$. Since $a$ is invertible at primes of $g$ and $b$ at primes of $m$, the matrix products $\beta\bar b$ and $\bar a\beta$ vanish respectively at those primes. Thus $e=\bar a\beta\bar b/N$ is integral, has norm one and has zero scalar part by cyclicity of the trace. This recovers exactly the six choices above.

For two such primes, each shell tuple has 24 twins. Twelve yield the two proper factors and twelve are the universal rotations. The uniform-twin success probability would be one half even on the hard class above. For squarefree $N$ with $k$ such prime factors, each shell tuple has $6\cdot2^k$ twins with probability $1-2^{1-k}$ for a nontrivial gcd under uniform choice of a twin. These counts agree with the global ordered-pair enumeration of Kiss and Kutas. The construction in this proof uses the divisor to locate its six witnesses. It does not supply a uniform-twin sampler from $N$ alone. [Kiss and Kutas, Theorem 1.3](https://arxiv.org/pdf/1108.3113)

The broader change-of-basis invariant also explains why a rational orthogonal transformation of a universal pair, defined modulo every prime of $N$, cannot generate a genuinely new successful pair. The sign of its determinant specifies the same preservation or exchange of the two rulings at every prime. [Both content invariants and the Hodge-star proof](twins.md)
