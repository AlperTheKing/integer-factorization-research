# Exact scalar square-root table for the SIQS factor base

The table gave **no aggregate speedup** in the eight-round development comparison. Stock TIFA averaged 247.488 µs per input and the table variant 248.767 µs, using the arithmetic mean of each input's eight-call median. The stock/candidate ratio was 0.99486. The width-stratified bootstrap interval was 0.98961–0.99996. The variant won on 71 of 132 individual inputs. The ratios for 96–104 and 100–104 bits were 0.99274 and 0.98942. All 2,112 measured outputs matched the certified pairs with zero FLINT fallbacks. No new holdout was used. [Development measurements](roots-dev-cases.tsv) · [Per-process records](roots-dev-runs.tsv)

The diagnostic pass replaced 6,353 of 22,010 native factor-base root attempts (28.86%) and returned all 132 certified pairs. For whole-process bounds, medians including startup, input and output were 39.762 ms for stock and 39.594 ms for the variant. The first variant process took 104.759 ms and is included in the raw record. All eight variant process walls averaged 47.847 ms, reflecting that first launch. The measurements are specific to these binaries and this host.

For every odd prime through 509 inclusive, store one 16-bit entry for each residue. The table contains the root orientation returned by TIFA 0.5.1, a sentinel for a nonresidue, or zero. The stock factor-base builder handles zero separately, including its reduced logarithmic weight. Keeping the original root orientation preserves the input used to construct the SIQS polynomials. Primes above 509 and the extended factor-base loop keep the stock arithmetic. The cutoff was fixed before timing.

The [Rust generator](roots_generate.rs) calls the pinned upstream functions only at build time. For each of the 96 primes it enumerates squares independently to identify every residue. It checks all 22,450 nonzero inputs against the general upstream function, checks the 11,225 nonzero quadratic residues against the known-residue function as well and verifies each returned square. The bound is small enough to store the original root itself. The 22,546 entries occupy 45,092 bytes, plus 192 bytes for offsets. The resulting 45,284 bytes of read-only data require no process-local construction. Executable loading and page faults can still cost time. The initial macOS binary grew from 988,528 to 1,038,208 bytes, including linker layout and signing.

The [Rust lookup](roots.rs) is compiled for a generic target with compiler loop and SLP vectorization disabled. The build copies and recompiles the stock SIQS translation unit with its original release flags, and links it ahead of the unchanged upstream archive. The timed executable contains no instrumentation. A separate diagnostic binary prints the number of root lookups replaced and the number of native root attempts retained, including the extended-prime loop. It counts neither zero residues nor candidates the upstream Legendre filter already rejected.

Start with the pinned stock build from the [scalar control](../hasse104/tifa.md). From the experiment directory, supply an unused build directory. The second command runs the instrumented binary for correctness and coverage only.

~~~sh
python3 -B tifa104/roots_build.py "$TIFA_BUILD" "$ROOTS_BUILD" "$GMP" "$FLINT" "$MPFR"
"$ROOTS_BUILD/tifa-service-counts" < reference104/replication-inputs.tsv
~~~
