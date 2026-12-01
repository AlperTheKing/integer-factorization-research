# Which properties distinguish SIQS siblings?

Within each of the 622 archived 200-bit polynomial families, every sibling has the same value distribution modulo every fixed integer over a complete period. Also, changing the sibling changes the continuous mean log magnitude across the symmetric sieve interval by **less than 8.935 × 10⁻⁸** in natural log units in every family. The first statement is an identity of residue histograms. The second is an upper bound computed by exact rational arithmetic on the archived coefficients. Both statements allow finite, incomplete intervals to exhibit different numbers of smooth values. [Checks by fixture](checks.tsv) · [Verifier](verify.py)

## Equivalence at every finite modulus

Set D = kN and write Q_b(t) = 2At² + 2bt + c with b² − 2Ac = D. Assume A positive and odd, gcd(A,D) = 1, and b odd. A sibling Q_d has the same A and D, with d also odd. For every prime p choose a sign ε in {−1,+1} such that εb − d is divisible by the p-part of 2A. At an odd p dividing A, the product (b−d)(b+d) is divisible by A, and at most one factor can be divisible by p since b and d are both units. At p = 2 either sign works because b and d are odd. For p coprime to 2A one can choose +1.

Then h = (εb−d)/(2A) is a p-adic integer. The identity

```
2A (εt + h) + d = ε (2At + b)
```

gives Q_d(εt+h) = Q_b(t), using 2A Q_b(t) = (2At+b)² − D. The affine map permutes the classes modulo every pᵉ. Given a modulus m, combine the signs and shifts by the Chinese remainder theorem across its prime powers. The result is an affine permutation t ↦ ut+s of the classes modulo m that identifies the two polynomial values modulo m. The local signs can differ. Thus complete-period counts agree for every function of Q mod m, including joint prime-power divisibility conditions. An incomplete interval need not map to itself. Related earlier finite-window work measured how often a *single* shift or reflection preserves sieve marks. [Finite-window mark reuse](../../frontier/translation/oracle/README.md)

For a small example take A=15, b=1, d=11 and D=61. The normalized polynomials are 30t²+2t−2 and 30t²+22t+2. Choose sign − modulo 3 and sign + modulo 5. Their corresponding shifts are 2 modulo 3 and 3 modulo 5. The combined map modulo 15 is t ↦ 11t+8. Substitution gives 2t−2 on either side modulo 15. For D=−29, both constant coefficients increase by three and the same map works.

## Local prime contributions across different leading coefficients

For an odd p coprime to 2AD, the number of roots at every pᵉ is 1 + (D/p), where (D/p) denotes the Legendre symbol. This follows from the invertible affine map t ↦ 2At+b and simple-root lifting. At an odd p dividing A the normalized polynomial is linear modulo p with nonzero derivative. Its one root lifts uniquely to each pᵉ. Since p divides b²−D and gcd(b,p)=1, D is a square at p. Across a complete p-adic distribution the expected exponent of p is the sum of the root counts divided by pᵉ. Replacing a split prime's two roots by one therefore reduces its expected contribution to log smooth part by log(p)/(p−1). For a common underlying split-prime baseline containing all the primes dividing A, the penalty is the sum of those terms over distinct primes dividing A. This is an expected log contribution. Predicting the number of smooth values on a finite interval requires additional information.

Bradford, Monagan and Percival discuss the loss of one root at a leading-coefficient prime, norm size, initialization and duplicate relations in their SIQS implementation. Murphy and Brent explicitly trace the quadratic NFS smoothness correction to an earlier MPQS correction. NFS polynomial selection may also change the discriminant. The fixed-D sibling result above specifies why that source of variation is absent here. [Bradford, Monagan and Percival, §2.3](https://www.cecm.sfu.ca/CAG/papers/NT2006.pdf) · [Murphy and Brent](https://maths-people.anu.edu.au/brent/pub/pub178.html)

## Real magnitude over the sieve interval

Use the continuous mean over [−M,M] of log|Q_b(t)|. Put S = 2AM, y = b/S, and z = D/S². Up to the common additive log(2AM²), the mean is the even function

```
L(y) = (1/2) ∫ from −1+y to 1+y of log|s²−z| ds.
```

For a family let U be the largest |b| observed and let δ=U/S. If δ < 1 and D lies outside [(S−U)²,(S+U)²], the interval swept by either endpoint contains no logarithmic singularity. Write g = min(|(S−U)²−D|, |(S+U)²−D|). The derivative of log|s²−z| is 2s/(s²−z). Consequently |L″(y)| ≤ 2(1+δ)S²/g on |y| ≤ δ. Since L′(0)=0 and L is even, integrating this bound between the absolute values of two displacements gives

```
|L(y₁)−L(y₂)| ≤ U²(S+U)/(Sg).
```

This bound holds even when a root of the quadratic lies strictly inside the sieve interval. It requires only the endpoint separation checked above. All 622 archived families passed that check. The largest rational bound was attained on input 3, family 58 and was below 8.935 × 10⁻⁸. This bounds a difference in the continuous mean of the natural logarithm. Individual grid points and the frequency of smooth values can vary more.

The verifier also evaluates the centred mean L(0) + log(2AM²) across A. For z=r²>0 the odd antiderivative at s=1 is (1−r)log|1−r|+(1+r)log(1+r)−2, with 0 log 0 interpreted as zero. For z=−r²<0 it is log(1+r²)−2+2r arctan(1/r). The within-fixture range across different A varied from **0.04219 to 0.32628** natural log units over the eight inputs. The corresponding ranges in the leading-prime penalty varied from **0.00228 to 0.00519**. These cross-family values use floating-point evaluation. The sibling bounds use integers and rational arithmetic throughout.

## Independent finite checks

For each of the 157,859 non-initial siblings, the verifier computes the affine permutation relative to the first sibling of its family and checks equality of all three polynomial coefficients modulo lcm(16,27,25,49,A²). All comparisons required both signs among the odd primes dividing A. For the first two siblings in each eligible family it separately enumerates the complete residue histograms modulo 16, 27, 25, 49, the smallest prime dividing A and the largest prime dividing A. This covered 1,100,634 domain positions with both polynomial histograms computed at each modulus. All recorded D in these eight fixtures are positive. Direct tests on the hand example include both signs of D. The script consumes polynomial coefficients, the base list and metadata from the frozen archive. The reported quantities use no prime factor label of N. [Original archived polynomials](../../wide_residual/trace/README.md)

```sh
python3 -B verify.py
```
