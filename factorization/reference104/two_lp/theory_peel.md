# Exact compression of two-large-prime parity constraints before factor splitting

On 20 fixed 144–192-bit synthetic SIQS streams, two passes over the residual words reduced 487,816 distinct nonsquare candidates to 14,221 explicit splits by a product-tree gcd. Twelve additional words required exact compositeness tests. All 41,379 independent exterior-parity dependencies survived with their original row supports and integer square roots. In a matched one-thread component comparison, this implementation nonetheless took **4.10 times the native classification-plus-graph time**. [Per-input counts](theory_peel_stats.tsv) · [Matched component measurements](peel_compare-summary.tsv) · [Independent original-row check](peel_compare-check.json)

## Domain and claim

Each row supplies a positive exterior residual after complete removal of all possible prime factors through P. Let P < L < P² and L ≤ R ≤ P·L. The original policy admits residual 1, a single prime ≤ L, or a product of exactly two primes ≤ L with product ≤ R. It excludes solitary primes above L, including repeated copies of such a prime. Let F be its set of admissible supports, represented in the original row indices. A support is admissible when every selected row is admitted and the product of its exterior residuals is a square. The procedure below gives exactly F, for every input satisfying the bounds and roughness assumption. Original factor-base columns, signs, roots and row identities can be carried unchanged.

Write H for the product of the distinct single-prime labels. Every rough word in (P,L] is prime. Each rough word in (P²,R] is either a prime greater than L or a product of two primes in (P,L]. This follows from R < P³ and the absence of smaller prime divisors. Keep square tails as loops with their exact square root. Collect the multiplicity m of each remaining distinct nonsquare word r in (P²,R]. The single-prime labels and the nonsquare words are disjoint sets.

## One reduction pass

For each current distinct r, set U = H times the product of all current distinct words, and compute g = gcd(r, (U mod r²)/r). The remainder is a multiple of r, and its quotient is congruent to U/r modulo r. The gcd therefore records the prime factors of r shared with other words or single-prime labels. A prime r in this window cannot divide another distinct rough word s ≤ R. If r divided s, their quotient would have a prime divisor above P, implying s > P³.

1. **If g < r and m = 1**, discard the row. Either it was already inadmissible or a genuine double has a prime endpoint appearing nowhere else in the current words and single-prime labels. Its coefficient must be zero. An occurrence in a square loop has even exponent and cannot change this conclusion.
2. **If g < r and m > 1**, a proper nonunit g already proves compositeness. When g = 1, decide compositeness exactly. Exclude a prime above L. For a composite, introduce one new parity column labelled by the integer r and use an edge (1,r) for each occurrence. The private endpoint of the original pair requires even multiplicity in any selection. Selecting 2j occurrences then also cancels the other endpoint and contributes exactly r^j to the integer square root. These groups can be removed from later product trees immediately. Their total contribution to every exterior parity equation is zero on admissible supports.
3. **If g = r**, retain the word for the next pass or recover its endpoints on the final pass. A prime cannot have this overlap. The sibling subtrees on the path from r’s leaf to the root partition all other leaves. At least one sibling product has nonunit gcd with r. A proper gcd splits r. If the gcd is r, descend to a child with nonunit gcd, selecting a proper divisor when available. A saturated leaf is impossible because no other leaf is divisible by r. The two factors found are necessarily primes in (P,L].

The first two replacements preserve the same supports in both directions, preserving all original square roots. The third produces the original pair. Applying the rules successively proves the claim for any fixed positive number of passes. It also covers components without any single-prime label. Intersecting F with the equations from other columns gives the same complete dependency supports. Imposing zero on all rows after a chosen prefix gives the same prefix kernel. Processing a complete tape uses future rows, so a streaming implementation must charge checkpoint collection and reprocessing separately.

The algorithm requires no general-purpose factor splitter. In the worst case every nonsquare word can survive and need a subtree split, and many private repeated words can require exact testing. Degree-one removal can also leave bridges between cyclic components. The theorem only claims equality of the dependency supports.

## Recorded streams

| Stage or outcome, summed over independent streams | Count |
|---|---:|
| Original evaluated residuals | 1,326,388 |
| Nonsquare words in (P²,R], counted with repetitions | 487,833 |
| Distinct nonsquare words in that interval | 487,816 |
| Saturated groups after one pass | 19,355 |
| Saturated groups after two passes, resolved by subtree gcd | 14,221 |
| Subtree gcd queries for those splits | 143,148 |
| Repeated groups requiring an exact compositeness decision | 12 |
| Trial divisors tested across these 12 prime words | 269,754 |
| Repeated opaque groups and their combined row count | 3 groups, 6 rows |
| Genuine native double rows removable as unique bridges | 40,760 |
| Ordinary smooth, single and square rows retained | 18,541 / 107,470 / 4 |
| Nonsquare double rows retained with explicit endpoints | 14,223 |
| Native and compressed exterior nullities | 41,379 / 41,379 |

The native graph had 54,993 double rows. The independent replay checked 40,760 removed unique pairs against the bridges of the original simple graph, and all three opaque groups against bridges after parallel copies were collapsed. At each original row position the native and encoded graph nullities agreed. A separate exhaustive test evaluated every original-row support of 6,188 small multisets under each pass budget from one through four, including exact scalar square roots. A second implementation compared the complete canonical cycle witnesses on each recorded graph. Its certificate checks also recovered the same original modular roots and factor on all 20 inputs. [Replay and independent bridge calculation](theory_peel_check.py) · [Exhaustive support and square-root audit](peel_exhaustive.md) · [Certificate check](peel_compare-check.json)

### Reproduction

Run `python3 theory_peel_build.py` in this directory to build the resident Rust/C LP64-GMP library. Then run `python3 theory_peel_check.py` for the fixture checks, or supply the original full `--raw` archive described in the capture protocol. The per-input output hashes encode the original one-based sequence, kind, and both labels of every surviving row. The compact public residue tape and its matched replay also include all classification failures. [Library ABI](theory_peel.h) · [Rust policy](theory_peel.rs) · [Final product-tree descent](theory_peel_tree.c) · [Captured streams](capture.md) · [Compact tape manifest](peel_compare-tapes.json)

Lenstra and Manasse developed the two-large-prime graph and its cycles. Bernstein treated factorization into coprime bases for arbitrary finite sets. An earlier repository experiment already built batch gcds of distinct words and split them into coprime atoms. The bounded-domain observation here permits discarding single private rows, representing eligible parallel occurrences by one integer atom, and deciding eligibility of opaque repeats for the original two-prime admission rule. The measurements establish the effect of those operations on the stated streams. [Lenstra and Manasse, 1994](https://infoscience.epfl.ch/server/api/core/bitstreams/490ebcc2-36fb-4a5a-80fa-6a8e6f0831fe/content) · [Bernstein, 2005](https://research.tue.nl/en/publications/factoring-into-coprimes-in-essentially-linear-time/) · [Earlier repository implementation](../../tifa104/cofactor.md)
