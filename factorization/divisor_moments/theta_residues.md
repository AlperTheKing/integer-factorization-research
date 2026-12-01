# Which divisor-sum residues are available from the input?

Let $N=pq$ with distinct odd primes $p,q>3$. There are three different pieces of information here: the residue of the product $N$, the existence of a representation by a binary quadratic form, and a representation of $N$ by four squares. Their exact implications can be derived for this input family.

## The largest modulus determined by a public product residue

Fix $m\ge1$ coprime to $N$. Consider all pairs of units $x,y$ modulo $m$ with $xy=N\bmod m$. Then $(1+x)(1+y)$ is the same for every such pair if and only if
$$
m\mid D(N),\qquad D(N)=4\cdot2^{[N\equiv3\bmod4]}\cdot3^{[N\equiv2\bmod3]}.
$$
The common answer in these cases is zero modulo $m$. The theorem concerns rules using only the product residue. A method using the full integer can extract other information.

**Proof.** Compare $x,N/x$ to $1,N$. The difference between the two values is $(x-1)(x-N)/x$. Test independently at each prime power using the Chinese remainder theorem. Above 3, at most two roots modulo a prime cannot cover all of its nonzero residues. At 3 the two roots cover the units precisely when $N=2\bmod3$. In this case $x=4$ makes the product divisible by 3 exactly once. For the dyadic part write $x=1+2u,N=1+2v$. The numerator becomes $4u(u-v)$. If $v$ is even, odd $u$ attains valuation two. If $v$ is odd the numerator is always divisible by eight, and $u=2$ attains valuation three. In either case these are uniform lower bounds including the vacuous smaller moduli. Finally $D(N)\mid2(N+1)$, the value for $x=1$. Each permitted pair of unit classes can be realized by distinct primes away from 2 and 3 using Dirichlet's theorem. These can be prime factors of different integers in the same prescribed progression.

