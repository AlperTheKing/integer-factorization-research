# Lucas endpoints, Edwards ECM and the cost of starting a factoring service

On 432 previously unused 96–128-bit semiprimes, the quickest measured single-worker complete service on the equally weighted mixture was tuned TIFA with A4 v2 (**519.3 µs**). A width-dependent sequence trained on seven CADO probes, six YAFU probes and five experimental Lucas probes took **525.6 µs**. The time ratio, tuned TIFA divided by this sequence, was **0.988** (paired 95% interval **0.972–1.008**). Stock TIFA took **552.0 µs**, the YAFU small-number dispatcher took **933.1 µs**, and the mainline msiqs, FLINT and PARI controls took **1,548.7**, **1,884.7** and **2,065.5 µs** respectively. All arms received the same moduli and paid for the final A4 check of both factors. Raw measurements include **34,560 complete calls** (20 arms, 432 inputs, four repetitions). [Means and CPU times](data/summary.tsv) · [Paired intervals](data/ratios.tsv) · [Methods and frozen protocol](protocol.md)

## What the new test added

A unit of norm −1 gives a signed Lucas endpoint that can separate two primes after the ordinary endpoint is already zero modulo both. For example, with $N=143$, the odd-exponent trace is $+2$ at the factor 11 and $-2$ at 13. One gcd returns 11. The ordinary full-exponent check returns 143. The proof gives an explicit sufficient condition involving the two local group orders and the number of doublings actually performed. [Proof and witness](torus.md) · [Independent arithmetic check](torus-check.json)

On the blind panel, forcing opposite quadratic characters and checking the signed levels found the same five factors as the ordinary endpoint at the same starting value. Adding the second-stage scan found 42 more. With that scan held constant, changing from a fixed to the character-selected starting value gained seven inputs and lost eleven. The trained full sequence was byte-identical to the sequence trained on established probes alone. Their measured time ratio was 1.00050 (0.99897–1.00190). At 96 bits both chose one Williams probe; at 112 bits four Edwards and Williams method calls; at 128 bits one Edwards curve. The Lucas-only fit chose direct general TIFA at every width. [Hit-set comparisons](data/mechanisms.tsv) · [Full plan](data/expanded.plan) · [Reference plan](data/reference.plan) · [Lucas-only plan](data/lucas.plan)

In a separate retrospective calculation, giving a solver every successful result of 112 fixed two-base Lucas grids for free on 384 training inputs put the speed ceiling at **1.0532×** over the measured retained-TIFA search cost. The grids found 127 inputs, including zero of the 96 balanced products. That ceiling binds the specified finite catalog, historical input weights and unchanged fallback. [Exact local signatures and proof](geometry.md)

## Which inputs favor Edwards ECM?

Each row below contains 108 fresh inputs. The smaller factor's width was hidden from the solver. Times are mean complete single-worker microseconds. The Edwards column uses YAFU's scalar twisted-Edwards search and completes a miss with general TIFA; the separate YAFU column uses its small-number dispatcher with the same outer A4 checks.

| Smaller prime | General tuned TIFA | Edwards then tuned TIFA | Full YAFU small-number dispatcher | Edwards prefix hits |
|---|---:|---:|---:|---:|
| 20 bits | 64.5 | 56.3 | 77.4 | 108 / 108 |
| 26 bits | 142.9 | 116.7 | 131.7 | 108 / 108 |
| 32 bits | 490.9 | 259.0 | 280.2 | 108 / 108 |
| Half the product width | 1,378.8 | 2,154.4 | 3,242.9 | 6 / 108 |

The scalar Edwards search uses the upstream target-0 schedule. The YAFU dispatcher uses its own trial division and factor-size rule. The standalone Kleinjung control uses its documented small-prime guard. Peak resident memory, including loaded libraries, had a median of 11.30 MiB per measured block for the expanded sequence, 5.94 MiB for tuned TIFA and 4.84 MiB for the YAFU dispatcher. The child clock excludes driver startup; the following batch experiment includes it. [YAFU revision and implementation details](ref.md) · [Per-input timings and exact outputs](data/blind.tsv.gz) · [RSS and host utilization](data/memory.tsv)

## Two workers on the same modulus

A second set of 432 fresh inputs tested one scalar Edwards worker alongside one scalar balanced-sieve worker. The loser retires before the timed call returns. Edwards checks cancellation between curves. An uncancelled search has the same curve schedule as the scalar comparator. Across 13,824 complete requests all returned pairs matched independently certified factors. [Worker behavior and cancellation checks](race-method.md) · [Prespecified comparison](race-protocol.md) · [Raw results](race-data/calls.tsv.gz)

