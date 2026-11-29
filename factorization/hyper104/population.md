# How often ordinary prime pairs can lie in the search window

At 104 bits, a search through the first 2²⁴ integers starting at ⌈2√N⌉ can split **at most 0.2737%** of ordinary balanced products under the prime-pair distribution below. At the 65,536-position budget the bound is **0.0172%**. These are upper bounds on the population of inputs. They apply to any method requiring the true factor sum in the specified window, including the filtered discrete-logarithm method with a final square check. [Reproducible integer counts for all 33 widths](../results/hyper104-population.tsv)

For a b-bit product let P = 2^(⌊b/2⌋−1) and Q = 2^(⌈b/2⌉−1). Draw p and q independently and uniformly from the primes in [P,2P) and [Q,2Q), respectively. Condition on pq ≥ 2PQ and p ≠ q. This makes the product b bits long. For even b every product has two ordered representations of equal probability. For odd b the prime intervals are disjoint. A close pair then has to lie near the boundary at 2P. This distinction matters when comparing adjacent bit widths.

| Product bits | k=1, 65,536 positions | k=1, 16,777,216 positions | Sixteen multipliers, 4,096 positions each |
|---:|---:|---:|---:|
| 72 | ≤2.5856% | ≤13.9125% | ≤3.7420% |
| 73 | ≤0.0022% | ≤0.1427% | ≤3.2264% |
| 80 | ≤0.9167% | ≤4.7685% | ≤0.9953% |
| 88 | ≤0.2422% | ≤2.4558% | ≤0.2631% |
| 96 | ≤0.0641% | ≤1.0201% | ≤0.0698% |
| 104 | ≤0.0172% | ≤0.2737% | ≤0.0184% |

## Derivation

For each allowed factorization rs = k, the zero-based offset of the corresponding proper square is ⌊(√(rp)−√(sq))²⌋. The tested primes exceed every multiplier. Thus a split within the first L positions requires |√(rp)−√(sq)| < √L for at least one ordered pair (r,s). For each fixed p with rp ≥ L, this puts sq strictly between rp+L−2√(rpL) and rp+L+2√(rpL). Both endpoints increase with p. At fixed p the real interval for q has length 4√(rpL)/s. Its integer endpoints follow by using ⌊√(4rpL−1)⌋ as an inclusive radius about rp+L. [Exact finite-window factorization identity](coverage.md)

Partition the p interval into 64 disjoint integer slabs [a,b]. A lower count of eligible ordered pairs in a slab is the product of lower prime counts for [a,b] and [max(Q,⌈2PQ/a⌉),2Q−1]. Subtract an upper bound on the diagonals when P = Q. For the upper count use the wider range q ≥ max(Q,⌈2PQ/b⌉). Intersect the slab with the permitted p interval obtained by exchanging p and q. For every p in this intersection bound the number of permitted q using both the union of their possible intervals and the maximum length of an individual interval. Sum the resulting pair counts over the slabs and coefficient pairs. Counting a pair several times in this sum preserves the upper bound.

The prime-count interval estimates use the lower and upper bounds in Dusart’s Theorem 6.9, equation (6.7). All endpoints used with π exceed the required thresholds. The implementation encloses each logarithm between adjacent decimal numbers on opposite sides of its correctly rounded value, then evaluates the rational expressions using exact fractions. An interval containing h consecutive integers also contains at most ⌊h/m⌋φ(m) + min(h mod m,φ(m)) primes larger than 23 for each primorial m through 23#. The higher-precision per-width results use integer numerators and denominators, and the percentages above round upward. The script checks the offset inversion against direct enumeration and tests the pair-count inequalities with exact prime counts at four smaller widths. [Dusart, Theorem 6.9](https://arxiv.org/pdf/1002.0442) · [Bound and self-check](population.py)

This calculation bounds the chance of an early split. Converting it to elapsed time requires costs for the successful inputs and the misses. For a separate finite corpus where those costs were measured, the multiplier-schedule optimizer computes that conversion explicitly. [Cost-weighted finite-corpus bounds](coverage.md)