For an odd prime $\ell\ge5$, even specifying the quadratic characters of both factors modulo $\ell$ does not in general determine the next answer. Compare $(1,1)$ with $(u,u^{-1})$ for any square $u\ne1\bmod\ell$. Both have product one and two positive characters, but the sums differ by $(u-1)^2/u\ne0$. Other finitely many local conditions at coprime moduli may be held fixed by CRT. Congruence methods for modular forms that accept the prime factorization of the coefficient index do not provide it as an output. [Bruin, computing coefficients of modular forms](https://pub.math.leidenuniv.nl/~bruinpj/coefficients.pdf)

## Exactly what a positive binary norm test would give

Let $r_4(N)$ be the number of ordered, signed representations by four squares, $r_2(N)$ the corresponding count for $a^2+b^2$ and $r_{1,3}(N)$ the count for $a^2+3b^2$. Jacobi's formulas and Lorenz's binary-form formula give
$$
r_4(N)=8\sigma_1(N),\qquad
r_2(N)=4\sum_{d\mid N}\chi_4(d),\qquad
r_{1,3}(N)=2\sum_{d\mid N}\chi_3(d)
$$
at odd $N$, where $\chi_4,\chi_3$ take value $+1$ at the residue 1, $-1$ at the residue $-1$, and zero on nonunits. The Eisenstein integer norm $a^2+ab+b^2$ has $6\sum_{d\mid N}\chi_3(d)$ representations. Above an odd norm, each orbit under multiplication by the six units has exactly two elements whose second Eisenstein coordinate is even. These correspond to elements $x+y\sqrt{-3}$ of norm $x^2+3y^2$. [Hirschhorn's derivation of the three formulas](https://web.maths.unsw.edu.au/~mikeh/webpapers/paper72.pdf) · [Divisor sums and the Eisenstein theta series](https://doi.org/10.1016/j.jnt.2020.11.014)

| Input information | Representation count | Consequence for the moment |
|---|---:|---:|
| $p\equiv q\equiv1\pmod3$ | $r_{1,3}=8$ | $\sigma_1(N)=1\bmod3$ |
| At least one prime is $-1\bmod3$ | $r_{1,3}=0$ | $\sigma_1(N)=0\bmod3$ |
| $p\equiv q\equiv1\pmod4$ | $r_2=16$ | $\sigma_1(N)=4\bmod8$ |
| At least one prime is $-1\bmod4$ | $r_2=0$ | $\sigma_1(N)=0\bmod8$ |

For an equal-residue pair $p\equiv q\equiv s\pmod m$ with $s$ a unit, an independently observed value of $s$ also determines $p+q\bmod m^2$. Indeed, $s(p+q)-s^2-N=-(p-s)(q-s)$. Thus the split/split versus inert/inert choice at $N=1\bmod3$ specifies the first moment modulo nine, and the corresponding choice at $N=1\bmod4$ specifies it modulo sixteen. If both positive norm predicates hold, then $p\equiv q\equiv1\pmod{12}$ and $\sigma_1(N)=2(N+1)\bmod144$. The extra digits follow algebraically from the same observed classes. No low-cost general norm decision procedure is established by the identities.

## Uniform four-square samples and rational rotations

A cyclic permutation of the last three coordinates partitions the ordered representations into fixed points $(a,b,b,b)$ and orbits of size three. It follows that $r_4=r_{1,3}\bmod3$. The congruence yields the same result as reducing the theta power by the Frobenius identity $\theta(z)^4=\theta(z)\theta(z^3)\bmod3$. Computing a coefficient by this identity reduces to counting the binary representations.

A uniform four-square representation lies in a specified coordinate two-plane with probability $2/\sigma_1(N)$ for the Gaussian split/split case and zero otherwise. All six coordinate two-planes together give $12/\sigma_1(N)$, since $N$ is nonsquare and each of their representations has exactly two nonzero coordinates. For one specified plane $(a,b,b,b)$ the analogous probability is $1/\sigma_1(N)$ in the Eisenstein split/split case and zero otherwise. If all signed coordinate permutations of that plane are allowed, there are sixteen distinct planes (four singleton positions, four relative sign choices). Their integer representations are disjoint, because three equal absolute values determine the singleton and all four coordinates are nonzero. The exclusions use the assumptions that $N$ is odd, non-square, and not three times a square. Their combined probability is $16/\sigma_1(N)$.

A list of rational orthogonal changes of coordinates extends this count. Suppose one of the matrices has denominator $h$ and its image is tested for either specified binary plane. Multiplication by $h$ sends any successful tuple injectively into the corresponding integral binary representations of $h^2N$, even when its rotated coordinates were not integral. The two bounds $r_2(v)\le4\tau(v)$ and $r_{1,3}(v)\le6\tau(v)$ hold for every $v>0$, by the cited Dirichlet character formulas, including Lorenz's extra dyadic term for even $v$. For $h\le N^C$ with fixed $C$, the uniform divisor bound $\tau(h^2N)=N^{o(1)}$ applies. Thus $T$ prescribed rational transforms have probability at most $T N^{-1+o(1)}$ under uniform sampling. In fact these particular binary planes give a bound independent of the denominator. Let $P$ be a rational plane whose Gram determinant in a rational basis has square class $d=1$ or $3$. This condition includes every rational orthogonal preimage of the corresponding coordinate plane. If $P$ has an integral vector $v$ of norm $N$, fix one and orient the plane. For each integral $w$ in the same shell put $u=v\cdot w$ and take the signed area of $(v,w)$ divided by $\sqrt d$ as $s$. The basis determinant gives $s\in\mathbb Q$, while $d s^2=N^2-u^2$ is an integer. Since $d$ is squarefree, $s$ is integral. The two coordinates $(u,s)$ uniquely specify $w$ in this oriented plane, so the shell contains at most $r_{1,d}(N^2)$ points. Here $r_{1,1}(N^2)\le36$ and $r_{1,3}(N^2)\le18$, by the odd-input divisor formulas and $\tau(N^2)=9$. Thus even $T$ transformations with arbitrarily large denominators cover at most $36T/(8\sigma_1(N))$ of the uniform tuples when testing one specified plane per transformation. The transforms may depend on $N$ before drawing the sample. Nonuniform samplers or an algorithm that exploits a much larger family without listing its elements require a separate argument. In a nonsplit case the corresponding binary representation count stays zero, since multiplying by $h^2$ leaves the parity of inert prime exponents unchanged.

The standalone Rust check enumerated signed four-square tuples for every integer up to 2,048, then independently verified the representation counts, union sizes, a rational rotation of denominator five, and the two-digit identities on all 283 semiprimes in scope. Enumeration of the unit pairs for every modulus through 384 checked all 44,940 product residue classes with 8,130,278 ordered pairs. [Rust verifier](theta_residues.rs)

~~~sh
rustc --edition=2021 -C overflow-checks=yes -D warnings -O theta_residues.rs -o /tmp/theta-residues
/tmp/theta-residues
~~~
