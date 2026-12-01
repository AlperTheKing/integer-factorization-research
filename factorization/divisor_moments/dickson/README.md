# Collision counts for shifted Dickson walks

The degree-`2^k` Dickson map shares one advantage of the octahedral experiment. Many inputs can have exactly the same output modulo an unknown prime. Each Dickson evaluation takes just `k` scalar modular squarings, using `D₂(x)=x²−2`. We tested whether those squarings pay for the extra collisions. Across the full small synthetic panel, the ordinary quadratic used fewer squarings at every tested higher degree. The rare class `p ≡ −1 (mod 128)` produced a positive operation count at degree 128. The factor labels identify this class only after the run. [Octahedral protocol](../octahedral/protocol.md)

## Exact one-step count

Let `p` be an odd prime, `m≥1`, and `F(x)=D_m(x,1)+c`. Write `E` for the number of ordered pairs of distinct field elements with the same image. The translation `c` leaves this number unchanged. The normalized quantity `κ=E/(p−1)` is 1 for the ordinary quadratic. A uniform pair of distinct probes collides with probability `κ/p`.

Each `x` is the trace `z+1/z` in one of the cyclic tori of orders `p−1` and `p+1`. The two lifts are inverses, and the tori intersect at `±1`. The Dickson identity sends the trace to `z^m+1/z^m`. Chou, Gomez-Calderon and Mullen determined the image size for general Dickson polynomials. Qureshi and Panario describe the functional graph of the unshifted Chebyshev maps. The following count tracks all fiber sizes, including the endpoints, so neither the image size nor a random-walk assumption is needed. [Chou, Gomez-Calderon and Mullen, 1988](https://doi.org/10.1016/0022-314X(88)90006-6) · [Qureshi and Panario](https://arxiv.org/abs/1803.06539)

For each `n ∈ {p−1,p+1}`, put `g_n=gcd(m,n)`, `v_n=n/g_n`, and `e_n=1` when `v_n` is even, zero otherwise. In that torus the power map covers `v_n` group elements. The identity and, if `e_n=1`, minus one are the only fixed points of inversion in its image. The other image elements form inverse pairs. Each such pair gives one trace value with `g_n` preimages. Across the two tori, the endpoints have fiber sizes `A=Σg_n/2` and `B=Σe_n g_n/2`: lifting counts either two inverse elements or one of the common endpoints counted in both tori. Thus

```text
E = A(A−1) + B(B−1) + Σ [(v_n−1−e_n)/2] g_n(g_n−1).
κ = (gcd(m,p−1)+gcd(m,p+1))/2 − 1 + O(m²/p).
```

For `x^m+c`, the zero input is a singleton and all other nonempty fibers have size `gcd(m,p−1)`. Hence its normalized coefficient is exactly `gcd(m,p−1)−1`. A high-power map exploiting *known* divisibility of `p−1` already occurs in Brent and Pollard's factorization of the eighth Fermat number. When `c=0` the iterated Dickson trace is `z^(m^j)+z^(−m^j)`, with an order dividing `p−1` or `p+1`. Classical order methods exploit smooth parts of such orders. Translating the trace preserves its one-step fibers and generally destroys this iteration identity. [Brent and Pollard, 1981](https://maths-people.anu.edu.au/~brent/pub/pub061.html) · [Williams, 1982](https://doi.org/10.1090/S0025-5718-1982-0658227-7) · [Polynomial extensions already tested in this project](../../portfolio104/README.md)

## Operation bounds and scope

For fixed `m`, primes become equidistributed in the reduced residue classes modulo `m`. In those classes each `d|m` divides `p−1` with probability `1/φ(d)`, and likewise for `p+1`. From `gcd(m,a)=Σ_{d|m,d|a} φ(d)`, both maps have limiting mean `κ=τ(m)−1`, where `τ` counts divisors. Passing to the nonsplit torus can help a particular prime without raising this mean. For two independent primes uniform on the units modulo a fixed multiple `M` of `m`, each remains marginally uniform conditional on their product modulo `M`. This also covers selecting the degree from that public product residue among divisors of `M`.

For `D_(2^k)` the mean is `k`. Give each map evaluation `w` additional multiplication units for comparison or bookkeeping and charge one per squaring. At a large fixed operation budget, the ratio of expected colliding pairs for uniform probes drawn **without replacement** relative to the quadratic tends to `k(1+w)²/(k+w)²`, following from the number of probe pairs. For `w=1` this is `4k/(k+1)²<1` at every `k>1`. More generally, a division-free polynomial circuit of degree `m` needs at least `s=ceil(log₂ m)` nonscalar multiplications. Even giving an arbitrary Dickson map this optimistic cost, `4(τ(m)−1)/(s+1)²<1` at every `3≤m≤839`. Degree 840 is the first to exceed 1 under this lower bound, by `124/121`. Achieving that cost or a real speed advantage does not follow. These are finite-field incidence and cost calculations. Successive values of one walk are dependent, and a factorizer must also detect a collision and extract a proper gcd.

For `p≡±1 mod 128`, `D₁₂₈` has `κ=64+O(128²/p)`. A pure 128th power instead has `κ=127` on the positive sign and `κ=1` on the negative sign. These two favorable residues form only 2 of 64 odd classes. The product residue alone cannot certify that a factor lies in either. For each odd residue `r` modulo 128, the complement of the two favorable classes and its image under `a↦r/a` have nonempty intersection by counting.

## Why large average pair counts can mislead

Consider the first image collision among a uniformly shuffled list of the inputs in `F_p`. For each fixed degree `m≥3`, take the mean over primes `p∈[P,2P]` and then let `P` tend to infinity. In this model the mean work of evaluating a degree-`m` Dickson polynomial until a collision is at least

```text
Ω(√P · log(m) / (log log(3m))²)
```

when every evaluation uses a scalar division-free polynomial circuit. Quasi-linear multipoint batch evaluation, early recognition from other information, and dependent rho iteration lie outside this model.

To see the bound, consider primes with `p ≡ 3 or 5 mod 8`, `p ≡ 2 or 7 mod 9`, and `p ≠ ±1 mod ℓ` for every prime `ℓ≥5` dividing `m`. The first constraint gives 2-parts 2 and 4 for the two neighboring integers. The second permits a factor 3 on just one side and no factor 9. The last excludes all other primes dividing `m`. Consequently the two gcds sum to at most 14. The exact endpoint formula gives `κ≤6+O(1/p)` here with an absolute constant.

By equidistribution in fixed reduced classes and the Chinese remainder theorem, this set of primes has limiting fraction

```text
δ(m) = (1/6) ∏_{ℓ | m, ℓ≥5} (1−2/(ℓ−1)) ≳ 1/(log log(3m))².
```

For the inequality, split the product at `y=max(5,log(3m))`. Including all primes from 5 to `y` in the first part only reduces it. Each factor there is `(1−1/ℓ)²(1+O(1/ℓ²))`, giving a lower bound of order `1/(log y)²` by Mertens' product theorem. The number of larger prime divisors is at most `log(m)/log y`, and each remaining factor is `1−O(1/y)`, so their product is bounded below by an absolute positive constant.

For primes in these classes, the union bound on `r` probes gives a probability at most `binom(r,2)κ/p` of any collision. For a sufficiently small constant `c>0`, the mean collision time is therefore at least a constant multiple of `√p` (a missing collision can be censored after all `p` inputs). Multiplying by the class fraction and the degree lower bound `ceil(log₂m)` proves the estimate. For an ordinary quadratic the opposite nonzero inputs have identical images and zero is a singleton. After `j` distinct probes with distinct outputs, at least `j−1` of the remaining inputs would collide immediately. The survival probability through `r` probes is at most `exp(−(r−1)(r−2)/(2p))` for `r≥2`, giving mean `O(√p)` with constant work per probe. Consequently the first-collision work ratio in this specific model diverges as the fixed degree is increased, even if rare primes give large contributions to the average number of colliding pairs. No uniform prime equidistribution result with `m=m(P)` is assumed here.

## Scalar walk experiment

We used all 320 previously generated balanced semiprimes with 20, 24, 28, 32 and 36 bits. Their generator conditions on `N≡1 mod 3`. We validated the labels by division, prime-tested both factors by trial division, and used them to count the exact number of map calls until the first repeat modulo each prime. Each of 32 starting-point and shift pairs depends only on the product and a counter. All degrees and both arms reuse each pair. The monomial control uses `x^(2^k)+c−2` so that its degree-two map is identical to `D₂(x)+c`. A run counts a labeled prime occurrence, so a prime appearing in two products counts twice. Results use ratios of total counts. The cycle oracle incurs no cost in this experiment. [Existing inputs](../norm_bench/inputs.tsv) · [Rust checker](check.rs) · [Full counts](counts.tsv)

| Prime occurrences and map | Runs | Map calls relative to quadratic | Squarings relative to quadratic | Work with half a witness multiplication per step |
|---|---:|---:|---:|---:|
| All, Dickson degree 4 | 20,480 | 0.709 | 1.418 | 1.182 |
| All, Dickson degree 16 | 20,480 | 0.582 | 2.327 | 1.745 |
| All, Dickson degree 128 | 20,480 | 0.559 | 3.912 | 2.794 |
| All, monomial degree 128 | 20,480 | 0.734 | 5.138 | 3.670 |
| `p≡1 mod 128`, Dickson degree 128 | 576 | 0.133 | 0.932 | 0.665 |
| `p≡1 mod 128`, monomial degree 128 | 576 | 0.093 | 0.651 | 0.465 |
| `p≡−1 mod 128`, Dickson degree 128 | 320 | 0.122 | 0.854 | 0.610 |
| `p≡−1 mod 128`, monomial degree 128 | 320 | 0.947 | 6.629 | 4.735 |

The negative-sign row contains ten prime occurrences. It warrants an algorithm comparison only for a genuine input family imposing this factor congruence. The table contains neither factor extraction times nor a comparison against a complete order-method implementation. The exact moment formula was also checked by enumerating every field input for all odd primes up to 509 and every degree from 1 to 128 (12,288 cases). To reproduce, compile `check.rs` with `rustc --edition 2021 -O` and pass the manifest path as its sole argument.
