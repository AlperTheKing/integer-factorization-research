# What information does a second factorization constraint supply?

The residue-known lattice searches for the smaller prime factor $p$ of $N=pq$ in a progression $p=\sigma+mt$, where the search loops over $\sigma$. We compared this approach with a second short-vector method, with quadratic-sieve relations, and with an independent divisor-sum computation. Two independent rows of the lattice describe a curve in the plane of candidate indices. The curve has a compact membership test. The expensive step is obtaining usable information about the unknown point on that curve. The results below quantify several ways of attempting this step. [Harvey and Hittmeir](https://doi.org/10.1090/mcom/3708) · [Gao et al., §4](https://arxiv.org/html/2512.19076v1#S4) · [Stănică, §3](https://arxiv.org/html/2611.06580v1#S3)

| Candidate | Mathematical or computational result |
|---|---|
| Batch many different quadratic progressions | A shared factorial and a monic remainder tree evaluate intervals of total length $L$ over $t$ polynomials in soft $O(\sqrt L+t)$ modular operations with unit leading coefficients. A uniformly translated nonlinear family has no higher prime-hit probability than the same number of distinct linear indices. [Proof, coverage and exact checks](interval_products.md) |
| Add the quotient of a short quadratic polynomial | After division by the known linear direction, the coefficient lattice maps onto the original two-dimensional trace lattice. Both index families coincide up to translations. Their geometry and implementations can still differ. [Map, inverse and norm](lift_theorem.md) |
| Read more digits at the same odd auxiliary prime | At every regular prime the full local image is a translated square class. Its density at powers of $\ell$ approaches $\ell/(2(\ell+1))$. Additional digits do not each halve the candidate list. [Proof and exhaustive counts](lift_theorem.md) |
| Optimize translations jointly across auxiliary primes | With every leading-sign pattern present, even sign-dependent CRT translations and an arbitrarily shaped common table attain the same optimum as independent local translations. [Proof and small exhaustive checks](block_tensor.md) |
| Force all leading coefficients into a chosen square class | Actual input families require long lattice vectors under the specified sign-selection rule. An explicit four-prime instance has minimum normalized length 30.187, while an ordinary independent basis has lengths close to one. [Proof, assumptions and example](choice_obstruction.md) |
| Add a third coefficient to cancel more Taylor terms | For the family $aN/p+bp+cp^2$, balanced inputs and the determinant-only interval model give exponent $2/9$, above $1/5$. This calculation imposes no lower bound on other algorithms. [Derivation](curved.md) |
| Transfer a square relation before it gives a dependency | Quadratic exclusion of divisor classes is classical. Rows involving primes outside the target modulus must first cancel those columns. The first relation supported on positive primes through 61 appeared at a median 95.86% of the offered rows to the first ordinary split on 80 inputs. Short individual certificates are too rare on ordinary inputs in the proved height range. [Character constraints and a quartic family](sign_transfer.md) · [Full trace and rank computation](siqs_prefix_rank.md) · [Counting proof](low-height.md) |
| Supply an independent residue of $p+q$ | A residue of the divisor sum gives this observation on distinct-prime semiprimes. It fixes the next divisor digit under the nonzero derivative condition. [Bit cost and divisor-moment experiment](../divisor_moments/README.md) |

## Complete factorization on the quartic family

For $F(t)=t^4-10t^2+1$ at even $t$, the two classes $1,23$ modulo 24 suffice for every prime divisor. A scalar Rust implementation recovered the parameter from $N$ and used just these classes. On all 993 even $t$ from 64 to 2048 (24–44 bits), the mean per-input median for extraction was 6.515 µs with the full ordinary wheel, 1.798 µs with the two-class rule, and 1.134 µs with FLINT's word factorizer. Including identical A4 v2 checks and exact product reconstruction gave 21.877, 17.105 and 16.452 µs respectively. Each method received the same integer. The structural restriction sped up trial division, while FLINT led both clocks on this panel. [Protocol, timings and verifiers](structured/README.md)

## Two trace coordinates

Let $N\sigma$ be a unit modulo $m$, and let $L$ consist of integer rows $(a,b)$ with $b\sigma^2\equiv aN\pmod m$. Pick any basis $(a_i,b_i)$ of $L$ and set $D=(a_1b_2-a_2b_1)/m=\pm1$. Center each trace at its rational value at $\sigma$. With $P=\sigma+mt$, put

$$
J_i(t)=\frac{a_iN/P+b_iP-(a_iN/\sigma+b_i\sigma)}{m^2}.
$$

These values are well-defined locally modulo $m$. Ordinary integer interval origins add known offsets. Expansion gives $J_i=A_i t^2+B_i t\bmod m$, where $A_i=a_iN/\sigma^3$ and $B_i=(b_i\sigma^2-a_iN)/(m\sigma^2)$. Their coefficient determinant is $DN/\sigma^3$, a unit. Consequently the joint image consists of exactly $m$ points, even for the prime powers and composite moduli in the check. For numerical indices $(x,y)$, invert the two-by-two coefficient matrix to obtain $(s,t)$. Testing $s=t^2\bmod m$ recognizes the entire curve without a table. Over the rationals one also has $a_1J_2-a_2J_1=Dt$ exactly. Hence enumerating the curve parameter simply enumerates the original divisor coordinate.

The Rust oracle compared this criterion against direct evaluation and modular inversion of the two rational functions modulo $m^3$. It tested 330,656 candidate pairs in 160 fixtures. In one modulus-101 fixture, each coordinate individually attains 51 values and their joint image contains 101 pairs. The comparison against the 2,601-element Cartesian product identifies a correlation. The existing one-coordinate sieve already uses a list of 51 at that prime. [Rust verifier](joint.rs) · [Integer origins, the affine-line count and attainable digits](slice.md)

## A group element that preserves the character

Over a finite field of odd characteristic distinct from $\ell$, suppose a primitive $\ell$th root $\omega$ is given and $y=\omega^k$. Define $\Theta(y)=\sum_{t=0}^{\ell-1}y^{t^2}$. For $k$ nonzero modulo $\ell$, a square $k$ permutes the nonzero square exponents and keeps the sum unchanged. A nonsquare permutes them onto their complement. As the nontrivial powers of $\omega$ sum to $-1$, this negates the sum. Moreover $\Theta(\omega)^2=(-1/\ell)\ell\ne0$ by the quadratic Gauss sum identity. The zero exponent is recognized by $y=1$. The value of the sum for this case can coincide with a nonzero-exponent value in some characteristics; testing $y=1$ suffices.

The scalar Rust verifier checked all exponents for 910 primitive roots in 50 small prime fields. For a single input, known fast quadratic-exponential-sum evaluation and baby-step giant-step for the full logarithm both have square-root-scale arithmetic bounds up to logarithmic factors. These are established comparisons for this promised group problem. [Finite-field verifier](theta.rs) · [42,106 checks](theta_check.json) · [Bostan and Yurkevich, §§2–3](https://arxiv.org/html/2012.08656) · [Gao et al. on Gauss periods](https://www.math.clemson.edu/~sgao/papers/GGPS00.pdf)

If $\ell$ does not divide the order of the base $\beta$, the same group element $\beta^k$ represents exponents of both square classes modulo $\ell$. For example $2^1=2^{31}\pmod{11}$, while 1 and 31 have opposite characters modulo 7. Passing to an extension field preserves that equality. Thus applying the Gauss sum to an arbitrary collision target cannot generally supply the missing digit. The generic unreduced product of quadratic powers also lacks the fixed-order recurrence used for rapidly summing quadratic powers. [Degree argument](choice_obstruction.md)

To rerun the two Rust arithmetic oracles, use these commands in this directory.

~~~sh
rustc --edition=2021 -D warnings -C overflow-checks=yes -O joint.rs -o /tmp/joint-index-check
/tmp/joint-index-check
rustc --edition=2021 -D warnings -C overflow-checks=yes -O theta.rs -o /tmp/quadratic-theta-check
/tmp/quadratic-theta-check
~~~
