# First matrix readiness and incremental dependency recovery

On a generated 198–218-bit cofactor, the pinned solver normally collects one-large-prime relations and checks a sparse factor-base matrix in batches. The baseline signed-quarter source chooses its original positive multiplier and original target geometry at every width above 192 bits. All three native arms in this comparison share those choices. At 144–192 bits the solver already tries each new dependency immediately using bounded incremental elimination (BIDS), so it has no initial surplus of waiting relations to remove.

| Arm | Factorization policy at 198–218 bits |
|---|---|
| `stock` | Existing binary, copied exactly. At a normal readiness check, allow the first matrix solve once the singleton-stripped core has at least 32 more columns than used rows. |
| `early4` | For the first matrix solve, reduce this threshold to four. After a miss, keep all relations and require both fresh work and the ordinary threshold of 32 for readiness. |
| `bids` | Enable the existing incremental solver throughout this one-LP band. Feed each materialized full relation to its persistent parity and provenance basis and test a dependency as soon as it appears. |

The original readiness cadence starts after about three quarters of the nominal factor-base size and then rechecks every bounded FB/128 new LP-free relations. The normal full relation target can also end collection. Both rules continue to operate in the batch arms. A readiness trigger is a lower bound on the column excess: an entire sieve polynomial or worker buffer can arrive between checks. Additional results may be merged while the workers are joined. Therefore the two batch arms can first solve the same matrix, and the number of rows or columns available at the exact first check can differ from the number passed to the solver.

Four excess columns guarantee at least four binary dependencies in the peeled matrix; complementary square roots can still give only trivial gcds. The release's existing retry machinery retains all materialized full relations. On an unsuccessful batch, its next target is anchored to the current relation count plus a retry batch capped at 128. In two-worker collection, actual new rows can exceed this increment because ready buffers must be joined. The solver keeps its original matrix reduction, the 1,536-column dense/Lanczos crossover, the dependency congruence checks and gcd recovery. The sparse reducer caps excess above 64; it does not require 64 excess columns to proceed. This approach does not recreate the exact counterfactual ordering of future polynomials after a speculative solve.

The repository already reports a five-threshold TIFA early-checkpoint experiment on smaller inputs, with no full-panel mean improvement. The msiqs BIDS implementation cites Lenstra and Manasse's 1988 work on compact incremental Gaussian elimination over GF(2). The changes here test an existing batch or incremental policy in a defined input band. [Previous TIFA checkpoint measurements](../../tifa104/rank.md) · [Prior dependency analysis](../../tifa104/dependency_budget.md)

## Exact checks on independent inputs

Three independently PARI-proven semiprimes triggered the genuine batch path with 4,677, 5,424 and 6,293 factor-base primes. Each used Lanczos for its natural batch solve. The table gives the excess at the first readiness trigger, total full relations at completion, and the number of tested versus returned dependencies for the successful solve. All elapsed-time fields from verbose diagnostics were excluded from the archived comparison.

| Bits and worker cap | Stock excess / final full relations / tested dependencies | Early4 excess / final full relations / tested dependencies | Incremental final full relations / tested dependencies |
|---|---|---|---|
| 198 / 1 | 35 / 4,558 / 1 of 18 | 35 / 4,558 / 1 of 18 | 4,520 / 2 |
| 202 / 2 | 126 / 5,426 / 3 of 18 | 25 / 5,315 / 5 of 18 | 5,280 / 2 |
| 206 / 1 | 72 / 6,197 / 1 of 17 | 28 / 6,147 / 1 of 17 | 6,119 / 3 |

All natural first batch solves on these three examples returned the known factors. The diagnostic therefore tested the retry path by suppressing the first solve once, before constructing the matrix. It deep-copied each GMP square root and signed prime/exponent vector at that point. With one worker, the next actual solve contained all 4,558 original relations and 128 new ones. With two workers it contained all 5,315 original relations and 258 new ones. Exact per-row comparisons and both final factor checks passed. The second readiness check in each run used the restored 32-column threshold. This is explicit fault-injection evidence for retry behavior. The six release smoke requests and eleven separate diagnostic requests all returned their independent factor pairs, with A4 v2 status 2 at both endpoints. [Case ledger and matrices](native-check.json) · [Fixtures](native-fixtures.tsv) · [Diagnostic source](native_trace.h)

## Reproduction

The common GMP ABI `parallel_factor(n,p,q,cap)` is available at `/private/tmp/qs-early-square/{stock,early4,bids}/retained.dylib`. The experiment changes only the first 198–218-bit batch band and preserves the ordinary scalar compiler flags and strict one/two-worker scheduler. Each mount includes its pinned companion Rust selector; it is the native fallback that chooses k above the selector's 192-bit bound. [Production inputs, commands and hashes](native-build.json) · [Build code](early_build.py)

After preparing the pinned original solver, A4 v2 library and the wide Rust benchmark runner, run these commands from this directory.

```sh
python3 -B early_build.py
python3 -B native_inputs.py
python3 -B native_trace_build.py
python3 -B native_check.py
```
