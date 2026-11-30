# Where the packaged SIQS service spends time

On 40 narrow and 40 wider balanced semiprimes, filling and scanning the sieve occupied **50.4%** and **58.4%** of complete factoring time. At unchanged costs elsewhere, making both operations free would give speedups of **2.02×** and **2.41×**. Making the whole relation-collection loop free would give **3.06×** and **5.56×**. These estimates apply to this implementation and input panel. An algorithm that changes the number of required relations, matrix size, or extraction work changes the model. [Phase ceilings](phase_budget-ceilings.tsv) · [Package and panel](joint_holdout.md)

| Exclusive timed work | 72–104-bit grid sample | 112–128-bit built-in sample |
|---|---:|---:|
| SIQS setup and teardown | 12.36% | 6.25% |
| Sieve fill, including half and polynomial transitions | 42.11% | 50.15% |
| Sieve scan | 8.31% | 8.28% |
| Candidate values and filtering | 2.00% | 0.94% |
| Batch smoothness and relation retention | 14.56% | 22.52% |
| Other collection work | 0.29% | 0.11% |
| Relation decomposition and matrix construction | 9.42% | 5.95% |
| Dependency search, including sorting decompositions | 3.80% | 3.02% |
| Factor extraction and local solve cleanup | 5.21% | 2.26% |
| Remaining SIQS work and complete-call work outside SIQS | 1.94% | 0.51% |

The sieve fractions cover calls during relation collection. Initial factor-base and sieve construction is charged to setup. The fill-only ceilings are 1.73× and 2.01×. For a 10× improvement, at least 90% of the current time must disappear. Even if collection were free, the remaining work would still have to fall by a factor of 3.27 on the narrow panel or 1.80 on the wider panel. These are optimistic arithmetic limits computed as $1/(1-f)$ for the observed removable fraction $f$. They assume that the costs of the other stages stay fixed. [Unrounded stage fractions and times](phase_budget-stages.tsv)

## Measurement

The production arm was the frozen expanded package. A separate diagnostic binary overrode its SIQS translation unit and used the same package archive for the other code. Its clock assigns each elapsed interval to one active stage. Entering a nested stage charges time to its parent up to entry, and returning restores the parent. Work outside SIQS is the difference between complete call time and all recorded SIQS intervals. This includes dispatch, the driver's allocation and factor verification. All 480 instrumented observations balanced to their complete wall time. Each input had the same event count in all six diagnostic repetitions. [Diagnostic clock](phase_budget.h) · [Instrumented boundaries](phase_budget_build.py)

Each input ran six times per arm, alternating which arm went first. Both arms used one thread, the balanced setting, and the original panel's official grid or built-in parameters. All **960** factorizations returned the certified labels without a fallback. For each input, we averaged the phase vectors of the two middle diagnostic observations ordered by total wall time. This preserves the additive decomposition of the per-input median. The table pools those vectors over 40 inputs per range. [Per-input paired measurements](phase_budget-per-input.tsv) · [Raw observations](phase_budget-cases.tsv.gz)

The diagnostic averaged **217.330 µs** against **214.326 µs** in production on the narrow inputs, a ratio of 1.0140 with a 95% width-stratified paired bootstrap interval of 1.0080–1.0198. The wider values were **1,620.428 µs** and **1,624.787 µs**, a ratio of 0.9973 with interval 0.9906–1.0043. These paired comparisons measure the net effect of instrumentation, including code layout and timing variation. The phase percentages use the diagnostic's own elapsed time. [Overhead and intervals](phase_budget-summary.tsv) · [Executable and input hashes](phase_budget-freeze.json)

## Reproduction

Start with the expanded balanced package build and a fresh output directory. On the study machine the commands below use the same upstream build and wider driver as the original packaged comparison.

```sh
cd factorization/tifa104
python3 -B phase_budget_build.py /private/tmp/asal-hasse104-tifa-build1 \
  /private/tmp/tifa104-expanded-lib /private/tmp/tifa104-extend-v1/driver.c \
  /opt/homebrew/opt/gmp /private/tmp/asal-flint-dev/prefix /opt/homebrew/opt/mpfr \
  /private/tmp/tifa104-phase-replay
python3 -B phase_budget.py /private/tmp/tifa104-expanded-lib/service \
  /private/tmp/tifa104-phase-replay/diagnostic \
  /private/tmp/tifa104-tune-study/trained/grid/siqs.tuning \
  /private/tmp/tifa104-phase-replay/result
```
