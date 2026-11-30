# Complete-factorization reference methods

The resident driver accepts a positive integer, solves for its prime factors and multiplicities, checks every distinct factor through the pinned A4 v2 prime-expected entry point at a per-composite false acceptance target of 2⁻¹²⁸, and multiplies the returned prime powers to reconstruct the original integer. A4 runs inside every timed call, including on small primes and repeated inputs. The vector representing 1 is empty. The power stages adopt the convention 1 = 1¹. [Driver](driver.c) · [A4 build and decision interface](../reference104/pairproof/README.md)

| Method | External power stage | Factorization of the input or recovered base |
|---|---|---|
| `direct` | None | Full FLINT `fmpz_factor` |
| `parifull` | None | Full PARI `factorint(n,0)` |
| `flint` | Repeated `fmpz_is_perfect_power` | Full FLINT |
| `pari` | `Z_isanypower` | Full FLINT |
| `rust0`, `rust1` | Rust `pp_rust`, mode 0 or 1 | Full FLINT |

On multi-limb integers, the pinned FLINT perfect-power routine can return the first prime degree giving an exact root. Reapplying it to each returned root and multiplying exponents therefore compares maximal decompositions. Each root is smaller than its predecessor when the integer exceeds 1. If a terminal base had any remaining power representation, it would have a prime-degree representation and FLINT would continue. For example, the reference returns degree 24 for 1009²⁴, whose base exceeds FLINT’s prime trial table. Stock FLINT’s full factoring already calls `fmpz_is_prime` and tests for powers in its no-trial factorization path. Both its built-in checks and the independent A4 call are charged. [FLINT perfect-power source](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/fmpz/is_perfect_power.c) · [FLINT recursive factoring](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/fmpz_factor/factor_no_trial.c)

PARI's native stage obtains the maximal degree and the root in one call. The source and destination use word conversion with the significance-indexed PARI accessor. The full PARI arm runs its stock `factorint(n,0)` with the default probable-prime policy and automatic private prime additions disabled. Its final factors receive the same independent A4 checks. PARI is a pinned single-engine build. [Adapter](pari_stage.c) · [PARI integer library](https://pari.math.u-bordeaux.fr/dochtml/html-stable/usersch5.html) · [PARI factoring defaults](https://pari.math.u-bordeaux.fr/dochtml/html/GP_defaults.html)

## Measurements

The wall and process CPU clocks begin before hexadecimal parsing. The power subclock includes conversion into the selected stage’s representation and its maximal decomposition. FLINT’s stage leaves a native FLINT base ready for its factorizer. A Rust or PARI stage leaves a GMP base. Conversion to the factoring library is charged to the factor subclock along with native factoring, output allocation, sorting, merging equal factors and lifting base exponents. The A4 subclock encloses every final factor decision. The wall clock also includes exact product reconstruction and intermediate cleanup. Reading the input line, writing or destroying a delivered output vector, program startup, and dynamic loader work before main fall outside per-request latency. In-process initialization and peak resident bytes are reported per block. The complete wall time accommodates the slightly different stage boundaries.

The cap selects one or two FLINT threads. The direct PARI backend and the scalar Rust/PARI power stages run sequentially. A4 also runs sequentially within each request across all methods. Library-internal work uses the native GMP, FLINT and PARI builds listed in the manifest. A separate replay passed all 185 inputs in each panel to each method under each limit. With two workers each FLINT-backed method submitted 326 tasks on the first panel and 379 on the second. The single-worker calls and both full PARI runs submitted zero. The macOS probe identifies the pthread notification issued by FLINT's `thread_pool_wake` and counts dispatches across the process. Its positive control issued and observed exactly one task, and all 24 replay blocks resolved the calling symbols on every notification. These are counts of submitted tasks. The uninstrumented formal clocks measure elapsed and CPU time. [Build flags and hashes](driver_build.json) · [Worker dispatch counts](pool_check.json) · [Replay and positive control](pool_check.py)

A separate end-to-end check ran all six methods under both limits on inputs including 1, repeated inputs, mixed multiplicities, prime powers and powers of composite bases. All 192 returned vectors and 276 reported A4 decisions matched the constructed labels. Separate injected composite and failure verdicts caused rejection before output in all 12 cases. All 24 malformed or nonpositive inputs were rejected. [Test cases](driver_check.py) · [Correctness results](driver_check.json)

## Using the driver

On the comparison host, `python3 -B driver_build.py` builds the native executable. Its positional arguments are the method, worker cap, Rust shared object and A4 shared object. The Rust shared object is loaded only by a Rust method. The sources and paths to rebuild the pinned A4 binary are in the paired-factorization study. [Rust build script](rust_build.py) · [A4 build script](../reference104/pairproof/a4_build.py)

~~~sh
python3 -B driver_build.py
printf '40\n' | /private/tmp/factor-power/driver pari 1 /private/tmp/power-decomposition/libpp_rust.dylib /private/tmp/pairproof-a4-01/liba4pair.dylib
~~~

A setup record gives nanoseconds and the initial high-water RSS in bytes. Each tab-separated result line then gives the tag `row`, elapsed and process CPU nanoseconds, power/factor/A4 nanoseconds, the external power degree, the A4 call count, and a sorted vector of hexadecimal primes with decimal exponents. The final record gives high-water RSS in bytes. The example returns `2^6`. The direct references report external degree 1 and power-stage duration zero for every input.

## Using the maximal degree to select the factorizer

A follow-up applies a small patch to a separate build of the frozen driver. For each input the four hybrid methods compute its maximal degree. A degree of one sends the original input to full PARI. A larger degree sends the primitive base to full FLINT, then scales each factor multiplicity by the degree. The two complete native references retain the same control flow as in the initial driver. Every hybrid initializes PARI, loads its own stage as applicable and sets the FLINT worker cap. This setup is accounted for in the per-process statistics even when an individual input uses just one backend. [Patch](hybrid.patch) · [Separate build and input fingerprints](hybrid_build.json)

The method names are `hrust` for Rust's screened approach, `hgmp` for its GMP-predicate baseline, `hpari` for PARI’s maximal-degree stage and `hflint` for recursive FLINT. `python3 -B hybrid_build.py` writes `/private/tmp/factor-power-hybrid/driver`, accepting the same argument and input formats. An untimed diagnostic inserts observers on the two external full-factorization calls. It checks the exact operand supplied to each library, the type of library called, the number of A4 decisions, and the reconstructed factor vector on both caps. Across 120 requests every check passed, including 180 A4 calls. Each hybrid made ten FLINT and ten PARI calls over the two worker caps. The direct references each made twenty calls to their own full backend. [Diagnostic source](hybrid_check.py) · [Observed calls](hybrid_check.json)
