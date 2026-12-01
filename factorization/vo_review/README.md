# Independent checks of VO-SIQS on small composite integers

On 30 newly generated balanced 130-bit semiprimes, the Rust character and root calculations reduced complete VO208 time from 2.845 to 2.779 ms. An exact count over 68,979 sibling-polynomial pairs found that freely reordering, shifting and reflecting those existing rows could reuse at most 9.11% of tier marks in the eight archived traces. [Complete timings, mathematical bound and live arithmetic checks](frontier/translation/README.md)

On 120 fresh 130-bit semiprimes across six equally weighted smaller-factor widths, TIFA early stages followed by the VO208 sieve averaged 2.038 ms in a replay with six stock implementations. The fastest stock mean was 2.217 ms for TIFA 0.5.2. Direct VO won every comparison with the combined service at the 48-, 58- and 65-bit widths. [Frozen in-process combination, paired times and memory](width130/join/README.md)

A matched study holds both total width (130 bits) and the smallest prime fixed. TIFA reached SIQS in six of twenty two-prime products and in zero of the corresponding four-prime products. On the latter, TIFA averaged 0.578 ms per complete factorization against 2.965 ms for VO. [Native first splits, matched timings and finite p−1 count](first_factor/README.md)

For 24 three- and four-prime products of 130 bits, continuing the same sieve beyond its first proper divisor distinguished every prime within ten further polynomials. A fresh complete timing panel found comparable VO times on two- and three-prime inputs. On the four-prime inputs stock VO took 2.980 ms and the retained version 2.797 ms, while stock TIFA took 0.600 ms. The reference msiqs already collects successive splits from a live relation basis. [Square-congruence separation, complete benchmarks and memory](multi_leaf/README.md)

A new 60-input comparison holds the product at 130 bits and varies the smaller prime. On ten balanced products the full VO default build took 2.670 ms, ahead of msiqs at 3.256 ms and general-policy TIFA at 3.677 ms. TIFA led VO on every product with an 18- or 28-bit smaller prime. All 1,260 timed calls returned the verified pair. [Factor widths, complete timings and uncertainty](width130/README.md)

Across the original 60 and a second 60-input panel, choosing the fastest full implementation per input for free would give 1.340× and 1.331×, respectively, when every input has equal weight. On the second panel a fixed TIFA deadline followed by VO projected 2.098 ms per call. A live fork-and-cancel implementation took 4.286 ms against 2.327 ms for direct TIFA in the same run. [Exact selection bounds](width130/selection.md) · [Measured switching costs](width130/deadline/live.md) · [Memory measurements](width130/resource/README.md)

An exhaustive follow-up covers all 46,018,560 sieve positions in eight 130-bit runs. Supplying every eligible relation in the same family sequence reduced the earliest productive prefixes from 4,494 to 3,445 polynomials. Timing the ordinary small-prime score schedules, an input-specific ideal control and separate one- and two-worker batches established where the measured cost goes. [Complete front-end study](frontier/README.md)

The residual-log filter in both VO engines can discard a usable relation. We replayed one 60-bit and one 130-bit input against their original source. In each replay we changed the decision for **one sieve position** and observed the engine store the missed relation. In the first case the score credits 23 once although 23² divides the residual. The remaining prime is 3019, below the allowed 7712. In the second case 941² gets one credit, and the remaining prime is 83417, below 157580. The factor tables reconstructed both identities exactly. These examples concern the extra residual-log inequality in Theorem 5. Its error term would have to bound the omitted prime powers. The finite margins in the supplied engines do not do so. [Proof, witnesses and source replay](filter/README.md)

## What changing the filter buys

On 178 labelled 60-, 100- and 128-bit inputs, disabling the two late VO128 checks recovered **342 single-large-prime relations on 113 inputs**. Each row was traced through the engine to acceptance. Total polynomials at 128 bits fell from 27,777 to 27,704, while mean complete time increased from 2.865 to 2.920 ms. At 100 bits complete time increased 3.94%. The 60-bit difference was within the paired uncertainty. All timed calls returned the correct factor pair and passed A4 on both leaves. [Small-engine ablation and raw traces](recheck/README.md)

