# CADO small-cofactor reference

This adapter calls the unmodified CADO-NFS cofactorizer at commit `692ecb7e62f0f3bdab88ee44cc60b8ded0ea1a1b`. It accepts odd synthetic composites of 72 through 128 bits and returns a proper divisor when the selected stage splits the input. The caller handles misses and validates the completed factorization.

| Stage | Upstream method | Parameter | B1 | B2 |
|---|---|---:|---:|---:|
| `p1` | Pollard p−1 | | 315 | 2205 |
| `pplus27` | Williams p+1 | 2/7 | 525 | 3255 |
| `pplus65` | Williams p+1 | 6/5 | 525 | 3255 |
| `ecm12a` | MONTYTWED12 | 2 | 105 | 3255 |
| `ecm12b` | MONTYTWED12 | 1 | 315 | 5355 |
| `ecm16` | MONTY16 | 1 | 105 | 3255 |
| `ecmsigma` | BRENT12 | 19 | 105 | 3255 |

`default` calls the upstream one-sided `facul` entry point. The declared factor-base bound is zero, so the cofactorizer performs its own internal primality checks. Both the admissible input length and the admissible prime-factor length are 128 bits. With the curve budget set to automatic, upstream selects its 100-additional-curve policy for this two-large-prime regime. Its 103 methods comprise p−1, p+1 and 101 ECM curves. A miss has no implication for primality. CADO's strategy for relation collection after sieving can use different bounds. The harness must charge the same completion fallback to methods that miss and run the project’s chosen final factor check on every result. [Upstream constructor, budget and default chain](https://github.com/cado-nfs/cado-nfs/blob/692ecb7e62f0f3bdab88ee44cc60b8ded0ea1a1b/sieve/ecm/facul_strategies.cpp) · [One-sided driver](https://github.com/cado-nfs/cado-nfs/blob/692ecb7e62f0f3bdab88ee44cc60b8ded0ea1a1b/sieve/ecm/facul.cpp)

Each individual trial calls upstream’s `facul_doit_onefm` with the same bounds. The two named twist-Edwards curves reproduce the opening ECM pair from the upstream chain. Brent–Suyama sigma 11 is isomorphic over the rationals to its second curve, so the separate Brent probe uses sigma 19. Arithmetic dispatch is unchanged. In this input range CADO uses its 96-bit and 126-bit Montgomery layers, then the GMP layer above 126 bits. [Method dispatch and internal factor checks](https://github.com/cado-nfs/cado-nfs/blob/692ecb7e62f0f3bdab88ee44cc60b8ded0ea1a1b/sieve/ecm/facul_doit.cpp) · [Width selection](https://github.com/cado-nfs/cado-nfs/blob/692ecb7e62f0f3bdab88ee44cc60b8ded0ea1a1b/sieve/ecm/modset.cpp)

## Build and call

Use Clang with C++20, CMake, GMP and a Python interpreter with sqlite3, Flask and Requests. On the measured macOS environment CMake 3.31.6 accepted Flask 3.1.2 and Requests 2.32.5. The script disables OpenMP and compiler loop/SLP vectorization for the CADO build. It uses the installed GMP library. Its assembly optimizations depend on the local GMP build.

```sh
CC=clang CXX=clang++ CMAKE=cmake FACUL_PYTHON=/path/to/venv/bin/python3 \
    sh facul_build.sh /private/tmp/cofactor-facul-01
python3 facul_smoke.py /private/tmp/cofactor-facul-01/libfaculbench.dylib
```

The C ABI uses high/low native `uint64_t` values for 128-bit integers. Call `facul_prepare()` once per process to construct the plans outside per-input timings. Zero means initialization succeeded. For a sequence on the same input, charge `facul_open(hi, lo)`, each `facul_apply(ctx, stage, &fhi, &flo)` and `facul_close(ctx)` to the sequence. Individual methods share a normalized modulus. The upstream default builds its own modulus once. The convenience function `facul_stage(stage, hi, lo, &fhi, &flo)` includes open and close in its call. Stage results 1, 0 and −1 mean verified proper divisor, exhausted stage and error respectively. A returned divisor can be composite.
