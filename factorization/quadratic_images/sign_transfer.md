# What quadratic residues tell us about divisor and index classes

## Divisor classes from smooth relations

Suppose that $N$ is odd and that $x_j^2\equiv z_j\pmod N$, with each $z_j$ a known signed product of primes and $\gcd(x_j,N)=1$. A common factor found by this last test can be treated directly. For every odd prime $p\mid N$ the Legendre symbols satisfy $(z_j/p)=+1$. This is Legendre's quadratic exclusion method. Kraitchik used factored residues obtained from differences involving $N$. Morrison and Brillhart describe how the same residues were used both to sieve possible divisors and to form cycles yielding square congruences. They give Kraitchik's worked example from page 27 of his 1929 book. [Kraitchik, *Recherches sur la théorie des nombres*, vol. II](https://books.google.com/books?id=fYq4AAAAIAAJ) · [Morrison and Brillhart, §6(a)–(b), pp. 198–199](https://doi.org/10.1090/S0025-5718-1975-0371800-5)

Use bits $0,1$ for characters $+1,-1$. Let $s$ encode $(-1/p)$, $b$ encode $(2/p)$, and $v_q$ encode $(p/q)$ for each odd factor-base prime $q$. Write the parity row of $z_j$ as $(e_-,e_2,(e_q)_q)$. Quadratic reciprocity gives the row equation over $\mathbb F_2$

$$
\left(e_-+\sum_{q\equiv3\bmod4}e_q\right)s+e_2 b+\sum_q e_q v_q=0 .
$$

The four unit classes modulo 8 realize all four $(s,b)$ pairs. If the CRT modulus is $M=8\prod_{q\in J}q$, collect these two columns and the columns in $J$ into $A$. Write $B$ for the columns of all other odd primes in the relations. The observable sign vectors $v$ are exactly those admitting some unobserved sign vector $w$ with $Av+Bw=0$. Their codimension is

$$r=\operatorname{rank}[A\ B]-\operatorname{rank}B.$$

Indeed the map $v\mapsto Av\bmod\operatorname{im}B$ has rank $r$. Every observable sign pattern has the same number of unit CRT representatives, hence $\varphi(M)/2^r$ unit classes survive these equations over a complete period. With an independently known $p\bmod8$, substitute its two bits first and use the same rank difference on the remaining columns and the resulting consistent affine system. If the modulus omits these two bits, they must instead be eliminated along with the unobserved columns. A bound on $p$ can further change the number of integer positions.

For $N=pq'$ the usual factor-base rule $(N/q)=+1$ gives $(p/q)=(q'/q)$. Given any unit residue for $p$, choosing the cofactor residue as $N/p\bmod q$ meets this condition. A verified square modulo $N$ can impose additional information about $p$ alone. For example $16^2-221=5\cdot7$. Both $(221/5)$ and $(221/7)$ are positive. The relation independently requires $(5/p)(7/p)=+1$. The true divisors 13 and 17 have both symbols negative, while the prospective divisor 3 has opposite symbols. If 7 is unobserved, this single row gives zero observable rank for modulus $8\cdot5$.

## Exact size of a union with prescribed leading signs

