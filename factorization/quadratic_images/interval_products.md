# A shared factorial for different quadratic progressions

Let `N ≥ 2` and let `P_i(X) = a_i X² + b_i X + c_i` have coefficients modulo `N`. For interval `i`, the requested output is the product of `P_i(s_i+j)` for `0 ≤ j < h_i`. The starts, lengths, and all three coefficients may differ. Write `t` for the number of intervals and `L = Σ h_i`. An arbitrary step in an interval can be absorbed by substituting its arithmetic progression into the polynomial.

With invertible leading coefficients, all these products can be computed in
`Õ(√L + t)` operations modulo `N`, plus at most one modular inversion per distinct leading coefficient. A fixed degree also suffices for the same asymptotic bound. The bound assumes quasi-linear polynomial arithmetic and suppresses logarithmic factors. With balanced lengths, separately running a square-root product computation per interval costs `Õ(√(tL))`. These are arithmetic bounds for the interval-product subproblem.

## Derivation

For a length-`h` block starting at `s`, set

```text
F_h(X) = ∏_{0 ≤ k < h} (X+k)
Q(X)   = P(s−X)/a = X²+BX+C .
```

The resultant `Res(F_h,Q)` is the product of `Q(−k)` because `F_h` already splits into monic linear factors over the ring. Swapping the arguments has sign `(−1)^(2h) = 1`. Therefore

```text
∏_{0 ≤ k < h} P(s+k) = a^h Res(Q,F_h).
```

Write `F_h mod Q = uX+v`. Multiplication by `uX+v` in the basis `(1,X)` has columns `(v,u)` and `(−Cu,v−Bu)`. Its determinant gives

```text
Res(Q,F_h) = v² − Buv + Cu² .
```

All quadratics for the same block length can now be leaves of one product tree. Reduce the shared `F_h` down this tree. Every divisor is monic, including internal products, so repeated quadratics and nonunit differences work over a composite modulus. For a fixed degree greater than two, use `Q(X) = (−1)^deg(P) P(s−X)/a` and the determinant of multiplication by the remainder. The two signs from the scaling and the exchanged resultant cancel.

Take `b` to be a power of two within a constant factor of `√L` for `L>0`. Split each interval into full blocks of size `b` and at most one tail block of each smaller dyadic size. There are at most `L/b + t(1+log₂ b)` blocks. Building one rising factorial per size costs `Õ(b)` in total. At any size `h` with `m` leaves, building the tree and propagating remainders costs `Õ(h+m)`. Raising leading coefficients and assembling outputs fit the same soft bound. Empty intervals give 1. A nonzero nonunit leading coefficient supplies a proper divisor of `N` by gcd if the objective is factorization. A vanishing leading coefficient permits degree reduction.

