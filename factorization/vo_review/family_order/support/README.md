# Which archived families and sibling blocks are indispensable?

For each of eight recorded 200-bit inputs, every square dependency that splits the labelled semiprime uses a relation from **every captured family**. All 622 families across the eight inputs are represented. Given the required rows for free, an arbitrary permutation of otherwise complete families saves at most **286 of 158,481 polynomial visits (0.1805%)** on the combined panel. Arbitrary selection of individual polynomials has a much larger ceiling of **7.0706×** on these same stored relations. Both results concern polynomial visits and give the selector knowledge of every future result. [Input and candidate provenance](../../wide_residual/trace/README.md) · [All 144 per-input optima](optima.tsv)

Partition each family's captured polynomials into aligned blocks of the stated width, starting at its first sibling and clipping at the end of the archive. Within any selected block, siblings are visited in their original order. For the contiguous model the scheduler may choose any block next. It completes each selected block before beginning another and may stop immediately at a split in its last block. The prefix model may stop at the last required sibling of *each* selected block and abandon that block's trailing suffix for free. Both models may skip blocks altogether. Changing the block order preserves each polynomial's original stored rows. Cost is one per visited polynomial. The last family of every input is clipped at the stock split. [Totals at all nine block widths](summary.tsv)

| Siblings per block | Best contiguous visits | Stock / best | Best with free trailing-suffix removal |
|---:|---:|---:|---:|
| 1 | 22,414 | 7.071 | 22,414 |
| 2 | 41,663 | 3.804 | 31,955 |
| 4 | 72,165 | 2.196 | 48,240 |
| 8 | 111,161 | 1.426 | 73,273 |
| 16 | 144,073 | 1.100 | 103,344 |
| 32 | 156,480 | 1.013 | 128,503 |
| 64 | 158,092 | 1.002 | 143,120 |
| 128 | 158,180 | 1.002 | 150,787 |
| 256 (whole family) | 158,195 | 1.002 | 154,532 |

## Exact minimization

Fix one productive dependency S. Each row in S belongs to exactly one archived polynomial. Let B range over the blocks touched by S. Let L(B) be its captured length and m(B) the one-based index of the last required sibling within that block.

* In the contiguous model, every required block other than the last costs its full length. Choosing a terminal block with the greatest L(B)−m(B) saves exactly that many polynomial visits. The optimum is Σ L(B) − max(L(B)−m(B)).
* In the prefix model each required block costs at least m(B), and stopping each block at its last needed sibling attains Σ m(B).
* At width one both expressions equal the number of distinct required polynomials. At width 256 each block is one native family.

Any schedule that produces a split has completed the support of a productive dependency. Conversely, visiting the support of any productive dependency permits the algebraic split. Minimizing the two expressions over *all* productive dependencies therefore gives the respective exact archived minima. The calculation assumes free factor-base processing, relation tracking, lookahead, block switches and dependency identification. It imposes no bound on libraries that use other candidate rows, later uncaptured polynomials, new families, or different work per polynomial.

The stock matrices have nullities 1,4,1,1,1,2,1,1. Row elimination on the signed factor-base and exterior-label parities yields a triangular basis with a distinct last row in each word. We check each basis dimension against the independently published full-prefix rank. Singleton peeling used only zero-forced coordinates. Nontrivial dependencies range over all nonempty symmetric differences of basis words. Each of the **24** nonzero words is checked independently by multiplying its original signed polynomial norms, taking an exact integer square root and computing both gcds. Exactly **16** words split the input. For each of these words the two gcds recover the labelled prime pair. The verifier also checks all 24 observed split statuses against the exclusive-or of the basis productivity bits. [Kernel and signed-root argument](../../wide_residual/README.md) · [Verifier and generator](supports.py)

The basis archives contain the productivity bit and the list of original (polynomial ordinal, position) coordinates for every basis word, in elimination order. The mask in `optima.tsv` identifies the least numbered minimizing word; bit zero denotes the first basis word. Each row also records the number of tied minimizers. The sums across inputs allow a different optimal mask per input and scheduling policy.

Run `python3 -B supports.py` to check every signed norm, gcd and combinatorial optimum and regenerate the small tables from the committed basis and polynomial archives. For an independent regeneration of the basis before that check, use `python3 -B supports.py --generate` after preparing the [complete norm decomposition](../../wide_residual/decompose/README.md). An analysis of a prospective polynomial ordering can import `productive_polynomials(idx)`, which yields the basis mask and the final physical position needed in each touched polynomial.
