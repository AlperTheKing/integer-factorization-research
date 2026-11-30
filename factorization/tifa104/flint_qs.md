# Direct FLINT SIQS on the joint semiprime panel

On 80 certified balanced semiprimes, the expanded TIFA package took **196.357 µs** on average at 72–104 bits and **1,504.543 µs** at 112–128 bits. Directly invoking FLINT 3.7.0-dev's self-initializing quadratic sieve took **1,150.782 µs** and **4,519.447 µs**, respectively. All 80 paired input medians favored TIFA. Both programs received the same declared input class. The clocks included validation of both returned prime factors. [Per-width measurements and intervals](flint_qs-summary.tsv) · [Certified panel](joint_holdout-inputs.tsv)

| Product bits | Inputs | FLINT time / TIFA time | 95% paired bootstrap interval | Median single-process peak RSS, FLINT / TIFA |
|---|---:|---:|---:|---:|
| 72–104 | 40 | 5.861× | 5.508–6.217 | 4.938 / 4.211 MiB |
| 112–128 | 40 | 3.004× | 2.856–3.182 | 5.820 / 4.586 MiB |

The two smallest width groups gave ratios of **14.092× at 72 bits** and **14.848× at 80 bits** against this FLINT routine. These products have 22–39 decimal digits across the entire panel. FLINT's developers describe SIQS as a method of choice for integers with no small factors at roughly **40–100 digits**, above our entire sample. For comparison, tuned stock TIFA took about 1.09 times the expanded package's time on these balanced groups. The FLINT-specific 14× results therefore do not establish a 10× gain over the strongest measured alternative. [FLINT's SIQS scope and API](https://flintlib.org/doc/qsieve/index.html) · [Matched stock TIFA and msiqs results](msiqs.md)

## What the two calls computed

The manifest contains products of two distinct, similarly sized primes. Each factor fits an unsigned 64-bit word. Expanded TIFA used its balanced hint, one thread, the registered SIQS grid trained on separate inputs at 72–104 bits, and built-in settings at 112–128 bits. The FLINT bridge called `qsieve_factor` directly with its built-in size table. Both solvers received only the integer. Expected factors stayed in the outer verifier. [TIFA tuning](tune.md) · [TIFA package](fast_library.md) · [FLINT tuning table](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/qsieve.h#L340)

FLINT's entry assumes a composite integer that is not a perfect power. It selects the last table row whose threshold is at most the input width, then enters `qsieve_factor_with_tune` at all ten widths. During multiplier or factor-base construction, a small divisor can lead to `fmpz_factor_no_trial` on the cofactor. Multiplier selection tests divisibility by 2 explicitly and includes 3 in its prime loop. Direct calls on 21 and 22 returned both expected primes in the build test. The panel factors are much larger than these setup primes. With `flint_set_num_threads(1)`, the relation collector obtains zero extra thread-pool handles and runs its worker on the calling thread. [FLINT top-level routine](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/qsieve/factor.c#L520) · [Multiplier selection](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/qsieve/knuth_schroeppel.c#L31) · [Thread-pool contract](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/thread_support/thread_support.c#L95)

The timed adapter checks that the two native factors have multiplicity one, are distinct primes, and multiply to the full product in 128-bit arithmetic. If FLINT supplies only a proper divisor, the adapter divides the input and verifies the two parts. If this fails, the common bridge runs the complete FLINT factorizer and charges that work to the same call. The two status columns distinguish partial recovery and complete fallback for each engine. Tests exercise both partial-output cases. All **1,280** single-input timed calls and all **1,280** separately timed throughput results matched both expected primes, with zero recoveries or fallbacks. [FLINT adapter](flint_qs_adapter.c) · [Recovery tests](flint_qs_test.c) · [Raw per-input timings](flint_qs-cases.tsv.gz)

## Six independent workers

| Bits per product | Program | 1 worker, ms / 40 inputs | 6 workers, ms / 40 inputs | Batch speedup |
|---|---|---:|---:|---:|
| 72–104 | Expanded TIFA | 12.301 | 12.035 | 1.02× |
| 72–104 | FLINT SIQS | 50.628 | 18.306 | 2.77× |
| 112–128 | Expanded TIFA | 63.829 | 20.343 | 3.14× |
| 112–128 | FLINT SIQS | 184.772 | 43.237 | 4.27× |

Each cell is the median of four cold batch wall times. Four counterbalanced orders put each program/worker count in every slot once. Both programs received the same rotated input order and round-robin shards with six or seven inputs per process. Process launch, startup, verification and process exit are included. For the 72–104-bit TIFA batch, the wall-time difference was 0.266 ms. Process startup and the slowest shard are both included in that comparison. These are throughput figures for batches of 40 with independent single-thread processes. The single-worker input latencies above were measured separately in eight counterbalanced passes per input. The bootstrap samples input pairs within each exact bit width. Peak memory in the first table is the median of eight independent 40-input single-worker process high-water marks. [All batch timings, statuses and process memory](flint_qs-runs.tsv) · [Protocol and verification](flint_qs_study.py)

## Reproduction

The build uses FLINT commit `7ba1360cd9a71a7a3e226c267dd713ab30e1d410`. The script checks all 12 upstream quadratic sieve C files and the QS header against the source archive. It compiles each factoring unit and the common verified bridge with `clang -O3 -fno-vectorize -fno-slp-vectorize`, links those objects directly into the service, and uses the existing library for low-level operations. Both programs share the same prebuilt GMP 6.3.0, FLINT dependencies and macOS system libraries. The measured CPU was an Apple M5 Max, with Clang 21.0.0. These controls cover the factoring kernels; the shared dependencies retain their own compiler and hardware choices. [Build script](flint_qs_build.py) · [Frozen source and binary hashes](flint_qs-freeze.json)

Run these commands from this study directory with absolute paths to the configured, pinned source tree and its matching installed libraries. `JOINT_SERVICE` is the expanded package with the registered wide balanced driver. `GRID_DIR` holds the registered narrow table under `siqs.tuning`. Use a new build directory and result prefix.

```sh
python3 flint_qs_build.py "$FLINT_SRC" "$FLINT_SOURCE_TARBALL" "$FLINT_PREFIX" "$GMP_PREFIX" "$MPFR_PREFIX" "$NEW_BUILD"
python3 flint_qs_study.py "$JOINT_SERVICE" "$NEW_BUILD/service" "$GRID_DIR/siqs.tuning" "$NEW_RESULT_PREFIX"
```
