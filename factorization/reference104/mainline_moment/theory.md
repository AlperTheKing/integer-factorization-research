# Transporting the quarter-moment rule to mainline msiqs

Mainline msiqs changes the distribution at 2. For signed discriminant D≡1 modulo 8, the physical-polynomial credit for the quarter-moment is **2.2252649200** natural-log units. Applying the uniform-raw-numerator credit of 1.7196642832 changes 19 of 86 signed multiplier choices in the independent selector audit. The centered continuous scales transport unchanged once they are applied to the slope dA. These are statements about the score and polynomial model. The timing comparison tests whether they predict complete factorization work. [Validated selections](theory_choices.tsv) · [Source at the pinned revision](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c)

## Coordinate and real size

Mainline SIQS scans integer x from −M through M−1. It builds d=2 exactly when D≡1 modulo 8, and d=1 otherwise. The odd squarefree A is a product of distinct nonramified split primes. For an admissible B its sieve polynomial is

    U = dAx+B,    Q(x) = dAx²+2Bx+C,    C = (B²−D)/(dA).

Thus U²−D=dA·Q. For d=2, B is odd, every U is odd, and Q is divisible by four everywhere. The postfilter removes the complete 2-exponent of Q, and relation reconstruction also records the one factor 2 in d. The sieve can divide an upper bound on |Q| by four when bounding the product of distinct odd hit primes. That envelope and the relation numerator serve different purposes. [Physical roots and parity](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c#L3431) · [Horner evaluation](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c#L4516) · [Factor of d in the relation](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c#L5250)

Put K=|D|, σ=sign(D), and s=dAM/√K. The exact normalized absolute norm is

    |Q(x)|/(M√K) = |s(x/M+B/(dAM))²−σ/s|.

A center-symmetric continuum approximation replaces the coordinate by y∈[−1,1]. At t=1/4 the objective for size is Jσ(s)=∫₀¹|sy²−σ/s|^(−t)dy. The common prefactor M√K contributes the −½ log|k| score term at fixed input; d produces no additional real-size reward. Optimizing J gives s₊=1.55536610615 and s₋=2.68078122578, hence **A≈sσ√K/(dM)** and the negative score penalty 4 log(J₊/J₋)=1.20803213334.

The discrete midpoints y=(x+½)/M have the exact residual shift (B/(dA)−½)/M. For q selected prime factors of A, mainline bounds |2B|≤(q+2(d−1))A. The shift matters near a real root, and very close lattice hits can make an individual positive polynomial differ from the continuous average. A fixed quarter moment and independent local factors model smoothness. They do not give a general factoring-time bound. The upstream target s=√2 equalizes the center and endpoint in the positive maximum-absolute-value model. For a negative discriminant that analogous maximum is s+1/s, minimized at s=1. Neither maximum determines the quarter-moment optimum. The byte-sieve threshold is a separate implementation parameter. [Original continuous derivation](../wider_sign/moment.md) · [Upstream target](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c#L3392)

For an independent numerical calculation, substitute w=1−u⁻² on the positive tail u>1, and w=u²/(1+u²) on the negative integral. Both resulting integrals use ½∫₀ᶻ w^(a−1)(1−w)^(−5/4)dw, with a=3/4 or 1/2. The positive integral also includes B(1/2,3/4)/2 from [0,1]. Termwise binomial integration gives positive terms with ratio z(j+5/4)(j+a)/((j+1)(j+a+1))<z, providing a geometric tail bound. Bisection on s|s²−σ|^(−t)=(1−t)∫₀ˢ|u²−σ|^(−t)du reproduces the three quoted constants. [Independent computation](theory_check.py)

## Local moments

For t=1/4 put z=2^t. In the d=2 class, U is uniform on the odd 2-adic integers when x is uniform. Every unit congruent to 1 modulo 8 has four square roots modulo 2ʲ for j≥3. Consequently v₂(U²−D)=3+G with P(G=j)=2^(−j−1). Dividing by 2A gives v₂(Q)=2+G. In the d=1 classes the unit slope permutes the residues of x. For D≡5 modulo 8 half the values have valuation 2 and half zero. For D≡3,7 modulo 8 or squarefree even D≡2,6, half have valuation 1 and half zero. These formulas apply to the modeled residual norm.

| D modulo 8 | d | E[2^(t v₂(Q))] | log credit at t=¼ |
|---|---:|---:|---:|
| 1 | 2 | z²/(2−z) | 2.2252649200 |
| 5 | 1 | (1+z²)/2 | 0.7529056258 |
| 2, 3, 6, 7 | 1 | (1+z)/2 | 0.3615689991 |

The first row tends to 3 log 2 in the limit of log credit as t→0, recovering mainline's original first-moment score. The unconditioned expression for a raw U²−D with uniform U would instead be (1+z³/(2−z))/2. Preserving equal real and local conventions matters here.

For an odd prime p outside 2AD, Hensel lifting gives r=1+(D/p) roots at every pʲ. Write b=(pᵗ−1)/(p−pᵗ). Its local moment is 1+rb. If p exactly divides D and p∤A it is 1+(pᵗ−1)/p. **If p divides A, a split p has only one root** of the normalized Q at each pʲ. Indeed Q is linear modulo p with slope 2B, a unit. The exact family-conditional moment is then 1+b. Using 1+2b for every split prime overcredits that specific p by log((1+2b)/(1+b))/t. The actual A is chosen after the multiplier. Our preselection keeps the upstream treatment of this dependency. The source already describes the corresponding first-moment limitation. [Mainline multiplier score](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c#L2224)

## Selector and bound checks

The scalar reference ranks candidates using Euler’s criterion, the observed native factor-base size, upstream's exact squarefree candidate order and the same multi-stage depths, finalist counts and score gap. A candidate consumes its prescribed number of **accepted** odd primes, with its own last prime. At 132–144 bits all odd squarefree k≤255 and k=2 are eligible before signs and refinement. At 145 bits the expanded even range and three-stage cascade begin. At 167 bits the odd positive magnitude limit becomes 511. The two signed modes append all negatives and rank both signs together. The 86 audit inputs cover all 78 inputs in the earlier quarter-moment panel plus eight selector fixtures including the transition widths. All 344 independently calculated native choices matched. The 19 changed winners compare the corrected and raw dyadic formulas within the identical signed quarter-moment candidate policy. The sample includes conditional cases and boundary fixtures. [Reference selector](theory_select.py) · [Recorded choices](theory_choices.tsv)

Changing s or admitting a negative D also changes the bound required by the byte-sieve certificate. With q≥2, h=q+2(d−1), A∈[l,r] from the chooser, the triangle inequality gives |Q|≤(A(dM+h/2)²+K/A)/d. Its right-hand side is convex in positive A; using the first term at r and the second at l gives a simple conservative envelope. For d=2 the guaranteed fourfold divisibility still permits a floor division by four for the distinct odd-prime product. The q=1 implementation may evaluate the true vertex neighborhood and the furthest endpoint directly on the integer interval. [Transported native envelope](native_geometry.h)

The independent small-aperture check verified the integer identity at 4,080 physical positions and exact complete root counts on 1,020 dyadic moduli and 1,224 odd prime powers, including 90 checks at primes in A. Run `python3 -B theory_check.py` and `python3 -B theory_select.py --all --mount /path/to/providers` to regenerate the results. [Counters and real constants](theory_checks.json)

The classic Knuth–Schroeppel heuristic already rates multipliers by prime divisibility and size. Murphy and Brent explicitly relate local roots to the predicted smoothness of quadratic polynomials. The preceding repository studies already tested quarter-moment weights. The correction here matches the random-variable model to the pinned solver's actual arithmetic. [Pomerance, *The Quadratic Sieve Factoring Algorithm*](https://math.dartmouth.edu/~carlp/PDF/paper52.pdf) · [Murphy and Brent, *On quadratic polynomials for the number field sieve*](https://maths-people.anu.edu.au/brent/pub/pub178.html) · [Previous positive-multiplier experiments](../../lp104/README.md)

A second selector audit used all 126 moduli in the newly frozen mainline study and the same eight boundary fixtures. All 536 native choices matched the independent reference. On all 126 study moduli the independently selected signed multiplier also matched the frozen manifest. Applying the raw-uniform dyadic credit would have changed 9 of 60 unconditional balanced choices, 6 of 36 negative-conditioned choices, and 4 of 24 asymmetric choices. All six warm-up choices stayed the same. The remaining two differences among 134 rows were on the boundary fixtures. [Mainline panel choices](theory_panel_choices.tsv)
