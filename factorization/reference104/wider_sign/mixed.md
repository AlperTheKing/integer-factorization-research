# Combining positive and negative quadratic-sieve streams

For a fixed odd semiprime N, two correctly reconstructed sieve relations can be multiplied modulo N even when their polynomials use different signed multipliers. This applies Dixon's method of congruent squares. Hart §3 explicitly describes combining smooth-times-square remainders obtained across positive multiples. The results here concern the effect of pairing opposite signs under a fixed budget. [Dixon, 1981, §2](https://pages.cs.wisc.edu/~cs812-1/dixon.pdf) · [Hart, 2012, §3](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/848A333234F5ECE503E5014BEE40D82E/S1446788712000146a.pdf/a-one-line-factoring-algorithm.pdf)

## Which dependencies can a second stream add?

The integer identity for an ordinary unpaired SIQS position is U²−kN=AQ, with signed multiplier k and its own positive polynomial coefficient A. Use a column for the sign of AQ and one per **numerical prime** dividing AQ to odd exponent. In particular, include the primes of A and the complete 2-adic valuation. There is no extra column for k or for the family label. An odd number of rows from either stream is permissible. Store the root U modulo N and enough information to recover the square root of an even product of the signed right sides.

Let M₊ and M₋ send row selections in the two streams to the union of their columns over the two-element field. The new degrees of freedom gained by pooling are exactly

    dim(im M₊ ∩ im M₋) = rank M₊ + rank M₋ − rank [M₊ M₋].

Indeed, a pooled dependency is a pair (x,y) with M₊x=M₋y. Mapping it to this common parity vector surjects onto the intersection and has kernel ker M₊ ⊕ ker M₋. Two positive-dimensional source spans can therefore contribute zero new dependencies. An intersection with positive dimension still need not produce a proper factor.

For a selection in the parity kernel, multiply its unit roots modulo N to get X and take the positive integer square root of the product of signed right sides to get Y. Then X/Y modulo N is a square root of 1. For N a product of two distinct odd primes, the class of this ratio modulo the global ambiguity ±1 has two possible values. It is multiplicative under symmetric difference of row selections, because removing common rows only inserts a common sign at both primes. A proper factor exists exactly when some kernel basis vector has X/Y outside ±1. Checking both gcds identifies the two factors. Nonunit rows can be tested separately by an immediate gcd.

The intersection is especially restricted for opposite signs. For an odd prime p not dividing 2Nk₊k₋, appearance on both sides requires (k₊N/p)=(k₋N/p)=1. Thus (k₊k₋/p)=1 is necessary. In particular for ±k every p ≡ 3 modulo 4 is private to one family. Such columns must cancel within that family before a cross-stream dependency is possible. For a negative discriminant the ordinary norm U²+|k|N is always positive, so the sign of the positive-discriminant rows must also cancel there. One can eliminate these private columns per stream and compare only the remaining vectors on shared columns.

## Two concrete mechanisms

On N=19,673=103×191, two roots give 141²−N=208=13×4² and 10²+N=19,773=13×39². Both rows have odd parity only at 13. Their product gives X=1,410 and Y=2,028, with gcds 103 and 191. In the equal-position schedule below, the pooled eight-position run finds these rows. Neither individual sign produces a factor even after sixteen positions per sign. Exhaustive enumeration at that longer budget tested 63 nonempty positive subsets and one negative subset.

Equal absolute roots across different discriminants can also be useful. For N=119=7×17, 13²−N=2×5² and 13²+N=2×12². These produce X=169, Y=120, and the gcds are 7 and 17. Generally, for a primitive integer right triangle with legs a,b and hypotenuse u, take N=|a²−b²|. The two same-root right sides have square class 2. Their combined gcds against N are |a−b| and a+b when both exceed 1. The two factors are coprime because one leg is even and the legs are coprime. When |a−b|=1 this construction gives a trivial pair.

A tempting way to produce the negative side cheaply is provably unproductive for the paired row. Suppose U²−dV²=kN. Multiply U+V√d by α+β√d of norm −1, obtaining U′=αU+dβV and V′=βU+αV. The resulting norm is −kN. But UU′−dVV′=αkN, so the resulting congruence always agrees globally up to sign, for unit U,V,d. The same obstruction applies to rational transformations with invertible denominators modulo N whenever the resulting rows are integral. Any split from pairing the two squareclass representations needs different local root orientations, as in the previous examples.

## Finite equal-position census

The panel contains every unordered distinct pair of primes in [101,199], giving 210 inputs. Each sign uses the same odd split prime coefficient A closest to floor(√N)/16 among 5,13,17,29 with roots on both sides, falling back to A=1. The implementation selects the minimum of |16A−floor(√N)|, breaking ties toward smaller A. It visits the positive absolute roots of the progression of each polynomial in order of distance to floor(√N) on the positive side and zero on the negative side, breaking ties toward smaller roots. It keeps full 31-smooth nonzero values with gcd(U,N)=1. Every visited root consumes one position, even if discarded. A split in this census requires a proper gcd from a positive-square dependency.

