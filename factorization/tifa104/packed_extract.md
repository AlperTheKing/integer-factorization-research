# Packing prime powers in the final quadratic-sieve square root

Packing adjacent prime factors into 128-bit operands removed **79.1%** of the Montgomery products used to form the square root $Y$ on two fresh 132-number panels. The general-input TIFA service was **1.0062×** as fast with the change on the first panel and **0.9994×** on the second. The smaller 64-bit packing also failed to reproduce a complete-factorization gain. The existing combined 0.5.2 package remains the baseline. [Scalar comparisons and intervals](packed_extract-summary.tsv) · [Every elapsed measurement](packed_extract-cases.tsv.gz) · [Live dependency counts](packed_extract-events.tsv)

| Panel and input policy | Stock 0.5.2, µs | Existing combined, µs | Pack to 64 bits, µs | Pair to 128 bits, µs | Combined / 128-bit, 95% paired interval |
|---|---:|---:|---:|---:|---:|
| A, general | 232.750 | 214.253 | 212.491 | 212.935 | 1.0062 (1.0034–1.0088) |
| B, general | 231.115 | 213.319 | 213.339 | 213.446 | 0.9994 (0.9978–1.0011) |
| A, balanced | 198.331 | 179.811 | 180.789 | 181.329 | 0.9916 (0.9884–0.9948) |
| B, balanced | 196.957 | 180.021 | 180.250 | 179.945 | 1.0004 (0.9989–1.0020) |

## The exact change

For dependency exponent totals $e_p$, the extractor forms $Y=\prod_p p^{\lfloor e_p/2\rfloor}$. In the released small-modulus path, TIFA groups repeats of each single prime into word-sized products. The experimental Rust routine traverses the same prime copies in the same order and keeps multiplying its current word until the next factor would overflow. Each completed word goes into a 128-word stack buffer. The 64-bit version submits each word to the native Montgomery multiplier. The 128-bit version forms an exact widening product of each adjacent pair, with a final single word for an odd count. A zero product count leaves the initial multiplicative identity. [Rust packing routine](packed_extract.rs) · [Native integration](packed_extract_build.py) · [Upstream extraction](https://github.com/milanje/tifa/blob/v0.5.2/lib/utils/src/lindep.c#L768-L920)

For odd $n>1$ representable in two 64-bit limbs, the native radix is $R=2^{128}$. The running residue $a$ is canonical and every submitted operand $b$ satisfies $b<R$, hence $ab<nR$. This is the native reducer's input bound even when $b\ge n$. Each Montgomery product introduces one factor of $R^{-1}$. The new $k_y$ counts the submitted operands, so the original unscale restores the same $Y$ modulo $n$. Packing writes the temporary buffer before touching the accumulator or $k_y$. If the buffer fills, the ordinary C loop starts from its original state. Even moduli and moduli larger than two limbs use the existing GMP path. The calculation and scale of the other square root $X$ are unchanged. [Original Montgomery reduction](https://web.itu.edu.tr/~orssi/dersler/cryptography/Montgomery.pdf) · [Independent arithmetic and operand-count bounds](packed_extract_bound.md)

## What the extraction saved

Across the general and balanced policies, the native tracing services encountered **1,125 dependencies**. The three implementations needed 158,360, 65,050, and 33,074 Montgomery products, respectively, for $Y$ before unscaling. Forming $X$ cost 79,257 products in each implementation. The same long dependency exceeded the scratch capacity once under each input policy, and the C path computed its 272 products both times. The largest successful packing used 122 words. These counts cover the final extraction. Complete elapsed time also includes finding relations, linear algebra, packing and scale restoration. [Every dependency's original and new counts](packed_extract-events.tsv)

In a separate checked build, each restored $Y$ matched an independent GMP calculation directly from the exponent vector on all 1,125 dependency visits in each variant. Tests of each variant also compared 3,937 synthetic products to GMP across modulus widths 2–128, exercised 127 scratch overflows with the accumulator and counter unchanged, and checked a second Montgomery operand of $R-1$ at 127 widths. [GMP oracle and boundary tests](packed_extract_test.c)

Both candidate archives passed all 20 registered upstream TIFA 0.5.2 tests, including the native threading test. Each public CLI also reproduced 132 unlabeled panel factorizations and passed 14 additional API controls and five invalid-input checks. [Upstream suite runner](upstream_tests.py) · [Public API checks](fast_check.py)

## Timing and reproduction

The panels use four independently sampled, certified balanced semiprimes at each width from 72 to 104 bits. The two panels are disjoint. Each arm used one software thread, the same trained TIFA grid and the same general or balanced input setting as its competitors. All four builds ran in every position twice in eight rotated and reversed orders. Every one of the **16,896** timed complete calls returned both certified prime factors through its own factoring path. The table contains arithmetic means of per-input median wall times. The percentile intervals resample paired inputs within bit widths and are unadjusted for multiple comparisons. The candidates have separate archives and the checked tracing binaries ran outside the timings. [Frozen settings](packed_extract-freeze.json) · [Panel A](packed_extract-a-inputs.tsv) · [Panel B](packed_extract-b-inputs.tsv) · [Process runs](packed_extract-runs.tsv) · [Existing combined library](root_product_study.md)

Supply the pinned stock TIFA 0.5.2 build, the packed-root plus weighted-smoothness archive directory, the matching default and balanced drivers, and the dependency prefixes. Build into a fresh directory and use a new result prefix. The study hashes all four services for each input policy before generating either panel. The production libraries contain the C and Rust arithmetic. The trace builds additionally compute the independent GMP result for each native dependency.

```sh
python3 -B packed_extract_build.py "$stock" "$combined" "$drivers" "$flint" "$gmp" "$mpfr" "$build"
for step in freeze measure trace summary; do
  python3 -B packed_extract_study.py "$step" "$build" "$grid/siqs.tuning" "$libpari" "$prefix" || exit
done
for arm in packed64 packed128; do
  python3 -B upstream_tests.py "$stock" "$build/libtifa-$arm.a" "$gmp" || exit
  python3 -B fast_check.py "$build/tifa-$arm" || exit
done
```
