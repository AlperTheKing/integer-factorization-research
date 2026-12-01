# Geometry of two possible factor orientations

On a fresh 48-bit panel, the best tested translated baby table needed an average of 135.625 group elements when the algorithm always followed the smaller factor. At exactly the same baby table and length, using both factor orientations took 121.750 elements. These are counts after selecting the coefficient ranges. The selection itself examines hundreds of thousands of intervals per input. [Work by width and modulus](summary.tsv) · [Filtered inputs and counts](sieve.tsv)

| Product bits | Products | Smaller-factor method with interval subdivisions and image sieve | Both orientations at the same baby table | Both orientations choosing their own table |
|---:|---:|---:|---:|---:|
| 36 | 8 | 10.625 | 10.375 | 10.375 |
| 44 | 8 | 82.625 | 74.375 | 73.500 |
| 48 | 8 | 135.625 | 121.750 | 120.375 |

All three columns use $m=210$. For each input the first method selects its minimum count over the eight permitted sieve periods and all permitted baby table lengths, breaking ties by least period. Those choices use the public product. The last column minimizes over the same options. The count charges every stored baby and giant entry equally. This comparison measures a part of the factorization problem. It does not measure powers modulo $N$, shared polynomial evaluation, collision recovery or A4 checks.

## Exact candidate intervals

The promised inputs have two primes of half the product's bit width. Let $U$ be the power of two just above either factor. The possible factor interval is $[N/U,U]$. For a unit $j$ modulo $m$ write $h=N/j\pmod m$. Consider coefficients $1\le A\le m$ and $0<|C|\le m$ satisfying $CN\equiv Aj^2\pmod m$. If a factor $P\equiv j\pmod m$ belongs to an interval $I$, the actual sum $S=AP+CN/P$ has known residue $z=Aj+CNj^{-1}\pmod{m^2}$. The derivative vanishes modulo $m$, so this expression depends only on $j\bmod m$. Over $I$ the possible integer indices $(S-z)/m^2$ lie in a contiguous interval. Its endpoints follow from evaluating the real expression at the two interval endpoints and the stationary point $\sqrt{CN/A}$ when it exists and lies inside. Integer divisions and integer square roots certify all rounding, including negative coefficients and exact integer boundaries.

For the complete interval of either factor, exchanging $j$ with $h$, $A$ with $C$, and $P$ with $N/P$ preserves $S$ and $z$. The unsieved search normalizes the sign of $A$, which preserves range length. The sieved comparison retains both signs; the common residue table is the same in each factor orientation. For a singleton $j=h$ the smaller factor always suffices. Related methods use modular hyperbolas to restrict linear combinations of complementary divisors, and the residue-known lattice of Harvey and Hittmeir to choose short coefficients. [Hittmeir, 2023](https://doi.org/10.1016/j.jnt.2023.02.010) · [Harvey and Hittmeir, Proposition 3.3](https://arxiv.org/abs/2105.11105) · [Gao et al., §4](https://arxiv.org/abs/2512.19076)

## Why the gain from removing the midpoint cut is bounded

Place a grid of real endpoints on $[N/U,U]$, symmetric under $P\leftrightarrow N/P$ with center $\sqrt N$. For a row with $L$ consecutive raw indices and a common baby span $R$, covering its range takes $\lceil L/R\rceil$ giants. For each segment the best available coefficient pair minimizes this count. A shortest-path computation over ordered grid endpoints finds the least total giant count for a partition of the whole interval. A conventional algorithm using only the smaller factor may independently subdivide both residue classes. Under the exchange above, this is the same calculation with a compulsory cut at $\sqrt N$. Allowing the path to cross that point implements the full two-orientation policy.

For every fixed $R$, a path can have at most one segment crossing the midpoint. Split that segment in two and use its original row on each subinterval. Either subinterval is covered with a subset of the same tiles. The compulsory-cut optimum therefore uses at most twice as many giant entries as the unrestricted optimum. This gives the same twofold upper bound on the reduction in total elements, even if each implementation optimizes its own baby table. The proof also holds for a common residue-sieved baby table whenever each mirrored row has the same index image and translations. It concerns this interval-tiling model; it imposes no such bound on unrelated factoring techniques.

In an initial experiment on 96 products, simply merging every pair of residue classes sometimes **increased** integer candidate counts. At 48 bits and $m=210$ the means were 7,183 candidates for the two smaller-factor orientations and 9,767 for the single full-range orientation. A second experiment on 48 different products gave both methods interval subdivisions. At $m=210$, the matched-memory costs were 39.00 versus 33.75 elements at 36 bits, 93.19 versus 81.94 at 44 bits, and 159.31 versus 148.81 at 48 bits. Allowing both methods to choose their own common baby table can yield a larger difference. Some moduli with striking ratios had much larger absolute work than other moduli on the same inputs. [First experiment](protocol.md) · [Every row count](cases.tsv) · [Subdivision protocol](pieces.md) · [Subdivision results](pieces.tsv)

## Shared residue sieve and costs

For each odd prime $\ell\mid D\mid105$, try all $P=j+mt$ with $0\le t<\ell$ and reduce $k=(S-z)/m^2$ modulo $\ell$, using modular inversion modulo $m^2\ell$. These lifts give the entire image. Changing $P$ by $m\ell$ changes $S$ by a multiple of $m^2\ell$, because its linear term has derivative divisible by $m$. The inverse map $P\mapsto N/P$ permutes the lift classes modulo $m\ell$; after swapping coefficients it preserves the local image exactly. The verifier compared the two images for every tested coefficient pair.

For a common table modulo $\ell$, take the union of the squares including zero and a translate of a nonsquare times the squares including zero, minimizing the union's cardinality. Enumerate translations that contain the actual local image. This allows any compatible coefficient, including degenerate images when they fit. Combine the local tables by CRT. At $D=105$ the common set has 40 residues. If the raw span is a multiple $R$ of $D$, the baby table takes $R|T|/D$ entries. For an allowed row discard empty ends using its exact image, then choose the most recent permitted starting translation at or below its first candidate. Dividing the remaining span into length-$R$ blocks counts all giant tiles. Tests on 6,960 separate small intervals enumerated all starting phases and counted occupied tiles directly. Stănică's preprint develops the underlying translated forbidden sets in a full deterministic algorithm. Here they supply a stronger shared-table control in a finite geometric comparison. [Stănică, §5 onward](https://arxiv.org/abs/2611.06580) · [Sieve protocol](sieve.md)

The larger integer interval does not come free. At $m=210$ each orbit scans $420$ coefficient pairs before the sign choice, examines 36 intervals per pair on the eight-piece grid and evaluates both signs for the sieve. The benchmark computes these public-product quantities jointly for both policies. Packed baby and giant entries have the same width in each comparison. Temporary coefficient search, modular inversions, image generation, dynamic programming, catalog preparation and extraction are outside the reported element counts. All 168 products across the three experiments are distinct. The labeled factor pairs checked the applicable row bounds after selection; the solver for those bounds uses only the public input.

From this directory the following commands reproduce the entire finite experiment with generic scalar Rust and overflow checks.

```sh
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp -C overflow-checks=yes -D warnings menus.rs -o /tmp/orbit-geo
/tmp/orbit-geo audit
/tmp/orbit-geo | diff - cases.tsv
/tmp/orbit-geo pieces | diff - pieces.tsv
/tmp/orbit-geo sieve | diff - sieve.tsv
python3 report.py | diff - summary.tsv
```