| Total positions | Fixed + | Fixed − | Separate halves | Pooled halves | Pooled succeeds when both fixed signs fail | A fixed sign succeeds when pooling fails |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | 99 | 41 | 76 | 78 | 1 | 49 |
| 16 | 136 | 75 | 126 | 131 | 2 | 41 |
| 32 | 170 | 129 | 170 | 181 | 0 | 19 |

At 32 positions pooling succeeds on 22 inputs missed by fixed positive and misses 11 found by fixed positive. At eight positions those paired counts are 17 and 38. Pooling the identical half-prefixes creates a split through a genuinely cross-stream dependency on 2, 5 and 11 inputs at the three budgets. This finite result measures positions in a toy family, without native sieving, partial-relation handling, setup, or linear algebra timing. The denominators for every count are the same 210 labeled inputs. [Per-input rows](mixed_census.tsv) · [Exact witness subsets](mixed_results.json) · [Reproduction script](mixed.py)

## Existing measurements and native reconstruction

The repository previously measured multiple positive multiplier streams of native Kleinjung MPQS. Every four-family optimal prefix on its two 33-input panels was attained by a single family. In its independent 132-input service panel, the quickest two-multiplier shared policy took 295.33 μs versus 294.17 μs with the same work and separate matrices and 272.14 μs for single-family online collection. That study already covers cross-multiplier algebra, Pareto prefix search and support-based scheduling. Its results constrain any speed claim for a new negative stream. [Previous four-family study](../../multimult104/README.md) · [Native service](../../multimult104/service.md)

In the retained TIFA source, the arrays smooth_redgx, u and a_idx_for_smooth describe accepted rows. The decomposition path factors the reduced value and restores the primes of A via add_primes_of_a. Native column indices index family-specific factor bases. A shared collector must remap every exponent by prime value, including large-prime labels that equal another family's small prime. Raw partials with equal residual L can be joined across streams by using the normalized root U₁U₂/L modulo N and square side V₁V₂/L². Test gcd(L,N) before inversion. Already paired native rows may contain such a modularly scaled root, so the original polynomial identity need not hold as integers for those rows. Check U²≡V modulo N. Carry both source coefficient contributions exactly once. For any normalized representation storing the product of both coefficient factors elsewhere, read that representation's exponent ledger.

Native drop_duplicate_relations and the large-prime pairing path suppress equal absolute roots within one multiplier. Preserve the distinction between equal roots from different multipliers unless the full square relation has been shown redundant. The N=119 witness above fails if one reuses the native absolute-root-only test globally.

## Matched native positive and negative SIQS streams

The native observer collected 5,264 accepted, fully decomposed relations from eight 80-bit and eight 96-bit inputs, with the first eight unconditional panel IDs in each width. It recorded every real half-interval painted and the cumulative positions when each Bernstein batch released its accepted relations. Each sign ran to native completion with the same input and dispatch hint. Indices p1 and n1 in saved witnesses refer to the first positive and negative admission in their respective streams. [Capture and limitations](mixed_native_capture.md)

For each input we evaluated all distinct pairs of admission prefixes, including the empty prefixes. There are 449 such rectangles in total. The primary checker built union prime-parity vectors without consulting the known factors, multiplied the original integer right sides of basis dependencies, took exact square roots, and tested gcds. The secondary checker constructed the previous repository's CRT character from the independently known labels to test all 449 outcomes with weighted elimination. It also reconstructed all 18 mixed-corner witnesses against source rows. The 1,247 equal-allocation checkpoints give the same number of paid positions to each sign, stopping when the shorter trace ends. Fixed-sign controls that have already succeeded are counted as successful at larger budgets.

| Bits | Inputs | Fixed positive | Fixed negative | Equal halves, separate | Equal halves, pooled | Best single per input | Best prefix allocation per input |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 80 | 8 | 1,872,000 | 2,898,000 | 3,540,000 | 3,420,000 | 1,770,000 | 1,770,000 |
| 96 | 8 | 6,352,950 | 7,890,450 | 11,574,300 | 10,836,300 | 5,787,150 | 5,787,150 |

Entries are sums of physical positions paid through the first productive prefix. A mixed corner is a productive pair that loses the split if either nonempty prefix is reduced by one release. We found six such corners at 80 bits and twelve at 96 bits, on 14 inputs across the two widths. Even the closest genuine corner cost 1.429 times the corresponding best single stream at 80 bits and 1.528 times at 96 bits. On every one of the 16 inputs, a single sign attained the unrestricted two-prefix minimum. Forcing equal progress on both streams let sharing beat separate matrices on one 80-bit and seven 96-bit inputs. This explains how sharing the same paid work can save positions while the additional stream still raises total work.

The horizon is limited to native-admitted and already-combined relations, their original release boundaries and these two fixed signed trajectories per input. The study of raw partials is separate. The comparison charges physical paint positions and supplies optimal stopping points in hindsight. It provides a lower bound within the observed trajectories on any causal schedule with the same release policy. It measures no elapsed time. [Per-input optima](mixed_native_summary.tsv) · [All prefix pairs](mixed_native_prefixes.tsv) · [Matched equal budgets](mixed_native_equal.tsv) · [Exact mixed gcd witnesses](mixed_native_witnesses.json)

To reproduce the native analysis from its captured files run `python3 -B mixed_analyze.py` and `python3 -B mixed_verify.py` in this directory.
