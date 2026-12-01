# Scoring the actual midpoint norm on each VO208 polynomial

Using the actual polynomial at all 64 midpoints changed 1,215 of 4,096 sampled bin scores. Six additional partial relations passed the coarse sieve and two partials were lost. All 50 originally visible full relations remained visible and there were no additional full relations. Whole factorization on eight labelled 130-bit products used 4,489 polynomials against 4,494 for the original filter. It took 2.803 ms per input against the original 2.719 ms. The Rust scoring kernel, source transformation and all new solver calls are restricted here to a fixed panel of eight research products. [Arithmetic and relation counts](bins.tsv) · [Eight-input protocol](protocol.md) · [Complete work counters](work.tsv)

## Midpoint calculation

Write $W=2M$, $h=W/64$ and $x_i=-M+(i+1/2)h$. In this panel $h=160$, so each midpoint is an integer. The exact norm is $Q(x)=2Ax^2+2Bx+C$. The original first-family code sets one base byte from the reference magnitude $H$, large-prime ceiling, slack and mean contribution of omitted small primes. It then adds a correction determined by the sign of the discriminant and a fixed ideal shape. We retain its base initialization and replace only that correction. Our addition is the nearest integer to $\log_2(H/|Q(x_i)|)$, clipped to $[0,K]$. The cap $K$ is 4 for positive discriminants, preserving the original profile floor 0.08 after rounding, and 7 for negative discriminants. A zero norm gets the maximal correction. The final score retains the source's byte range 2 through 118.

Use the original binary64 value of $\log_2 H$ and compute $U=\lfloor2^{\log_2 H-1/2}\rfloor$ once per input. The experiment defines the integer transition for credit $j\ge1$ as $|Q|\le U\mathbin{\gg}(j-1)$. Binary lengths locate the nearest such threshold, requiring at most one further integer comparison. For each polynomial we evaluate its first midpoint and the first difference, then advance the two differences across bins. The second difference is $4Ah^2$. This uses integer additions within the polynomial. The independent direct binary64 log oracle agreed at all 4,096 archived points, and integer boundary tests cover values immediately on both sides of thresholds. A separate C build checked direct Horner values against all 64 written bytes at every update on each new trajectory. [Rust kernel and boundary test](bins.rs) · [Archived-bin and whole-call equivalence checks](check.py)

Earlier QS work compared accumulated log weights with the size of a polynomial value. A previous msiqs experiment here used 32 norm-midpoint estimates on the first polynomial per family, harmonic normalization and a different threshold scale. This comparison holds VO's reference magnitude, binning scheme and score conventions fixed and also tests updating on every Gray step. [Pomerance, Smith and Tuler, pp. 391–392](https://math.dartmouth.edu/~carlp/pipeline.pdf#page=5) · [Earlier msiqs geometry study](../../../reference104/sieve_norm/geometry.md)

| First comparison | Complete ms | Stock time / arm time, paired 95% interval |
|---|---:|---:|
| Original scalar VO208 | 2.719 | 1 |
| Actual midpoint, once per family | 2.736 | 0.994 (0.986–1.003) |
| Actual midpoint, each polynomial | 2.803 | 0.970 (0.955–0.987) |
| Serial native msiqs | 3.403 | 0.799 (0.758–0.851) |

All 256 timed calls reconstructed the exact input and both A4 checks passed. The measurements are means of the per-input median of eight complete calls across eight balanced inputs. Williams orders balance call positions and pairwise predecessors within an input; the 95% intervals resample input pairs 10,000 times. The sample is specific to the recorded arm64 machine and the shared A4 verification. [Calls](calls.tsv) · [Summary](summary.tsv)

## An exact sparse update over Gray steps

On a fixed family, $B$ changes by sign choices on the precomputed $B_j$ and $B^2-2AC=D$ is constant. Denote the first coefficient by $B_0$. Set $S=|B_0|+\sum_j|B_j|$. Then $|B-B_0|\le S$ and $|B+B_0|\le S$ at every step. The identity

$$Q_B(x)-Q_{B_0}(x)=2x(B-B_0)+(B-B_0)(B+B_0)/(2A)$$

gives $|Q_B(x)-Q_{B_0}(x)|\le E(x)= S(2|x|+\lceil S/(2A)\rceil)$. At family setup the Rust kernel marks a midpoint only if the two endpoint credits at $\max(0,|Q_{B_0}(x)|-E(x))$ and $|Q_{B_0}(x)|+E(x)$ differ. The credit is monotone in the absolute norm, so an unmarked midpoint keeps its original byte through every sign choice. A marked midpoint is recomputed exactly on the current polynomial. This proof applies to the checked integer range, same discriminant, same $A$, same thresholds, and same family coefficients. [Follow-up protocol](sparse/protocol.md) · [Audited kernel](bins.rs)

Of 144 families, 115 had no marked midpoint, and at most four of the 64 midpoints were marked in any family. The ordinary per-polynomial version recomputed 287,296 midpoint scores. The sparse version recomputed 10,913 and evaluated another 9,216 midpoint norms to construct its masks. Counting both gives **20,129** midpoint evaluations, a **14.27×** reduction for that operation. Mask construction, comparisons, dispatch and scoring have different costs. A direct C check verified every output byte on every polynomial, and the extracted factors and all instrumented work counters matched the full per-polynomial version on all eight inputs. [Per-input mask sizes and evaluations](sparse/mask_work.tsv)

In a separate eight-pass whole-call comparison the original took **2.764 ms**, family-only **2.774 ms**, full per-polynomial **2.809 ms** and sparse per-polynomial **2.772 ms**. Full / sparse was **1.013×** (input-paired 95% interval 1.003–1.022), while stock / sparse was **0.997×** (0.985–1.011). These observations support an improvement to the specific per-polynomial component. The complete sparse implementation and stock have overlapping paired uncertainty at this width. [Follow-up timings](sparse/calls.tsv) · [Summary](sparse/summary.tsv) · [Counters](sparse/work.tsv)

## Reproduction

Use the external revisions and A4 library described in the [wide measurement record](../../measure/README.md). The source transformer checks the VO C/header hashes, the input manifest hash and the finite input set. It writes only to a temporary build directory. From this directory:

```sh
rustc --edition=2021 --test -D warnings -C overflow-checks=yes bins.rs -o /tmp/vo-geometry-unit
/tmp/vo-geometry-unit
python3 -B bench.py "$VO_SOURCE" "$MSIQS_LIB" "$A4_LIB" /tmp/vo-geometry-results
python3 -B sparse_check.py "$VO_SOURCE" "$A4_LIB" /tmp/vo-geometry-sparse-results
```
