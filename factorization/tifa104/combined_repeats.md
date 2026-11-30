# Repeated comparisons with stock TIFA 0.5.2

On seven disjoint panels of 132 generated balanced semiprimes each, the general one-thread interface of stock TIFA took **230.116 µs** per number. The existing version with the packed factor-base product and weighted smoothness test took **211.313 µs**, a ratio of **1.08898×**. Its per-input median was lower on 902 of the 924 inputs. Both implementations also received the balanced-input hint on five of these panels. The corresponding times were **196.861 and 177.393 µs**, a ratio of **1.10975×**, with lower per-input medians on 658 of 660 numbers. [All individual panel comparisons](combined_repeats.tsv)

| Input hint | Distinct inputs | Stock / combined, pooled | Smallest and largest panel ratios |
|---|---:|---:|---:|
| General, receives $N$ | 924 | 1.089× | 1.081–1.104× |
| Both told the product is balanced | 660 | 1.110× | 1.094–1.136× |

The pooled figures are retrospective summaries of four scalar experiments on the same Apple M5 Max, using the same 0.5.2 release, tuning grid and combined algorithm. Each panel contains four inputs at every bit width from 72 to 104. For each input the calculation takes the median wall time separately for each arm in the same experiment. It then divides the mean of the stock medians by the mean of the combined medians. All included cases had the required equal within-experiment repetition count and zero external fallbacks. The 660 balanced-hint inputs are a subset of the 924 general-hint inputs. The panel ranges describe between-session variation on this host. [Original combined comparison](root_product_study.md) · [Common-scale experiment](shared_scale.md) · [Jacobi experiment](dependency_order.md) · [Square-root packing experiment](packed_extract.md)

Only paired observations of the unchanged stock and combined controls from these four experiments enter the calculation. Separate comparisons against other libraries, experiments with a different version of the combined algorithm and timings of the proposed modifications are outside this table. An earlier study on 132 semiprimes measured **7.08× in favor of stock TIFA 0.5.1** against this project's standalone Rust MPQS. The current combined package integrates scalar Rust kernels into TIFA. [Standalone Rust comparison](../hasse104/tifa.md) · [Combined package](root_product.md)

~~~sh
python3 -B combined_repeats.py > /tmp/combined_repeats.tsv
cmp /tmp/combined_repeats.tsv combined_repeats.tsv
~~~
