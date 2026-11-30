# Odd rational roots from quadratic-sieve relations

Fix an odd $N>1$ and a finite set of unit relations $u_i^2\equiv v_i\bmod N$ with $u_i v_i\ne0$ and $\gcd(u_i v_i,N)=1$. Set $h_i=u_i^2/v_i$ and $H=\langle h_i\rangle\subset\mathbb Q^\times$. Every element of $H$ reduces to 1 modulo $N$. Ordinary quadratic-sieve extraction combines signed valuations of the right sides. An odd rational root test also needs the valuations of the numerators, since 2 is invertible modulo the odd degree. [Pomerance on the quadratic sieve](https://websites.math.leidenuniv.nl/algebra/sieving.pdf) · [Earlier square-root experiments](README.md)

## When a root gives a factor

For an odd prime $\ell$, a product $\prod_i h_i^{e_i}$ is a rational $\ell$th power exactly when every prime valuation is divisible by $\ell$. Either sign is allowed. The unique rational root $a/b$ in lowest terms satisfies $(a/b)^\ell=1\bmod N$. On squarefree $N$, $\gcd(a-b,N)$ is precisely the product of the prime divisors where $a/b$ reduces to 1. At every other prime divisor its order is $\ell$. Thus a proper split requires both kinds of reduction. In particular, at a prime divisor $r$ with $\ell\nmid r-1$ every such root is 1. For $N=pq$, two independent CRT vectors in $\mu_\ell(\mathbb F_p)\times\mu_\ell(\mathbb F_q)$ also suffice: some product of powers is 1 on exactly one component. For a single root that is nonidentity on both sides, taking powers alone cannot separate its components.

Two one-row examples use $v=u^2-N$. The ordinary signed square class of $v$ is nonzero in each example, so every ordinary square dependency uses the row an even number of times and its two gcds are trivial.

| $N$ | $u$ | $v$ | $h=u^2/v$ | $\gcd(a-b,N)$ for the cube root $a/b$ |
|---|---:|---:|---|---:|
| $91=7\cdot13$ | 8 | −27 | $(-4/3)^3$ | 7 |
| $217=7\cdot31$ | 27 | 512 | $(9/8)^3$ | 1 |

The second cube root has order three at both primes. Both examples are small differences of cubes and establish the two possible extraction outcomes.

## A certificate for all odd degrees

Let $A_{r,i}=2\nu_r(u_i)-\nu_r(v_i)$, using all primes in the finite support. Put $L=A\mathbb Z^m$, $d=\operatorname{rank}_{\mathbb Q}A$ and $L_{\rm sat}=(L\otimes\mathbb Q)\cap\mathbb Z^S$. The valuation map identifies $H$ with $L$, since its only possible nonidentity kernel element is $-1$ and $-1$ does not reduce to 1. The index $[L_{\rm sat}:L]$ is the gcd of the absolute $d$-rowed minors of $A$, with the empty minor taken as 1. This follows by reducing $A$ to Smith normal form using invertible integer row and column operations. Those operations preserve this gcd and the diagonal form gives the index as a product. The same saturation principle is used to recover missing powers in computations of number-field $S$-units. [Smith invariants and minors](https://math.mit.edu/~rstan/transparencies/snf-stanford.pdf) · [Multiquadratic $S$-units, §4C](https://msp.org/obs/2019/2-1/obs-v2-n1-p07-p.pdf)

If the index is a power of two, any $t\in\mathbb Q^\times$ with $t^\ell\in H$ for an odd prime $\ell$ is already in $H$. Its valuation lies in $L_{\rm sat}$ and multiplication by $\ell$ is invertible on the finite quotient. Choose $h\in H$ with that valuation. If $t=-h$ then $t^\ell/h^\ell=-1\in H$, a contradiction. Thus $t=h$ and reduces to 1. The conclusion also holds after adjoining rational square roots that reduce to 1: each such enlargement of $L$ has index a power of two. For an odd prime actually dividing the index, a new rational root exists, but its residue still has to pass the gcd test.

A single minor of determinant $\pm2^a$ of the **true full rank** suffices. Several full-rank minors with power-of-two gcd suffice as well. If there are $m$ independent generators, one can certify rank $m$ and the index bound together by finding $m$ triangular pivots with power-of-two absolute values. In particular, for $v_i=u_i^2-kN$ an odd prime $r$ with $\left(\frac{kN}{r}\right)=-1$ divides none of the $v_i$. If it divides only one remaining numerator with multiplicity a power of two, the resulting nonzero valuation is another power of two. Peeling the corresponding generator and pivot prime preserves the triangular certificate. For varying multipliers one must check the actual denominator valuations or inertness for every relevant multiplier. A partial peel leaves its remaining columns to certify. A parity rank from the earlier square test alone gives no all-odd conclusion.

## Certifying the exact matrix without prime factorizations

An alternative is a gcd-free basis for all $|u_i|$ and $|v_i|$. Express them in pairwise coprime integer blocks $c_j>1$. Replace each $c_j$ by $b_j^{g_j}$ with $g_j$ maximal, multiplying the recorded block exponents by $g_j$. Then the vector of prime valuations of each $b_j$ has gcd 1. The blocks have disjoint prime supports, so the map from normalized block exponents to full prime valuations has an integer left inverse by Bézout separately on each block. It identifies the block lattice with a direct summand in prime coordinates. Consequently the normalized block matrix has exactly the same nonzero Smith invariants as the full prime matrix. This permits an exact certificate using gcds, perfect-power tests and integer linear algebra. Omitting the normalization can lose odd torsion, as the one-block input $c=27$ shows. [Bernstein on coprime bases](https://cr.yp.to/lineartime/dcba-20040404.pdf) · [Bernstein, Lenstra and Pila on perfect powers](https://cr.yp.to/lineartime/powers2-20050509.pdf)
