# Prime-norm pair selection inside the stage-two search

For each marked curve of invariant $j=0$, generate the cubed abscissas of $Q,2Q,\ldots,KQ$. Comparing all distinct pairs uses $K(K-1)/2$ cross differences. A schedule retaining only $1\le b<a\le K$ for which $a^2+ab+b^2$ is an ordinary prime greater than 47 uses **72 of 276** differences at $K=24$ and **255 of 1,128** at $K=48$. Both schedules use the same additions and coordinate table. Each complete method first tries up to four curves, then falls back to the same Edwards micro-ECM and proved FLINT service. The scalar baseline goes directly to that service. [Mathematics](../README.md) · [Protocol fixed before timing](protocol.md) · [Rust implementation](bench.rs)

Two separate balanced panels have 48 products of each width 48, 56 and 60 bits. The primary panel reuses the earlier fixed inputs. The 144 confirmation products were newly generated from the prespecified seed. On confirmation, sparse $K=48$ averaged **23.74 µs** to return both factors, compared with **34.00 µs** for full $K=48$, **22.77 µs** for the original four-curve wheel and **10.04 µs** for direct Edwards. The full arm directly split 14 products, the sparse arm 12, and the wheel eight. All 6,912 completed requests matched the separately checked prime labels. [Primary data](primary.tsv.gz) · [Confirmation data](confirmation.tsv.gz) · [Per-width and per-pass comparisons](summary.txt)

| Panel | Schedule | Direct family hits | Extraction µs | Inclusive µs |
|---|---|---:|---:|---:|
| Primary | All pairs, 24 | 3 | 24.94 | 74.10 |
| Primary | Prime norms, 24 | 3 | 22.18 | 70.97 |
| Primary | All pairs, 48 | 8 | 36.94 | 85.53 |
| Primary | Prime norms, 48 | 8 | 26.01 | 74.81 |
| Primary | Previous wheel | 8 | 24.44 | 73.25 |
| Primary | Direct Edwards | — | 11.21 | 60.05 |
| Confirmation | All pairs, 24 | 5 | 23.05 | 69.99 |
| Confirmation | Prime norms, 24 | 4 | 20.84 | 67.79 |
| Confirmation | All pairs, 48 | 14 | 34.00 | 81.06 |
| Confirmation | Prime norms, 48 | 12 | 23.74 | 70.71 |
| Confirmation | Previous wheel | 8 | 22.77 | 69.62 |
| Confirmation | Direct Edwards | — | 10.04 | 56.69 |

The timings include all input-dependent setup, arithmetic, gcds and any fallback. Inclusive time adds two A4 calls and exact reconstruction. Each number is a mean of per-input medians over four interleaved passes. All measured fallback paths ended in Edwards. The experiment used a single generic Rust caller, disabled loop and SLP vectorization, and retained the native libraries used in the earlier comparison. Core affinity and exclusive host use were uncontrolled. The $K=48$ sparse arm took less time than its dense control at each width on both panels. Rate reductions from the coordinate loop include the cost of extra Edwards fallbacks whenever thinning missed a factor. [Build configuration](../../../octahedral/wide/README.md) · [Output and schedule audit](summarize.py)

## Exact audit of the lost matches

An untimed replay ran all four curves on all inputs, including curves skipped after an earlier split by the timed solver. In the primary replay, all six full-$K=24$ curve hits and all 14 full-$K=48$ hits survived thinning. In confirmation, two of eight full-$K=24$ curve hits and two of 19 full-$K=48$ curve hits were lost. These four losses had a unique full-schedule pair at the reported divisor. Independent affine arithmetic computed the exact residual point order in each case. [Primary curve replay](primary_audit.tsv.gz) · [Confirmation curve replay](confirmation_audit.tsv.gz) · [Certified exceptions](exceptions.tsv) · [Independent affine check](exceptions.py)

| K | Prime divisor | First matching pair | Residual order and norm | Occurrences |
|---:|---:|---|---:|---:|
| 24 | 963,407,971 | (15,11) | 511 = 7·73 | 2 curves for one input |
| 48 | 14,651,011 | (47,13) | 2,989 = 49·61 | 1 curve |
| 48 | 13,806,337 | (46,11) | 2,743 = 13·211 | 1 curve |

All three divisors were 1 modulo 3, and each residual order equalled the composite integer $a^2+ab+b^2$ for its matching pair. Raising by the stage-one exponent $\operatorname{lcm}(1,\ldots,47)$ can leave small prime factors of a point order if their multiplicities exceed the valuations in that exponent. The observed misses therefore concern composite residual orders. They do not contradict the prime-order preservation statement.

## Shared tables and reproduction

Each mask occupies one 64-bit word per upper index, 192 or 384 bytes per schedule, and each consecutive coordinate table uses 16 bytes per index, 384 or 768 bytes. The masks are compile-time constants independent of the product. The program allocates the same coordinate table and uses identical set-bit traversal in both consecutive arms at a given K. An isolated construction from scratch averaged approximately 1.32 µs and 10.77 µs for the sparse masks, across 256 timed builds per size on this host. The direct calls reuse compiled masks. [Table-construction check and timing](masks.txt)

Build bench.rs from this directory with the flags, libraries and objects specified in the [wide benchmarking instructions](../../../octahedral/wide/README.md). The executable accepts the following commands.

~~~sh
/tmp/asal-cm-consecutive masks
/tmp/asal-cm-consecutive panel /tmp/new-inputs.tsv /tmp/new-labels.tsv
/tmp/asal-cm-consecutive bench inputs.tsv
/tmp/asal-cm-consecutive audit inputs.tsv
python3 summarize.py
python3 exceptions.py
~~~
