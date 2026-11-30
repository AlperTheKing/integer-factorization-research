# Factor searches and common primality checks

The scalar Rust runner accepts one solver name and one hexadecimal modulus per line. An optional command-line argument selects the validation policy. The default is A4 at the 128-bit false-accept target, which can return probable primes. At the start of each timed request it converts the input, calls the specified factoring implementation, checks the returned split, evaluates the selected verifier on both factors and returns their sorted hexadecimal values. It measures elapsed wall and whole-process CPU time. The I/O and one-time loading of provider code are outside the timers. The native references return two candidates, and the runner requires the second to equal the exact quotient of the input by the first. The race returns a proposed divisor, and uses the same divisibility and quotient check. Equal factors are outside this experiment. The reported timings include all native preprocessing, repeated internal primality checks, and the work of any second worker still active when the factor pair was found. [Rust driver](solver.rs) · [Native interfaces](solver_native.c)

The stock and retained TIFA factorers use their existing general entry point. TIFA's internal `is_prime_mpz` tests up to one word with its deterministic implementation and larger integers with `mpz_probab_prime_p(n, 24)`. The outer verifier establishes the requested assurance on the final factors. The shared alternatives receive exactly the same native work. The `msiqs1` entry point is pinned mainline msiqs. The `flint1` entry point is FLINT's general `fmpz_factor` with one thread. The `parifactor1` entry point is unmodified PARI `factorint(n,0)` with the single-thread engine and its default internal factor assurance. The explicit `sieve1`, `sieve2` and `long2` calls use the earlier retained TIFA provider. The `switch` policy runs the two-worker race through 112 bits, then the native general policy with a two-worker cap. Dynamic libraries, compilers and flags are pinned by the build manifests. [Native searches and time accounting](../race.md) · [Reference libraries](../parallel_ref.c) · [Build](solver_build.py)

The two race workers may each verify a candidate before either can publish a result. The losing worker must retire before the next input starts. PARI is built as a single-engine library without thread-local computation stacks. A mutex protects its stack for every validation and factorization call, permitting a simultaneous pair of candidate verifications to take place sequentially. For the other policies, thread safety belongs to the invoked verifier. PARI's own number-theoretic operations remain single-threaded. The `replay` mode supplies two hexadecimal factors following the modulus, validates their product and primality through the same code and does no factor search. [PARI adapter](solver_pari.c)

| Validation policy | Result accepted for each factor |
|---|---|
| flint | FLINT's exact primality decision |
| pari | PARI's exact `isprime` decision |
| stockproof | TIFA's exact result, with FLINT on an inconclusive proof |
| candidate | The candidate's exact verifier, including its fallback |
| pari_guard, stock_guard | FLINT strictly below the fixed-base Sorenson–Webster threshold and the named exact verifier above, including equality |
| a4, sqft128, mr128 | The chosen test's proven-prime or probable-prime verdict |
| a4_guard | FLINT strictly below the same threshold and A4 above, including equality |
| a4_exact | A4's proven-prime verdict, or the exact candidate verifier after a probable-prime verdict |

Every A4, SQFT and MR adapter rejects a composite verdict. The runner terminates on negative or unknown verdict codes. The false-accept target in the probabilistic arms describes the individual prime test. The race can submit more than one candidate when branches finish close together. Each raw short timing record identifies its assurance through the process's chosen policy.

To rebuild, pass the frozen native race and reference directories, library prefixes, and a new output directory in this order.

~~~sh
python3 -B solver_build.py "$RACE_NATIVE" "$REFERENCES" "$FLINT" "$PARI_SINGLE" "$GMP" "$MPFR" "$SOLVERS"
PAIRPROOF_REFERENCES="$REFERENCES" PAIRPROOF_LIB="$EXACT_LIB" A4PAIR_LIB="$A4_LIB" STOCKPROOF_LIB="$TIFA_PROOF" "$SOLVERS/runner" flint
~~~

For the race and explicit native policies, set `TIFA_TUNING_DIR` to the trained grid at 96 bits and to an empty directory above 104 bits. The stock/retained general comparison libraries apply the same width rule internally.
