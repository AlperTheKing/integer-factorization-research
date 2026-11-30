# Reducing scalar SIQS time in TIFA

The 0.5.2 package combines the earlier Rust kernels with direct construction of the factor-base product and a weighted smoothness test. On 132 freshly certified 72–104-bit balanced semiprimes its single-thread speed ratios against the released 0.5.2 were 1.081× using the general hint and 1.106× using the balanced hint. [Time, memory and worker results](root_product_study.md) · [Library build](root_product.md) · [Current stock release](release052.md)

## Earlier 0.5.1 package

The expanded library reads the two polynomial roots directly on each half of the sieve and uses the scalar single-chunk fill with factor bases of up to 1,024 primes. On two fresh balanced-input groups, **it was 1.087× as fast as stock TIFA in each group**. Against the previous three-kernel build, its speed ratios were 1.013× at five widths from 72 through 104 bits and 1.073× at five widths from 112 through 128 bits. The smaller group used the official grid table on all builds, and the larger group used built-in settings on all builds. Every one of the 1,440 timed calls returned both certified primes. [Packaged library and use](fast_library.md) · [Final paired comparison](joint_holdout.md) · [Root reflection](reflect.md) · [Larger factor bases](wide_holdout.md)

On a separate 40-input batch at 112–128 bits, six workers divided the integers among them. Median wall time including launch fell from 19.737 to 18.282 ms. The single-worker batch fell from 79.219 to 73.070 ms. These measurements cover different integers being factored at the same time. [Worker results, output and timing boundaries](wide_batch.md)

## Limits of changing relation collection alone

In the expanded package, filling and scanning the sieve took 50.4% of elapsed time on the narrow group and 58.4% on the wider group. Giving the entire relation collection phase zero cost while keeping the rest of the computation fixed would allow about 3.06× and 5.56× on those groups. On two earlier 132-input panels, even perfect knowledge of when the existing rows first yield a factor would retain about 90% of the marked positions. [Nonoverlapping phase timings](phase_budget.md) · [First splitting dependency in the native rows](dependency_budget.md)

An exact replay allowed all square-product dependencies among the selected candidates, including those whose residuals differ. Compared with unrestricted matching of equal residuals, this left the first splitting candidate unchanged on all 40 smaller inputs and lowered the necessary candidate count by 1.23% across the 40 wider inputs. A separate executable test checked a less expensive representation for native matched pairs. It gave equivalent residues on 5,381 actual matches and increased full factoring time in both groups. [Coprime-base experiment and independent verification](cofactor.md) · [Modular division experiment](cofactor_lift.md)

In the first quarter of the native polynomial/half-interval sequence on 16 inputs at 80 and 120 bits, lowering the threshold by eight score points offered 34,065 rows. On each input these rows had full signed parity rank, so no nonempty subset produced an integer square. Dropping the threshold by four or eight also increased complete factoring time in direct tests. [Rank and scope of the certificate](cofactor.md#can-lower-scoring-positions-supply-a-much-earlier-square) · [End-to-end experiments](cofactor_gate.md)

## Previous three-kernel implementation

On 132 previously unseen balanced 72–104-bit semiprimes, three changes to TIFA cut elapsed time at both settings of its public factoring interface. Each call returned both prime factors. The comparison ran on one software thread on an Apple M5 Max. Both builds used the same native libraries and disabled compiler loop and SLP vectorization in the factoring kernels. The published experiment fixes the binaries before generating the panel and uses eight observations per integer per build. [Holdout design and measurements](tail_holdout.md) · [TIFA upstream](https://github.com/milanje/tifa)

| Run on the second holdout | Stock, µs per integer | Modified, µs per integer | Stock / modified | 95% paired interval | Inputs faster |
|---|---:|---:|---:|---:|---:|
| Default, input integer alone | 253.848 | 235.974 | 1.076× | 1.068–1.084 | 128 / 132 |
| Both given the balanced-input hint | 220.498 | 198.517 | 1.111× | 1.101–1.121 | 131 / 132 |
| Both given that hint, 100–104 bits | 478.940 | 438.362 | 1.093× | 1.077–1.110 | 20 / 20 |

In a separate run, comparing the unmodified default to the modified balanced mode gave 1.273×. This includes the benefit of telling TIFA that the two factors are of similar size. The matched rows above isolate the effect of the changes. The unit of resampling is the input, stratified by bit width. All 6,336 timed factorizations from the three full comparisons returned the certified answers, with zero fallbacks. [Raw times and summary](tail-holdout2-summary.tsv)

The standard-API static library and a single-number command-line program are available using the same TIFA headers and GMP dependency. Both run the three measured modifications. The command accepts a decimal integer or a hexadecimal integer prefixed with `0x`. It also accepts TIFA’s optional `--balanced` hint. [Build and command-line usage](fast_library.md)

## Comparison against machine-tuned TIFA

The official TIFA tuner trained on 350 separate semiprimes. Stock TIFA selected the grid table on development inputs. With the selected table applied to both implementations, a fresh set of 132 balanced 72–104-bit inputs took **253.057 vs 234.324 µs** per complete factorization under the default policy and **214.046 vs 194.584 µs** with the balanced-input hint. These are 1.080× and 1.100× on one thread. The two controls differ only by the factoring code within each pair. Eight fresh six-process batches per configuration gave median throughput improvements of 1.033× and 1.028×, with overlapping ranges. [Native tuning experiment, intervals and raw observations](tune.md) · [TIFA release and tool](https://pypi.org/project/tifa-factor/0.5.1/)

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

The central part of a sieve interval produced more fully smooth candidates per position. Marking only the interval from three eighths through seven eighths of each half reduced marked positions by 16.05% but required 67.45% more half-intervals and increased elapsed time by 6.38%. Selecting the half with the smaller mean squared polynomial value yielded 0.92% fewer fully smooth candidates than always using the positive half. A threshold based on local polynomial magnitude raised the candidate count by 7.62%. Early scoring of powers of two and three lowered the candidate count by 5.85%. Its direct and sparse implementations both increased elapsed time. [Position counts and translation bound](geometry.md) · [Cropped intervals](crop.md) · [Local magnitude](magnitude.md) · [Prime-power scoring](valuation.md)

A fixed table of small modular square roots preserved root choices but covered only 28.9% of native square-root calls. Time rose from 247.488 to 248.767 µs. Another experiment attempted a dependency solve early, retaining the collected relations and restoring the original target if that solve failed. The five tested checkpoints failed to improve the full-panel mean. Four independent dependencies appeared after a median 93.1% of stock rows and eight after 96.3%. Two matrices with at least eleven dependencies still required another solve. [Square-root experiment](roots.md) · [Matrix diagnostics](rank.md) · [Checkpoint experiment](checkpoint-summary.tsv)

The production archive passed all 19 native C library tests registered with the upstream helper, including SIQS retries, thread safety and time limits. An independent unlabeled command-line check covered the development panel and additional inputs outside its bit range. Four isolated RSS runs per configuration gave median peaks of 5.484 MiB for stock default and 5.531 MiB for modified default. The balanced figures were 4.531 and 4.625 MiB. All methods had the same input access and memory policy. [Upstream test runner](upstream_tests.py) · [CLI and controls](fast_library.md) · [Memory measurements](memory.tsv)

On the final narrow-width panel, a tenfold improvement over the balanced stock control would require about 23.16 µs per input. The measured expanded library averaged 213.10 µs. Further gains would have to come from reducing the work needed to obtain a splitting dependency or another factoring approach. [Final paired measurements](joint_holdout.md)
