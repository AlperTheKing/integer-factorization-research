# TIFA with its own machine-tuned parameters

Applying the same TIFA-generated SIQS table to both builds, the modified implementation was **1.080× as fast as tuned stock TIFA** on the default interface and **1.100×** when both received the balanced-input hint. All 132 new products had 72–104 bits. The modified build won on 132 of 132 inputs by the default interface and 131 of 132 with the hint. The experiment used one software thread on an Apple M5 Max. [Certified holdout](tune-inputs.tsv) · [Paired intervals and counts](tune-summary.tsv) · [Modified implementation](tail_holdout.md)

| Per-input wall time, µs | Stock, built-in | Stock, tuned | Modified, built-in | Modified, tuned | Tuned stock / tuned modified |
|---|---:|---:|---:|---:|---|
| Default interface | 259.955 | **253.057** | 239.780 | **234.324** | **1.080×** [1.073, 1.088] |
| Balanced-input setting | 220.115 | **214.046** | 200.224 | **194.584** | **1.100×** [1.091, 1.109] |

The official table independently improved stock TIFA by 1.027× and 1.028× in these two settings. For 100–104-bit inputs, applying the same table to both implementations gave ratios of 1.070× for the default interface and 1.081× with the hint. The stock implementation’s ordinary factoring stages, including its p−1 and ECM prefix, stayed active according to its native policy. The parameters tuned in this study govern SIQS. [Raw per-input observations, compressed TSV](tune-cases.tsv.gz) · [Process times, verification and fallbacks](tune-runs.tsv)

## Training and selecting the table

