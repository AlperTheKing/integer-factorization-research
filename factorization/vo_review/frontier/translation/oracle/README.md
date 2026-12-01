# Exact overlap between consecutive SIQS polynomials

On the eight archived 130-bit streams the native tier loops painted **32,638,458** in-window prime marks. Consecutive polynomials in the same family account for 31,593,086 destination marks. A separate integer shift chosen optimally on each of the 4,350 transitions matches **2,190,378** marks, or **6.933%** of the transition marks and **6.711%** of the whole run. With zero cost for choosing the displacement, transferring every match and discarding unused marks, the ratio in this mark-count model is at most **1.07194×**. [Per-input totals](summary.tsv) · [One row per polynomial, including the maximizing shifts](polynomials.tsv.gz)

| Allowed shift between two native windows | Total matched marks | Share of destination marks on transitions |
|---|---:|---:|
| Zero | 205,421 | 0.650% |
| At most 512 positions in either direction | 2,030,246 | 6.426% |
| Any integer shift with nonempty overlap | 2,190,378 | 6.933% |

## Counting convention

Each mark consists of a prime label and an offset $0\le i<W$ with its native multiplicity. Roots of the same prime may be matched even if they have opposite algebraic signs. Marks from different primes carry different labels. For a single displacement $d$, a source offset $i$ can supply a destination offset $i+d$ only when both lie in the window. Transitions use consecutive polynomials in original order within the same family. Each family’s first polynomial incurs its full cost. Tile and parabola scores, the sink buffer past the window and writes to other solver structures are excluded. These counts measure explicit tier-loop contributions. Aggregating equal byte scores from unrelated primes, storing separate shifts for separate prime sets, or changing the family sequence defines a different model.

For coefficient triple $A,B,C$, the discriminant is $D=B^2-2AC=kN$. For every painted odd prime $p\nmid A$, a root of the norm polynomial $Q(x)=2Ax^2+2Bx+C$ obeys $(2Ax+B)^2\equiv D\pmod p$. The physical residues are

$$
 r_\pm=M+(-B\pm\sqrt D)/(2A)\pmod p.
$$

The division is in the finite field. The Rust program enumerates a square root once per archived input and prime. The active-prime range starts at the recorded sieve-start index. It skips each prime dividing the leading coefficient, as do the native tier loops. For every polynomial on these inputs the largest factor-base prime is smaller than the window. If $p\mid D$, the native two lanes mark the same coordinates twice. Such marks can be reused twice. This accounts for 80,786 of the native marks, all on input 5. [Source capture and archive format](../../capture/README.md) · [Counting implementation](overlap.rs)

For an old residue $r$ and a new residue $s$, let $L=1+\lfloor(W-1-r)/p\rfloor$ and $R=1+\lfloor(W-1-s)/p\rfloor$. Marked positions have the forms $r+pk$ and $s+p\ell$. At displacement $d=s-r+ph$, they agree precisely when $\ell=k+h$. The exact overlap is therefore

$$
 \max(0,\min(L,R-h)-\max(0,-h)).
$$

Adding this value for $1-L\le h<R$ fills every possible displacement. For distinct roots, the four residue pairings each identify disjoint matches at a fixed displacement. For coincident roots we count the single progression pair with multiplicity two. The maximum is taken after summing over all primes on the edge. The saved row gives the smallest absolute maximizing displacement, breaking ties by smaller signed displacement.

## Independent checks

At the first same-family transition of each input a second implementation evaluates the polynomial directly modulo every included prime. It enumerates every old–new pair of actual marked coordinates with that prime label and increments the measured displacement. It uses the derivative to identify a double root. All eight complete histograms matched, covering 163,832 shift scores. Independently, for all 64 archived full score grids the oracle reconstructed the tier bytes from the two roots and native weights, added the archived tile and parabola bytes, and compared the result at all **655,360** positions with the observed native bytes.

Earlier work measured coincident progressions at a fixed displacement among equal-$A$ polynomials in the Kleinjung engine and tested periodic tables on small prime bundles. This calculation allows a separate unrestricted translation for each consecutive VO208 pair, includes finite-window clipping and uses the active VO tier marks. [Fixed-index alignment](../../../../period104/alignment.md) · [Native VO208 score grids](../../capture/polys.tsv.gz)

To regenerate the tables, run `python3 -B run.py` in this directory. It verifies archive hashes, compiles the Rust calculation with overflow checks in a temporary directory, then runs the grid and direct-enumeration checks before writing the results. [Driver](run.py)

## Changing the sibling order and orientation

For any two archived members of one family we also count shared marks after reflecting the old window by $i\mapsto W-1-i$ and then translating by the freely chosen integer $d$. A source progression with old residue $r$ has reflected residue $(W-1-r)\bmod p$, with exactly the same multiplicity. The clipped arithmetic-progression formula above applies to that reflected progression. The optimization allows a different displacement for each sibling edge. Each maximum is symmetric under interchanging the two members. The inverse of a translation is a translation, and a reflection composed with a shift is its own inverse. All 68,979 unordered edges of the 144 observed families were evaluated. [Translation and reflection maxima by edge](siblings.tsv.gz) On the first sibling edge for every input the direct physical enumeration also verifies the complete reflected histogram. Allowing reflection as well as translation, while preserving the original order within each family, matches **2,376,482** marks across the 4,350 transitions.

Run `python3 -B siblings.py` after the adjacent calculation to regenerate the full undirected edge table. Its columns give the source and destination archive ordinals, the maximum under translation and the maximum under reflection followed by translation. The driver verifies edge completeness within every family, checks that each amount is bounded by both vertex mark counts, and compares every adjacent translation edge with its previously computed value. [Sibling calculation](siblings.py)
