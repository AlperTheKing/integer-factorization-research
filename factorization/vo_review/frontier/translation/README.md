# Exact SIQS setup and the scope for reusing sieve rows

On 30 new 130-bit products of two 65-bit primes, an exact Rust replacement for two VO208 setup operations reduced mean complete time from **2.845 to 2.779 ms** on an Apple M5 Max. The modified build finished sooner on all 30, with a paired stock-to-modified ratio of **1.024×** (95% input bootstrap interval **1.021–1.026×**). With loop and SLP vectorization disabled in the matched builds, the times were 2.955 and 2.881 ms. Stock serial msiqs took 3.451 ms and general-policy TIFA 0.5.2 took 3.800 ms on these same inputs. [Paired timings and reference builds](bench/README.md) · [Predeclared comparison](protocol.md)

| Paid single-worker operation | Original | Modified | Original / modified |
|---|---:|---:|---:|
| Select the signed multiplier, isolated | 18.078 µs | 0.720 µs | 25.11× |
| Select the multiplier and scan 498 odd factor-base entries, isolated | 91.231 µs | 35.566 µs | 2.57× |
| Complete factorization of a balanced product | 2,844.756 µs | 2,779.392 µs | 1.024× |

The sieve scores candidate multipliers using the quadratic characters of kN at 31 small odd primes. Multiplicativity lets the new kernel evaluate N once per prime and reuse the characters of k. The modular root calculation also reuses powers that the old path evaluated separately. Mathematical identities for quadratic characters and Tonelli–Shanks are established. The implementation preserves the selected multiplier, the orientation of each modular square root, and the resulting polynomial stream. Separate checks covered all 14,582,740 nonzero residues for the odd primes below 16,384, and 366 complete fixture calls returned the same divisor and work counters. [Implementation, exhaustive checks and prior art](native/README.md) · [Handbook of Applied Cryptography, chapter 3](https://cacr.uwaterloo.ca/hac/about/chap3.pdf)

The additional static tables occupy 7,852 bytes. In the default builds the two isolated process observations gave additional peak memory of 7.938–8.000 MiB for the modified service and 7.828–7.844 MiB for stock. Reported warm timings exclude context setup. At two resident workers handling distinct integers, the median for a batch of all 30 fresh inputs fell from 44.162 to 43.128 ms. The speed ratios for moving from one worker to two were 1.922× for stock and 1.919× for the new build. No common hard memory cap or within-one-input parallel speedup was established in this test. [Setup and throughput](bench/README.md)

## Using the new setup in the mixed-input combination

The earlier TIFA 0.5.2 combination runs its normal p−1 test and up to eleven ECM curves before handing an unresolved root to VO208. Replacing the VO setup in that service preserved all 181 indexed outputs. In an interleaved four-arm replay on the **same** 120 mixed-width inputs as the prior study, the new combination averaged **1.980 ms**, the previous combination **2.023 ms**, stock TIFA 0.5.2 **2.202 ms**, and direct stock VO **2.739 ms**. The incremental gain over the previous combination was **1.022×** (1.020–1.023×). The ratio to stock TIFA was **1.112×** (1.090–1.134×). The direct VO reference still won on all sixty inputs with smaller primes of 48, 58 or 65 bits. These mixed inputs have six equally weighted factor widths and are separate from the new thirty-input balanced panel. [Mixed-panel timings and replay protocol](combined/README.md) · [Paired comparisons](combined/ratios.tsv) · [Native build audit](combined/build.json)

## Reusing the marks from the previous polynomial

A separate mathematical experiment examined **32,638,458** same-prime marks across 4,494 polynomials in 144 archived SIQS families. For each pair of siblings, count how many marks could be copied from the previous row with one freely chosen translation or reflected translation. Both finite window edges must be respected. We evaluated **all 68,979 pairs**. A matched mark must have the same prime label and location after transformation. [Exact pair counts, source verification and scope](oracle/README.md)

| Allowed change | Transferable marks | Fraction of all marks |
|---|---:|---:|
| Original order, best translation per edge | 2,190,378 | 6.71% |
| Original order, best translation or reflection per edge | 2,376,482 | 7.28% |
| Best possible family ordering and either transform | 2,960,487–2,972,840 | 9.071–9.108% |

The lower endpoint of the last row comes from explicit paths. The upper endpoint uses a maximum spanning tree with integer vertex potentials; a second implementation independently recomputes the upper certificate for each family. Even with free selection of the order and transform, the original tier mark count divided by the remaining count is at most **1.10022×** under this model. Both endpoints charge the first polynomial of every family in full. The bound holds for visiting the same published set of polynomials. Changes in which families are generated, the first productive dependency, per-prime transformations, and techniques working directly on aggregate scores have different costs. [Divisibility argument and graph certificate](path_bound.md) · [Per-family witnesses](paths.tsv)

## Reproduction

Generate the independent panel from certified primes with the same FLINT library as the width study. The native and benchmark subdirectories contain the build recipes, source hashes, raw clocks and verification commands. To recompute the graph analysis, run from this directory.

```sh
python3 -B fixtures.py | cmp - inputs.tsv
python3 -B paths.py | cmp - paths.tsv
python3 -B divisor_bound.py | cmp - divisor_bounds.tsv
```
