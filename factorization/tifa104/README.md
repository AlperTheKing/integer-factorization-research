# Reducing scalar SIQS time in TIFA 0.5.1

On 132 previously unseen balanced 72–104-bit semiprimes, three changes to TIFA cut elapsed time at both settings of its public factoring interface. Each call returned both prime factors. The comparison ran on one software thread on an Apple M5 Max. Both builds used the same native libraries and disabled compiler loop and SLP vectorization in the factoring kernels. The published experiment fixes the binaries before generating the panel and uses eight observations per integer per build. [Holdout design and measurements](tail_holdout.md) · [TIFA upstream](https://github.com/milanje/tifa)

| Run on the second holdout | Stock, µs per integer | Modified, µs per integer | Stock / modified | 95% paired interval | Inputs faster |
|---|---:|---:|---:|---:|---:|
| Default, input integer alone | 253.848 | 235.974 | 1.076× | 1.068–1.084 | 128 / 132 |
| Both given the balanced-input hint | 220.498 | 198.517 | 1.111× | 1.101–1.121 | 131 / 132 |
| Both given that hint, 100–104 bits | 478.940 | 438.362 | 1.093× | 1.077–1.110 | 20 / 20 |

In a separate run, comparing the unmodified default to the modified balanced mode gave 1.273×. This includes the benefit of telling TIFA that the two factors are of similar size. The matched rows above isolate the effect of the changes. The unit of resampling is the input, stratified by bit width. All 6,336 timed factorizations from the three full comparisons returned the certified answers, with zero fallbacks. [Raw times and summary](tail-holdout2-summary.tsv)

The standard-API static library and a single-number command-line program are available using the same TIFA headers and GMP dependency. Both run the three measured modifications. The command accepts a decimal integer or a hexadecimal integer prefixed with `0x`. It also accepts TIFA’s optional `--balanced` hint. [Build and command-line usage](fast_library.md)

## Changes and their measured contributions

We timed scopes within a separate instrumented binary on the existing 132-input development panel. The default prepass was entered 132 times. SIQS ran on 126 inputs. Filling the sieve took 115.7 µs per input on average and scanning it took 35.2 µs. Relation collection, which includes both stages, took 188.1 µs. These inclusive figures are from a diagnostic run and include its clock overhead. [Raw phase timings](profile.tsv) · [Instrumentation](profile.py)

- **Collect survivors using a word mask.** Stock tests 32 bytes together, then advances by eight when any byte qualifies. The Rust scan reads each word once and visits its marked bytes in index order. When the output buffer fills, it resumes at the exact next position and leaves unread bytes available. On the first independent holdout the scan alone gave 1.027× in default mode. [Scalar implementation](scan.rs) · [Oracle tests](scan_tests.rs) · [First holdout](bench-holdout-summary.tsv)
- **Reuse the number of hits per prime.** On a single sieve chunk with a small factor base, the quotient of chunk length by each prime is constant across polynomials. The Rust kernel uses this precomputed count and omits root writes that the next half-interval overwrites. Checks against the native fill agreed on all 121,111,080 score bytes tested. Isolated development ratio 1.024×. [Fill, proof and tests](fill.md)
- **Shorten the final candidate batch.** When at most 32 relations remain, estimate the next batch size from the observed yield, with a margin and a minimum batch size. After an empty shortened batch, restore the native quota. On the development panel the policy shortened 120 batches. Isolated development ratio 1.032×. [Policy, counters and tests](tail.md)

Earlier experiments compared standalone Rust MPQS and stock TIFA, which follow different paths. The paired stock TIFA comparison above includes its existing choice of prepass, SIQS, prime checks and complete-output verification. The gains here apply to the stated balanced distribution and machine. [Previous complete-factorization comparison](../hasse104/tifa.md)

## Parallel batch and first-call costs

With both engines given the balanced-input hint, median wall time for the 132-input batch including worker process launch, transport and exit fell from 33.581 to 32.807 ms with one worker and from 11.381 to 10.170 ms with six. Each worker processed independent numbers serially. These ratios are 1.024× and 1.119×, with four complete batches per configuration. [Worker study and factor outputs](throughput.md)

A separate modification defers construction of ECM plans until the existing scheduler requests them. The development trace showed 11 plans built eagerly or by initial setup in stock TIFA and three in the modified version. Both issued the same 319 curve requests in the same order. On 66 new inputs with a fresh process for each number, the first default library call fell from 1.773 to 0.445 ms and the whole command fell from 6.152 to 4.820 ms. Stock balanced mode took 0.381 ms for the first library call. Once the default service was warm, the deferred setup showed a small per-number slowdown. This separate experiment accounts for the first-call cost of building the plans and does not enter the sustained three-change results above. [Cold and sustained measurements](cold.md) · [Plan counts](lazy_plans.tsv) · [Trace and build](lazy_trace.py)

## Changes tested on development inputs

A fixed table of small modular square roots preserved root choices but covered only 28.9% of native square-root calls. Time rose from 247.488 to 248.767 µs. Another experiment attempted a dependency solve early, retaining the collected relations and restoring the original target if that solve failed. The five tested checkpoints failed to improve the full-panel mean. Four independent dependencies appeared after a median 93.1% of stock rows and eight after 96.3%. Two matrices with at least eleven dependencies still required another solve. [Square-root experiment](roots.md) · [Matrix diagnostics](rank.md) · [Checkpoint experiment](checkpoint-summary.tsv)

The production archive passed all 19 native C library tests registered with the upstream helper, including SIQS retries, thread safety and time limits. An independent unlabeled command-line check covered the development panel and additional inputs outside its bit range. Four isolated RSS runs per configuration gave median peaks of 5.484 MiB for stock default and 5.531 MiB for modified default. The balanced figures were 4.531 and 4.625 MiB. All methods had the same input access and memory policy. [Upstream test runner](upstream_tests.py) · [CLI and controls](fast_library.md) · [Memory measurements](memory.tsv)

For a tenfold improvement over stock under the same balanced policy on this holdout, a full factorization would need to average about 22.05 µs per integer. The measured modified implementation averages 198.52 µs. Further gains would have to come from reducing the work needed to obtain a splitting dependency or another factoring approach.
