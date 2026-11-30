# Expanded scalar library on TIFA 0.5.2

The static package replaces two of the 47 native object files in TIFA 0.5.2. It rebuilds `siqs.c.o` and `siqs_sieve.c.o` with the release's compiler commands and headers. It keeps the other 45 objects byte for byte, including the new Edwards ECM implementation. The four Rust objects implement the scanner, two signed fills and the final candidate-batch policy. They match the earlier expanded package byte for byte. On the measurement host the new archive had SHA-256 `8900f3574ee1562e41cd787dafeb6c9f96b850187f9f9ac370226ea7537b92ed`. A second build in a different output directory produced the same digest. Rebuilding the previous 0.5.1 package also reproduced all 48 historical object files. [Package builder](fast_build.py) · [Matched upstream release build](release052.md)

All 20 native C library tests registered by upstream's `tifa_add_test` passed, including its new Edwards test and its thread, time-limit and SIQS tests. The upstream C++ public-header client compiled, linked and passed. The packaged one-integer CLI verified 132 archived semiprimes, 14 general API cases and five malformed input cases. Both policy-specific services returned the certified primes on all 80 joint-panel inputs, using zero fallbacks in 160 calls. [Native test list](release052-package-tests.tsv) · [CLI cases](fast_check.py) · [Certified products](joint_holdout-inputs.tsv)

The signed-coordinate sieve oracle compared **743,805,990 score bytes** across 252 complete checked inputs, 16,756 positive halves and 16,624 negative halves. All bytes matched the independent coordinate enumeration, and each input returned its certified factors. These results check the baseline package on the new upstream release. Experimental replacement kernels have separate builds and checks. [Per-panel score counts](release052-package-sieve.tsv) · [Oracle](joint_oracle.py)

## Build and check

Run in this directory. Set `build` to the output of the matched release build, `pkg` and `oracle` to fresh output paths, and the library-prefix variables to the same GMP, FLINT and MPFR installations as the stock build. The production archive and example CLI depend on GMP. FLINT and MPFR belong to the benchmark bridge.

```sh
stock="$build/stock052"
python3 -B fast_build.py "$stock" "$pkg" "$gmp" --expanded
python3 -B fast_check.py "$pkg/tifa-fast"
python3 -B upstream_tests.py "$stock" "$pkg/libtifa-fast.a" "$gmp"

for hint in default balanced; do
  python3 -B joint_service.py "$stock" "$build/driver-$hint.c" \
    "$pkg/libtifa-fast.a" "$gmp" "$flint" "$mpfr" "$pkg/service-$hint" || exit
done
python3 -B joint_oracle.py "$stock" "$build/driver-balanced.c" "$pkg" \
  "$gmp" "$flint" "$mpfr" "$oracle" \
  tune-inputs.tsv wide-inputs.tsv joint_holdout-inputs.tsv
```

The balanced service had SHA-256 `5230e9d5d9ef2a98f8770f27bd75a105a6c9f49bcfab042e8d38fc4f847b682c` and the default service `68481564c0d032c4c33d8ae49f9b7b9e8b9cb8fce8360220fadc52a266b2542f`. The release-aware link helper uses the configured source tree to select matching public headers. To test an experimental kernel, use its own build script against this stock tree and package. A directly linked `fill_runs.o` precedes the archive and supplies both signed fill symbols. The smooth-power builder replaces the SIQS object and adds its helper objects to a new, separately named archive. [Link helper](build_variant.py) · [Smooth-power build](smooth_power_build.py)