Let $\ell_i$ be distinct odd primes. In coordinate $i$ choose a fixed translate $A_{i,+}$ of the squares including zero and a fixed translate $A_{i,-}$ of the nonsquares including zero. Both have size $h_i=(\ell_i+1)/2$. Put $u_i=|A_{i,+}\cup A_{i,-}|$. The shifts may differ between coordinates and signs but are shared by every word using that coordinate and sign. Stănică gives the minimizing value $u_i=\ell_i-(\ell_i-\chi_{\ell_i}(-1))/4$. The formula below also holds for every other fixed alignment. [Stănică, Propositions 3.5–3.6](https://arxiv.org/html/2611.06580v1#S3)

Suppose the permitted **leading coefficient** signatures form a nonempty affine binary code $C=c+V$. For each $s\in C$ retain the box $\prod_i A_{i,s_i}$. Select coordinates for a random set $E$ independently with probabilities $e_i=2(u_i-h_i)/u_i$. The fraction of the full product union retained is

$$
\frac{\left|\bigcup_{s\in C}\prod_i A_{i,s_i}\right|}{\prod_i u_i}
=\mathbb E_E\,2^{-\dim\{w\in V^\perp:\operatorname{supp}(w)\subseteq E\}} .
$$

To prove this, sample a cell uniformly from the product of the local unions. In coordinate $i$, exactly $u_i-h_i$ locations allow only the positive sign and the same number allow only the negative sign. The remaining $2h_i-u_i$ locations allow either. Thus $E$ indexes the uniquely signed coordinates. Conditional on $E$, their signs are independent fair bits. A cell belongs to the retained union precisely when these bits lie in the projection of $C$ onto $E$. This affine image has dimension $\dim\pi_E V$. Its codimension $|E|-\dim\pi_E V$ counts the independent characters orthogonal to $V$ supported entirely on $E$. This proves the equality for any affine offset $c$.

For one parity check with nonempty support $S$, the retained fraction is $1-\frac12\prod_{i\in S} e_i$. Two optimally aligned coordinates 5 and 7 with their signs constrained to agree retain $18/20$ cells. For 5, 7 and 11, requiring all three signs equal retains $120/160$ cells. A collection of checks with overlapping supports is accounted for by the dimension in the expectation.

The finite oracle tabulates every CRT cell and its compatible words directly, generates every affine binary code, then independently evaluates the dual-support formula. It checks all 51 codes and all 105 relative alignments for $(3,5,7)$, plus all 307 codes for each of three alignments at $(3,5,7,11)$. All 6,276 comparisons agree. [Rust verification](sign_transfer.rs)

## Which signatures transfer?

For the normalized quadratic baby index the leading character at a true residue $\sigma\equiv p\pmod\ell$ is $\chi_\ell(aN\sigma^{-3})=\chi_\ell(a)\chi_\ell(N/p)$. A divisor constraint can therefore be used directly to prune the giant residue classes $\sigma$. To apply the union formula to the baby indices one needs the resulting code of **leading** signs. For example, a parity of the cofactor signs transfers with a known right-hand side if the same parity of the coefficients $\chi_\ell(a)$ is fixed across the candidates in a table. Ordinary short-vector selection can choose a different $a$ for each $\sigma$. The factor alone then supplies no such fixed parity. Coordinates where $a=0\bmod\ell$ follow a linear or constant local image and require separate treatment. [Leading coefficient formula and selection bounds](choice_obstruction.md)

## A family with two independent characters supplied by the input

Take even $t\ge4$ and $N=F(t)=t^4-10t^2+1$. The integer $N$ alone identifies this representation: for $t\ge4$, $(t-1)^4<F(t)<t^4$, so test $t=\lceil N^{1/4}\rceil$ and verify $F(t)=N$ and even parity. Both $2t$ and 3 are coprime to $N$. The identities

$$F(t)=(t^2-1)^2-8t^2=(t^2+1)^2-12t^2$$

exhibit square roots of 2 and 3 modulo $N$ after division by $(2t)^2$. Thus every prime divisor belongs to $\{1,23\}\bmod24$. Two of the eight unit classes remain. The polynomial is the minimal polynomial of $\sqrt2+\sqrt3$ in $\mathbb Q(\sqrt2,\sqrt3)$. More generally, for a primitive integral generator of a multiquadratic field with minimal polynomial $F$, an unramified prime $p\mid F(t)$ avoiding $\operatorname{disc}(F)$ has a residue-degree-one prime above it. The extension is Galois, so $p$ splits completely. Each independent quadratic subfield therefore contributes a prescribed character.

For a cyclotomic input, if $p\mid\Phi_m(t)$ with $p\nmid m$, then $t\bmod p$ has multiplicative order $m$, hence $p\equiv1\bmod m$. The quartic family supplies its characters before sieve work. Its $O(X^{1/4})$ positive values up to $X$ form a sparse part of a general integer input range. The public small-coefficient polynomial and $x-t$ already give a common root modulo $N$ for a special number field sieve polynomial pair. Comparing factorization time on this family would require accounting for that existing advantage and for the cost of enumerating the surviving classes. The fourfold reduction proved here counts divisor classes. [Lenstra, Lenstra, Manasse and Pollard, *The number field sieve*](https://infoscience.epfl.ch/entities/publication/96196942-75ab-496b-b985-5bf2855c0d6d)

One possible extension to ordinary $N$ would search for a small $t$ and a multiplier with $N\mid F(t)$. For the fixed quartic and $X\le N\le2X$, the number of inputs having a witness $|t|\le X^\alpha$ is at most $X^{\alpha+o(1)}$: each nonzero $F(t)$ has polynomial size in $X$, hence $X^{o(1)}$ divisors. The same argument works for $X^{o(1)}$ fixed-degree polynomials of polynomial coefficient height when integer zeros are excluded. For $\alpha<1$ the covered fraction of balanced semiprimes tends to zero. Finding a small multiple of the quartic is consequently an insufficient route to broad coverage in this height range. Computing large modular roots by an independent low-cost method would have a different cost analysis. [Uniform divisor bound and denominator for balanced semiprimes](low-height.md)
