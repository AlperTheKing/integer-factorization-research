# Small-factor probes before a signed quadratic sieve

Elliptic curves find a factor when a point has suitable order modulo one of the unknown primes. Their cost depends strongly on the size of that prime. A quadratic sieve's workload depends mainly on the size of the input. This experiment measures when it pays to search with a bounded number of curves before starting the signed sieve, with no factor-size advice at runtime. The new Rust dispatcher receives the entire modulus and the thread cap. It uses signed quarter-moment TIFA through 168 bits and signed quarter-moment mainline msiqs above 168 bits. [Lenstra, *Factoring integers with elliptic curves*](https://annals.math.princeton.edu/1987/126-3/p09) · [Zimmermann and Dodson, *20 Years of ECM*](https://members.loria.fr/PZimmermann/papers/40760525.pdf) · [Rust dispatch and correctness checks](router.md)

The primary experiment contains 144 distinct semiprimes from two seeds at 144, 168 and 192 bits. The smaller prime occupies one half, one third or one quarter of the product width, with 48 products in each population. A single resident driver checks exact multiplication and calls A4 v2 on each returned factor; those costs are in the timed request. The decision target is $2^{-128}$ for each fixed composite operand. PARI independently proved the reference primes at generation. Timings use one software thread or a two-thread cap on the same Apple M5 Max. The ordinary upstream msiqs with two sieve workers also uses a third coordinator and is tabulated separately. There was no exclusive CPU reservation. [Frozen design](protocol.md) · [Inputs](inputs.tsv) · [Common verification driver](../wider_sign/runner.md)

## What the first stages actually found

The full native TIFA probe found factors on **0/48** balanced products, **8/48** with a one-third-size smaller prime, and **45/48** with a one-quarter-size smaller prime. All 53 splits occurred in ECM. The preceding p−1 stage found none on this panel. Independent tests of a CADO p−1, Williams p+1 and four-curve ECM sequence found the same 14 products with either Lucas selection policy. A probe that misses postpones the sieve, and a probe that hits may avoid an expensive sieve. The full measurements charge both possibilities. [Per-input stage observations](stages.md) · [Native TIFA budgets and implementation](prelude.md)

