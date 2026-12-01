# Cubic coordinates in the second stage on a curve with j = 0

Work over a prime field of characteristic `p>3` on `E: y²=x³+B`, with `B≠0`. Let `Q` be the post-stage-one point. Write `x(O)=∞` and extend cubing to the projective line by fixing infinity. We compare three tests on giant and baby indices `u,v`.

| Test | Equality |
|---|---|
| Ordinary linear | `x([u]Q)=x([v]Q)` |
| Cubed coordinate, linear indices | `x([u]Q)³=x([v]Q)³` |
| Ordinary abscissa, cubic indices | `x([u³]Q)=x([v³]Q)` |

The linear test implies the cubed-coordinate test, which implies the cubic-index test. **If the order of Q is prime and larger than 3, the middle test equals one of the two others.** It attains cubic-index coverage precisely on the lines invariant under the order-three automorphism, apart from cases where the two outside tests already coincide. This refinement pertains to the stage-two comparison. The project already implements the corresponding squared-coordinate approach for `j=1728`, including a comparison with square indices on the same curve. Polynomial continuations are classical. [Prior project results](../../cm104/README.md) · [Brent, Kruppa and Zimmermann, §8.2](https://maths-people.anu.edu.au/~brent/pd/rpb264.pdf)

### Proof

Let `ζ` be a primitive cube root of unity over the algebraic closure and put `φ(x,y)=(ζx,y)`. The points `R,φR,φ²R` lie on a horizontal line, giving `1+φ+φ²=0` as an endomorphism. Two points have equal cubed abscissas exactly when they differ by one of the six automorphisms `γ=±φʲ`. For finite points this follows from the curve equation: equal cubes imply equal squared ordinates. The point at infinity is its own orbit. If `[u]Q=γ[v]Q`, commutation with scalar multiplication gives `[u³]Q=γ³[v³]Q=±[v³]Q`. This proves both inclusions without a restriction on the order or indices.

Suppose `Q` has prime order `r>3`. If `v=0 mod r`, all tests hold exactly when `u=0 mod r`. Otherwise set `t=u/v mod r`. The linear and cubic-index tests say respectively `t=±1` and `t³=±1`.

* On an invariant line `H=⟨Q⟩`, write `φQ=[λ]Q`. The relation `λ²+λ+1=0 mod r` makes `λ` a primitive cube root, since `r>3`. Thus `r=1 mod 3` and the six possible cubic-index ratios are exactly `±1, ±λ, ±λ²`. Each is realized by an automorphism on `H`.
* On a noninvariant line, `H` and `φH` intersect only at zero, and likewise for `φ²H`. No nonzero multiple of `Q` can match a nontrivial rotation of another. Only `t=±1` remains. For `r=2 mod 3`, cubing is a permutation in the scalar field, so all three tests agree.

If `p=1 mod 3`, the automorphism is rational and a unique rational `r`-torsion line is automatically invariant. In particular this holds if `r²` does not divide the group order, hence also when `r>√p+1` by Hasse's bound. Full rational `r`-torsion can contain noninvariant lines. If `p=2 mod 3`, cubing already permutes the base field, so the middle test gives exactly linear coverage. Over such a prime every nonsingular curve in this family has `p+1` points: for each ordinate exactly one abscissa solves the equation. For a split prime there are at most six isomorphism classes of these curves, since scaling the coordinates changes `B` by a sixth power. Repeating the curve parameter cannot supply an unrestricted sequence of different group orders.

### Composite residual orders

On an invariant cyclic subgroup of order `h`, `φQ=[λ]Q` gives an exact criterion for arbitrary indices: `u=±λʲv mod h` for one global choice of sign and `j`. For `h>1` coprime to 6 and `v` a unit modulo `h`, every prime divisor of `h` is 1 modulo 3 by the polynomial for `λ`. Modulo each prime power dividing `h`, the unit group is cyclic and there are three cube roots of each of `+1` and `−1`. The Chinese remainder theorem therefore gives `2·3^k` cubic-index ratios for `k` distinct primes dividing `h`. The cubed coordinate accepts exactly six. It recovers every cubic-index ratio on prime powers with a unit baby index, and the fraction `3^(1−k)` at higher `k`. For nonunits the original congruences still apply.

### Examples and independent sweep

On `N=2,715,463=1669·1627`, take `E: y²=x³−7`, `P=(2,1)` and `Q=[lcm(1,…,64)]P`. The group orders at these two primes are prime, respectively 1663 and 1597. Both post-stage-one points retain their initial prime orders. Use the previous project's full schedule of 200 pairs with `u=60,90,…,1530` and `v∈{1,7,11,13}`. Every ordinary difference is a unit because `0<|u±v|≤1543`. Exactly one cubed-coordinate difference vanishes modulo 1669, at `(570,7)`. None vanishes modulo 1627. The gcds of the complete products are **1 for ordinary linear indices and 1669 for cubed coordinates**. Standard cubic indices find the same factor on this example.

| Case | `p, B, Q` | Order | Linear indices | Cubic-index equality | Cubed-coordinate equality |
|---|---|---:|---|---|---|
| Strict extra hit | `73, 13, (4,2)` | 67 | 30 and 1 | Yes | Yes |
| Inert characteristic | `41, 1, (7,4)` | 7 | 2 and 1 | Yes | No |
| Split, noninvariant line | `43, 3, (1,2)` | 7 | 2 and 1 | Yes | No |
| Stable, two residual primes | `73, 5, (1,15)` | 91 | 12 and 1 | Yes | No |

All four ordinary linear comparisons fail. In the split counterexample the group has order 49 and the automorphism sends the specified point off its line. In the composite example `12³=−1 mod 91`, yet `[12]Q=(32,54)` has a different cubed abscissa.

The Rust checker visits all 1,448 pairs `(p,B)` at primes from 5 through 109 and keeps one generator for each cyclic subgroup. It checks 24,623 scalar ratios on 1,201 prime-order lines above order 3, of which 673 are invariant. There are 2,692 additional folded ratios over the linear test and 656 cubic-index ratios the folded test misses. It also verifies 63 stable composite-order profiles and 37,254 arbitrary pairs of indices including nonunits and infinity at primes up to 23. These counts weight curves and subgroups as enumerated; they are independent of practical stage-one probabilities. The checker verifies the 200-pair example in both fields and reconstructs the product gcds by CRT. Compile with `rustc --edition 2021 -O check.rs` and run the binary. [Rust checker](check.rs)

With affine ordinates already available, `y(U)²=y(V)²` is exactly the same test and costs one squaring per stored coordinate. In Jacobian coordinates both invariants use denominator `Z⁶`. Actual stage-two timing also depends on point generation, normalization, projective infinity and product/gcd handling. The companion studies examine inert-prime coverage and measure complete scalar searches. [Inert-prime analysis](inert.md) · [Scalar pilot and timings](pilot/README.md)
