# Pairing signed numerator magnitudes during SIQS extraction

Pairing one-limb numerator magnitudes reduced native Montgomery multiplications in the numerator product from **73,324 to 39,796** on 1,033 observed dependency attempts. It produced the identical signed product modulo $N$ on every attempt. The elapsed-time improvement from two balanced-input panels did not survive a third, independently generated panel. The prior combined TIFA 0.5.2 package remains the reference. [Exact extraction events](packed_numerator-events.tsv) · [Factorial results](packed_numerator-summary.tsv) · [Independent confirmation](packed_numerator-c-summary.tsv)

## Single-worker result

The two initial panels each contained four new PARI-certified balanced semiprimes at each width from 72 through 104 bits. Four arms used the identical trained grid, scalar compilation settings, native libraries, input order and hint within each comparison. **Base** denotes the combined 0.5.2 archive with root-only factor-base construction and weighted smoothness. **X** adds numerator packing, **Y** adds the wide denominator packing, and **XY** applies both. The table gives means of per-input median wall times in microseconds. The ratio and its paired, width-stratified 95% bootstrap interval compare Base and X. Both factorization outputs and the absence of external backup were checked on all 16,896 timed calls. [Frozen protocol and binaries](packed_numerator-freeze.json) · [Timed calls](packed_numerator-cases.tsv.gz) · [Process runs](packed_numerator-runs.tsv) · [Y implementation](packed_extract_build.py)

| Panel | Input hint | Base µs | X µs | Y µs | XY µs | Base / X, 95% interval |
|---|---|---:|---:|---:|---:|---:|
| A | General | 210.101 | 211.056 | 210.184 | 209.741 | 0.99547 [0.99286, 0.99825] |
| B | General | 208.794 | 207.981 | 209.531 | 208.401 | 1.00391 [1.00219, 1.00555] |
| A | Balanced | 180.085 | 179.063 | 179.509 | 180.102 | 1.00571 [1.00256, 1.00914] |
| B | Balanced | 176.126 | 175.443 | 176.647 | 175.989 | 1.00389 [1.00247, 1.00536] |

X alone also beat Y on both balanced panels. The ratios Y/X were 1.00249 [1.00024, 1.00484] and 1.00686 [1.00529, 1.00856]. We therefore froze a third balanced-only comparison against both Base and released upstream TIFA before generating its 132 inputs. On panel C, X took **182.509 µs**, Base **182.365 µs**, and upstream **201.444 µs**. The Base/X ratio was **0.99921 [0.99734, 1.00101]**, with 60 of 132 per-input wins. All 2,376 calls in the six counterbalanced orders returned both certified factors. The release-to-X ratio of 1.10375 was similar to the release-to-Base ratio of 1.10462. These figures attribute the sustained improvement over upstream to the earlier combined package. [Confirmation freeze](packed_numerator-c-freeze.json) · [Inputs](packed_numerator-c-inputs.tsv) · [Individual confirmation times](packed_numerator-c-cases.tsv.gz) · [Complete confirmation summaries](packed_numerator-c-summary.tsv)

The prescribed stock/X comparison on panels A and B gave 1.10618 and 1.11111. Six independent, single-threaded worker processes consumed separate shards of 132 numbers. Median complete batch wall times for Base/X were 15.238/15.295 ms on A and 15.152/15.164 ms on B. With one worker the same times were 27.915/27.948 and 27.995/27.900 ms. These include process startup, input transfer, the complete factorization and worker exit. The third-panel condition for another parallel test was a positive third-panel scalar comparison. [A/B direct upstream comparisons](packed_numerator-stock-balanced.tsv) · [One- and six-worker observations](packed_numerator-parallel-balanced.tsv)

## Invariant and integration