For the CADO test the two allowed Lucas traces are 2/7 and 6/5. Their discriminants have square classes −3 and −1. For an odd prime away from the denominators and discriminant, the two roots of $X^2-tX+1$ are inverses. At a split prime Frobenius fixes a root and its order divides $p-1$. At a nonsplit prime Frobenius exchanges the roots, so its order divides $p+1$. A negative Jacobi symbol at a product of two distinct primes therefore guarantees that exactly one is nonsplit. On $N\equiv7\pmod{12}$ the alternate trace provides this guarantee while the first trace has positive Jacobi symbol. The switch was applicable on 32 of 144 inputs. Neither trace on its own found a factor on any of those 32 at the frozen bounds. [Arithmetic implementation](cado.cpp) · [Isolated, matched Lucas tests](stage_check.py) · [Upstream Lucas implementation](https://github.com/cado-nfs/cado-nfs/blob/692ecb7e62f0f3bdab88ee44cc60b8ded0ea1a1b/sieve/ecm/pp1.cpp)

## Measured complete requests

All **9,072** timed requests returned the independently proved factor pair and two successful A4 decisions. On the equally weighted mixture the combination of the full TIFA prelude and the signed width rule averaged **67.99 ms** on one thread. General TIFA, the fastest other fixed implementation, took **75.03 ms**, a ratio of **1.104×** (paired 95% interval 1.070–1.142). At two threads the same comparison was **37.98 vs 41.74 ms**, or **1.099×** (1.067–1.136). General TIFA was also the fastest other strict choice within each mixture width. Ratios and absolute times vary with the distribution. [Per-input timings](calls.tsv.gz) · [Selection-adjusted and fixed-reference intervals](ratios.tsv) · [All methods and seeds](summary.tsv)

| Population | Full prelude + signed sieve, 1 thread | General TIFA, 1 thread | Signed sieve alone, 1 thread | Full prelude + signed sieve, 2 threads | General TIFA, 2 threads |
|---|---:|---:|---:|---:|---:|
| Balanced | 108.26 ms | 120.17 ms | 89.85 ms | 60.35 ms | 66.58 ms |
| One-third-width smaller prime | 92.59 ms | 101.78 ms | 85.96 ms | 51.65 ms | 56.65 ms |
| One-quarter-width smaller prime | 3.12 ms | 3.15 ms | 87.04 ms | 1.95 ms | 1.98 ms |

The 27.9× scalar saving over the bare sieve on one-quarter-size factors comes from TIFA’s existing small-factor search. General TIFA with that search already achieved 3.15 ms. Across the mixture, the prelude saved a mean 84.88 ms on each of its 53 successful inputs and cost an additional 18.38 ms on each of its 91 misses, relative to the bare signed router. The alternative CADO probe and the directed Lucas choice yielded no clear overall advantage over the bare router. [Cost of successes and misses](stage_economics.tsv) · [Mix-dependent break-even points](mixture.tsv) · [Process memory and host load](resources.tsv)

## Selecting and ordering curve levels

The second experiment treats each native ECM level as a bounded search that keeps its own original curve identifiers. An exact dynamic program finds the least-cost ordered subset under the measured training cost model. It uses which individual searches found a factor on training inputs and how long each search took on those same inputs. This captures overlap between successful searches. At runtime the Rust program looks up one sequence using only input width and worker cap. It can skip levels and stop after fewer unsuccessful searches. The decision uses no factor-size label. [Recurrence and proof](level_math.md) · [Native implementation and independent curve checks](level_native.md) · [Rust service](learned_router.md)

The 576 training inputs were distinct from both timed panels. Collecting costs for both worker caps took 106.46 seconds on the study host; fitting the six table entries took 0.044 seconds. The TIFA levels have lower-stage bounds 50, 100, 200, 400, 800, 1,600, 3,200, 6,400 and 12,800 in order. At 144 bits the fitted sequence uses bounds **800, 400**; at 168 bits **1,600, 3,200**; at 192 bits **6,400, 12,800, 1,600**. Both caps chose the same sequences. Among schedules restricted to an initial segment of TIFA’s natural order, the training model preferred the entire segment at all six settings. Most of the modeled training gain came from omitting levels. [Frozen schedule](level_policy.tsv) · [Training vs natural order](level_training_fit.tsv) · [Cost of omitting and reordering levels](level_attribution.tsv)

On 144 fresh confirmation inputs, **6,048 of 6,048** complete requests passed. The trained schedule improved the mixed-population mean over the full native prelude by 2.42% in speed ratio on one thread and 2.53% on two. The comparison that isolates the choice of levels is smaller: the ratios over the same assembled kernel in natural order were **1.016×** (1.009–1.022) and **1.018×** (1.011–1.025). The lower endpoints for the first seed considered separately were 0.999 in both cases. The trained service had a median process peak RSS across width blocks of 11.28 MiB with one thread and 11.88 MiB with two. [Confirmation ledger](level_calls.tsv.gz) · [Paired intervals by population, width and seed](level_ratios.tsv) · [CPU and memory](level_resources.tsv)

| Confirmation population | Trained levels, 1 thread | Natural levels, 1 thread | General TIFA, 1 thread | Trained levels, 2 threads | Natural levels, 2 threads | General TIFA, 2 threads |
|---|---:|---:|---:|---:|---:|---:|
| Equal mixture | 64.53 ms | 65.53 ms | 71.55 ms | 36.04 ms | 36.69 ms | 39.57 ms |
| Balanced | 103.91 ms | 105.70 ms | 115.82 ms | 57.59 ms | 58.88 ms | 63.76 ms |
| One-third-width smaller prime | 80.79 ms | 83.11 ms | 90.76 ms | 45.15 ms | 46.58 ms | 50.30 ms |
| One-quarter-width smaller prime | 8.90 ms | 7.79 ms | 8.07 ms | 5.36 ms | 4.61 ms | 4.65 ms |

On balanced confirmation products the bare signed width router remained faster, at 87.28 and 48.36 ms respectively. Among the 48 one-quarter-width cases, pruning lost one successful early split and changed the first successful level on 26 other cases. Across all 144, natural-order ECM split 52 and trained ECM split 51. The choice that minimized training cost on the mixture sacrifices some easy splits. [Hit and witness audit](level_hits_summary.tsv) · [All seven complete methods](level_summary.tsv)

The cold-start check launched a fresh process for every request on a preselected subset of 18 confirmation moduli. All 432 requests passed. With one thread the trained service averaged **77.35 ms** including process startup and exit, versus **79.80 ms** for the full native prelude and **82.19 ms** for general TIFA. At two threads the figures were **50.34, 50.78 and 51.49 ms**. The trained service's maximum observed peak was 10.98 MiB and 11.56 MiB at the two budgets; general TIFA peaked at 23.27 and 24.23 MiB. The OS file cache was uncontrolled. These 18 cases characterize startup cost and footprint; the 144-input comparisons above characterize resident performance. [Cold-start protocol](cold_protocol.md) · [Per-process results and peak memory](cold_summary.tsv)

## Reproduction

Build the [common driver and earlier signed sieves](../mainline_moment/README.md), the [CADO cofactor library](../cofactor_strategy/facul_notes.md), the [bounded TIFA provider](prelude.md) and the [Rust dispatcher](router.md). From this directory run the primary study as follows. A second invocation reuses completed measurement blocks only when source, input and binary hashes still match.

```sh
python3 -B cado_build.py
python3 -B panel.py --replay
python3 -B benchmark.py /private/tmp/qs-wide-prefix-measure-01
python3 -B analyze.py
```

For the second study, build the [isolated level kernel](level_native.md) and [learned and natural Rust controls](learned_router.md), then run the following commands from the same directory. The fitting command creates a policy hash required by the confirmation driver. Refit times can vary when collecting new hardware timings. The published policy can also be used for direct replay of confirmation calls. [Confirmation design](level_protocol.md)

```sh
python3 -B level_panel.py
python3 -B level_train.py /private/tmp/qs-wide-level-training-01
python3 -B level_fit.py
python3 -B level_confirm.py /private/tmp/qs-wide-level-confirm-01
python3 -B level_summary.py
```
