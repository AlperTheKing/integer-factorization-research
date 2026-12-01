# How many sign-blind comparisons distinguish the residual prime orders?

For YAFU's stage-one bound 47 and stage-two bound 1,175 there are 178 target prime orders. Without a restriction on which positive scalar indices can be used, **89 primary comparisons** cover the target primes; a single adaptive comparison resolves an opposite-sign tie. **119 fixed comparisons** distinguish all 178 targets and one common class for other orders. Both counts are optimal in the comparison model below. Native Edwards uses 125 comparisons, 27 distinct compared indices and 37 group additions/doublings to prepare them. The straightforward 89-comparison construction needs 98 distinct indices, hence at least 97 group operations before charging the tie operation. These are operation counts. [Exact results](results.txt) · [Finite Rust check](check.rs)

A separate experiment keeps the native wheel and computes a sign only after a saturated product. The sign separated 48 native level-47 target pairs in the exhaustive model and saved work on one of 288 synthetic inputs. [Native orientation, skip-only control and exact witness](native.md)

Prime pairing in ECM stage two is established. Atnashev and Woltman study practical pairing with reusable centers and report pairing as many as 99.9% of the primes for some parameter ranges. The elementary pairing construction here examines the cost of additional distinguishability guarantees and makes no claim of priority. [Atnashev and Woltman, *Prime pairing in algorithms searching for smooth group order*](https://eprint.iacr.org/2021/1462)

## Comparison model

Over each good residue field let Q have order h≥2. The projective abscissa includes the point at infinity. A sign-blind comparison of [A]Q and [b]Q, with distinct positive indices and A+b≤B₂, hits exactly when h divides |A−b| or A+b. The order-one case is recognized as the stage-one point at infinity. Let the target set contain m odd primes q in (B₁,B₂] and assume each exceeds √B₂. A local hit is a positive comparison bit. A factor is exposed if the comparison has different bits over two prime divisors of the input.

Every nonzero endpoint is at most B₂ and can be divisible by at most one target prime. Consequently a column covers at most two targets and any primary set covering all targets needs at least ⌈m/2⌉ columns. Pair successive target primes u<v and choose A=(v+u)/2, b=(v−u)/2. The endpoints are exactly u and v, so for h≥2 this column hits precisely those two orders. For one leftover prime v use endpoints 1 and v. All nontarget orders, including composite orders and higher prime powers, have the same zero profile. The expression h≥2 includes orders larger than B₂, which automatically miss these primary columns.

Two different occupied primary buckets, or one occupied bucket and the zero class, supply a distinguishing term. Accumulate the cross differences in batches, take a gcd and replay the terms when a product saturates. When the same doubleton column vanishes at both factors, one oriented query suffices. Compare [(A+1)]Q with [(b+1)]Q. Their difference endpoint is u and their sum endpoint is v+2. For order u the comparison hits, whereas v divides neither u nor v+2 because v>2. In the primary column b is nonzero modulo both u and v, since they are distinct odd primes and 2b=v−u. If either shifted point is infinity, its projective abscissa still gives the stated equality test. The shifted comparison is only consulted on a saturated doubleton, so possible extra divisors of v+2 do not alter the zero class. This separates unequal target orders, or a target from a nontarget. Identical order labels make no distinction. For two prime components, only one primary column can vanish at both, since the occupied buckets are disjoint. Opposite buckets can also saturate the aggregate product using two individually proper gcds; term replay distinguishes that case.

The endpoint cap concerns the primary set. If the oriented query must also stay under B₂, use (A−1,b−1) for b>1. For b=1 use (A−2,1), whose endpoints are u−2 and u. These alternatives have the same target orientation. For the measured interval, +1 also meets the cap for each scheduled doubleton.

## Optimal number of fixed comparisons

Each target must have a distinct nonzero binary profile to be distinguishable from the zero class and the other m−1 targets. With k columns, at most k profiles have weight one. There are at most 2k incidences in the whole array. Hence 2k ≥ 2m − k, giving k ≥ ⌈2m/3⌉. Partition the target primes into consecutive triples u,v,w. Use the two pair columns with prime endpoints {u,v} and {v,w}. The three profiles in that block are 10, 11 and 01; different blocks occupy disjoint coordinates. For one or two residual primes, use one singleton each. This attains the lower bound for all three remainders and keeps every h≥2 outside the target set in one class. The lower bound is for fixed individual sign-blind comparisons with positive, distinct indices, bounded endpoints and unrestricted scalar precomputation. It is independent of arithmetic time.

## Cost of generating the indices

| Scheme, B₁=47 | Comparisons | Distinct compared scalar indices | Lower bound on scalar operations | Consecutive chain up to largest index | Positive non-target orders h≥2 |
|---|---:|---:|---:|---:|---:|
| Native Edwards | 125 | 27 | 26 | 1,229 | 76 |
| Sorted doubletons, primary | 89 | 98 | 97 | 1,166 | 0 |
| Sorted triples, fixed | 119 | 128 | 127 | 1,157 | 0 |

The scalar-operation lower bound charges one group operation per different output index beyond Q when all compared multiples are physically produced. A consecutive differential chain beginning at Q gives the stated upper bound, with one doubling followed by additions. The native source uses a specialized shared chain costing 27 additions/doublings during initialization and 10 subsequent giant advances, for 37 in total when all columns are visited. Kummer or other reorganizations that bypass materializing individual outputs fall outside the index bound. The native table covers all 178 target primes but has a different partition of local orders, including 76 other positive orders with nonempty profiles. Its actual accumulator also uses a different stopping rule. Savings in column count therefore provide no claim of faster factorization. [Pinned native source](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/gmp-ecm/microecm_edw.c#L800-L861) · [Published table](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/gmp-ecm/edw_tiny_v2.h)

The verifier exhausts all local h≤1,178 and all 15,931 pairs of distinct classes (178 prime classes plus the zero class). It additionally checks small target counts with every remainder modulo three. On the CRT product 143=11·13, use the local curves y²=x³+x+B with B=7,4 and marked points (1,3),(0,2) respectively. The points have orders 5 and 7. The (6,1) comparison vanishes at both primes, while the (7,2) comparison has locally normalized cross residue 66 modulo 143 and gcd 11. This finite example uses genuine elliptic-curve group laws, including infinity in the shifted comparison.

~~~sh
rustc --edition 2021 -O -C overflow-checks=yes -D warnings check.rs -o /tmp/asal-signed-wheel
/tmp/asal-signed-wheel /path/to/yafu/factor/gmp-ecm/edw_tiny_v2.h
~~~
