# How many entire sieve polynomials must a productive relation use?

On 66 generated 72–104-bit semiprimes, a chooser given the winning polynomials in advance would paint **10,157,312 of 15,302,144 positions** through the first available split. That is a 33.62% reduction in positions, a ratio of 1.507×. On 57 inputs the reduction was at least 10%, and the largest individual ratio was 2.4×. This is an exact minimum for the retained rows of the original multiplier up through its first productive whole polynomial on each input. All predecessor polynomials may be generated, and the chooser may omit the painting of any of them. The cost of discovering which ones to omit is outside that bound. [Primary optima and witnesses](polynomial_support_primary.tsv) · [Independent sample](polynomial_support_replication.tsv) · [Original data and polynomial generator](../allrelations104/trace.md)

| Positions through the first split | Seed 105211 | Seed 105223 | Fraction of original over 66 inputs |
|---|---:|---:|---:|
| Original order | 7,682,304 | 7,619,840 | 100.00% |
| Exact minimum for individual polynomials | 5,035,520 | 5,121,792 | 66.38% |
| Exact minimum for blocks of two polynomials | 6,627,072 | 6,569,728 | 86.24% |
| Exact minimum for blocks of four | 7,481,600 | 7,269,632 | 96.40% |
| Exact minimum for blocks of eight or sixteen | 7,682,304 | 7,619,840 | 100.00% |
| Keep every polynomial touched by the ordinary parity kernel | 6,476,800 | 6,587,136 | 85.37% |
| Keep every polynomial surviving repeated singleton-column deletion | 6,940,672 | 6,970,624 | 90.91% |

A block starts at the first polynomial or an ordinal one past a multiple of the block size. The final block ends at the observed horizon. One hit charges the full length of the associated block, including polynomials whose own rows do not occur. The kernel and singleton rules use relations already observed across the entire horizon. Their positions express the potential value of knowing that information before sieving.

## Why the minimum is exact

For each retained row let $u_i^2\equiv v_i\pmod N$. Form a matrix $A$ with one row per occurrence, one column for the sign of $v_i$, and one column per prime in $|v_i|$, with exponents reduced modulo two. A binary coefficient vector $s$ gives a positive integer square exactly when $A^T s=0$. On this kernel the local root orientations at the two known prime divisors define a linear bit $c(s)$, equal to one exactly when the two square-root signs differ. A dependency with $c(s)=1$ gives a proper gcd. The input factors are available only for the retrospective local sign calculation. Euclidean gcd extraction verifies every winning witness independently. [CRT derivation](../allrelations104/oracle.md) · [Implementation](polynomial_support.py)

The first productive complete polynomial defines the horizon, including all retained rows of that polynomial. The resulting kernel dimension was between 1 and 10. Gaussian elimination with provenance supplies one productive vector $s_0$ and a basis of the vectors in the kernel with sign bit zero. The complete set of productive vectors is their affine coset through $s_0$. We enumerated every member and summed the lengths of the distinct polynomials touched by its support. A productive set of whole polynomials must contain such a support. Conversely, each enumerated support can be recovered after painting precisely the polynomials that meet it. Minimizing this sum therefore gives the exact optimum over arbitrary subsets of the horizon.

Every ordinary kernel vector either belongs to the productive coset or is the difference of two members of it. Consequently the indices touched by at least one productive support are exactly those touched by the whole ordinary kernel. This union can be computed from ordinary signed prime parities alone. A polynomial disjoint from it can be omitted from every solution. The individual polynomials *indispensable to all* productive supports account for 6,729,472 positions. Compatibility between the choices for different optional polynomials raises the minimum to the 10,157,312 positions above.

A second implementation reconstructed the signed prime parities from the original integer values and native residuals. It selected pivots in the opposite order and enumerated all nonempty ordinary dependencies, without receiving the prime factors or constructing CRT signs. Using integer roots and gcds, it found 308 proper splits among 583 nonempty dependencies in the first sample, and 888 among 1,743 in the second. All minima for block sizes 1, 2, 4, 8 and 16, all indispensable and union-of-kernel counts, and every winning witness matched. [Independent verifier](polynomial_support_check.py)

## What two ranking rules can realize

Within the supplied horizon we evaluated three orderings. The geometry rule prefers smaller mean log absolute reduced polynomial value on 16 equally spaced midpoint samples, using $Q=((A(x-d)+B)^2-kN)/A$. The pilot rule paints the first eighth of each polynomial and counts its retained rows. It tests for a factor after each head, then paints the remaining seven-eighths in descending pilot density, checking at each completed tail. The third ordering gets each full polynomial's true retained-row density for free. Ties retain the original order. Each rule admits mixed-polynomial dependencies and pays the full painted head or tail even if a useful row lies early in it.

