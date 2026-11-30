# Single-thread TIFA and both embedded msiqs implementations

The joint package had the lowest average time of the four implementations at every one of the ten tested bit widths. Its nearest competitor on each pooled range was stock TIFA, which took **1.099×** and **1.089×** its time. Among the two independent msiqs implementations, the GMP edition was faster on both pooled ranges. [Per-width means, paired intervals and wins](msiqs-summary.tsv) · [Certified input panel](joint_holdout-inputs.tsv)

| Product bits, eight inputs per width | Joint TIFA µs | Stock TIFA µs | Embedded msiqs GMP µs | TinySIQS128 µs |
|---|---:|---:|---:|---:|
| 72 | 56.234 | 64.219 | 111.065 | 111.958 |
| 80 | 82.552 | 93.500 | 160.323 | 165.732 |
| 88 | 134.469 | 149.456 | 249.880 | 263.286 |
| 96 | 260.102 | 286.159 | 399.755 | 459.255 |
| 104 | 451.169 | 488.995 | 680.456 | 747.432 |
| **Pooled smaller group** | **196.905** | **216.466** | **320.296** | **349.533** |
| 112 | 850.586 | 948.016 | 1,164.885 | 1,253.747 |
| 116 | 978.781 | 1,062.883 | 1,311.469 | 1,447.609 |
| 120 | 1,313.490 | 1,422.117 | 1,608.919 | 1,959.849 |
| 124 | 2,010.401 | 2,174.154 | 2,375.651 | 2,807.810 |
| 128 | 2,292.745 | 2,499.497 | 2,817.513 | 4,778.609 |
| **Pooled larger group** | **1,489.201** | **1,621.333** | **1,855.687** | **2,449.525** |

The joint binary was faster on all 80 inputs against stock TIFA and TinySIQS128, and on 79 against embedded GMP SIQS. On the 124-bit input `0x8eb68c57f9a4242fa271abbdc6cdcdd`, GMP SIQS took 2,123.542 µs against the joint binary's 2,151.917 µs. Pooled GMP/joint time ratios were 1.627 (95% paired input interval 1.564–1.695) and 1.246 (1.213–1.279). These are measurements on an Apple M5 Max using the existing sample. [Raw per-input observations](msiqs-cases.tsv.gz) · [Runs and fallback counts](msiqs-runs.tsv)

## Scope and controls

Dana Jacobsen distributes two distinct serial engines. We used the pinned embedded sources. The GMP-free core accepts unsigned 128-bit inputs. We called `tinysiqs128(n)`, retaining its ordinary primality pretest, then recovered the complementary divisor. The GMP edition accepts inputs through 512 bits and can return a partial multiplicative partition. We called `gmp_siqs(n, &count, 0, 0)`, retaining ordinary pretests and releasing the returned partition inside the clock. The author describes the embedded editions as separately maintained copies. The earlier comparison with Kleinjung MPQS measured only TinySIQS128 and stopped at 104 bits. [Pinned msiqs editions and API](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/embedded/README.md) · [Earlier independent comparison](../reference104/tiny.md)

All four arms received only the modulus through their normal API. Stock and joint TIFA received their balanced-input hint and loaded the same official machine-trained grid at 72–104 bits. They used their built-in SIQS parameters at 112–128 bits. The msiqs APIs use their packaged default policies with no equivalent balanced flag passed. Their sources used the same Clang optimization and disabled both loop and SLP vectorization. The GMP edition additionally used the loop alignment suggested in its build example. Shared native GMP and FLINT libraries retained their existing platform-specific builds. This comparison assesses those deployment settings on balanced products.

The driver used the same complete-output checks and fallback for all arms. Inside the timed interval it verified both returned factors for primality, multiplied them to recover the input and sorted the pair. The certified labels were consulted outside the timed interval. All 2,560 observations passed with zero FLINT fallbacks. Four process rotations and their reversals gave eight observations per input per arm, with each arm appearing twice in each slot. Times are arithmetic means of within-input wall-time medians. The reported 95% intervals use 4,000 paired resamples stratified by exact bit width and quantify variation across inputs. [Binary, source and input hashes](msiqs-freeze.json) · [Study driver](msiqs_study.py)

Four fresh serial processes per engine and size group gave median peak resident memory of **4.289, 4.258, 3.555 and 3.766 MiB** on the narrow sample for stock TIFA, joint TIFA, TinySIQS128 and GMP SIQS, respectively. On the wider sample their medians were **4.664, 4.609, 4.125 and 3.984 MiB**. Each of the 32 children processed its full 40-input group, and all 1,280 results matched both prime labels with zero fallbacks. These are whole-process high-water marks from macOS `wait4`, including each executable, loaded libraries and allocator state. [Raw per-child RSS](msiqs-memory.tsv) · [Reproduction harness](msiqs_memory.py)

## SQUFOF2 and two quadratic fields

Bradford and Wagstaff use a two-dimensional sieve over primitive pairs for a binary quadratic form, then an ambiguous-form extraction. Their Section 8 obtains QS-like asymptotic time and space under stated hypotheses. The paper gives worked examples. We found no independently maintained executable for their full method accompanied by 80–128-bit timings. A previous matched-stream experiment in this project compared square-form extraction on 58 ordinary MPQS inputs; 241 completed extractions agreed with the classical method and one walk reached its cap. It did not measure a full two-dimensional SQUFOF2 relation collector. Prest and Zimmermann's two-nonlinear-polynomial NFS paper studies polynomial selection. The project's two-quadratics studies measured selection and norm constraints. None of these observations ranks a complete general two-quadratics implementation by speed on this panel. [Bradford and Wagstaff](https://homes.cerias.purdue.edu/~ssw/squfof2.pdf) · [Matched extraction study](../squarelift104/bw.md) · [Prest and Zimmermann](https://tprest.github.io/pdf/pub/polynomial-selection.pdf) · [Two-quadratics experiments](../doublequad104/README.md)

## Reproduction

With the unmodified pinned msiqs checkout, the existing wide service driver and a fresh output prefix, run the following from this directory. All four arm hashes and the panel hash are recorded before measurement. [Adapter builder](msiqs_build.py)

```sh
python3 -B msiqs_build.py /private/tmp/asal-reference104-msiqs \
  /private/tmp/tifa104-extend-v1/driver.c /private/tmp/tifa104-msiqs-replay \
  /opt/homebrew/opt/gmp /private/tmp/asal-flint-dev/prefix /opt/homebrew/opt/mpfr
python3 -B msiqs_study.py /private/tmp/tifa104-extend-v1/stock \
  /private/tmp/tifa104-expanded-lib/service /private/tmp/tifa104-msiqs-replay/tiny \
  /private/tmp/tifa104-msiqs-replay/gmp /private/tmp/tifa104-tune-study/trained/grid/siqs.tuning \
  /private/tmp/tifa104-msiqs-replay/result
```
