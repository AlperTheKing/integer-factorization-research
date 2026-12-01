# Complete single-worker measurements

The eleven-curve prefix was the development winner under both frozen selection rules. Its mean complete time on 120 fresh 130-bit semiprimes was **2.025 ms**, compared with **2.222 ms** for stock TIFA, **2.760 ms** for default VO and **3.317 ms** for msiqs. The ratio of the fastest stock mean to the joined time was **1.097×** with a stratified paired bootstrap interval of **1.074–1.120×**. The seven-curve variant had the smallest observed holdout mean at 1.928 ms. Its rank was known only after the holdout. [Frozen selection](../selection.json) · [All eight holdout means](summary-holdout.tsv) · [Training results](summary-train.tsv)

| Smaller prime, bits | Frozen join, ms | Fastest stock, ms | Stock / join | Faster joined inputs |
|---|---:|---:|---:|---:|
| 18 | 0.079 | TIFA 0.077 | 0.967× | 4 / 20 |
| 28 | 0.138 | TIFA 0.137 | 0.987× | 8 / 20 |
| 38 | 2.295 | TIFA 2.465 | 1.074× | 12 / 20 |
| 48 | 3.145 | VO 2.658 | 0.845× | 0 / 20 |
| 58 | 3.192 | VO 2.703 | 0.847× | 0 / 20 |
| 65 | 3.301 | VO 2.809 | 0.851× | 0 / 20 |

On each of the sixty inputs with smaller factors at least 48 bits, default VO beat the frozen join. For the 38-bit group, the interval of 0.974–1.112× included equality. Across all widths the frozen join finished sooner than the fastest single stock choice, TIFA, on 75 of 120 inputs. [Intervals and paired wins](holdout-intervals.tsv) · [Raw holdout calls](holdout.tsv.gz)

## Timing protocol

Each of eight resident native services received the same product by its published fixture index. The three controls use stock TIFA 0.5.1 with its general-input policy, the default VO complete routine and the serial msiqs CLI collector. The five joined services use the same outer TIFA dispatcher and an upstream prefix of zero, two, four, seven or eleven ECM curves before falling through to VO. Each arm has its own initialized state and receives only the current product. [Stock adapters](../../../multi_leaf/reference/bridge.c) · [Joined adapters](../native/build.py)

We warmed every service on the separate balanced fixture. At each of four passes, the driver shuffled the inputs and called every arm on each input. For each pair of passes and input, it drew a fresh order of the eight arms and reversed that order on the second pass. Every service therefore occupied positions with the same average within each input. A complete clock includes factorization, retrieval, sorting, exact reconstruction and both A4 checks. Known prime labels were compared after the clock. We also retained the shorter clock ending immediately after retrieval. All methods used one worker. OS core placement, background work and clock frequency were uncontrolled. [Timing code](timing.py) · [Common clock and A4 validation](../../../multi_leaf/reference/bench.py)

The primary statistic is the arithmetic mean across input medians. Each of six small-factor widths has equal weight in the combined mean. The development program exited before any holdout invocation. A new process loaded the same pinned binaries, verified the published training hashes and the two frozen selections, repeated the separate warm-up, and only then timed the new inputs. [Training choices](../selection.json) · [Build receipts](build.json)

For each frozen choice and population, the interval resamples complete input indices within width, keeping all methods paired. Each draw chooses the fastest of the three stock mean times in that resampled population. The ratio is that stock time divided by the candidate's mean. The endpoints summarize variability across the sampled inputs on this machine. They do not account for other processors or OS configurations. [Bootstrap calculation](uncertainty.py)

## Reproduction

The native build inputs and A4 library are documented in the [original reference build](../../../multi_leaf/reference/README.md). From this directory, use the following commands with those paths. The five joined libraries must already exist. The holdout program verifies the receipt produced by the policy selector between the two invocations. [Native join build](../native/README.md) · [Selection protocol](../protocol.md)

```sh
python3 -B build.py --out "$STOCK" --vo "$VO_SOURCE" --ms "$MSIQS_SOURCE" --tifa-src "$TIFA_SOURCE" --tifa-build "$TIFA_BUILD" --gmp "$GMP" --a4 "$A4" > build.json
python3 -B timing.py train --stock "$STOCK" --native "$NATIVE" --a4 "$A4"
# Run the training selector from the parent directory and freeze its receipt.
python3 -B timing.py holdout --stock "$STOCK" --native "$NATIVE" --a4 "$A4"
python3 -B uncertainty.py
```

## Release and implementation comparison

A separate process replayed the same 120 holdout integers with an independently shuffled call order. It measured eight complete services together. The 0.5.1 and 0.5.2 joined builds used the same frozen eleven-curve prefix. All 3,840 timed calls returned the exact pair and passed both leaf checks. Since the holdout integers were reused, this comparison checks the implementations and versions on the same population. [Release replay rows](release-holdout.tsv.gz) · [Timings by width](summary-release.tsv) · [Release 0.5.2 build](../native/release052.json)

| Complete service | Mean time, ms |
|---|---:|
| Frozen eleven-curve join on TIFA 0.5.1 | 2.038 |
| Same join on TIFA 0.5.2 | 2.041 |
| TIFA 0.5.2 general | 2.217 |
| TIFA 0.5.1 general | 2.221 |
| Default VO | 2.763 |
| Serial msiqs | 3.320 |
| FLINT | 6.998 |
| Yamaquasi Auto, one worker | 7.298 |

Against the best mean of the six stock configurations, the ratio for the 0.5.1 join was **1.088×** (paired stratified interval **1.066–1.110×**). For the 0.5.2 join it was **1.086×** (**1.064–1.109×**). The ratio between the two join times was 0.999× (0.997–1.001×). At 48-, 58- and 65-bit smaller factors, all 60 per-input medians favored direct VO over the 0.5.2 join. Reweighting input types can therefore change the overall ranking. [Paired comparisons](release-intervals.tsv) · [FLINT build receipt](flint.json) · [Yamaquasi Auto build receipt](../resources/yama/build.json)

After building the two 0.5.2 adapters and Yamaquasi Auto for the same frozen index table, run the following from this directory. The FLINT adapter uses the previous stock bridge and pinned binary. The eight methods occupy complementary timing positions within each pair of passes as in the first experiment.

```sh
python3 -B release.py build-flint --stock "$STOCK" --flint "$FLINT" > flint.json
python3 -B release.py time --stock "$STOCK" --native "$NATIVE" --yama "$YAMA" --a4 "$A4"
python3 -B release.py summarize
```
