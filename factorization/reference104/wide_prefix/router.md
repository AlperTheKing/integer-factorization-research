# Resident Rust dispatcher

Each provider receives one positive odd GMP integer from 132 through 192 bits, two initialized, distinct GMP results, and a worker cap of one or two. The Rust policy reads the bit width and selects a signed SIQS backend. It preserves the full integer through every call. Through 168 bits it uses the signed quarter-moment TIFA release. From 169 bits it uses the Rust-scored quarter-moment mainline msiqs release. Both providers respect the supplied worker cap. The driver accepts distinct prime pairs and checks their exact product and both A4 v2 verdicts before stopping the clock.

| Build | Prefix |
|---|---|
| `none` | Direct call to the width-selected sieve |
| `pm1` | TIFA general prechecks, trial factors and native p−1 |
| `one` | Same prelude, followed by at most one admitted native ECM curve |
| `full` | Complete bounded native TIFA prelude |
| `cado_fixed` | Fixed CADO p−1, p+1 and four ECM curves |
| `cado` | Same CADO schedule, with the predeclared quadratic-character rule for the p+1 seed |

On a prefix hit the provider returns its split directly to the common verifier. On a miss the provider clears both output slots and calls the width-selected fallback with the original modulus and cap. Prefix errors propagate as a failed request. The Rust code spawns zero threads. It loads both fallback DSOs and the arm's selected prefix when the service mounts. Direct controls have no prefix dependency. Solving and prelude dispatch are synchronous. CADO's reusable plans initialize according to its own DSO implementation.

Build, check, then stream one hexadecimal input per line to the resident driver.

```sh
python3 router_build.py
python3 router_check.py
PAIRPROOF_REFERENCES=/private/tmp/qs-wide-hybrid/one /private/tmp/qs-widersign-runner/runner retained1 < inputs.hex
```

Replace `one` with any build in the table and `retained1` with `retained2` for two workers. `WIDE_HYBRID_TIFA`, `WIDE_HYBRID_MAIN`, `WIDE_HYBRID_PREFIX` and `WIDE_HYBRID_CADO` override the DSO paths embedded at build time. `A4PAIR_LIB` selects the verifier in the outer driver. The distributed build was compiled on macOS and measures the portable scalar Rust policy with the pinned native dependencies. The build file records the actual compiler, flags and dependency hashes.

The check file contains 60 functional cases. For each of the six arms and both worker caps a forwarder records the modulus, worker cap, prefix budget, actual prefix result, selected complete solver and both A4 calls. Each prefix arm found the deliberately small factor and missed on the balanced 144-bit fixture. All real solver outputs passed the exact product check and both A4 decisions. Injected prefix misses at 168 and 169 bits confirmed the backend boundary on all six arms. A separate balanced 192-bit fixture exercised the real Rust-scored sieve at each cap. Ten negative cases covered provider failures, invalid products, equal factors and composite factors from either stage. The check verifies the codes and order before producing `router-check.json` and omits durations. See `router-build.json` for hashes of the six release mounts.
