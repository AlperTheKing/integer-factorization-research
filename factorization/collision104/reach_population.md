# A finite population bound for the base-2 local collision search

Draw p and q independently and uniformly from the primes in [P,2P) and [Q,2Q), where P=2^(⌊b/2⌋−1) and Q=2^(⌈b/2⌉−1) for a b-bit product. Condition on p≠q and pq≥2PQ. The following probabilities are rigorous upper bounds on any successful split for the finite base-2 search, including full-modulus and single-prime collisions. The bound on rare primes uses only integer divisibility and applies to every possible multiplicative order of 2. [Exact integer numerators and denominators](../results/collision104-reach-population.tsv)

| Product bits | 1 pair × 2,048 positions | 9 pairs × 128 positions | 9 pairs × 2,048 positions | 43 pairs × 2,048 positions |
|---:|---:|---:|---:|---:|
| 80 | ≤7.8077% | ≤6.6471% | ≤74.3015% | ≤100% |
| 88 | ≤2.1295% | ≤1.8148% | ≤21.0842% | ≤98.7356% |
| 96 | ≤0.5766% | ≤0.4917% | ≤5.7723% | ≤28.3483% |
| 104 | ≤0.1553% | ≤0.1325% | ≤1.5592% | ≤7.7538% |

The pairs are the specified prefix of all ordered coprime (a,b′) with a,b′≤8, sorted by (ab′,a,b′). In the proof below b′ denotes the second coefficient. The bound concerns coverage. Any conversion into a speed ratio needs a distribution for the cost of the misses and hits. [Exact weighted costs on the finite corpus](reach.md)

## A bound on the wrapped intervals for a fixed prime

Fix p and let u be the order of 2 modulo p. For this orientation set F(q)=(√(aq)−√(b′p))². Its integer part is the exponent aq+b′p−⌈2√(ab′pq)⌉. For a local collision within H positions with H<u, F(q) must lie in [ku,ku+H) for some nonnegative integer k. The k=0 intervals are the geometric hits, bounded separately across both orientations. [Geometric prime-pair count](../hyper104/population.md)

For k≥1 consider the two inverse branches of F, q=(b′p+y±2√(b′p y))/a with y=F(q). The minus branch exists for y≤b′p. The absolute derivative with respect to y decreases on each branch. On the positive branch the length in q occupied by a window is at most (H/a)(1+√(b′p/u)). On the negative branch it is at most (H/a)√(b′p/u). These follow from the derivative at y=ku, with k≥1.

On one branch the image of [Q,2Q) is an interval with endpoints s≤t. Take a window [ku,ku+H) meeting [s,t]. Whenever (k−1)u≥s and ku≤t, its inverse length is at most H/u times the inverse length of [(k−1)u,ku]. The integrand is nonnegative and nonincreasing, so the mean derivative to the right of ku is at most the mean on the preceding period. Truncating the window at the right endpoint t can only decrease its inverse length. These fully available preceding periods are disjoint for different k. They remain within [s,t]. The corresponding q intervals across both branches are in the disjoint portions of [Q,2Q) on the two sides of the stationary point, sharing at most that point. Their total length is therefore at most Q.

For the unpaid windows, (k−1)u<s and ku+H≥s. Since H≤u, there are at most two such integers k per branch, including the case where the branch begins inside a window. Use the individual length bounds above for each. This gives joint inverse length at most

```text
H Q/u + (2H/a) [I₊ + (I₊+I₋) √(2b′P/u)].
```

Here I₊ equals 1 when the positive branch is possible somewhere in the p,q box and I₋ is the corresponding indicator for the other branch. The maximum of F is attained at a pair of opposite corners. A uniform integer upper bound on it is R=max(2aQ+b′P, aQ+2b′P)−⌊√(8ab′PQ)⌋. There are at most (I₊+I₋)⌊R/u⌋ inverse intervals. For a union of I intervals of total length S, each fixed residue class modulo m contains at most S/m+I integers. Each prime in the range exceeds 23, so the allowed count is at most φ(m)(S/m+I) for every primorial through 23#. We take the least such bound, including m=1. Upper-bounding the square root by an integer leaves only rational arithmetic in these calculations.

## Summing over every possible local order

Each prime p≥P with ordₚ(2)<h divides the product of 2ʲ−1 over 1≤j<h. Distinct primes have product at most that integer; its binary logarithm is strictly less than h(h−1)/2. The number of such p therefore cannot exceed ⌊h(h−1)/(2 log₂ P)⌋. Intersect this bound with an upper bound on the total prime count in [P,2P).

Partition orders into consecutive integer bins [l,h), starting at 1 and advancing by h=max(l+1,⌊17l/16⌋). For each bin with l≤H, charge the entire upper count of possible q. For l>H sum the wrapped-interval bounds over the chosen coefficients, cap by the same prime count, and substitute u=l. These upper bounds are nonincreasing in l. An upper bound for the weighted sum over p follows by filling the lowest bins up to the cumulative order-count bounds, then subtracting successive capacities. This places every permitted unit of mass as far left as allowed. The fictitious mass supplied when the upper prime count exceeds the true count has nonnegative cost.

The procedure is repeated with p and q interchanged, for the second prime's local collisions. Add both directional upper counts and the geometric upper count, then divide by a lower count of distinct prime pairs with the required product width. For the prime-count estimates and denominator this calculation reuses the previous implementation of Dusart's Theorem 6.9, equation (6.7), with outward rounding. All 16,416 small-modulus checks compare the single-direction interval bound with direct enumeration for actual primes and six different potential periods. [Bound and check](reach_population.py) · [Prime-pair denominator and interval proof](../hyper104/population.md) · [Dusart, Theorem 6.9](https://arxiv.org/pdf/1002.0442#page=9)

```sh
python3 -B reach_population.py --check
python3 -B reach_population.py
```
