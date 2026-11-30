# A mixed-character identity for an entire CM orbit

Let $D<0$ be a fundamental discriminant, $H_D$ its Hilbert class polynomial, and $j_1,\ldots,j_h$ its complex roots. The class-number-one identity in the earlier study extends to $h>1$ by including off-diagonal pairs. For distinct odd primes $p,q$ coprime to $D$, suppose $p$ is inert and $q$ splits in $\mathbb Q(\sqrt D)$. With $N=pq$ and the classical modular polynomial $\Phi_N$, put

$$
R_D(N)=\prod_{i=1}^{h}\prod_{j=1}^{h}\Phi_N(j_i,j_j).
$$

Then $R_D(N)$ is an integer and $\gcd(N,R_D(N))=p$. At $D=-35$, $N=93$ the product over the diagonal pairs alone is $64\bmod 93$ and has gcd one. The off-diagonal value is $31\bmod 93$ and the full product is also $31\bmod 93$. The distinction already occurs at class number two. [Earlier scalar identity and its cost](../../hasse104/cm_value.md) · [Level-93 residues](level93.tsv)

## Proof

Each $j_i$ is an algebraic integer. Galois permutes the full multiset, so the orbit product is a rational algebraic integer. For distinct primes $r,s$, a cyclic subgroup of order $rs$ determines its unique subgroup of order $r$. Conversely, composing cyclic isogenies of coprime prime degrees gives cyclic kernel. This gives the classical resultant of $\Phi_r(X,T)$ and $\Phi_s(T,Y)$ in $T$, equal to $\Phi_{rs}(X,Y)$ up to a unit sign. The prime-level Kronecker congruence gives, up to that sign, the following identity modulo $r$:

$$
\Phi_{rs}(X,Y)\equiv\Phi_s(X^r,Y)\,\Phi_s(X,Y^r)\pmod r.
$$

