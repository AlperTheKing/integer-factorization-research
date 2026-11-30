# Resident search and validation

The common input domain is an odd product of two distinct primes, 72–128 bits long. Inputs contain only the hexadecimal modulus. A resident process receives one modulus per line. It emits eight whitespace-separated fields.

```text
mode n_hex smaller_factor_hex larger_factor_hex wall_ns process_cpu_ns winner hit
```

A search-only result from `probe STAGE` reports zero factors, `miss`, and zero for the hit flag when the stage exhausts its budget. A successful probe checks the candidate proper divisor and computes the exact quotient. The `probe sieve` control calls the same single-worker balanced TIFA API as the direct `sieve` solver. This control includes any internal work done by TIFA's complete-factorization request.

Complete modes call A4 v2 on each final factor, including small factors. The pinned build uses the prime-expected order at target 128. A4 may issue a probable-prime verdict. Each emitted factor pair has the exact product and both factors passed A4. Independent labels establish primality in the benchmark. [A4 decision bridge](../pairproof/a4_bridge.c) · [Primality call audit](engine_check.py)

| Invocation | Search |
|---|---|
| `stock1`, `stock2` | Stock TIFA general policy with worker cap 1 or 2 |
| `retained1`, `retained2` | Retained TIFA general policy with worker cap 1 or 2 |
| `msiqs1`, `flint1`, `parifactor1` | Standalone MSIQS policy, FLINT factorization and PARI factorint with worker cap 1 |
| `sieve`, `sieve2` | Balanced TIFA first with worker cap 1 or 2 |
| `single STAGE` | One bounded search, then single-worker balanced TIFA on miss |
| `cado` | Upstream default CADO cofactor strategy, then single-worker balanced TIFA on miss |
| `sequence FILE` | Run the width-specific ordered stages and fall back to the single-worker balanced solver |
| `parallel FILE` | Race the ordered stages on one worker against the single-worker balanced solver |
| `race` | Race the retained native prepass against the balanced solver |
| `switch` | Run the native race through 112 bits and retained two-worker general policy above 112 bits |

The complete modes label a rare balanced-solver miss followed by a successful general rescue as `general_rescue`. The last field records a prefix-stage victory in the complete modes. A direct solver or a sieve fallback reports zero. For `probe` the last field records whether the isolated stage found a proper divisor. The process stops on any inconsistent result from a backend. [Rust driver](engine.rs) · [Native balanced and prepass entry points](../race_native.c)

The schedule is loaded once. Each line starts with a bit width followed by zero or more stage names separated by whitespace. A row containing only a width requests an immediate balanced solve. A modulus requires an explicit row for its width. The `--help` output lists stage names. Stage selection uses the modulus and the frozen schedule only. [CADO adapter](facul_bridge.cpp)

The timer covers parsing the hexadecimal modulus, setting up each input, invoking searches, validating the selected result and retiring the other computation when two workers race. Plan creation, optional module loading, worker startup, stdin line acquisition and formatting the output are outside the per-input clock. Process CPU time includes both workers. CADO methods share a lazily initialized per-input modulus context during a sequence. A CADO or cross-stage call in flight finishes before its worker can retire. The balanced solver and native prepass poll their stop callback. Both candidate splits may arrive during a race. An atomic operation selects the winner after divisibility checks, then the outer factor-primality checks run once. The comparative guard in the earlier pairproof runner tested primality before attempting to claim victory. [Previous runner](../pairproof/solver.rs)

Build the runner using an existing `solver-build.json` and its native dependencies. The output includes a manifest containing compiler commands and driver hashes. At startup the driver uses `PAIRPROOF_REFERENCES`, `A4PAIR_LIB`, `FACUL_LIB` and `CROSS_LIB` for the libraries needed by the selected mode. See the experiment manifest for the shared-library hashes actually used.

```sh
python3 -B engine_build.py "$SOLVER_BUILD" "$ENGINE_BUILD"
"$ENGINE_BUILD/runner" sequence frozen-plan.txt < moduli.hex
```
