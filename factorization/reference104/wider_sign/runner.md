# Resident factorization runner for 132–192-bit products

The Rust runner consumes one hexadecimal integer per line and returns a pair of distinct positive factors. It passes the entire integer to GMP, orders the returned factors, checks their product against the original modulus and calls the pinned A4 v2 implementation on each factor. A4 runs with the error target 2⁻¹²⁸. Its status 1 means proven prime, and status 2 means probable prime. A complete benchmark uses independently certified input labels to confirm both answers. The solver receives only the modulus. [Rust driver](runner.rs) · [Arithmetic and verifier bridge](verify.c) · [A4 adapter](../pairproof/a4_bridge.c)

| Mode | Provider | Maximum total threads |
|---|---|---|
| `stock1`, `stock2` | TIFA stock provider | 1, 2 |
| `retained1`, `retained2` | TIFA variant selected by provider directory | 1, 2 |
| `msiqs1`, `msiqs2` | Jacobsen msiqs | 1, 2 (both use the serial engine) |
| `flint1`, `flint2` | FLINT `fmpz_factor` | 1, 2 |
| `qsieve1`, `qsieve2` | FLINT `qsieve_factor` | 1, 2 |
| `parifactor1` | Single-engine PARI `factorint(n,0)` | 1 |

The native providers export `parallel_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned api_threads)`. TIFA counts the caller within its thread budget. Parallel msiqs uses a coordinator plus at least two sieve workers, so the strict two-thread budget still selects its serial implementation. The two FLINT routes set the FLINT thread-pool budget before taking requests. Direct FLINT QS uses its built-in size table and checks for perfect powers and probable primes before calling the sieve, as its API requires a composite input other than a perfect power. The published 132–192-bit cases all fall within its tuning table. The PARI bridge imports and exports every GMP limb and restores the PARI stack after each request. [Native adapters](../parallel_ref.c) · [Public FLINT QS API](https://flintlib.org/doc/qsieve.html) · [PARI bridge](reference_pari.c)

Build and run the coverage checks on the reference macOS host:

~~~sh
python3 -B runner_build.py --check
export PAIRPROOF_REFERENCES=/private/tmp/qs-widersign/balanced/m3
export A4PAIR_LIB=/private/tmp/pairproof-a4-01/liba4pair.dylib
/private/tmp/qs-widersign-runner/runner retained1 < moduli.hex
~~~

`PAIRPROOF_REFERENCES` selects the directory containing the relevant `retained.dylib`, `stock.dylib` or `msiqs.dylib`. Its default is `/private/tmp/parallel-ref-01`. The default A4 library is the path shown above. When applying a fixed TIFA hint or multiplier policy, the benchmark keeps the same provider through the input stream. The build script accepts explicit FLINT, PARI, GMP, MPFR, output, A4 and reference directories and records dependency, runner and source hashes in the output directory. [Build and validation script](runner_build.py)

Each output line contains eight tab-separated fields:

~~~text
mode  n_hex  p_hex  q_hex  wall_ns  process_cpu_ns  p_status  q_status
~~~

Both timers start before hexadecimal validation and GMP parsing. They include the selected search, exact multiplication, two A4 decisions and factor serialization into native buffers. The output write is outside the timers. Provider initialization happens once per process. Invalid input, a failed provider, a wrong product, equal factors, or a failed A4 verdict makes the request fail with a nonzero exit and a diagnostic on stderr. The diagnostic gives the native status and both A4 statuses when available. Benchmarks must count such failures. There is no replacement factorizer in these modes.

The coverage check passes the same two generated validation products through each of the eleven modes. Their widths are 132 and 192 bits. The latter has a 160-bit prime factor. Seven additional checks inject unsorted factors, the strict msiqs cap, a composite factor with the correct product, equal factors, a wrong product, a provider error and an A4 error. The test wraps the actual A4 library to observe the exact two factor arguments and the verdicts. It records the observations in `runner-check.json`. These checks produce no comparative timing claims.