| Two-worker policy | Mean wall µs | Mean process CPU µs |
|---|---:|---:|
| Edwards ECM racing the balanced sieve | 453.8 | 675.7 |
| Previous ECM worker racing the balanced sieve at all widths | 452.1 | 720.3 |
| Edwards race through 112 bits, then two-worker TIFA | 434.5 | 724.5 |
| Previous width switch | 424.9 | 683.2 |
| Tuned two-worker TIFA | 430.8 | 634.3 |

The primary ratio was **0.936** for the previous width switch divided by the Edwards race (paired 95% interval **0.880–0.995**). With a 32-bit smaller prime, the Edwards race took **278.6 µs**, the previous all-width race **280.8 µs** and single-worker Edwards with completion **284.2 µs**. The paired intervals for both comparisons include equality. The previous width switch took 437.7 µs in that stratum; it dispatches 128-bit inputs to general TIFA. With balanced factors the previous switch led the Edwards race **1,029.0 to 1,274.1 µs**. [All classes, CPU time and winner counts](race-data/summary.tsv) · [Matched intervals](race-data/ratios.tsv)

## What would a tenfold gain require here?

Balanced products made up one quarter of each panel. They accounted for **66.38% of tuned TIFA's one-worker time** and **60.55% of the previous width switch's two-worker time**. If every other input completed instantaneously and the balanced cases retained their measured cost, the best possible overall ratios on these panels would be **1.51×** and **1.65×**. More generally, if balanced cases use fraction $s$ of the baseline time and their time improves by a factor $b$, the speed ratio is at most $b/s$, even if the remaining classes cost zero. A tenfold gain on the single-worker mixture therefore requires at least **6.64×** on the balanced cases, even under that optimistic assumption. At 128 bits alone the requirement rises to **7.51×**. These are bounds on the measured mixtures and named baselines. [By-width costs and ceilings](budget.tsv) · [Calculation from per-input medians](budget.py)

## Process startup and throughput

Starting the original CADO adapter constructed a 103-method default strategy even in processes that only used named short probes. Deferring that construction reduced median startup and exit for an empty process from **580.5 ms to 8.1 ms**. The two adapters gave the same factors, winner and hit flag on all 432 moduli. Median CPU measured inside the one-worker requests was 232.4 ms before and 232.6 ms after the change across the batch.

Three width cohorts per 432-number batch paid for three fresh process startups at each worker setting. Across four paired repetitions, the corrected service handled **1,658 numbers/s with one process and 3,870 with four**, versus **1,736 and 4,298** for tuned TIFA. Four-process throughput improved **17.46× against the earlier integration**; the extra initialization time charged to each fresh worker explains the difference. Median per-worker peak RSS fell from 11.29 to 6.90 MiB in the one-worker setting. All measurements were on the same arm64 macOS machine with the installed GMP library. [Matched batch results and repeat ranges](lazy_batch.md) · [Deferred initialization and ABI](lazy.md) · [Original cold-process run](batch.md)

## Reproduction

Build the previous [resident Rust runner](../cofactor_strategy/engine.md) and its [general-fallback variant](../cofactor_strategy/follow_build.py), then the [scalar YAFU provider](ref.md) and [Lucas provider](torus.md). Build the additional dispatch entries with the command below. With the local library paths in the manifests or their documented environment overrides, run these commands from this directory and use an empty output directory for a new timing run. For archive-only reanalysis, run the analysis command on a copy of the archived data. Training uses 384 earlier cases; PARI certifies the three newly generated panels independently of the A4 checker. System activity is included in the host utilization counters where the sampling interval advances.

~~~sh
python3 -B build.py "$PREVIOUS_GENERAL_BUILD" "$GEOMETRY_BUILD"
export GEOMETRY_ENGINE="$GEOMETRY_BUILD/runner"
python3 -B study.py panel "$OUT"
python3 -B study.py lock "$OUT"
python3 -B study.py train "$OUT"
python3 -B study.py blind "$OUT"
python3 -B analyze.py "$OUT"
~~~

Application code that uses the named CADO stages can select the corrected shared library with the existing `FACUL_LIB` environment variable. The optional full-strategy preparation call is documented with the adapter. [Frozen dependencies](data/freeze.json) · [Sealed policies](data/seal.json)