Baby-step/giant-step factorials and monic remainder trees are published tools. This derivation shares their work across distinct polynomials. No novelty claim is made for the resulting identity. [Bostan, Gaudry and Schost, SIAM J. Comput. 2007](https://specfun.inria.fr/bostan/publications/BoGaSc07.pdf) · [FLINT, subproduct and remainder trees](https://flintlib.org/doc/algorithms/polynomials/subproduct-tree.html)

## Consequences for factor search

* **A structured promise gives a factor algorithm.** Suppose all candidate values are positive integers smaller than `N` and some value is divisible by a factor of the composite `N`. Retain gcds at block level. A gcd strictly between 1 and `N` gives a factor. If it equals `N`, scanning that one block takes at most `b` gcds and must yield a proper divisor, since an individual candidate cannot be divisible by `N`. Thus a catalog of quadratic candidates can be cleared in `Õ(√L+t)` modular operations plus gcds of the same soft order. For a constant number of known quadratics with input intervals of length `O(N^{1/4})`, this yields `Õ(N^{1/8})` on the promised class. A single polynomial already admits a square-root product algorithm.
* **Known small-root methods compete on the promised class.** For a monic quadratic with a root modulo an unknown divisor at least `N^β`, May's Theorem 1.5 gives a polynomial-time search over an interval of width proportional to `N^(β²/2)`, by shifting its center. For a balanced factor of size proportional to `√N`, tiling a single interval of length `N^(1/4)` also reaches exponent `1/8`. The shared-factorial result alone establishes no record on that class. [May, Theorem 1.5](https://www.cits.ruhr-uni-bochum.de/imperia/md/content/may/paper/intro_to_coppersmiths_method.pdf)
* **An input-independent bounded-height catalog has limited coverage.** For primes in `[P,2P]`, each nonzero integer of absolute value at most `P^C` contains at most `⌊C⌋` distinct such primes. The prime number theorem therefore requires `Ω(P/log P)` entries to cover them all for fixed `C`. This bounds catalog size. It places no lower bound on other algorithms, particularly catalogs derived from information specific to `N`.
* **SIQS offers no extra factor hits through these gcds.** Write `aQ(x)=(ax+b)²−kN` with `gcd(a,N)=1`. For each prime `p|N`, `p|Q(x)` is equivalent to `p|(ax+b)`. The prime support of the gcd for any product is exactly that of the corresponding linear product. For squarefree `N` the two gcds are equal. A multiplier, different discriminant, or longer interval does not change this implication. The usual QS collects smooth relations, whose value the gcd does not measure. At the true trace for `N=77`, for instance, `18²−4·77=16` is a square and its gcd with 77 is 1.
* **Quadratic exponents are a different problem.** The identity evaluates ordinary `P(s+j)`. It supplies no compression guarantee for `∏(X−q^(j²))` or for testing integer squareness. No general factorization speedup or wall-time record follows.

## Exact probability for randomly chosen quadratic families

Choose `b,c` independently and uniformly modulo `N` and use `P(x)=x²+bx+c`. Fix the interval before drawing the coefficients. For `p|N` prime and `h` consecutive indices, set `m=min(h,p)`. The probability that at least one candidate is divisible by `p` is exactly

```text
H(p,h) = m/p − m(m−1)/(2p²).
```

There are `m` distinct evaluation points modulo `p`. At a single point, exactly `p` of the `p²` pairs of coefficients give a root. At two different points exactly one pair does, since their difference is invertible modulo `p`. Three distinct roots are impossible for a monic quadratic over a field. Inclusion–exclusion therefore terminates after its pair term. For independent draws of the polynomials, the chance that a collection of intervals hits `p` is `H_p=1−∏_i(1−H(p,h_i)) ≤ L/p`. When `N=pq` with distinct primes, the events of hitting `p` and `q` are independent by the Chinese remainder theorem. A single gcd of the total product returns a proper divisor with probability `H_p+H_q−2H_p H_q`.

More generally, fix any polynomial `f` independently of a uniform additive shift `c`. For an index set `S` modulo `p`, exactly `|f(S)|` shifts make some `f(j)+c` vanish. Thus the hit probability `|f(S)|/p` is at most `|S|/p`. The linear choice `f(x)=x` attains this maximum for every prime simultaneously. The incidence loss of the random quadratic above is exactly its pair term. This comparison concerns hitting a divisor. An aggregated gcd can still saturate at `N`.

For balanced `p,q`, even allowing block splitting, constant success probability requires `L=Ω(√N)`, by the union bound `L/p+L/q`. At this necessary catalog scale the square-root term of the shared-product algorithm is already of order `N^(1/4)`. This limits the above random construction and its proved work estimate. It gives no computational lower bound for other ways of evaluating the same products or for input-specific polynomials encoding additional information.

The standalone Rust check uses schoolbook multiplication and long division as an exact implementation of the tree identities. At six maximum block sizes it compares with direct multiplication on 54,708 interval products over every modulus 2 through 95, including 23,196 zero products. It also enumerates every coefficient pair for 337 prime/length combinations. For `N=77` and `h=5` it recovers exactly the predicted 2,980 proper single-gcd splits among 5,929 coefficient pairs. This check measures correctness, and its arithmetic does not attain the fast-polynomial bound. [Rust check](interval_products.rs)