| Ordering on the supplied horizon | Positions, both panels | Fraction of original |
|---|---:|---:|
| Geometry at 16 sample points | 15,115,008 | 98.78% |
| Paid one-eighth pilot | 15,186,336 | 99.24% |
| Actual retained density supplied in advance | 14,681,600 | 95.94% |

These rankings already receive the endpoint in hindsight. We also applied each of the first two rules in successive batches of eight geometries, with no knowledge of the stopping position. All eight polynomials of a batch must be generated before it is reordered. On 14 geometry cases and 11 pilot cases the original native program stopped before the final batch of eight was fully recorded. We bound the unknown completion using the constant interval length of the native parameter row. Painting every missing polynomial and then the known required work suffices, and success cannot precede the first possibly productive charged segment. A pilot can also certify a split in already-observed heads regardless of the unavailable geometry. Across all cases this gives **15,233,536–15,410,944** positions for geometry and **15,256,000–15,413,728** for the pilot. Even the favorable endpoints save less than 1% relative to the ordinary 15,302,144 positions. The reported segment boundaries are position costs. Generating buffered polynomials, scoring them and solving are additional work. [Causal replay and censoring bounds](polynomial_support_schedule.py) · [Primary cases](polynomial_support_schedule_primary.tsv) · [Second sample](polynomial_support_schedule_replication.tsv)

## Combining multiplier families with the same generation budget

The earlier exhaustive study optimized prefix lengths over four ranked multiplier families, charging all positions of every preceding polynomial. Its global optima on 66 inputs were all attained by a single family. Here we consider all six pairs, restrict their **combined prefix lengths in positions** to the corresponding original single-family budget, and find every first-success corner. Such a corner is productive and removing the final polynomial from either nonempty prefix destroys that property. The budget charges the full lengths of all generated geometries in the two prefixes as an allowance. The painting objective then permits omitting any polynomial in that rectangle. Geometry selection and the choice of family or pair are free to this oracle. [Original four-family result](budget.md) · [Ranked streams](trace.md) · [Two-family support search](polynomial_support_pairs.py)

The two panels yielded 190 distinct eligible onset rectangles, including 90 with two nonempty prefixes. Their kernel dimensions were at most 12, and enumeration inspected 4,732 productive supports counted across the respective rectangles. Selecting only among single-family onsets gave **9,863,936** painted positions. Including mixed onsets reduced this to **9,857,792**, an extra **6,144** positions saved on exactly one input. On that 94-bit input of seed 105211, ranks 2 and 3 supplied the first 48 and 81 polynomials respectively. The best single-family support used 181,248 positions, and the mixed support used 175,104. The witness was checked directly. The resulting 1.552× ratio to rank 1 covers two-stream onset rectangles and their stated generation budget. Later rectangles, arbitrary new polynomials, and three- or four-family mixtures with selective painting are outside this calculation. [Primary allocations and witnesses](polynomial_support_pairs_primary.tsv) · [Second sample](polynomial_support_pairs_replication.tsv)

## Reproduction

Run from this directory with the public labels and the full uncapped first-ranked geometry for each seed. The primary geometry SHA-256 is `599db36105433e7dc8a1034ce8eee8d7b1a07b2316199fe160a1b24b44ee4291` and the second sample's is `ef987e7ee9b192eba416bc556cb097a6a7f988db8caa7d0d451942f4dc0efd6f`. Use the previously published native traces of multiplier ranks 2, 3 and 4 for the same seed. Replace `primary` by `replication` and select the corresponding geometry and ranks for the second panel.

~~~sh
labels=../results/adic104-bench-inputs.tsv
python3 -B polynomial_support.py "$labels" "$geometry" budget_exact_primary.tsv > /tmp/poly-support.tsv
cmp /tmp/poly-support.tsv polynomial_support_primary.tsv
python3 -B polynomial_support_check.py "$geometry" /tmp/poly-support.tsv
python3 -B polynomial_support_schedule.py "$labels" "$geometry" /tmp/poly-support.tsv > /tmp/poly-schedule.tsv
cmp /tmp/poly-schedule.tsv polynomial_support_schedule_primary.tsv
python3 -B polynomial_support_pairs.py "$labels" "$geometry" /tmp/poly-support.tsv "$rank2" "$rank3" "$rank4" > /tmp/poly-pairs.tsv
cmp /tmp/poly-pairs.tsv polynomial_support_pairs_primary.tsv
~~~
