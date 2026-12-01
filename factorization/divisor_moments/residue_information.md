# Information in ordinary and mixed divisor moments

Let $N=pq$ for distinct odd primes. The following claims concern the information in the specified observations. Testing a formula against known factors does not supply a method to compute that observation from a large arbitrary integer.

## Ordinary moments at any modulus

Write $s=p+q$ and $\sigma_j(N)=\sum_{d\mid N}d^j$. For every $j\ge1$,
$$
\sigma_j(N)=1+N^j+D_j(s,N),\qquad
D_0=2,\quad D_1=s,\quad D_{j+1}=sD_j-ND_{j-1}.
$$
The recurrence follows by multiplying $p^j+q^j$ by $p+q$. It is an integer polynomial identity and survives reduction modulo every integer $m$. Thus $N\bmod m$ and $\sigma_1(N)\bmod m$ determine all ordinary moments there. Fixing $N\bmod m$ and observing the full list imposes exactly the same local conditions as observing $\sigma_1$. A high exponent can be computationally preferable only if its residue is independently cheaper to obtain. [Related modular-hyperbola image counts, Bower et al.](https://arxiv.org/abs/1212.2930)

For an odd prime $\ell\nmid N$ and a single observed exponent $j$, let $g=\gcd(j,\ell-1)$ and $h=(\ell-1)/g$. The local alternatives are the units $a$, with paired cofactor $N/a$. Put $u=a^j,\ v=(N/a)^j$. Their product is known, and the moment gives $u+v$. Consequently there are exactly $g$ choices of $a$ if $u=v$, and exactly $2g$ otherwise. Each distinct root of the quadratic has exactly $g$ antecedents in the power map. For $g=1$, raising the unordered pair to the inverse exponent modulo $\ell-1$ recovers the original pair. For $j=1$ the number of distinct attainable sums is $(\ell+(N/\ell))/2$, by counting the fixed points of $a\mapsto N/a$.

The moment is forced by $N\bmod\ell$ for all formal unit divisors in exactly two cases. For $h=1$ it is $4\bmod\ell$. For $h=2$ and $N^j=-1\bmod\ell$ it is zero. Indeed a constant sum would place the entire power subgroup of size $h$ among the roots of one monic quadratic. When $h=2$, its elements are $1,-1$, so their trace values $1+N^j$ and $-1-N^j$ coincide only in the stated case.

## Repeated roots and several auxiliary primes

At $\ell^k\mid m$, put $v=\min(k,v_\ell(p-q))$. Given the true trace and product, the number of admissible oriented local residues $x$ is
$$
\#\{x:(x-p)(x-q)=0\bmod\ell^k\}=
\begin{cases}
2\ell^v,& k>2v,\\
\ell^{\lfloor k/2\rfloor},& k\le2v .
\end{cases}
$$
This includes $\ell=2$ when both factors are odd. In the first case one difference must have valuation greater than $v$ and the other exactly $v$. Thus $x$ lies in the disjoint classes of $p,q$ modulo $\ell^{k-v}$. In the second case the condition is exactly $x=p\bmod\ell^{\lceil k/2\rceil}$. CRT multiplies these fiber sizes. This is a count of formal roots, and ignores global size or divisibility information.

For squarefree $m$ with $r\ge1$ local pairs of distinct roots, there are $2^r$ orientations and $2^{r-1}$ unordered pairs of residues mod $m$. Every list of ordinary moment residues permits each one. The sum itself can of course be reconstructed as an integer if the available modulus exceeds the known archimedean width. [Width bound](README.md)

## Exactly which interactions distinguish orientations?

For one fixed set of distinct local pairs, label the choices by $\epsilon_i\in\{+1,-1\}$. The two factors correspond to $\epsilon$ and $-\epsilon$. Subtract the directly computable contributions of $1,N$ from a scalar weighted divisor sum. The remaining observation is $f(\epsilon)+f(-\epsilon)$. In the real Fourier expansion on the sign cube this doubles every even-order coefficient and annihilates every odd-order coefficient. The claim follows separately on each basis function $\prod_{i\in S}\epsilon_i$. In particular, measuring parity products with even support rows in a binary matrix $A$ leaves exactly $2^{r-1-\operatorname{rank} A}$ unordered orientations. A connected tree of pair products suffices.

There is a universal separability test as well. For a function $f$ on a product of local sets with values in an additive abelian group, $f(x)+f(y)$ is invariant under every coordinate swap between $x,y$, for **all** formal local pairs, exactly when $f=c+\sum_i f_i(x_i)$. Each such sum is invariant. Conversely fix a reference tuple $o$ and interchange coordinate $i$ between $x$ and $o$. The equality gives $f(x)=f(x\text{ with }x_i=o_i)+f(o\text{ with }o_i=x_i)-f(o)$. Iterating proves separability. This universal assertion allows coincident reference coordinates. The sign-cube parity statement above applies to an individual set of distinct roots.

Choose odd primes $\ell_i$ with $(N/\ell_i)=-1$. At each such prime the two local factors have opposite Legendre signs, so a sign identifies the local factor if the unordered pair is known. Define $\chi_i(d)=(d/\ell_i)$. The mixed sum
$$
A_{ij}=\sum_{d\mid N}\chi_i(d)\chi_j(d)
=(1+\chi_i(p)\chi_j(p))(1+\chi_i(q)\chi_j(q))
$$
is either zero or four. Four means that the two signs at $p$ agree; zero means they differ. With $\ell^*=(-1)^{(\ell-1)/2}\ell$ and $D=\ell_i^*\ell_j^*$, reciprocity gives $(D/p)=\chi_i(p)\chi_j(p)=(D/q)$. Hence $A_{ij}=4$ iff $D$ is a square modulo $N$. The Jacobi symbol $(D/N)$ is positive in both cases. A previously known modular square root of $D$ supplies a positive edge. The same sum counts ideals of norm $N$ for the quadratic field of fundamental discriminant $D$ by the Euler factors at the two unramified primes. This connection puts an explicit price on the proposed edge: deciding its value is exactly this small-discriminant quadratic-residuosity decision. The identity makes no hardness claim. [Green and Soundararajan, §3, quadratic-field ideal counts](https://arxiv.org/abs/2401.04817)

If direct local signs fail to separate some pairs, a general numerical weight still suffices. For each known distinct pair choose a local function $f_i$ with values $+1,-1$ at its two roots; extend it in any computable way to the other residues. Put $H(d)=\sum_{i=0}^{r-1}2^i f_i(d)$, and $F=\sum_{d\mid N}H(d)^2$. Then
$$
H(p)^2=(F-H(1)^2-H(N)^2)/2 .
$$
Its two signed integer square roots yield the complementary orientation masks $(H(p)+2^r-1)/2$. A single $O(r)$-bit mixed measurement can therefore supply all $r-1$ orientation bits. Expanding the square shows exactly which cross-coordinate contributions must be evaluated. Implementing these functions of whole residues within a multiplication network requires additional work beyond the independent bit weights used for ordinary moments. No accelerated evaluator for $F$ on general inputs is established here.

## Availability of small-discriminant norms on balanced semiprimes

Green and Soundararajan proved that almost all ordinary integers up to $X$ are of the form $x^2+d y^2$ for some $d\le(\log X)^{\log 2+\epsilon}$. Their density result does not directly give a density on the zero-density subset of balanced semiprimes. For that sampling model a fixed-family calculation is possible. [Green and Soundararajan, Theorem 1.1 and Corollary 1.2](https://arxiv.org/abs/2401.04817)

Take the imaginary quadratic fields of discriminants $-3,-4,-7,-8,-11,-19,-43,-67,-163$. Each has class number one; one may check that the principal form is the only reduced primitive positive form of its discriminant by enumerating $|b|\le a\le c$, $b^2-4ac=D$, with $3a^2\le|D|$. For distinct unramified primes $p,q$, there is an integral element of norm $N=pq$ precisely when both split in that field. Indeed an inert prime has even exponent in every ideal norm. When both split, a product of one prime ideal over each has norm $N$, and in class number one the ideal is principal. In integral coordinates these norms are $x^2+y^2$, $x^2+2y^2$, or $x^2+xy+(1-D)y^2/4$ according to the fundamental discriminant. [Binary quadratic form and ideal correspondence](https://arxiv.org/abs/2401.04817)

For a prime sampled uniformly in $[X,2X]$, the nine quadratic characters have independent limiting fair signs by CRT and the prime number theorem in fixed arithmetic progressions. The seven odd discriminants have pairwise coprime odd prime conductors; the two characters at 2 take four different pairs on the four units mod 8. Sample two distinct primes independently from that interval, conditioned on distinctness. The number of fields in which their product is a principal norm consequently converges in distribution to $\operatorname{Binomial}(9,1/4)$. In particular the limiting share with at least one representation is $1-(3/4)^9\approx92.49\%$. The existing nine-field CM selection experiment used the different event in which the two local signs disagree. Here they must both be positive. [Nine character distributions and input model](../hasse104/README.md)

On the 132 archived 72–104-bit balanced semiprimes, evaluation at the certified factors detects at least one eligible field in 124 cases and at least two in 91. The histogram for zero through six eligible fields is $8,33,36,35,10,8,2$. This diagnostic used the known primes. An input-only Jacobi test rules out a field when the two signs differ. A positive Jacobi symbol still leaves open whether both split or both are inert. An independently exhibited representation resolves this uncertainty. Restricting both coordinates to very low height would lose coverage by the separate counting argument. No competitive general-input witness finder is supplied here. [Frozen inputs](../reference104/replication-inputs.tsv) · [Low-height certificate theorem](../quadratic_images/low-height.md)

## Independent finite checks

The standalone Rust control verified 145,088 prime-field power observations against direct powering, and 33,157 ordered unit-pair instances against exhaustive trace/product fiber sizes over 18 prime powers including powers of two. On 270 small distinct-prime products, it formed the mixed second moment by enumerating the divisors independently. Every decoded sign mask matched one of the true complementary orientations. In 1,623 pairwise comparisons, direct search for square roots of $D$ modulo $N$ agreed with the mixed character sum. All 4,851 unramified small prime-pair/field checks also compared the two-character splitting test against direct enumeration of integral solutions of the binary norm equation. [Rust control](residue_information.rs)

~~~sh
rustc --edition=2021 -O -C overflow-checks=yes -D warnings residue_information.rs -o /tmp/divisor-residue-information
/tmp/divisor-residue-information
~~~
