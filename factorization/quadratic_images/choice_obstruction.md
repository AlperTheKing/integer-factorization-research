# Cost of imposing one quadratic character signature

Stănică's Lemmas 3.2–3.4 express the leading coefficient of the local quadratic index as $aN\sigma^{-3}$, where $(a,b)$ belongs to $L_\sigma=\{(a,b): b\equiv N\sigma^{-2}a\pmod m\}$. A single translated half-sized local image could be used if each of its leading characters were prescribed in advance. The following bound applies when the selection must cover every residue class processed by the giant-step loop. [Stănică, Section 3](https://arxiv.org/html/2611.06580#S3)

## A counting bound at a regular geometry

Put $X=mm_0$, $D=NX\sigma_0^2$ and $g=\sigma_0\sqrt{X/N}$. Normalize vector lengths by $\sqrt D=Ng$. Since the first coordinate of $T(a,b)$ is $Na$, every vector of normalized norm at most $R$ satisfies $|a|\le gR$. For a fixed signature $e$ on $t$ selected odd primes, a usable $a$ must have
$$
 (\chi_\ell(a))_\ell=(e_\ell\chi_\ell(N)\chi_\ell(\sigma))_\ell.
$$
As $\sigma$ ranges over the units modulo squarefree $m$, the right side takes all $2^t$ values equally often by CRT. There are at most $2\lfloor gR\rfloor$ admissible nonzero signed integers of the required size. A fixed signature can therefore reach at most a fraction $\min(1,2\lfloor gR\rfloor/2^t)$ of the residue classes within that radius. The bound allows every lattice vector and arbitrary deterministic precomputation.

More generally, suppose several target signatures $e_j$ have potentially different budgets $R_j$ and all residue classes must be served by at least one of them. Then
$$
  2\sum_j\lfloor gR_j\rfloor\ \ge\ 2^t.
$$
This bound permits the signatures to depend on $N$ and the common interval anchor. They must be shared within their respective groups. If separate full local half-image tables are built per signature, each table has local CRT density $\prod_{\ell\in S}(\ell+1)/(2\ell)\ge 2^{-t}$. At $g\asymp1$, the usual density-times-radius estimate for building these tables separately thus loses its exponential saving. This statement concerns that accounting model. Overlapping tables, correlated multipoint evaluations, and information ruling out prospective divisor positions require their own accounting.

The obstruction is present near $\sigma_0=\sqrt{N/X}$. The lattice has the independent basis $(0,m),(1,b_1)$ where $b_1\equiv N\sigma^{-2}\pmod m$ is closest to $N/\sigma_0^2$ in that progression. Their normalized lengths are $g$ and at most $\sqrt{g^{-2}+g^2/4}$. At $g\asymp1$ both are uniformly bounded, while the first-coordinate bound shows every nonvertical vector has normalized length at least $1/g$. A reduced basis is consequently in the paper's regular regime at this geometry for sufficiently large parameters. For the endpoint $X=N^{1/5+o(1)}$, the geometric anchor is $N^{2/5+o(1)}$. The actual rounded interval schedule visits a lower neighbor with $g=1-o(1)$ because $m_0$ and the anchor tend to infinity. The interval width divided by $m$ is $g\lambda_0$ where $\lambda_0=\sqrt N/X^{3/2}=N^{1/5+o(1)}$, so every candidate residue class has integer representatives in that interval.

## Width of a divisor-blind enclosure

For $f(x)=aN/x+bx$ and three equally spaced positives $x,x+d,x+2d$,
$$
f(x)+f(x+2d)-2f(x+d)=\frac{2aN d^2}{x(x+d)(x+2d)}.
$$
An interval covering all three values has length at least half the absolute second difference. Choose the three positions congruent to $\sigma\pmod m$ within the multiplicative search interval of width $W=\sigma_0/m_0$. Take its first admissible integer for $x$ and choose the largest multiple of $m$ with $x+2d$ strictly below the upper endpoint. For $W/m\to\infty$, $d=(1/2+o(1))W$. Hence the range of $f(x)/m^2$ on all admissible integer positions is $\Omega(|a|\lambda_0/g)$, regardless of $b$ or the center chosen for that enclosure. This is an interval-geometry obstruction. A proof that uses additional information that an actual $x$ divides $N$ need not enclose every sampled position.

## An obstruction on the true divisor

