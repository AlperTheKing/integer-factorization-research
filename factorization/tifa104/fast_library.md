# Build and use the single-thread SIQS changes

Use `--expanded` to package the direct-root and wider-factor-base changes with the three earlier kernels. This produces the factoring code used in the final single-thread and batch measurements. Run from the directory containing the experiments. Each build takes an unused output directory. [Final measurements](joint_holdout.md) · [Batch throughput](wide_batch.md) · [Archive verification and CLI tests](joint_check.md)

~~~sh
python3 -B tifa104/fast_build.py "$TIFA_BUILD" "$EXPANDED_BUILD" "$GMP" --expanded
"$EXPANDED_BUILD/tifa-fast" --balanced 0xbab5857ccce7a103bd
~~~

The precomputation stores one 32-bit hit count per factor-base prime, at most 4 KiB per eligible-size sieve context. The two original root arrays remain allocated. For a negative sieve index representing \(x=-1-i\), the residue \(r\bmod p\) becomes \(p-1-r\). Reading that value during marking removes two root-copy passes between successive half intervals. Other sieve geometries retain the upstream path. A diagnostic compared every active byte with a separate loop over signed integer coordinates on 252 inputs, including both narrow and wider panels. [Exact score-byte counts](joint-oracle.tsv) · [Oracle and source check](joint_oracle.py)

## Reproducing the earlier build

The build produces **libtifa-fast.a**, a static library with TIFA 0.5.1's existing public API, and **tifa-fast**, a small command-line example. It packages the same scalar Rust scan, single-chunk fill and adaptive tail objects used in the second independent comparison. On that panel the same-setting speed ratios were 1.076× with default options and 1.111× with the balanced-input hint. [Matched results](tail_holdout.md)

Start with a pinned TIFA 0.5.1 generic scalar build containing its static archive and CMake compilation database. The scalar control instructions produce this layout inside the directory named by TIFA_BUILD. Supply the same GMP installation to the package build. From the directory containing the experiments, select an unused output directory and run the following. [Stock build instructions](../hasse104/tifa.md) · [Library build script](fast_build.py)

~~~sh
python3 -B tifa104/fast_build.py "$TIFA_BUILD" "$FAST_BUILD" "$GMP"
"$FAST_BUILD/tifa-fast" 1234567890
"$FAST_BUILD/tifa-fast" --balanced 0x1f269db
python3 -B tifa104/fast_check.py "$FAST_BUILD/tifa-fast"
~~~

Supply one integer of at least two in decimal or 0x-prefixed hexadecimal. Each output line contains a base-10 prime factor and its multiplicity separated by a tab. The default uses one TIFA worker with the general hint. Choose the balanced hint when input provenance supports it. The example validates the factor product exactly and checks the factors using GMP's primality test with 32 repetitions. It returns nonzero on incomplete results and malformed inputs. [Example C client](fast_cli.c)

To run the measured machine-specific SIQS settings, use a fresh directory and install the deposited table there under the name TIFA looks up. The table was trained on one Apple M5 Max at widths 72 through 104. The same directory works with the stock and modified builds. [Tuning, measurement and training instructions](tune.md)

~~~sh
mkdir "$TUNING_DIR"
cp tifa104/tune-grid.tuning "$TUNING_DIR/siqs.tuning"
TIFA_TUNING_DIR="$TUNING_DIR" "$FAST_BUILD/tifa-fast" --balanced 0xbab5857ccce7a103bd
~~~

C consumers include TIFA's normal public headers from the matching source/build and call its standard factorization API. Substitute libtifa-fast.a at the link step and link GMP, pthreads and the platform math library as needed. The production build only requires the matching TIFA stock archive, C compiler, Rust compiler, Python, archiver, ranlib and GMP. The packaged TIFA sources carry their upstream LGPL-2.1-or-later notices. Rebuild the native archive for each target and use the matching TIFA configuration and GMP library.

The measured and tested target was 64-bit arm64 macOS with 64-bit GMP limbs. The Rust interfaces use fixed-width integer types and native pointers. A compile-time assertion checks the C sieve object's alignment for the appended counts. The scanner uses unaligned word reads and explicitly handles byte order. These properties do not establish that an untested target has the same performance or ABI. All packaged changes build for the host's generic Rust CPU with both compiler vectorizers disabled. The stock dependencies retain their own build configuration.

For packaging, the script checks the source digests of both patched TIFA units and the scalar flags of the stock objects. It verifies the old archive contains each replaced unit once, the three new members are unique, and all five archived byte strings equal their compiled objects. On the measurement host both C units and all three Rust objects matched the corresponding timed objects byte for byte. The normal example passed 132 unlabeled panel inputs, 14 additional public-API controls and five invalid inputs. Controls include primes, repeated and multiple factors, and 120- and 150-bit semiprimes with both hints. [Repeatable API checks](fast_check.py)