Indeed the two factors of $\Phi_r(X,T)$ reduce to $T-X^r$ and $T^r-X$ up to sign. Over the algebraic closure the latter has the root $X^{1/r}$ with multiplicity $r$. The coefficients of $\Phi_s$ belong to the prime field after reduction. [Classical modular polynomials and isogenies](https://msp.org/obs/2013/1-1/obs-v1-n1-p26-p.pdf) · [Prime-level Kronecker congruence, §11](https://www.math.utoronto.ca/~ila/Cox-Primes_of_the_form_x2%2Bny2.pdf)

In characteristic zero an ideal of norm $q$ sends a CM curve in the orbit to another curve in the same orbit by a cyclic $q$-isogeny. Its target need not coincide with its source when the ideal is nonprincipal. Thus $\Phi_q(j_k,j_l)=0$ for some pair. Reduce at a prime over $p$. The roots of $H_D$ after reduction are permuted as a multiset by Frobenius, even in the presence of collisions. Taking a root whose Frobenius image is the reduced $j_k$ yields a vanishing factor in $R_D(N)$ by the congruence above.

At a prime over $q$, each reduced CM curve is ordinary with geometric endomorphism algebra $\mathbb Q(\sqrt D)$. Its endomorphism order contains the original maximal order and consequently equals it. A $p$-isogeny joining two such reductions would be horizontal. Horizontal $p$-isogenies arise from invertible ideals of norm $p$, of which there are none when $p$ is inert. Frobenius again permutes the reduced roots, so every factor in the congruence modulo $q$ is nonzero. This proves the gcd assertion. The reduction and ideal-action facts are classical. [Horizontal isogenies and CM action, §2](https://msp.org/obs/2013/1-1/obs-v1-n1-p25-s.pdf)

## Direct and independent checks

For $h=2$ write $H_D(X)=X^2+aX+b$ and work in $(\mathbb Z/N)[x]/(x^2+ax+b)$. The conjugate root is $x'=-a-x$. Symmetry makes $t=\Phi_N(x,x')$ an ordinary scalar because it is an integer symmetric polynomial in the two conjugate roots before reduction. The product is $\mathrm{Norm}(\Phi_N(x,x))\,t^2$. The scalar Rust implementation reads published composite-level coefficients, $N$ and the class-polynomial coefficients. It streams decimal coefficients into residues. The check used the 18 listed fundamental discriminants of class number two at each of $N=35,77,93$. All 17 mixed-character cases returned the predicted inert prime. The $D=-35,N=93$ example was the only one of these 17 whose diagonal alone had gcd one. [Rust evaluation](orbit_pair.rs) · [Class polynomials](class2.tsv) · [Level 35](level35.tsv) · [Level 77](level77.tsv) · [Level 93](level93.tsv)

The independent check regenerates each $H_D$ with PARI, computes both prime-level modular polynomials with PARI, finds the two roots of $H_D$ in each residue field's quadratic extension, and applies the Frobenius congruence there. This checks the diagonal, off-diagonal and full residues in both characteristics for **all 54** input–discriminant pairs. Only this retrospective check receives the two prime labels. [Independent checker](check.py) · [PARI modular-polynomial interface](https://pari.math.u-bordeaux.fr/dochtml/html-stable/Polynomials_and_power_series.html#polmodular)

## Coverage and computational cost

For odd $N=pq$ coprime to $D$, a Jacobi symbol $(D/N)=-1$ detects the mixed-character hypothesis. The nine scalar CM fields have squareclass rank 9 in $\mathbb Q^\times/(\mathbb Q^\times)^2$. Including the 18 class-number-two discriminants raises the rank to 20. The checker reduces the sign and prime-exponent parity vectors over $\mathbb F_2$. Independent squareclasses yield independent quadratic Dirichlet characters on the units modulo a common fixed conductor. The prime number theorem in arithmetic progressions gives uniform limiting character patterns for primes away from that conductor. Thus two independent primes have the same entire pattern with limiting probability $2^{-9}$ for the original set and $2^{-20}$ for the enlarged set. On all 8,256 unordered pairs of distinct primes in $[173,1000)$, eight pairs escaped the original fields and none escaped the enlarged set. This finite census measures only selection coverage.

For a fixed collection of fields, the Jacobi symbols can select the first usable discriminant before any modular polynomial is evaluated. On the mixed-character inputs the identity therefore needs just one scalar evaluation and one gcd. If a factor-independent evaluator costs $T(b)$ bit operations for a $b$-bit input and the chosen field, the resulting split costs $T(b)$ plus polynomial work in $b$ for symbol selection and the gcd. The selection density above measures the domain of that reduction. Its end-to-end complexity depends on constructing the evaluator.

The degree of $\Phi_{pq}$ in either variable is $(p+1)(q+1)>N$. The level-93 source alone contains **8,156** nonzero symmetric-table entries and occupies **10,572,424 bytes**. Computing the orbit product from this explicit representation is much more costly than factoring these tiny integers. An end-to-end speed gain would require a fast evaluation avoiding the composite-level table. No such evaluator is established here. [Author's classical tables and degree convention](https://math.mit.edu/~drew/ClassicalModPolys.html)

Bruinier, Ono and Sutherland give the composite-level algorithm used to generate the published tables. Enge's interpolation method also supports composite levels, with complexity measured against the size of the computed polynomial. Sutherland gives a direct specialization that avoids storing the full bivariate polynomial for a prime level and an elliptic curve over a prime field. The problem here is a scalar value at composite level $N$ modulo the same composite $N$, with its factors unknown. The output-size cost above applies to the explicit table. It supplies no lower bound for that scalar problem. [Composite-level tables, Algorithm 1.1 and Corollary 3.4](https://arxiv.org/abs/1301.5672) · [Enge on interpolation](https://arxiv.org/abs/0704.3177) · [Sutherland on prime-level evaluation](https://arxiv.org/abs/1202.3985)

## Reproduction

Compile and run from this folder. PARI is needed only for the independent checker. The coefficient files are available in the author's distribution. [Level 35](https://math.mit.edu/~drew/modpolys/jfiles/phi_j_35.txt) · [Level 77](https://math.mit.edu/~drew/modpolys/jfiles/phi_j_77.txt) · [Level 93](https://math.mit.edu/~drew/modpolys/jfiles/phi_j_93.txt)

~~~sh
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops \
  -C no-vectorize-slp orbit_pair.rs -o /tmp/orbit-pair
for n in 35 77 93; do
  /tmp/orbit-pair "$n" "$TABLE_DIR/phi_j_$n.txt" class2.tsv > "/tmp/level$n.tsv"
  cmp "/tmp/level$n.tsv" "level$n.tsv" || exit
done
python3 -B check.py "$LIBPARI"
~~~

| Level | Source SHA-256 |
|---:|---|
| 35 | `4bbd84ad1e60caaf990984874bf37dbc42fb5e1b8f1316054a6d4f6af9802631` |
| 77 | `784804bd30235c706ffb7ead1b5a9caec3a3a79086f85aadc229d5889f0015d1` |
| 93 | `f1333b62581dc66df1baf7e93e643f20f54f91334e86874d1a6d9ec912c5b57a` |