TIFA 0.5.1 includes hand-selected, size-dependent defaults. The distribution’s optional baked table accessor returns no rows and the test-fixture tables exercise the parser. The upstream `tifa-tune` executable creates real machine-specific tables. The user can load them at runtime by pointing `TIFA_TUNING_DIR` at a directory containing `siqs.tuning`. The library interpolates selected numeric parameters between rows and carries other choices from the lower row. [Upstream release and source](https://pypi.org/project/tifa-factor/0.5.1/) · [TIFA tuning documentation](https://github.com/milanje/tifa/tree/ef3db684476c16c2a0d81c7b6113622c2ebc1b24#parameter-tuning)

The unmodified tuning tool was linked against the same static scalar TIFA build as the factoring control. The official full grid and official coordinate descent each started from built-in defaults. Each used GMP seed 111019 and nine width anchors, 72 to 104 in increments of four. Both searches evaluated the same 350 balanced training products, 50 per width through 88 bits and 25 per width thereafter. Each search had a 90 s outer limit. Native per-trial watchdog forks were disabled. Both searches finished normally, with all nine rows present, in 5.556 s and 1.235 s respectively. The official score uses CPU time per successful split with a 90% success target and prunes grid points that already exceed the current bound. [Training inputs](tune-training-inputs.tsv) · [Training time and table hashes](tune-cost.tsv) · [Search runner](tune_train.py)

The existing 132-input development panel selected the table using only stock TIFA. Each search result and the built-in control occupied each measurement position equally over six rounds. The grid and descent respectively gave 250.601 and 253.136 µs on the default interface and 215.191 and 218.401 µs with the hint. The grid won both selections. We froze the two learned tables and four service binaries before generating the holdout using seeds 111211 and 111223. Training and holdout shared no product with each other or with 28 earlier input manifests. The native lookup probe verified all seven effective SIQS parameters at every width from 72 to 104. Both learned configurations had a matching row at all 33 widths, each different from the built-in parameters. The empty directory had zero applicable rows. [Freeze and validation means](tune-freeze.json) · [Grid](tune-grid.tuning) · [Descent](tune-descent.tuning) · [Native lookup checks](tune-probe.tsv)

Each holdout interface compared four configurations over eight rounds. Each configuration occupied each position twice, with identical panel order within a round. The table averages per-input median wall time and gives 95% paired bootstrap intervals, with 4,000 resamples of inputs within width. Each service timed the complete factorization call, product verification and proof that both reported factors were prime. The parent compared both returned labels on every call. All 4,752 validation and 8,448 holdout results matched, with zero fallbacks. The C factoring kernels used Apple Clang 21.0.0 with loop and SLP vectorization disabled. The modified kernels used generic scalar Rust. Both implementations retained the same prebuilt GMP and FLINT libraries. [Comparison harness](tune_study.py) · [Control build](../hasse104/tifa.md)

## Six independent workers

Four separate RSS runs per binary used the same frozen grid and certified holdout. With the default hint the median process maxima were 5.570 MiB for stock and 5.531 MiB for modified TIFA. With the balanced hint they were 4.547 and 4.625 MiB respectively. These are whole-process high-water marks. Both implementations loaded the same 9-row tuning table. The six-worker timings below were collected separately. [RSS observations](tune-memory.tsv) · [Memory harness](tune_memory.py)

| Matched trained table | Stock median batch, ms | Modified median batch, ms | Stock inputs/s | Modified inputs/s | Stock / modified time |
|---|---:|---:|---:|---:|---:|
| Default interface | 18.826 | 18.217 | 7,012 | 7,246 | **1.033×** |
| Balanced-input setting | 16.545 | 16.087 | 7,978 | 8,205 | **1.028×** |

Each timed batch launched six fresh one-thread services. Each service received 22 distinct products, so all 132 inputs were factored exactly once per batch. Wall time included coordinator thread and operating-system process startup, parameter-table loading, factorization, output collection and worker termination. Input shards were prepared before starting the clock. On every output, the worker checked the factors internally and the coordinator separately verified both labels, their order and their product. All 4,224 answers passed without fallback. Each of the four configurations occupied each measurement position twice over eight rounds. Modified TIFA won six of eight batch pairs in each setting. Individual paired ratios ranged from 0.949 to 1.076 on the default interface and 0.934 to 1.153 with the hint. These measurements describe throughput of short independent-input batches under the host scheduler. [All batch timings and verified-label digests](tune-workers.tsv) · [Six-worker harness](tune_workers.py)

## Reproduction

Start in the directory containing the factorization experiments. Use the frozen stock and merged executables from the earlier matched comparisons, the pinned TIFA 0.5.1 source build and new output directories. The local study used CMake 3.31.6, rustc 1.100.1 and PARI 2.19.1. The machine-specific table will depend on observed training times. The deposited grid and descent files preserve the settings used for the reported numbers. [Upstream build](../hasse104/tifa_build.sh) · [Merged service](tail_build.py) · [Build of the tuner and probes](tune_build.sh)

```sh
sh tifa104/tune_build.sh "$STOCK_BUILD" "$WORK" "$GMP" "$FLINT" "$MPFR"
python3 -B tifa104/tune_train.py "$STOCK_BUILD/build/tools/tune/tifa-tune" "$WORK/trained"
mkdir "$WORK/empty"
TIFA_TUNING_DIR="$WORK/empty" "$WORK/probe" builtin
TIFA_TUNING_DIR="$WORK/trained/grid" "$WORK/probe" grid
TIFA_TUNING_DIR="$WORK/trained/descent" "$WORK/probe" descent
python3 -B tifa104/tune_replay.py "$STOCK_DEFAULT" "$STOCK_BALANCED" "$MERGED_DEFAULT" "$MERGED_BALANCED" \
  "$WORK/trained" "$WORK/training-inputs.tsv" "$LIBPARI" "$WORK/results"
python3 -B tifa104/tune_workers.py "$STOCK_DEFAULT" "$STOCK_BALANCED" "$MERGED_DEFAULT" "$MERGED_BALANCED" \
  "$WORK/trained" "$WORK/results/freeze.json" "$WORK/results/inputs.tsv" "$WORK/workers.tsv"
```

The replay verifies the archived certified sample against both new draws from its original seeds and the training set before timing. The original study driver additionally refused any prior holdout overlap and certified each newly drawn prime label with PARI. [Replay entry point](tune_replay.py)
