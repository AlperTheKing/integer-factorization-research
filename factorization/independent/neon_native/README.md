# Scalar C hot loops for Neon's odd-B SIQS

On 33 archived balanced semiprimes at 72–104 bits, moving the sieve and candidate verification from CPython to C reduced the paired median elapsed time by a factor of **8.78**. The established native classical MPQS implementation finished **19.66 times faster** than the hybrid on the paired median. The ordering held on each of the 33 inputs. All 297 timed calls returned both certified prime factors through their first method.

| Input width | Cases | Frozen Python, ms | Hybrid, ms | Classical, ms | Python / hybrid, paired median | Hybrid / classical, paired median |
|---|---:|---:|---:|---:|---:|---:|
| 72–82 | 11 | 19.293 | 2.663 | 0.125 | 6.93 | 21.78 |
| 83–93 | 11 | 44.445 | 4.645 | 0.236 | 8.78 | 20.64 |
| 94–104 | 11 | 96.338 | 8.613 | 0.439 | 11.55 | 16.18 |
| 72–104 | 33 | 44.445 | 4.645 | 0.236 | 8.78 | 19.66 |

Each time column is the median across inputs of medians from three rotations. Ratios are computed within input, then summarized. The ratios of summed per-input medians over the full range are 10.11 for Python/hybrid and 17.91 for hybrid/classical. The experiment used a single thread on Darwin arm64, CPython 3.15.2 and Apple clang 21.0.0 with -O3. Input-specific preparation, allocations, factor extraction, FLINT primality verification and a fallback on any miss are inside the timer. Module loading and the reusable classical context are outside. The native loops use scalar integer operations in C and have no architecture intrinsics. The results compare these implementations. A fully native implementation of Neon's remaining Python work would require its own measurement.

## What was translated

The build script checks the frozen source digest and copies it into the specified build directory. A generated module delegates the periodic byte presieve, ordinary sieve, threshold scan and exact candidate trial division to the CPython extension. It uses signed 128-bit polynomial values and unsigned 128-bit residuals, narrowing to unsigned 64-bit division when possible. It emits the original ascending offsets and ordered factor indices and multiplicities. The original Python code supplies all multipliers, factor bases, modular roots and Gray updates, A/B/C choices, valley thresholds, budgets, partial pairing, matrix rows, elimination and final GCDs. It also assembles parity masks from the C output. The C call materializes one chunk's candidate list before its Python consumer processes the rows. On a direct-divisor exit the extension may therefore have computed additional candidates in the same chunk. The factor selection order remains identical.

Each polynomial family gets a freshly allocated C context. For widths outside 72–104 the wrapper calls the frozen implementation directly. For an unexpectedly large factor base or coefficients exceeding the stated native limits it restarts the unchanged frozen splitter and charges its complete cost. The native path handled every traced public input. Source validation here is finite and empirical.

## Differential validation

All 132 independently generated composites archived in window104-bench-inputs.tsv returned the exact same divisor from the original and generated production modules. On one public case at every width 72–104, two separately instrumented modules produced identical ordered event digests for all 33 factor bases, 172 polynomial/root-table states, 8,126,464 sieve bytes, 5,504 thresholds, 70,601 admitted rows with multiplicities and parity masks, and 33 elimination inputs including all paired relations and remaining partials. These checks include exact equality of the selected divisor, not just divisibility. The compiled and Python implementations share the frozen high-level decisions and differential testing checks agreement with that source.

## Reproduction

From the repository root, using a CPython with matching C headers and clang or GCC supporting 128-bit integers, run the commands below. The timing reference is the same native library built by independent/compare_build.sh from the project's pinned MPQS objects. Replace its path below as appropriate. The output TSV paths must be fresh.

```sh
python3 -B factorization/independent/neon_native/build.py /tmp/asal-neon-public
python3 -B factorization/independent/neon_native/public.py /tmp/asal-neon-public audit /tmp/asal-neon-public/audit.tsv
python3 -B factorization/independent/neon_native/public.py /tmp/asal-neon-public time /tmp/asal-neon-public/times.tsv --reference /tmp/asal-independent-reference.dylib
python3 -B factorization/independent/neon_native/public.py /tmp/asal-neon-public summarize /tmp/asal-neon-public/times.tsv
```

The public panel SHA-256 is 7526b3f520b69d4f96f8801b2a3665ec1cc69a23fc21d06c12058fc4133cf741. Environment-specific generated candidate.py, extension and classical reference hashes in this run were 036e12cbd7528e2cf9930ed72454802a6d60c5b6d7749b2a35c294315bc0ec27, d07cc49da7f156f82f9d34bb280deb08ebc4069af12f8180b2b63fca23f42754 and d2c6ffea5c60e444f318f9eeba5f0d9161cf1cdef22eac70541aca75e0a4720b. See PROTOCOL.md for the fixed input choice and measurement order, public-audit.tsv for event counts and digests, and public-times.tsv for every timed observation.