For fixed external $m,m_0$, $X>2$, and a fixed target $e$, the difficulty can hold for an actual prime divisor. Take $H$ with $2H<2^t$ and choose a signature $s$ missed by all $0<|a|\le H$. CRT followed by Dirichlet's theorem gives arbitrarily large primes $q$ with $\chi(q)=e\,s$ on the selected primes, coprime to $m$. Bertrand's postulate gives a prime $p$ between $q/(2X)$ and $q/X$, up to integer roundoff. For large enough $q$ choose such a $p$ coprime to $m$. At the true residue $\sigma=p\bmod m$, $\chi_\ell(aN\sigma^{-3})=\chi_\ell(aq)$, so the target requires $\chi(a)=s$ and hence $|a|>H$. The true anchor has $g\asymp1$, since at $\sigma_0=p$ it equals $\sqrt{pX/q}$, and its rounded scheduled lower neighbor differs by a bounded factor. This first construction treats the auxiliary modulus as an external parameter. The next construction handles the $N$-dependent endpoint at its leading secondary exponential scale.

For $S=\{11,13,17,19\}$, $m=46,189$, $m_0=31$, the primes $p=100,000,007$ and $q=143,185,911,131,579$ give such an instance at the actual scheduled anchor $99,381,077$. Imposing four positive leading signs requires $|a|\ge30$. The shortest such vector has normalized norm $30.187334$, while the displayed independent basis has lengths $0.993811$ and $1.015687$. The certificate uses trial primality, all signed coefficients inside the proved length cutoff, exact nearest representatives of $b$ for each $a$, and an exact-rational second-difference check. [Verification code](choice_check.py) · [Exact values and all 16 signatures](choice_check.json)

## True residue at the asymptotic primorial endpoint

