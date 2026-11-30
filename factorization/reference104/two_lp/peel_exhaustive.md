# Exact small-domain check of private-endpoint peeling

The independent test examined all 6,188 multisets of at most five rows from the twelve-element alphabet `1, 11, 13, 47, 53, 121, 143, 169, 187, 209, 221, 247`. Bounds were P=7, L=41 and R=287, so each unresolved rough residue satisfies 49 < r ≤ 287 < 343. Among 164,865 subsets, 22,476 nonempty subsets contained only admissible original rows and had square product. The counts include both singleton anchors and squares, overlapping cycles, repeated rows and inadmissible primes. [Exact counts by multiset size and illustrative fixtures](peel_exhaustive.json)

The ground truth factors each tiny residue by trial division, checks original row admissibility, and takes the integer square root of the product chosen by each original row-ID mask. The independent peeling model computes overlap against the explicit product of the other distinct values and anchors. Separately, the test calls the compiled Rust/GMP ABI using Python's standard-library `ctypes`. On the encoded side it toggles a parity column for each encountered endpoint. On the second occurrence of a label it multiplies the reconstructed square root by the numerical label, including any private composite label. Both implementations produced the same original-row supports and the same exact integer roots as the oracle for every multiset and every pass count from one through four. This gives 659,460 mask comparisons and 89,904 nonempty-root comparisons per implementation. No assertion assumes the ground-truth graph and encoded graph use the same columns. [Independent executable test](peel_exhaustive.py)

| Original rows in the given order | Nonempty accepted supports | Reconstructed positive square root |
|---|---|---:|
| 143, 187, 221 | All three triangle edges | 2,431 |
| 143, 143 | Both identical opaque rows | 143 |
| 53, 53 | None | — |
| 11, 143, 13 | Both singleton anchors and their shared edge | 143 |
| 187, 143, 247, 143 | Second and fourth rows | 143 |

In the last fixture, the duplicate 143 is a literal edge after one pass. Once the two leaf rows are pruned, the duplicate becomes an opaque label in the second pass. Its original row IDs and square root remain identical. By comparison, 53 is a rough prime above the allowed exterior-prime bound 41. Although 53² is a square, neither copy is a valid native row. Accepting an arbitrary repeated value as opaque would invent a dependency on those inadmissible rows. This is why an unidentified repeated private value needs the admissibility check. The 47,47 fixture also checks the rejection interval L < r ≤ P².

Run `python3 peel_exhaustive.py` for the independent model, or `python3 peel_exhaustive.py --library /private/tmp/qs-two-lp-theory-peel/peel.dylib` to validate the compiled implementation as well. The archived JSON includes both code hashes. This is a finite functional check. The general argument and its hypotheses are documented separately. [Peeling implementation and proof](theory.md)
