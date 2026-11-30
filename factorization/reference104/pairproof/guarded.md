# Matched exact prefix for the small-factor validation experiment

Every guarded policy uses FLINT's exact decision for each candidate factor x strictly below 3,317,044,064,679,887,385,961,981. At or above this cutoff the chosen prover or probable-prime test decides that factor. The cutoff is the published first simultaneous strong pseudoprime to the first thirteen prime bases. Equality goes to the upper branch. The small-word shortcut, conversion and complete-factoring requests are shared across these guarded policies, so each upper-branch method has access to the same cheap decisions. [Sorenson and Webster](https://doi.org/10.1090/mcom/3134) · [Dispatch and build](guarded_build.py)

The default in this separate executable is `a4_guard`. Its upper branch uses A4. `sqft_guard` and `mr_guard` use SQFT3 and Miller–Rabin from the same arithmetic build as A4. `gmp_mr_guard` runs 64 independently sampled strong MR rounds using GMP's `mpz_powm`. `openssl_guard` runs upstream OpenSSL 3.5.9 `BN_check_prime`. On the upper branch each of these offers a probable-prime decision with the stated 2⁻¹²⁸ per-composite bound for the studied range. `stock_guard` calls the stock TIFA exact proof with its exact fallback. The unchanged raw A4 and exact-candidate policies are also available. The original frozen solver keeps its original raw A4 default. [Factor provider and proofs](solver-notes.md) · [Independent MR controls and source references](reuse.md)

The executable links the same arm64 OpenSSL 3.5.9 static `libcrypto.a` as the wider study, with its stock architecture-specific code enabled. Local C uses `-O3 -fno-vectorize -fno-slp-vectorize`. Local Rust uses a generic CPU target with vectorization disabled. Every worker that actually enters the OpenSSL path owns a separate `BN_CTX` attached to that OS thread, allowing simultaneous validation on a two-worker race without sharing scratch space. Repeated jobs on the same thread reuse the context. [Native adapter](guarded_native.c) · [OpenSSL thread-local state](guarded_context.h) · [Build manifest and digests](guarded-build.json)

The first argument optionally selects the policy. Each input line contains the engine and modulus. Replay additionally takes the candidate factors. The six output fields retain the original solver format. Rebuild from the frozen short and wide-reuse builds or their freshly prepared equivalents.

~~~sh
python3 -B guarded_build.py "$SOLVERS" "$REUSE" "$GUARDED"
PAIRPROOF_REFERENCES="$REFERENCES" A4PAIR_LIB="$A4_LIB" "$GUARDED/runner" a4_guard
~~~