Let $R=2^{128}$ and let a TIFA two-limb Montgomery accumulator $x$ be canonical modulo an odd $N<R$. For one-limb magnitudes $a,b\le2^{64}-1$, the product $w=ab<R$ is exact in two limbs. The native call with operands $x,w$ is valid even when $w\ge N$, since $0\le xw<NR$. It replaces the two numerators by one multiplication introducing one factor of $R^{-1}$. The program counts the reductions actually executed, so the existing final restoration by $R^{k_x}$ yields the same mathematical $X$. Large signed operands still pass individually through TIFA's original residue conversion, including modular reduction when required. Modulo an odd $N$, sign can be applied before or after Montgomery restoration. The canonical negation is $N-x$ for $x\ne0$ and zero when $x=0$. This also handles zero and nonunit inputs. [Rust grouping](packed_numerator.rs) · [Native primitive integration](packed_numerator_bridge.c)

The Rust routine groups the dependency's indexed terms in chunks of at most 128. A pending unmatched word survives a chunk boundary and is flushed after the last chunk. An XOR tracks the sign of small inputs. Moving the wide operands ahead of or behind pairs leaves the commutative product unchanged. For $s$ small and $b$ wide occurrences the exact reduction count is $b+\lceil s/2\rceil$. The native bridge allocates a 64-entry array of two-limb products and 128 wide row indices on the stack, about 1.5 KiB plus state. This adds a second walk over dependency indices and temporary memory traffic. The native loop retains its original decomposition accumulation. The arithmetic count covers X formation and excludes final Montgomery unscaling and all other extraction work.

The two-limb specialization probes the configured GMP header before building. C11 assertions verify the GMP integer header size, member offsets, signed integer representation, 64-bit pointers and limbs, no nails, and the sizes and offsets shared with Rust. Rust has matching layout assertions. The ordinary numerator path handles other layouts and moduli outside TIFA's two-limb specialization. Empty native inputs do not require a valid row or index pointer. Construction of the diagnostic tests and normal public CLI is included in the builder. [Package builder](packed_numerator_build.py)

## Verification and replay

For each of X and XY, a separate diagnostic compared **16,764 constructed products** with direct signed GMP multiplication modulo $N$. The tests include empty products, zero, unit and nonunit inputs, negative signs, maximal words, near-radix products, larger signed operands, odd singletons, and chunk boundaries up to 258 input occurrences. On the two real panels the diagnostic compared each reconstructed X with GMP and compared its reduction count with the exact formula. The X and XY trajectories agreed in all four panel/hint combinations. Both archives passed all 20 upstream C tests, and each regular CLI passed the 132 independently labelled semiprimes, 14 additional public API calls and five invalid input controls. [GMP oracle](packed_numerator_test.c) · [Public CLI checks](fast_check.py) · [Upstream test runner](upstream_tests.py)

Use the configured stock 0.5.2 CMake build, the prior combined archive directory, the previously built wide-Y directory, the matching general and balanced drivers and native library prefixes. The builder produces the two ordinary public CLIs in its output directory. The hash of the X archive in this experiment was `e7cf967f28fc7ff4cbd1aa611597ca90e28a7aff62bd931fec4488e93be9bb02`. XY was `c0b774f583c1f1ce9da8ebfa1e8e78343c5a118136e0a40594dc92dfcf47cf2d`. Choose a fresh output directory and output prefix for a replay. The prefix is a filename prefix in an existing directory. [Two-panel driver](packed_numerator_study.py) · [Third-panel driver](packed_numerator_confirm.py)

~~~sh
python3 -B packed_numerator_build.py "$stock" "$combined" "$wide_y" "$drivers" "$flint" "$gmp" "$mpfr" "$out" --qa
"$out/tifa-x" --balanced 143
python3 -B fast_check.py "$out/tifa-x"
python3 -B upstream_tests.py "$stock" "$out/libtifa-x.a" "$gmp"
for stage in freeze check measure summary; do
  python3 -B packed_numerator_study.py "$stage" "$out" "$drivers" "$grid" "$pari" "$prefix"
done
for stage in stock parallel; do
  python3 -B packed_numerator_study.py "$stage" "$out" "$drivers" "$grid" "$pari" "$prefix" --winner x --hint balanced
done
for stage in freeze measure; do
  python3 -B packed_numerator_confirm.py "$stage" "$out" "$drivers" "$grid" "$pari" "$prefix"
done
~~~
