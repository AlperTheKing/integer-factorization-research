# Cyclic cubic collisions in integer factorization

This analysis tests whether three conjugates in a single cubic algebra can reveal a prime factor more often than classical order tests. The construction sometimes recovers a factor missed by testing equality of all three conjugates. For the specified exponents and uniform units, the upper bound on its coverage is too small to justify a speed benchmark on the public panel. Cyclotomic factorization and the use of group orders dividing cyclotomic values are classical. The results below concern a particular pair of gcd tests and the limits of that strategy. [Bach and Shallit](https://doi.org/10.1090/S0025-5718-1989-0947467-1)

## From a collision to a factor

Let $N=pq$ be a product of distinct primes coprime to 7. Work in $R_N=(\mathbb Z/N)[X]/(X^3+X^2-2X-1)$. Its generator $\theta$ represents $\zeta_7+\zeta_7^{-1}$, and the automorphism $\sigma$ sends $\theta$ to $\theta^2-2$. Choose a uniform unit $\alpha$ of this ring, compute $z=\alpha^M=a+b\theta+c\theta^2$, and take the following two gcds.

$$
g_1=\gcd(N,b,c),\qquad
g_2=\gcd(N,b^3-2b^2c-bc^2+c^3).
$$

**Proposition.** At an unramified prime factor, divisibility of $g_1$ means all three values of $z$ at the conjugate roots agree. Divisibility of $g_2$ means at least two agree. The algorithm returns a proper factor exactly when the two primes fall into different classes among no collision, exactly one pair, and all equal.

**Proof.** The three roots $r_i$ in an algebraic closure of the residue field are distinct since the polynomial discriminant is 49. A polynomial of degree at most two constant at all three is constant. For each pair $i,j$, the difference of the two values is $(r_i-r_j)(b+c(r_i+r_j))$. Since $r_i+r_j=-1-r_k$, the product of the three second factors is the displayed binary cubic. Evaluating the gcds modulo each prime proves the classification, including when one gcd is $N$. For example, $N=247,\alpha=\theta,M=6$ gives $g_1=1$ and $g_2=13$, recovering 13 and 19. [Scalar Rust check](finite_check.rs)

## Exact probability before attempting factorization

For a prime $r\mid N$, put $s=\gcd(M,r-1)/(r-1)$ and $t=\gcd(M,r^2+r+1)/(r^2+r+1)$. The local probabilities in the order no collision, exactly one pair, all equal are

| Local algebra | No collision | One pair | All equal |
|---|---:|---:|---:|
| Three copies of the prime field | $1-3s+2s^2$ | $3s(1-s)$ | $s^2$ |
| A cubic field | $1-t$ | 0 | $t$ |

**Proof.** Frobenius acts on the conjugates by multiplication by $r$ on the nonzero residues modulo 7 taken up to sign. The algebra splits if $r\equiv\pm1\pmod7$ and is a field otherwise. In the split case the three powered coordinates are independent uniform elements from a subgroup of size $h=1/s$. Counting ordered triples with three, two or one distinct labels gives the first row. In the field case, two equal Frobenius conjugates force all three to agree. An element $x^M$ is fixed precisely when $x^{M(r-1)}=1$; cyclicity of the multiplicative group gives the second row. CRT makes the local unit draws at $p,q$ independent. If their two probability vectors are $v_p,v_q$, the success probability per draw is exactly $1-v_p\cdot v_q$.

Three independent scalar bases give a comparison using ordinary modular powers. Their pairwise differences identify the specific equal pair at each prime. Adding comparisons to 1 costs gcds and uses the same powers. For $j$ labels including the anchor, a particular partition into $b$ blocks has probability $(h-1)\cdots(h-b+1)/h^{j-1}$. Summing products of matching partition probabilities at the two primes gives the failure probability. [Exact calculation](group_check.py)

## An upper bound across all unramified cyclic cubic fields

Let $M_* = \operatorname{lcm}(1,\ldots,B)$ and use $M_*$ to calculate $s,t$. For **any** cyclic cubic field unramified at both primes, using its full unramified residue algebra and the same conjugate-collision conditions, put

$$
w_r=\max(3s-2s^2,t),\qquad h_N=(1-w_p)(1-w_q).
$$

Odd primes dividing the index of a chosen polynomial presentation must also be excluded if that presentation fails to represent the unramified algebra. The bound allows the field and exponent to depend on $N$, even allowing free knowledge of the two local splitting types.

**Proof.** The two possible Frobenius types in a cyclic cubic extension are precisely the two rows above. A conjugate equality at any exponent dividing $M_*$ persists at $M_*$. Testing several such exponents for one sample still requires a collision at $M_*$ somewhere. Local independence therefore bounds the one-draw failure probability below by $h_N$. After $k$ fresh conditionally uniform draws the failure probability is at least $h_N^k$, by conditioning on the preceding unsuccessful trials. This also covers adaptive choices of the next unramified field or exponent. Specially constructed correlated points, extra collision predicates, other exponents and second stages require their own analysis.

For a panel with fixed reference costs $T_N$, a free method followed on failure by the original reference has expected speedup at most

$$
\frac{\sum_N T_N}{\sum_N T_N h_N^k}.
$$

This compares total reference cost with expected total cost at equal input weights. The weights below are the recorded per-input medians of nine single-threaded MPQS measurements. The method makes no distributional assumption about the prime labels of the 132 panel members. The unit model concerns randomness inside the method. [Certified inputs](../rust104/replication_inputs.tsv) · [Reference costs](../rust104/replication_external.tsv)

At $B=1024$ the conductor-seven test has **0.00156203 expected splits in 132 inputs** per draw. Three scalar bases with pairwise comparisons give 0.00687544, or 0.01374239 if 1 is also compared. Even choosing the most favorable cyclic cubic field and making sixteen free draws caps the estimated speedup at **1.000449×** (rounded upward). In this model at least **668,364,027,730** draws are necessary for the upper bound itself to permit 10×. This is a necessary count on these 132 inputs, not an estimate of a viable algorithm. Rejection costs for obtaining units and time for exponentiation would lower the realizable gain. The bounds apply conditional on drawing units; factor discoveries during nonunit sampling are a separate algorithmic event. [Field and scalar results](coverage.tsv) · [Thresholds for 10× and 20×](thresholds.tsv)

The calculation can also credit a complete factorization on every nonunit ring draw. Replace the local miss floor by the smaller of $(1-1/r)^3(1-3s+2s^2)$ and $(1-1/r^3)(1-t)$. These are the probabilities of drawing a unit with no collision in the split and inert algebras respectively. Their product across the two primes still bounds failure from below. With this additional allowance, sixteen free attempts at $B=1024$ still give an upper bound below 1.000449×. The first number of free attempts at which the upper bound permits 10× drops to 652,056,217,759. This variant includes ordinary independent sampling of all three ring coordinates and charges zero for checking the sample. [Raw-draw thresholds](thresholds.tsv)

## Reproduction

From this directory run the following commands. The Python program uses exact rational probabilities and directed fixed-point bounds on the large powers at the threshold. The Rust check independently computes determinants of multiplication and enumerates all units at eight small primes for seven exponents each. The examples are untimed arithmetic checks.

```sh
python3 -B group_check.py --exhaust
python3 -B group_check.py ../rust104/replication_inputs.tsv ../rust104/replication_external.tsv
python3 -B group_check.py ../rust104/replication_inputs.tsv ../rust104/replication_external.tsv --thresholds
rustc --edition=2024 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp finite_check.rs -o /tmp/cubic-check
/tmp/cubic-check
```