Fix the constants in the preprint's endpoint construction, put $c=\log(4/3)$, choose a large real $L$, and write $E=L/\log L$. Define
$$
X_* = \exp(L/5-cE/50),\qquad
P=(e^L/X_*)^{1/2},\qquad Q=(e^L X_*)^{1/2}.
$$
Consider all pairs of primes $p\in[P,2P]$, $q\in[Q,2Q]$ and their semiprimes $N=pq$. Here $p<q$, $\log N=L+O(1)$, and the paper's selected-prime interval has endpoints varying by $O(1)$ over the whole rectangle. This follows by substituting $\log N$ into $B=(\log N)/10-s(\log N)/\log\log N$ and $y=(2+\varepsilon)B/\log B$. Intersecting all selected sets gives a common set $S_*$ with $t_*=E/10+o(E)$ primes, differing from any candidate's set in $O(1)$ primes. Let $U$ be the primorial through the largest possible $B$. Then $U=\exp(L/10+o(L))=o(P)$ and $U=o(Q)$. The possible endpoint primorials and selected sets have boundedly many distinct states, say at most $J$ with a bound independent of $L$. [Stănică, equations (17)–(21)](https://arxiv.org/html/2611.06580#S3)

Allow a target rule that, separately for any of these states, can be an arbitrary function of the public residue $N\bmod m$ for that state. Extend it to $h\in(\mathbb Z/U\mathbb Z)^*$ by projection and restrict its signs to $S_*$. The all-positive signature is a special case. For a fixed state and product residue $h$, the pairs of unit residues $(v,w)$ with $vw=h\pmod U$ are parametrized by $w$. A true divisor with these residues can meet the target using $0<|a|\le H$ only if $\chi(w)$ on $S_*$ is one of at most $2H$ signatures. The equal cardinalities of the sign fibers show that the proportion of such residue pairs is at most $2H/2^{t_*}$, independently of $h$ and of the target rule. Including all $J$ states, the number of *integer* pairs in the rectangle with both components coprime to $U$ which can meet any corresponding target is therefore at most
$$
\left(P/U+1\right)\left(Q/U+1\right)
\varphi(U)^2\,\frac{2JH}{2^{t_*}}
\le (1+o(1)) P Q\,\frac{2JH}{2^{t_*}}.
$$
Choose $H=\lfloor 2^{t_*}/(10J\log P\log Q)\rfloor$. By the ordinary prime number theorem, the rectangle contains $(1+o(1))PQ/(\log P\log Q)$ prime pairs. Every such pair consists of units. Thus for all large $L$ there exists a prime pair for which **every true sign-forcing coefficient satisfies $|a|>H$**. The argument counts all integer pairs to control the easy pairs and needs no prime distribution estimate in arithmetic progressions.

For any such pair, Stănică's formula for the actual endpoint tuning gives $\log X(N)=\log X_*+o(E)$. The true scheduled lower anchor has $\sigma_0/p=1-o(1)$ since $m_0\to\infty$ and $p\to\infty$. With $p/q\asymp1/X_*$ this yields $g=\exp(o(E))$ and $g^{-1}=\exp(o(E))$. The two displayed basis vectors have normalized length $\exp(o(E))$. The paper's regular threshold $Y=\exp(cE/20+o(E))$ eventually exceeds that bound. Nevertheless every sign-forcing vector for the true residue must have normalized length at least
$$
 H/g=\exp\bigl((\log 2/10+o(1))E\bigr).
$$
Together with the finite-difference bound, the entire residue-position enclosure has index width at least $\lambda_0\exp((\log2/10+o(1))E)$ on this family. The density of a Cartesian product of translated single half-images is $\exp(-(\log2/10+o(1))E)$, and its period has size $N^{1/10+o(1)}$, far smaller than the enclosure. Listing the complete half-image intersection with such an enclosure therefore costs at least $\lambda_0\exp(o(E))$ entries at the secondary exponential scale. Translations do not change this density.

The construction concerns an algorithm insisting on its specified single half-image signature and enclosing every position matching the interval and modulus. It supplies no lower bound for general factorization. It permits arbitrary target dependence on the product residue and on the boundedly many endpoint states. A target computed using finer information in $N$, extra information on which positions are possible for the true factor, or an alternative evaluation that shares work across many different shapes can evade the model.

## Prior character bounds

A sign prescription is a coset of the kernel of the map from units modulo $M=\prod_{\ell\in S}\ell$ to $\{\pm1\}^t$. The kernel has index $h=2^t$. Lamzouri, Li and Soundararajan separate the least prime outside a subgroup from the least prime inside a specified coset. Their GRH-conditional Theorem 1.4 bounds a prime representative of a specified coset, with explicit dependence on $h$. A bound on the least nonresidue for one prime does not supply one signed coefficient realizing every simultaneous prescription within polynomial radius in $t$. Pomerance and Shparlinski study related simultaneous local power conditions for pseudosquares, including a nonsquare restriction absent here. The unconditional counting argument above uses neither estimate. [Lamzouri, Li and Soundararajan, Theorem 1.4](https://www.math.ksu.edu/about/personal/xiannan/papers/QuaResL1ver2Sound.pdf) · [Pomerance and Shparlinski](https://arxiv.org/abs/0712.1081)

## A separate recurrence question

For indeterminates $x,q$, set $P_n=\prod_{j=1}^n(x-q^{j^2})$. The generic sequence has no nonzero ordinary $q$-holonomic recurrence of fixed order over $\mathbb Q(x)$. Indeed, after clearing denominators such a recurrence would have the form $\sum_{i=0}^r A_i(q,q^n)P_{n+i}=0$ for fixed polynomials $A_i\in\mathbb Q(x)[q,z]$ and $A_r\ne0$. Each nonzero specialized coefficient has degree $O(n)$ in $q$ and is nonzero for all sufficiently large $n$, since distinct $z$ exponents separate in degree. The degree of $P_n$ is $d_n=n(n+1)(2n+1)/6$. For every $i<r$, $d_{n+r}-d_{n+i}$ grows quadratically. For large $n$ the final summand has strictly greatest degree and cannot cancel. This is also consistent with Garoufalidis's general quadratic quasi-polynomial degree theorem. [Garoufalidis, Electronic Journal of Combinatorics](https://www.combinatorics.org/ojs/index.php/eljc/article/view/v18i2p4)

Bostan and Yurkevich accelerate sequences supplied with a suitable fixed-order linear recurrence polynomial in $q$ and $q^n$. Their results for quadratic-exponent **sums** and for $q$-factorials do not give this product a recurrence of the required form. If exponents are first reduced modulo a fixed $\ell$, the degree obstruction changes: the factors become periodic as a function of $j$, and $P_{n+\ell}=P_nP_\ell$ for that periodic version. This identity requires the length-$\ell$ product as input and does not accelerate its initial construction. Specialized rings, simultaneous polynomial evaluations, or another representation could satisfy different identities. [Bostan and Yurkevich, Journal of Symbolic Computation](https://www.sciencedirect.com/science/article/pii/S0747717122000669)
