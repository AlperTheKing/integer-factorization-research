# Detecting a local collision by evaluating a derivative

On 30 new balanced products of 48, 56 and 60 bits, a product polynomial gave the same factor-detection decisions as checking the full triangle of cubed abscissas. At 1,024 indices the derivative reduced mean extraction time from 1,358 to 1,222 µs against a four-stream scalar triangle with early exit. The direct Edwards micro-ECM control took **7.88 µs**. At 48 and 256 indices the four-stream triangle was faster than the derivative. [Strengthened control protocol](blocked_protocol.md) · [Results by input width](blocked_summary.txt)

| Indices | Direct family hits out of 30 | Four-stream triangle, extraction µs | Derivative, extraction µs | Triangle / derivative, comparison phase | Triangle / derivative, extraction | Triangle / derivative, with A4 |
|---:|---:|---:|---:|---:|---:|---:|
| 48 | 3 | 28.43 | 45.23 | 0.175 | 0.629 | 0.801 |
| 256 | 11 | 161.31 | 213.82 | 0.682 | 0.754 | 0.801 |
| 1,024 | 19 | 1,358.00 | 1,221.53 | 1.067 | 1.112 | 1.105 |

Complete extraction includes curve/table construction and the usual Edwards/FLINT fallback. Inclusive time adds reconstruction and A4 on both factors. Each number is a mean of per-input medians over three interleaved passes. The 1,024-index extraction ratio by width was 0.698 at 48 bits, 1.330 at 56 bits and 1.029 at 60 bits. Its paired, width-stratified 95% input-bootstrap interval for all 30 was [1.004, 1.197]. The interval excludes clock or machine-load variability across campaigns. In the strongest control process-wide median peak RSS was 3.22 MiB for the 1,024-index triangle, 4.89 MiB for the derivative and 3.16 MiB for Edwards. [Timing rows](blocked_timings.tsv.gz) · [First-curve phase rows](blocked_phase.tsv.gz) · [Fresh-process memory](blocked_memory.tsv)

The original protocol used a single final product gcd with conditional replay. Against that triangle, extraction at 1,024 indices appeared **4.073×** faster and the comparison phase **6.051×** faster. We subsequently specified the independent four-stream control, which checks every 256 pairs and stops at the first split. This change accounts for most of the apparent advantage. Both direct implementations and the native polynomial allocations are included in the timed paths. [Original protocol](protocol.md) · [Original results](summary.txt) · [Raw original timing](timings.tsv.gz) · [Blocked direct code](blocked.rs)

## What the polynomial decides

For an odd modulus N and finite affine labels, first remove whole-modulus duplicates. For the resulting distinct labels form the monic polynomial F(T) = ∏(T − xᵢ). The product rule in the ring ℤ/Nℤ gives

$$F'(x_i)=\prod_{j\ne i}(x_i-x_j).$$

The product of all derivative values has a nontrivial common divisor with N exactly when some pair differs by a nonunit. A proper gcd with N is already a factor. On a saturated aggregate gcd, look up a derivative value with nontrivial gcd. A proper value gcd again gives a factor. If that value vanishes modulo N, inspect its at most K−1 partners. Since the labels are distinct modulo N, each of those differences is nonzero modulo N. A prime dividing the value and N must divide at least one difference. Its individual gcd therefore exposes a proper divisor. This argument works for nonsquarefree moduli too. The existence guarantee permits different proper divisors for different discovery orders.

For the measured squarefree two-prime inputs the projective front end separately records exceptional curve operations, returns a proper denominator gcd as a factor when the table is finished, removes global infinity and normalizes the finite coordinates by one batch inversion. Both triangle and derivative consume the same sorted residues. The timed driver uses two documented FLINT calls for polynomial construction and fast evaluation. With multiplication cost M(K), a subproduct and remainder tree take O(M(K) log K) ring operations with monic division. Recovering a saturated row adds at most O(K) gcd operations, plus O(K log K) comparisons to sort the original labels. This is a bound in the *table length*. It gives no factorization complexity improvement in the bit length of N without a separate bound on factor discovery. [FLINT multipoint algorithm](https://flintlib.org/doc/algorithms/polynomials/subproduct-tree.html) · [FLINT bridge](flint_bridge.c) · [Rust implementation](bench.rs)

## Why the larger table loses to Edwards

At K=1,024, 16 inputs produced a factor in the coordinate comparison and three during table generation. Eleven still needed Edwards. On this panel an ideal zero-cost prefix with these exact 19 hits would still spend 2.85 µs per input in fallback, leaving a total average prefix budget of 5.03 µs to beat Edwards. For the 27 first curves that reached the coordinate comparison, just generating the table took approximately 23 µs. The finished derivative pipeline averaged 1,222 µs per input. Increasing table length buys coverage, with a measurable cost even before comparing any coordinates. The observed upper speed limit for this fixed hit set against Edwards, even with a free prefix, was 2.77× in extraction. [Per-width and break-even figures](blocked_summary.txt)

## Validation and reproduction

All 1,260 complete outputs across the original and supplemental runs matched independently verified reference factors and passed both A4 checks. All 1,080 first-curve phase rows were checked for matching stage and factor existence. On 168,452 additional finite lists per direct implementation, the FLINT derivative values matched explicit word-arithmetic products at every point. Tests include distinct primes covering different partners of the same saturated root, global duplicates, prime powers, mixed denominator gcds and global infinity. The generator's 30 products are disjoint from both prior 144-input panels. [Finite checks](check.rs) · [Timing verifier and summary](summarize.py) · [Public inputs](inputs.tsv) · [Independent labels](labels.tsv)

The benchmark ran on shared Darwin arm64 with Rust 1.100.1, FLINT 3.7.0, the established A4 bridge, and scalar Edwards objects. The Rust compiler used generic CPU, disabled loop and SLP vectorization, and FLINT used a single worker. The installed native FLINT polynomial kernels may use machine-specific instructions. No CPU affinity or frequency lock was applied. Raw phase and memory data for the original run are also included. The reproduction commands below use macOS with paths configurable in the build script. [Build](build.sh) · [Common native dependencies](../../../octahedral/wide/README.md) · [Initial load](host.txt) · [Original phase rows](phase.tsv.gz) · [Original memory rows](memory.tsv)

~~~sh
sh build.sh
/tmp/asal-cm-product check
/tmp/asal-cm-product panel /tmp/cm-product-inputs.tsv /tmp/cm-product-labels.tsv
/tmp/asal-cm-product bench inputs.tsv
/tmp/asal-cm-product phase inputs.tsv
python3 memory.py /tmp/asal-cm-product inputs.tsv
BLOCKED=1 OUTPUT=/tmp/asal-cm-product-blocked sh build.sh
/tmp/asal-cm-product-blocked check
/tmp/asal-cm-product-blocked bench inputs.tsv
/tmp/asal-cm-product-blocked phase inputs.tsv
python3 memory.py /tmp/asal-cm-product-blocked inputs.tsv
python3 summarize.py
python3 summarize.py blocked
~~~
