# Measured native work through the first unrestricted square

On the eight 120-bit balanced inputs the native SIQS setup and byte fills through the first productive unrestricted half averaged 205.016 µs. Giving the algorithm the stopping half in advance and charging only these operations and A4 on the two recovered factors gave 264.076 µs. The same scalar balanced TIFA service completed the ordinary search with A4 in 1,359.469 µs. The measured ratio was 5.148 (paired 95% interval 4.854–5.405). A tenfold improvement on these inputs would require changing additional costs, even with free relation processing. [Observed times](prefix_runs.tsv) · [Results by width](prefix_summary.tsv)

| Bits | Distinct inputs | Physical halves filled in total | Native setup and fills, µs | Setup, fills and A4, µs | Complete balanced control with A4, µs | Control / optimistic time, paired 95% interval |
|---:|---:|---:|---:|---:|---:|---:|
| 80 | 8 | 52 | 24.505 | 81.385 | 143.651 | 1.765 (1.671–1.854) |
| 120 | 8 | 268 | 205.016 | 264.076 | 1,359.469 | 5.148 (4.854–5.405) |

The diagnostic starts the wall clock before dispatch on each input. It follows the same one-thread TIFA 0.5.1 expanded package, balanced hint, parameter choice, allocations, factor base, first polynomial and sieve setup as the archived trajectories. The ordinary native fill routine marks the entire byte array before any row can be read, including in the last half. It uses the native polynomial and sign transitions. After a fill the diagnostic moves the scan cursor to the end, which grants free search of its contents. There is one timing interval around the entire uninterrupted fill loop. A separate run matched each of the 320 emitted halves against the archived polynomial coefficients, sign, valid width, threshold and quadratic scaling flag. [Native loop](prefix_loop.h) · [Earliest productive halves](wide-rank.tsv) · [Archived native trajectories](../../tifa104/square_tail-halves.tsv)

After the timed prefix, the diagnostic discards the consumed sieve, recreates the initial one and runs a real full search to obtain the factors. It verifies their exact product and certified identities and times the two A4 v2 decisions on the recovered factors. A4 uses the in-process prime-expected mode with fresh randomness and the per-test target of 128 bits. The optimistic column sums the timed prefix and the two A4 checks from the same invocation. The control sets the requested prefix to zero, does one ordinary full search and includes its A4 checks in the full-call time. The raw full wall time in the prefix arm also includes restarting and completing the ordinary search and is supplied for audit. All 512 timed requests matched the independently certified factors and used zero fallbacks. [A4 adapter](../pairproof/a4_bridge.c) · [Primality and clock integration](prefix_driver.h) · [Exact measurement procedure](prefix_study.py)

The optimistic time grants for free the stopping oracle, all candidate detection, relation construction, square extraction, divisor recovery and cleanup. Implementations with different setup, different batch sizes or no native log sieve may have different costs. The control and diagnostic arms alternated order over 16 rounds. Each process received a warmup before the eight shuffled measured inputs. Means use the per-input medians of the relevant sum, so the mean medians of individual stages need not add to the reported total. The paired percentile interval resamples complete moduli 4,999 times within each width. Machine-wide idle time was not measured. The separate general-purpose reference comparison uses the same 16 inputs and includes the same A4 endpoint. [General and independent implementations](controls_summary.tsv)

## Reproduction

Run from this directory, using the archived scalar build and the matched A4 release. The builder verifies the source and native driver hashes. The measured expanded archive SHA-256 was `39f5a38d4b80e9045eb7a5b568989b691b31f3f6ef4f4f6334b923a4c801ea54` and the A4 library SHA-256 was `53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae`. The measured native diagnostic had SHA-256 `c7b44b5625f29305499a5ed5e2a5f143c2a8d971dd3125debeb088f90d73dcd1`. [Build integration](prefix_build.py) · [Expanded package instructions](../../tifa104/joint_holdout.md)

~~~sh
python3 -B prefix_build.py /private/tmp/asal-hasse104-tifa-build1 \
    /private/tmp/tifa104-expanded-lib /private/tmp/tifa104-extend-v1/driver.c \
    /opt/homebrew/opt/gmp /private/tmp/asal-flint-dev/prefix /opt/homebrew/opt/mpfr \
    /tmp/siqs-prefix-build
python3 -B prefix_study.py /tmp/siqs-prefix-build/prefix \
    /private/tmp/pairproof-a4-01/liba4pair.dylib /private/tmp/tifa104-tune-study/trained/grid \
    /tmp/siqs-prefix-build /tmp/siqs-prefix-results
~~~
