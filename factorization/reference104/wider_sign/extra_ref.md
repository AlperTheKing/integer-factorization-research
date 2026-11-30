# Independent Rust SIQS and automatic factoring reference

Yamaquasi 0.3.0 provides an independent Rust implementation of the self-initializing quadratic sieve. We use the public upstream revision `dd5868b72079cff56db12672eb454fead6c4ef55`. The direct reference calls `factor(n, Algo::Siqs, &prefs)`. A second provider calls `factor(n, Algo::Auto, &prefs)`, which includes upstream trial division, heuristics for small factors and SIQS. Both return a pair through the ordinary GMP interface to the common A4-enabled Rust runner. No factors or sign labels are supplied to either provider. [Upstream factoring API](https://github.com/remyoudompheng/yamaquasi/blob/dd5868b72079cff56db12672eb454fead6c4ef55/src/lib.rs) · [Upstream sieve](https://github.com/remyoudompheng/yamaquasi/blob/dd5868b72079cff56db12672eb454fead6c4ef55/src/siqs.rs) · [GMP bridge](extra_ref.c) · [Rust adapter](extra_ref.rs)

The native boundary exports GMP input into three little-endian 64-bit limbs, moves those limbs into Yamaquasi's 1,024-bit input, and returns the two GMP factors. Returning two distinct factors with the exact product is required by the provider. The common verifier checks the product and calls A4 on both values. All six independent smoke fixtures passed both providers, including a 192-bit modulus with a 152-bit factor. [Smoke calls and full-width factors](extra_ref_checks.tsv) · [Runner check](extra_ref_check.py)

The experiment uses one worker inside each Yamaquasi provider, including when given a total cap of two. Setting the upstream preference to one makes SIQS take the sequential loop, with no Rayon worker pool. With higher upstream worker counts the factor function creates its own pool in addition to its caller. Both references here should be labeled single-worker. The build selects a generic Rust CPU, disables LLVM loop and SLP vectorization and uses the same portable AArch64 dependency configuration as the earlier independent reference. It suppresses the `wide` crate's explicit NEON guards. The local source archive and dependency cache suffice for the complete build. The shared library size on the measured host was 2,818,064 bytes per reference. Resident and working memory during factorization depend on the inputs and process baseline. [Earlier portable reference build](../rustlib_build.py) · [Current build](extra_ref_build.py)

~~~sh
python3 -B extra_ref_build.py /tmp/qs-widersign-extra
python3 -B extra_ref_check.py /tmp/qs-widersign-extra /tmp/qs-widersign-runner/runner /tmp/extra-checks.tsv
~~~

The main output directory holds the direct SIQS provider as `retained.dylib`. Its `auto` subdirectory holds the corresponding Auto provider. The build manifest records the upstream revision, dependency hashes, compiler options, library hashes and link commands.