The wide-engine experiment replayed the analogous change on 24 separately generated products. All 24 took longer after bypassing this filter. At 200 bits the eight products needed 2.0% fewer polynomials and passed 3.67 times as many candidates into the next stage. Their mean end-to-end time rose from **316.23 to 444.38 ms**. The same inputs took 298.44 ms with the original VO default-optimization build and 308.86 ms with serial native msiqs. These aggregate times are specific to this panel. [Wide ablation, time and work](measure/gate_summary.tsv) · [Protocol](measure/gate_protocol.md)

A sufficient replacement condition bounds the product of the distinct factor-base primes allowed by the observed score. A candidate with a possible repeated scored prime or an unaccounted leading-coefficient prime is deferred. Provided the score is an upper bound for the total weight of the distinct prime hits, the resulting integer inequality can rigorously reject an oversized cofactor. In a standalone Rust check it rejected 5,643 of 6,147 synthetic polynomial positions, all correctly. In the integrated scalar VO208 trial, the Rust reference certified **21,917 of 22,576** proposed rejections at 130 bits and **112,608 of 116,630** at 160 bits. Its ordered relations matched the bypassed-filter control on all 16 inputs after canonicalizing each factor list. Explicitly checking prime-square and leading-coefficient exceptions cost time. At 130 bits the full call rose from **2.787 to 5.238 ms** and at 160 bits from **21.988 to 56.518 ms**. [Certificate and proof](certificate/README.md) · [Integrated control, raw results and checks](certificate/in_engine/README.md) · [Score bound for the original sieve](filter/survivor-score.md)

On eight balanced 200-bit inputs, unrestricted factorization of all 1,023,908 native sieve candidates reduced the earliest productive square from 158,481 to 143,036 total polynomials. This gives a 9.75% ceiling on polynomial savings for the fixed streams and signed-square criterion. Across eight additional 200-bit inputs, raising the stock single-residual bound gave 304.047 ms, against 308.568 ms for default VO208 and 315.935 ms for serial msiqs. [Exact witnesses, paid comparisons and memory](wide_residual/README.md)

## How fast are the solvers?

Mean of per-input medians in milliseconds, four timed calls per solver and input. VO used its scalar build in this comparison. Each reported call includes exact reconstruction and the two common A4 checks. Each fresh row covers twelve inputs. The historical row uses the ten previously published 200-bit products.

| Panel | Scalar VO | Serial native msiqs | Inputs with lower median time, VO / msiqs |
|---|---:|---:|---:|
| Fresh 130 bits | 2.959 | 3.554 | 12 / 0 |
| Fresh 160 bits | 22.449 | 23.281 | 9 / 3 |
| Fresh 200 bits | 341.483 | 336.259 | 6 / 6 |
| Historical 200 bits, independently remeasured | 359.081 | 321.977 | 6 / 4 |

For the historical ten, the medians across inputs were **386.40 ms VO and 300.04 ms msiqs**, close to the reported 386.13 and 302.20. A few expensive inputs can change the aggregate ranking even when a solver wins the majority of individual inputs. On the 36 fresh inputs, a hypothetical free selector that knows both measured times in advance could improve on the best fixed choice by at most **1.0375×** for this mix. Restricting this selector to bit length gives a ceiling of **1.0039×**. [Raw observations and uncertainty](measure/README.md) · [Two-solver selection bound](measure/routing.md)

Two Rust variants moved exact 128-bit division by an odd prime into the candidate evaluator. Their largest change to the pooled fresh mean at any width was under 0.6%. On all 46 inputs they returned valid factors and matched the reference relation counters in a separate instrumented pass. Division by modular inverse is a published technique. [Rust implementation and arithmetic checks](reciprocal/README.md) · [Granlund and Montgomery](https://doi.org/10.1145/178243.178249)

Two resident workers handling separate 200-bit inputs completed the batch of eight in **1.328 s** for scalar VO against **2.525 s** with one worker (1.90×). The corresponding msiqs times were **1.343 s** and **2.459 s** (1.83×). This is batch throughput. The single-input experiments above used one worker per integer. [Batch observations](measure/batches.tsv) · [Driver](measure/throughput.py)

## Scope of the original results

All 290 original holdout products were reconstructed, and FLINT proved all 580 distinct factor labels prime. On the published holdout tables, the faster of the two VO builds led by median at 10 of 13 tested widths, and by mean at nine. At 200 bits msiqs led by both measures. The original report stores aggregate times. This repository supplies input-level rows for the new experiments and identifies the external VO source by SHA-256. The supplied source tree is a separate build dependency. [Source and benchmark audit](audit/README.md)
