# Product-tree pruning preserves the exterior kernel and increases elapsed time

Across 20 recorded SIQS streams, the two-pass product-tree method took **931.234376 ms** to classify residuals and materialize an exterior-cycle basis, versus **227.240165 ms** for the native two-large-prime resolver with the same graph implementation. These are sums of the median time on each stream over three matched rotations. Their ratio is **4.0980**. Every individual stream favored the native path, with product-tree/native ratios ranging from 2.1823 to 4.6315. [Per-stream medians](peel_compare-summary.tsv) · [All 120 timed calls](peel_compare-times.tsv)

| Source bits | Streams | Native / product-tree retained rows | Kernel dimension | Native time, ms | Product-tree time, ms | Product-tree / native |
|---:|---:|---:|---:|---:|---:|---:|
| 144 | 4 | 7,545 / 7,003 | 3,319 | 5.396166 | 12.325168 | 2.2841 |
| 156 | 4 | 17,877 / 14,944 | 4,996 | 16.620499 | 49.969209 | 3.0065 |
| 168 | 4 | 30,458 / 24,472 | 7,565 | 33.529791 | 122.200290 | 3.6445 |
| 180 | 4 | 49,236 / 38,734 | 11,248 | 58.482959 | 240.356417 | 4.1099 |
| 192 | 4 | 75,888 / 55,091 | 14,251 | 113.210750 | 506.383292 | 4.4729 |

Each width sums the four paired stream medians, with their naturally occurring counts of primes, composites and rejected candidates. The combined ratio therefore weights streams by their native processing times. The native resolver and shared Rust graph used generic scalar build flags with automatic vectorization disabled. The product-tree library used its published optimized Rust/C build and the same installed GMP library; its build did not explicitly disable compiler auto-vectorization. No SME2 implementation was requested by these arms. The machine was nonexclusive. No concurrent benchmark from this study was scheduled. The run did not record host load or peak process RSS. [Stage totals in nanoseconds](peel_compare-widths.tsv) · [Measurement protocol](peel_compare-protocol.md)

## Why fewer rows took longer

Both arms received the same 1,326,388 resident row positions. Smooth values, singleton anchors, squares and every in-range prime or composite remained in the tape. Zero and above-bound residuals were represented by zero for both. The reference invoked the original msiqs resolver, including the primality and square checks, tinyecm64 and serial fallback. The two-pass Rust/GMP alternative classified residuals without native endpoint labels, safely pruned exterior bridges, and represented six rows with a repeated composite label. It returned 140,244 of the native path's 181,004 rows. [Blinded input archive](peel_compare-tapes.u64.gz) · [Per-stream input hashes and sizes](peel_compare-tapes.json)

The downstream common graph routine took 8.371917 ms on the pruned outputs versus 12.183833 ms on native outputs, a ratio of 0.6871. The classification step took 922.900917 ms versus 215.073833 ms, a ratio of 4.2911. Stage totals use per-stage medians, so their sum may differ slightly from the median of the combined measurement. The native classifier and the product tree return different row sets. Their timed contract includes translating those sets to the same exterior-kernel basis. [Common cycle construction](peel_compare_basis.rs) · [Reference resolver wrapper](peel_compare_native.h)

## What the verification establishes

The common routine materialized each fundamental cycle as the sorted list of original row positions. It included smooth self-loops, repeated edges and cycles involving at least one 2LP relation. All 41,379 basis vectors, comprising 80,394 row references, were byte-for-byte identical between methods in every paired rotation. Independently, on each arm the check reconstructed the original productive congruence of squares for all 20 moduli from that arm's own returned labels, the stored factor-base exponents and the polynomial values. Every reconstructed X and Z matched the archived values modulo N and yielded the same known proper factor by gcd. The corresponding capture had previously validated the complete returned prime pair with A4 v2. The replay itself did not call A4. [Basis digests, counters and factor checks](peel_compare-check.json) · [Original congruence witnesses](theory_certificates.tsv.gz)

The timing begins at the call to classify the residual tape and ends when the graph routine returns the allocated basis. Source tape creation, file I/O, input and output staging, checking known answers, copying and freeing the final output buffer, and certificate reconstruction are outside that interval for both arms. The experiment does not measure sieving a new integer, finding a factor-base dependency, or stopping collection online. It establishes a component slowdown at the recorded widths and batch sizes.

## Reproduction on the benchmark machine

Build the native fixed-policy two-LP source and the separate two-pass product-tree implementation first. The archived tapes suffice for independent replay without the original full capture. Run the following from this directory. The output files retain every row count, per-stream median, stage time and verification digest.

```sh
python3 -B native_build.py
python3 -B theory_peel_build.py
python3 -B peel_compare_build.py
python3 -B peel_compare.py restore
python3 -B peel_compare.py time
python3 -B peel_compare_analyze.py
```

The original complete capture can also be converted again with `python3 -B peel_compare.py prepare --trace /path/to/capture_rows.tsv.gz`. [Comparative build pins](peel_compare-build.json) · [Driver](peel_compare.py)
