# Collapsing octahedral orbits in a scalar factor search

For an unknown prime divisor $p>3$, one can merge up to 24 points into a single value before looking for a collision modulo $p$. An exact calculation gives the number of remaining values. This changes how frequently a collision can occur, while each evaluation now uses several modular products. We compare both effects by running a complete integer factor search on synthetic semiprimes with independently checked factors. Klein's octahedral invariant and Brent's collision detector have published descriptions. The experiment concerns their combination, including the cost of obtaining a coordinate system. [Maier, section 3](https://doi.org/10.1007/s00365-017-9403-5) · [Brent, sections 5–7](https://maths-people.anu.edu.au/~brent/pd/rpb051i.pdf)

## A map with all 24 symmetries over each prime

First find $s,t$ satisfying $s^2+t^2=-1\bmod N$, or return a proper divisor during this setup. A four-square representation provides these parameters. For a projective point $(x:y)$, put

$$
 u=x^2+y^2,\quad v=2sxy+t(y^2-x^2),\quad w=2txy-s(y^2-x^2).
$$

Then $u^2+v^2+w^2=0$. At each prime dividing the odd squarefree input, this parametrization is a bijection onto the isotropic conic. It is an invertible linear change of the Veronese coordinates $x^2,xy,y^2$, since the characteristic is odd and $s^2+t^2=-1$. Signed permutations of the three coordinates act projectively on the conic. Quotienting by the common sign gives 24 transformations, all rational over the residue field. This construction charges the cost of the seed representation and any inversions needed to obtain the chart. [Chart and four-square construction](../projective_lift.md)

Write $A=u^2,B=v^2,C=w^2$. Their sum vanishes. Put $e_2=AB+BC+CA$ and $e_3=ABC$. The invariant is the projective pair

$$
 Q(x:y)=(e_3^2:e_2^3).
$$

It has degree 24 and no base point. Simultaneous vanishing of the symmetric functions would force $A=B=C=0$ from the cubic with roots $A,B,C$. It is invariant under all 24 group elements. To see directly that its fibers are exactly the orbits, if both symmetric functions are nonzero at two points with the same quotient, set $d=(e'_3/e_3)/(e'_2/e_2)$. Then $d^2=e'_2/e_2$ and $d^3=e'_3/e_3$. The two cubics have the same roots up to common scale $d$. Taking projective square roots recovers the triple up to signs and permutation. The same conclusion holds over an algebraic closure when one symmetric function vanishes, by scaling the nonzero one. Each signed permutation is defined over the base field, so geometrically equivalent rational points lie in the same rational orbit.

There are three exceptional geometric orbits. One coordinate vanishes at six points, which are rational exactly when $-1$ is a square. Eight points have $e_2=0$, rational exactly when $p=1\bmod3$, since their squared coordinates are proportional to the three cube roots of unity. Twelve points have two squared coordinates equal, rational exactly when $-2$ is a square. Away from these three sets the stabilizer is trivial. In fact a stabilizer must permute the squared coordinates up to a common scalar. A transposition forces equal squares or a zero coordinate, and a three-cycle of distinct squares forces the three cube roots configuration. Write $I_4,I_3,I_2$ for these three rationality indicators, respectively. The exact image size over the projective line is

$$
 K_p=(p+1+18I_4+16I_3+12I_2)/24.
$$

Consequently the probability that two **independent uniform** projective inputs agree after the map equals

$$
 \frac{24(p+1)-108I_4-128I_3-144I_2}{(p+1)^2}.
$$

These are single-evaluation statements. The implemented recurrence follows a deterministic orbit. After the first step there are at most $K_p$ possible states modulo $p$, since the post-map is a projective bijection. The equations give neither a birthday-time guarantee nor a guarantee that a repeated state modulo one prime distinguishes it from the other. The implementation detects equality with the determinant of two coordinate pairs. No modular inversion is required during iteration. The same comparison of a scalar affine control takes one subtraction. [Scalar source](quotient.rs)

## A rational formula with no input-specific chart

Klein's classical formula in the affine coordinate $z$ is, up to scaling and projective relabeling,

$$
 \frac{(z^8+14z^4+1)^3}{z^4(z^4-1)^4}.
$$

Homogenize by taking $a=x^4,b=y^4,v=(a-b)^2,h=ab$. Its coordinate pair is $((v+16h)^3:h v^2)$. Negation, inversion, and $z\mapsto(z+1)/(z-1)$ preserve the formula in every characteristic greater than three. They generate a group of order eight. Over a field containing $i^2=-1$, also use $z\mapsto iz$. These transformations permute the six poles $0,\infty,\pm1,\pm i$ transitively, and the stabilizer of zero contains four rotations. As the quotient map has degree 24, this realizes its entire group of 24 deck transformations. When $i$ is absent, Frobenius acts on this group by conjugation with $z\mapsto-1/z$, as one checks on the generators. Its centralizer has order eight: it is a double transposition in the octahedral group (it commutes with the listed dihedral subgroup, is noncentral, and a noncentral element of $S_4$ commuting with eight elements is a double transposition). On an unramified fiber containing a rational point, each other rational point is obtained by a unique Frobenius-fixed group element. Thus generic rational fibers have size 24 for $p=1\bmod4$, and eight for $p=3\bmod4$. This distinction holds without knowing which primes divide the input. [Octahedral polynomial and invariant, Maier](https://doi.org/10.1007/s00365-017-9403-5)

The two searches share the seed $(2:1)$, the post-map $(U:V)\mapsto(U+3V:U+4V)$, and Brent checkpoints. The post-map is invertible at both primes. When a batch gcd equals the entire modulus, the implementation checks the individual differences to recover any proper divisor. A miss invokes the same full-factorization fallback in each timed arm. A4 v2 checks both returned factors in the inclusive timing. The projective coordinate comparisons respect reduction at the hidden primes, a requirement when using alternative iteration functions. [O’Donnell and Malone](https://math.colgate.edu/~integers/aa132/aa132.pdf)

## Choosing a twist without either factor

A third construction keeps a rational parametrization and can select which splitting behavior occurs across the two hidden primes. For a small integer $a$ put $h=a^2+1$, $U=x^2-y^2$, $V=2xy$, $W=x^2+y^2$. Then $C_1=aU-V$ and $C_2=U+aV$ satisfy $C_1^2+C_2^2=hW^2$. Evaluate the first invariant on the three squared coordinates $C_1^2,C_2^2,-hW^2$. All coefficients are available modulo $N$. At a prime where $-h$ is a nonzero square the entire group acts rationally. At a prime where it is a nonsquare, Frobenius changes the sign of the third coordinate in the untwisted conic model. This sign change corresponds to an axial half-turn. Its centralizer in the projective signed-permutation group has eight elements. A generic nonempty rational fiber consequently has 24 or eight elements respectively. If $\gcd(h,N)$ is proper, the construction immediately exposes a divisor.

The computable Jacobi condition $(-h/N)=-1$ ensures that the full group is available at exactly one factor of an odd squarefree semiprime, without identifying the factor. Its frequency for random $a$ can be computed exactly. For $r=p,q$, put $\epsilon_r=(-1/r)$ and $A_r=r-1-\epsilon_r$. Then precisely $(A_p A_q-\epsilon_p\epsilon_q)/2$ residues $a\bmod N$ have Jacobi symbol $-1$. Indeed $A_r$ counts nonzero character values and their sum is $-\epsilon_r$. The latter follows by counting the $r-1$ pairs satisfying $(y-x)(y+x)=1$ and summing $1+((x^2+1)/r)$ over $x$. CRT multiplies the nonzero counts and the character sums separately. This count is for uniform $a$ modulo $N$. The measured selector tests at most 33 consecutive small integers and includes its cost. [Twist protocol](twist/protocol.md)

## A limit on collision amplification

For any nonconstant degree-$d$ rational map over a field of $p$ elements, each fiber on the rational projective line has at most $d$ points. If their sizes are $m_j$, two independent uniform inputs agree in their values with probability $\sum_j m_j^2/(p+1)^2\le d/(p+1)$. A union bound on all pairs among $k$ independent samples therefore gives a collision probability at most $\binom{k}{2}d/(p+1)$. A fixed degree can improve a constant in this sampling model. To change the exponent for general inputs one needs more structure, such as a degree growing with the input and sufficiently cheap evaluation, or deliberately correlated samples. The bound places no restriction on other factoring algorithms, and does not model the deterministic trajectories in the benchmark. On a separate test, growing powers in the split and nonsplit multiplicative groups favored some residue classes but increased total squarings on the pooled sample. [Dickson maps and scope of the counts](../dickson/README.md)

## Transfer to an elliptic curve

A faster scalar reference on the wider inputs used Edwards micro-ECM. Simply replacing its coordinate by the 24-symmetry invariant would require checking that the projected value retains the next operation. There is a small explicit counterexample. On $y^2=x(x-1)(x-3)$ modulo 101, both $x=8$ and $x=93$ are abscissas of rational points. Their Klein values are both 27. Doubling gives abscissas 88 and 25 whose Klein values are 23 and 52. Thus the projected value alone cannot determine the doubled projected value on this curve. The scalar checker verifies these numbers.

There is an independent geometric limitation. A projective automorphism lifted from an automorphism of an elliptic double cover must preserve the four branch points of that cover. In characteristic above three, their Möbius stabilizer has at most 12 elements over the algebraic closure. Indeed the six cross-ratio values of four distinct points are the orbit of $\lambda$ under $\lambda\mapsto1-\lambda$ and $\lambda\mapsto1/\lambda$. A stabilizer of size 24 would require both generators to fix $\lambda$, forcing $\lambda=1/2=-1$, possible only in characteristic three. The order divides 24, giving the upper bound. This excludes lifting the full group as automorphisms. It leaves the smaller groups on special curves available. Ordinary elliptic-curve stage two compares coordinates of prescribed multiples, for which powers of the indices supply the classical Brent–Suyama extension. [Four-point stabilizers](https://arxiv.org/abs/2506.00729) · [Brent, Kruppa and Zimmermann, section 8.2](https://maths-people.anu.edu.au/~brent/pd/rpb264.pdf) · [Previous squared-coordinate experiment](../../cm104/README.md) · [Cubic-coordinate test](../cm_stage2/README.md)

The wide panel gives a practical upper bound for a selector that chooses one of the two *complete* searches at zero cost. On each of the 144 inputs the median extraction time of Edwards micro-ECM was below the median for Klein. Even perfect advance knowledge of the faster arm leaves the same mean. At 60 bits, on this machine, Klein averaged 10,358.5 calls and 526.50 µs per extraction. Matching the 16.58 µs Edwards extraction time at the same number of calls would allow 1.60 ns per call including all overhead. The observed effective cost was 50.83 ns. This selector bound applies only to these two measured implementations on the panel. It leaves open sharing mathematical work across the methods or changing the numbers of calls. [Wide benchmark, raw data and separate two-worker throughput](wide/README.md) · [Selector and cost calculation](wide/selection_bound.py)

## Verification

An independent scalar checker enumerates all 21,624 projective points across the 93 primes from 5 through 499 for each map. For the conic quotient it enumerates signed permutation orbits and verifies every fiber and all three exceptional counts. For the chart-free quotient it tests the generating Möbius transformations, all fibers where the full group is rational, and every unramified fiber in both residue classes. There were 20,656 unramified input points for the latter map. The timing panels use separate inputs. [Finite-field verifier](check.rs) · [Small-word benchmark and raw data](benchmark.md)

~~~sh
rustc --edition=2024 -O -C overflow-checks=yes -D warnings check.rs -o /tmp/octa-orbits
/tmp/octa-orbits
~~~
