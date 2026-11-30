# Two elliptic quotients of a split genus-two Jacobian

Cosset computes a single scalar multiple on a Kummer surface and maps it to two elliptic quotients of the same Jacobian. Both curves act on the same integer. His Table 4 compares this first stage with two ECM first stages on a Core 2. The reported time ratio is 1.15 for 100-decimal-digit integers, 1.00 at 250 digits and 0.89 at 1,000 digits. The smallest of these inputs already exceeds the 72–104-bit range. [Cosset, §§2–4](https://arxiv.org/pdf/0905.2325) · [GMP-HECM source in GMP-ECM 7.0.5](https://sources.debian.org/src/gmp-ecm/7.0.5%2Bds-1/hecm/)

## Exact endpoint probability

Let N=pq for distinct odd primes of good reduction, and let φ map the fixed Jacobian J to A=E₁×E₂ by a (2,2)-isogeny defined over both residue fields. Fix a scalar k. The detector takes a separate gcd for each elliptic endpoint, using a primitive projective representation that detects the point at infinity in each residue field. Write bᵣ for the two-bit vector specifying which of the two projected points times k are at infinity modulo r. For every starting divisor, the detector returns a proper factor exactly when bₚ and b_q differ. This covers the final endpoint checks. Arithmetic during setup or the ladder may also return a divisor.

Suppose the starting divisor is drawn uniformly from J(Fₚ)×J(F_q). The CRT makes its two components independent. If πᵣ(b) is the local law of the bit pair, then

$$
\Pr(\text{a proper endpoint gcd})=1-\sum_{b\in\{0,1\}^2}\pi_p(b)\pi_q(b).
$$

The two bits within one residue field may depend on one another. Set Gᵢ=Eᵢ(Fᵣ) and H=φ(J(Fᵣ)) ⊆ G₁×G₂. The induced distribution on H is uniform because φ is a homomorphism. The kernel of φ is killed by 2, so multiplication by 2 on J factors through φ over Fᵣ. This gives a morphism ψ with φψ=[2] on A, hence 2A(Fᵣ) ⊆ H. In particular H contains the entire odd-order part of A(Fᵣ).

There is an exact small expression for πᵣ even when k leaves some 2-power torsion. Put W=H/2A(Fᵣ). It has at most 16 elements since each elliptic group has rank at most two. For Cosset's rational Rosenhain family at a good odd prime there are exactly four. All six branch points are rational, so J[2] is rational and the entire order-four kernel of φ lies in J(Fᵣ). Isogenous abelian varieties over a finite field have the same number of rational points, hence [A(Fᵣ):H]=4. The two elliptic quotients both have full rational 2-torsion, giving [A(Fᵣ):2A(Fᵣ)]=16. Dividing the two indices gives |W|=4. For a coset cᵢ of 2Gᵢ, put

$$
 t_i(c_i)=\frac{\#((c_i+2G_i)\cap G_i[k])}{\#(2G_i)}.
$$

Here cᵢ denotes any representative when it appears in the numerator. The value is zero if the intersection is empty and otherwise equals #((2Gᵢ)[k])/#(2Gᵢ). Conditional on a class (c₁,c₂) in W, the lift is a pair of independent points in the respective cosets. Thus πᵣ is the equal-weight mixture over W of two independent Bernoulli laws with success probabilities t₁(c₁), t₂(c₂). For an explicit finite-group example, take G₁=G₂=ℤ/4×ℤ/2, match both coordinates modulo two in the two groups, and use k=2. Each success probability is one half and the two bits always agree.

The tᵢ are determined by the invariant factors of Gᵢ and the parity coordinates. For a cyclic factor of order m put g=gcd(k,m) and h=m/g. Its annihilated elements are precisely the multiples of h. If m is odd, the contribution is g/m. If m is even and h is odd, the multiples occupy both parities equally and the contribution is again g/m. If h is even, the contribution is 2g/m in the even class and zero in the odd class. Multiply these contributions over the cyclic factors.

If k annihilates both 2-primary subgroups, every tᵢ is constant across its cosets. Indeed, writing a point as the sum of its 2-primary and odd components, its annihilation then depends only on its odd component. Uniformity on H gives independent, uniform odd components. Consequently the two local endpoint bits are independent, with probabilities #Gᵢ[k]/#Gᵢ. This conditional statement applies to the two fixed elliptic groups. The orders of the two groups can remain correlated as the curve parameters vary. Cosset discusses a shared 4-torsion condition in Remark 2.6. A fixed Kummer starting point requires its actual reductions or an independently justified distribution. [Cosset, §2](https://arxiv.org/pdf/0905.2325)

## A ceiling for one uniformly sampled divisor

Write αᵢᵣ for the local probability that k kills coordinate i. The kernel Uᵢ of the map from H to Gᵢ given by coordinate projection and multiplication by k is a subgroup. Thus αᵢᵣ=|Uᵢ|/|H|. Either the entire projected subgroup is killed, or αᵢᵣ is at most one half. Moreover,

$$
\frac{\Pr(b_{1r}=b_{2r}=1)}{\alpha_{1r}\alpha_{2r}}
=\frac{|H|\,|U_1\cap U_2|}{|U_1|\,|U_2|}
=[H:U_1+U_2].
$$

In particular the local covariance δᵣ of the two kill bits is nonnegative. The sum U₁+U₂ contains 2A(Fᵣ), since (2x,0) lies in U₂ and (0,2y) lies in U₁. In the rational Rosenhain family the displayed index can only be 1, 2 or 4.

Suppose none of the four local projections on this input is entirely killed by k. The global factor indicator Sᵢ is the exclusive-or of coordinate i's local kill bits at p and q. Its success probability is αᵢₚ+αᵢq−2αᵢₚαᵢq ≤ 1/2. Write mᵢᵣ=1−2αᵢᵣ. Independence across p and q and the identity 1−2Sᵢ=(1−2bᵢₚ)(1−2bᵢq) give

$$
\operatorname{Cov}(S_1,S_2)=\delta_p m_{1q}m_{2q}
+\delta_q m_{1p}m_{2p}+4\delta_p\delta_q\ \ge 0 .
$$

Hence the chance of at least one proper gcd is at most 1−(1−Pr(S₁))(1−Pr(S₂)) ≤ 3/4. This proof allows dependent elliptic coordinates. It requires the uniform divisor law and separate final gcds.

For each fixed input and chosen curve let E denote the event that at least one of the four full elliptic group exponents divides 2k. This can be checked from the four groups without computing the isogeny image. Because 2Gᵢ lies in the projected image, annihilating the entire projection implies E. Outside E the 3/4 ceiling applies. If a matched fallback costs T and the stage is free, its baseline-time-weighted coverage is therefore at most 3/4+w/4, where w=E[T·1_E]/E[T]. A tenfold improvement requires w≥0.60. A twentyfold improvement requires w≥0.80. Positive front-end cost raises both thresholds. These bounds concern one uniform attempt ending after stage one. Stage two, selected nonuniform starting points and multiple attempts have different success laws.

## Certifying a ceiling without selecting any elliptic curves

For the 132 certified public inputs let k=lcm(1,…,B), K=2k. At a prime r any good quotient group has invariant factors a|b, both even, with a|(r−1) by the Weil pairing and L≤ab≤U by Hasse, where L,U=r+1∓⌊√(4r)⌋. The group G=Cₐ×C_b contains exactly gcd(K,a)gcd(K,b) points killed by K. The size of k times the image of the elliptic projection is at least |KG|, since the image contains 2G. Thus each local kill probability is bounded by

$$
\alpha_{ir}\le 1/|KG|\le\frac{K\gcd(K,r-1)}{L}.
$$

We also test the small possible images explicitly. Their invariant factors are u=a/gcd(a,K), v=b/gcd(b,K), with u|v. To check whether |KG| can be as small as j, enumerate uv=j for j from 1 through 8. This requires a|Ku, b|Kv in addition to the constraints above. For each even a|gcd(Ku,r−1) we search for a divisor of Kv/a in [⌈L/a²⌉,⌊U/a²⌋]. Multiplying this divisor by a gives b. The search checks divisors as products of two disjoint prime-power lists with exact integer endpoints. A witness has actual image invariants dividing u and v, so it would already have been found at an earlier size if its image were smaller. Any witness only certifies feasibility of these arithmetic constraints. The corresponding elliptic curve or paired Jacobian might not exist in the proposed family.

For each prime use the reciprocal of the resulting lower bound on |KG|, also incorporating the preceding analytic inequality, to upper-bound either local success probability by hᵣ. If both hₚ,h_q≤1/2, the success of one elliptic quotient is at most s=hₚ+h_q−2hₚh_q by monotonicity on this square. Nonnegative covariance proved above bounds the pair's per-input success by H=1−(1−s)². Where either local bound is one we allow H=1. The groups and image cosets may differ across inputs and quotient pairs.

| Stage-one B | Primes admitting exponent dividing K (of 264) | Inputs admitting such a prime (of 132) | Upper speed ratio, one free attempt | Upper speed ratio, four free attempts |
|---:|---:|---:|---:|---:|
| 8 | 0 | 0 | 1.000000288 | 1.000001149 |
| 16 | 0 | 0 | 1.001126 | 1.004244 |
| 24 | 0 | 0 | 1.101028 | 1.330205 |
| 32 | 0 | 0 | 1.553910 | 5.825178 |
| 64 | 106 | 69 | 2.248688 | 9.069673 |

These upper bounds charge zero time for the attempts. Each miss receives the input's archived median MPQS time over nine runs. For four attempts, each new divisor must be uniform conditional on the past and on the newly chosen good curve. Since H bounds success on every admissible curve for the input, the chance of four misses is then at least (1−H)⁴, including when the curve choice depends on previous misses. Each ratio in the table is rounded upward from ΣT divided by the corresponding lower bound on expected fallback time. At B=64 the 69 inputs passing the simpler exponent test represent 27.5951% of the baseline time. The refined one-attempt success ceiling is 55.5297% on the same time weighting. The ordinary labels and timings are public. This calculation gives deterministic bounds for a specified random-start model on that finite panel. [Public labels](../rust104/replication_inputs.tsv) · [Raw C times](../rust104/replication_external.tsv) · [Prime-by-prime certificates](hasse_window.tsv) · [Summary](hasse_summary.tsv) · [Exact calculation](hasse_window.py)

Run `python3 -B hasse_window.py` from this directory to regenerate the prime-by-prime table, then `python3 -B hasse_window.py hasse_window.tsv` for the summary. An independent verifier explicitly lists possible exponents b at each value of b/gcd(b,K) from one through eight, locates the candidates in each Hasse interval, and checks their divisibility by the first invariant. It agrees with all 1,320 per-prime results up to image size eight and verifies every positive witness, including those at B=64. Run `python3 -B verify_window.py hasse_window.tsv`. [Independent verifier](verify_window.py)

## Check on the published example

The preprint’s §3.4 gives two post-stage-one points for N=4,816,415,081. Direct point counting on the printed curves and exact point multiplication give these results. [Check with Python integer arithmetic](paper_example.py)

| Prime | First curve order | First point order | Second curve order | Second point order |
|---:|---:|---:|---:|---:|
| 58,027 | 58,308 | 4,859 | 58,044 | 691 |
| 83,003 | 83,292 | 631 | 83,220 | 73 |

At k=73 the second endpoint is at infinity only modulo 83,003. This verifies the reported proper factor from stage two. The preprint also gives 2·7·631 as the order of the initial point on the first quotient modulo 83,003. The group on the displayed model has order 83,292=2²·3·11·631. It has no point whose order is divisible by seven. Independently, seven does not divide the preprint’s reported Jacobian point order, although the order of any homomorphic image must divide the source point order. This discrepancy concerns the initial point order in the May 2009 preprint. [Cosset, §3.4](https://arxiv.org/pdf/0905.2325)

## Condition for a tenfold speedup

Consider one paired attempt followed on each miss by the same complete MPQS run. For an input let T be its matched complete MPQS time, C the full cost of the attempt, including completing and validating each hit to the same standard, and I the indicator that it returns both factors. With unchanged fallback cost, the mean time is E[C]+E[T]−E[TI]. To improve the measured mean by a factor of ten requires E[TI]−E[C] ≥ 0.9 E[T]. Even a free attempt must cover 90% of the baseline time. An attempt that covers every input may use at most 28.95 µs on the previously measured 289.50 µs panel mean. [Measured scalar reference](../rust104/replication.md)

With only the two specified endpoint tests, the hit indicator is the union of their individual success indicators. Its time-weighted coverage is at most the sum of their time-weighted coverages. At least one quotient must therefore cover at least 45% of total baseline time for even a free pair to meet the tenfold target. This necessary condition holds for fixed starting points and arbitrary dependence. Additional stage-two checks and factors obtained in setup require their own success events in this accounting.
