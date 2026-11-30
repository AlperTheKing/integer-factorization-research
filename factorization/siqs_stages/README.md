# Reducing the cost of the quadratic sieve on uniform integers

The ordinary TIFA 0.5.2 dispatcher spent 52.51% of total request time filling its quadratic sieve in the K/L sample. Its largest inputs sometimes split cheaply, while difficult cofactors from smaller inputs could dominate latency. Consequently these comparisons give each method the entire integer and time all work through a checked, complete prime factorization. [Stage attribution and its calibration](internal_profile.md) · [Original stock TIFA, FLINT and PARI comparison](../power_dispatch/README.md#uniform-integers-without-planted-factors)

## One traversal for the two signed halves

For one root `a` of the sieve polynomial modulo an active prime `p`, positive slots begin at `a` and negative slots begin at `p−1−a`. Both sequences advance by `p`. In one traverse of the factor base, the scalar Rust kernel writes each prime's contributions to both half-intervals. The native scanner receives the original positive half first and the cached negative half next. The method pays for its second score buffer and for producing a negative half even if factorization ends early. The same congruences, marked positions, multiplicities and candidate order apply on both sides. Alford and Pomerance describe the self-initializing polynomial family and its roots. The implementation here changes how those roots are applied to two finite intervals. [Derivation and Rust code](paired.md) · [Alford and Pomerance](https://math.dartmouth.edu/~carlp/implementing.pdf)

Each observed score byte of the new path matched a direct progression oracle over 35,444 pairs of halves in the original K/L inputs. Fourteen cached halves went unused. The 2,314,828,076 byte comparisons included both positive and negative sides. Ineligible multi-chunk paths used the native implementation. [Input-level correctness evidence](paired_check.json)

| Complete one-worker mean, ms | K/L, 64 prior inputs | M/N, 64 new inputs |
|---|---:|---:|
| Stock TIFA | 17.773 | 22.521 |
| Previously retained scalar package | 17.642 | 22.293 |
| Two halves per traversal | **16.811** | **21.434** |
| Oriented partial-relation product | 17.750 | 22.483 |
| Deferred partial-relation denominators | 17.779 | 22.450 |

On the fresh M/N sample the paired fill achieved **1.051×** the speed of stock TIFA (paired 95% interval 1.026–1.090) and **1.040×** that of the retained package (1.017–1.077). The latter won on the per-input median for 37 of 64 inputs while paired fill had the smaller overall mean. All 3,200 complete calls returned their independent labels. The common A4 v2 endpoint checked 16,575 distinct factors counted across calls. The fixed methods target the same per-factor error bound and verify exact reconstruction. [Full timings and peak memory](complete_summary.tsv) · [Paired ratios and sensitivity to individual inputs](complete_ratios.tsv) · [Protocol and timers](comparison.md)

The earlier K/L route traces explain where the difference arose. Nine inputs reached SIQS with a 161–194-bit cofactor. Paired fill reduced their mean from 94.163 to 88.716 ms relative to the retained package. Those nine accounted for 49.02 ms of the net 53.20 ms saved across all 64 input medians. On the seven inputs with an 89–128-bit SIQS operand, the retained package had the shorter mean (3.734 vs 3.766 ms). These retrospective groups use the actual cofactor presented to the sieve. [All four groups](operand_groups.tsv) · [Tracing and timing join](operand_groups.py)

## Two exact partial-relation formulas

Suppose two sieve relations contain the same unit residual `r`. When their square-root numerators agree up to sign modulo `r`, the oriented norm product replaces an inverse modulo the full input by an exact division by `r`. A second approach stores a small denominator for each matched row and multiplies selected denominators into the other side of the final square congruence. Both variants preserve the final gcd and the existing duplicate-handling rules. Among the 1,367 distinct matches in four exercised native requests, all admitted an orientation. Neither formula improved on the previously retained complete solver on M/N. The entire smoothness and relation-retention stage accounted for 5.75% of stock service time on K/L. [Oriented identity and checks](oriented.md) · [Deferred-denominator identity and checks](theory_scout.md)

## Can one signed half be copied from the other?

A stronger shortcut would use a shifted copy of already computed scores. For a single odd prime with positive roots `a,b`, a forward shift `t` matches the negative root pattern over its whole period exactly when `t ≡ 1+a+b (mod p)`. For a reversed copy of a half of width `W` the condition is `t ≡ −W (mod p)`. Even granting the best orientation and shift between −64 and +64 separately for each polynomial, only **1.65%** of 1,212,657,853 consumed negative root updates in K/L belonged to primes whose contributions matched on the overlapping slice. This is a count of arithmetic updates potentially covered by one such copy. It excludes copy, selection and correction costs. [Proof, exhaustive checks and all 41,613 entered negative halves](shift.md)

## Two workers on the same number

On a fixed 32-input M/N subset, the two-half implementation took **20.569 ms with one worker and 12.269 ms with two**. Its paired speed ratio was **1.676×** (95% interval 1.542–1.723). Under the same two-worker budget, stock and retained TIFA took 12.866 and 12.813 ms. Peak resident memory for the paired solver was 26.83 MiB on one worker and 27.61 MiB on two. The extra worker processes sieve polynomials of the same factorization when the native policy enables parallelism. All 1,152 measured requests passed the factor-list and product checks with 5,220 final A4 calls. [Whole-input and CPU timings](worker_summary.tsv) · [Paired comparisons](worker_ratios.tsv) · [Worker protocol](worker_protocol.md)

## Throughput on independent integers

On the same 32 inputs, running the paired solver as one persistent single-thread worker gave 50.73 factorizations/s. Four independent workers gave 88.53 factorizations/s with fixed round-robin partitions. Stock and retained TIFA achieved 87.72 and 88.83 factorizations/s with four workers. The relative order of the three four-worker services varied between blocks. Setup, shutdown, output parsing, A4 and validation are charged. All 1,152 answers were checked. [Whole-batch measurements, CPU, memory and scheduling variability](queue_results.md)

Four persistent workers also ran a live comparison with the same event loop and the same first four assignments. Giving the next input to the first free worker raised paired-fill throughput from **88.96 to 103.48 inputs/s** on M/N and **57.15 to 67.04** on the separate O/P batch. Within-block median wall-time ratios were 1.105× and 1.185×. Stock TIFA with the same work assignment achieved 102.28 and 66.73 inputs/s. Thus most of the batch speedup comes from balancing independent jobs and also applies to stock. All 2,304 vectors matched the labels, with 12,024 A4 checks. [Live throughput comparison](dynamic_summary.tsv) · [Block-by-block ratios](dynamic_ratios.tsv) · [Assignment and verification protocol](dynamic_protocol.md)

## Combining the fills and comparing independent libraries

The fresh O/P panels comprise 64 further uniform integers, half even, at the same four widths. One combination uses paired filling for every eligible interval of the retained solver. The second keeps the previous scalar fill wherever its original eligibility rule applies, including its 1,024-prime factor-base cutoff. Both retain its scanner, candidate-batch policy and general TIFA dispatcher. The cutoff was inherited before timing O/P. A competing implementation calls the independent msiqs GMP sieve on TIFA's unresolved cofactors and completes every partition through the general driver. Direct FLINT and PARI receive the original integer. [Combined implementations and checks](combined.md) · [Embedded msiqs reference and partition handling](external_leaf.md) · [Frozen confirmation protocol](confirmation_protocol.md)

| One worker, 64 fresh O/P inputs | Complete mean, ms | Peak process RSS, MiB |
|---|---:|---:|
| Retained fill in its original range, paired fill above | **28.723** | 39.30 |
| Paired fill throughout the eligible part of the retained solver | 28.766 | 39.27 |
| Paired fill on stock TIFA | 28.785 | 39.23 |
| TIFA prepasses and independent embedded msiqs | 29.583 | 15.25 |
| Previously retained package | 30.432 | 39.33 |
| Stock TIFA | 30.521 | 39.25 |
| Direct FLINT | 81.523 | 25.19 |
| Direct PARI | 101.099 | 13.53 |

The lowest observed mean belonged to the combined solver that kept the earlier fill in its original range. Against stock TIFA its ratio was **1.063×** (paired 95% interval 1.031–1.109, 63 of 64 input medians). Against the retained package it was **1.060×** (1.026–1.109). Its ratio against the independent msiqs completion was **1.030×** (0.977–1.113), and against paired fill on stock **1.002×** (0.999594–1.004431). Both latter intervals include equality. The msiqs program used about 39% of the combined solver's peak memory in this trial. All eight arms ran on the same host with the same worker allowance and unconstrained process memory. Peak RSS is the largest per-process high-water mark in the sample. The full 2,048 calls completed within the deadline and verified 11,200 final A4 decisions. [Per-panel timing, CPU and memory](confirmation_summary.tsv) · [Paired comparisons](confirmation_ratios.tsv) · [Verification totals](confirmation_audit.json)

Including the driver's explicit initialization as well as the measured request gave 33.018 ms for the combined cutoff rule, 33.873 ms for TIFA with msiqs and 34.810 ms for stock TIFA. This sensitivity calculation excludes process creation and the warm-up. Every arm remained below 40 MiB on every observed input. The combined solver stayed within 16 MiB on 57 of 64 inputs in every rotation, and msiqs did so on all 64. These counts describe observed usage under the common test conditions. [Reconstruction from per-process records](confirmation_resources.tsv)

## Reproduction

The calculation uses the pinned TIFA 0.5.2 source tree, GMP, PARI, FLINT and A4 library from the preceding stock-driver build, and a checkout of the pinned msiqs embedded GMP library. The new Rust kernels target a generic CPU and disable compiler loop and SLP vectorization. The shared arithmetic libraries retain their installed builds. Current timing and memory figures refer to the recorded macOS arm64 host. Generated upstream files and binaries are kept outside the source tree. [TIFA and A4 prerequisites](../power_dispatch/README.md#reproduction) · [Pinned embedded msiqs API](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/embedded/README.md)

From this directory, the scalar and two-worker entry points use the recorded native paths. Frozen fingerprint files identify the original experiment. An independent measurement on another machine needs its own build fingerprints and output directory. Raw timings can be analyzed in the original study layout without rerunning the native code.

```sh
python3 -B controls.py
python3 -B paired_build.py
python3 -B oriented_build.py
python3 -B carry_build.py
python3 -B compare.py freeze
python3 -B compare.py run
python3 -B compare_results.py
python3 -B operand_groups.py
python3 -B paired_threads.py build
python3 -B paired_threads.py check
python3 -B workers.py freeze
python3 -B workers.py run
python3 -B workers.py analyze
python3 -B queue_study.py freeze
python3 -B queue_study.py run
python3 -B queue_study.py analyze
python3 -B external_leaf_build.py
python3 -B combined_build.py
python3 -B confirmation.py freeze
python3 -B confirmation.py run
python3 -B confirmation.py report
```
