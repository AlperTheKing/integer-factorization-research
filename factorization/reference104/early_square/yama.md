# Independent Rust SIQS reference at 198–206 bits

The resident reference takes a positive odd 198–206-bit modulus and a total worker budget of one or two. It runs the direct self-initializing quadratic sieve in Yamaquasi 0.3.0, upstream commit `dd5868b72079cff56db12672eb454fead6c4ef55`. The adapter transfers four 64-bit limbs across the GMP interface. The upstream direct-method entry retains small trial division, perfect-power and probable-prime checks, multiplier selection, native factor base, relations, linear algebra and recursive factor recovery. The runner independently checks the exact product and calls A4 v2 on both factors at the 2⁻¹²⁸ target. The verification harness compares the returned pair with the independent fixture. [Pinned implementation](https://github.com/remyoudompheng/yamaquasi/blob/dd5868b72079cff56db12672eb454fead6c4ef55/src/lib.rs) · [Native SIQS](https://github.com/remyoudompheng/yamaquasi/blob/dd5868b72079cff56db12672eb454fead6c4ef55/src/siqs.rs) · [Rust adapter](yama.rs) · [GMP interface](yama.c)

At cap one, the original sequential SIQS loop runs on the calling thread. At cap two, the entry takes an externally supplied Rayon pool configured with `num_threads(2).use_current_thread()`. The existing parallel iterator distributes independent polynomial families across the caller and one worker. The caller is index zero. The first request creates the pool, and later requests from the same calling thread reuse it. The dedicated benchmark process calls the provider serially. A two-worker request arriving from a second calling thread returns failure. The check avoids silently creating an additional pool. Pool lifetime extends to process exit. [Pool integration](yama_build.py) · [Worker instrumentation](yama_worker.rs)

The Apple AArch64 build selects a generic Rust CPU, disables compiler loop and SLP vectorization, and disables all 211 explicit NEON configuration guards in the pinned `wide` dependency. The C boundary uses the corresponding Clang vectorization flags. GMP supplies integer imports and exports using the system installation shared by the other providers. The benchmark uses the 2,827,312-byte release dylib. The separate audit dylib counts physical polynomial-family calls, concurrent family calls and child starts. It samples the OS-reported process thread count at entry and on each worker’s first four families per modulus. [Build recipe](yama_build.py) · [Release build manifest](yama-build.json) · [Build and release fingerprints](yama_check.json)

| Worker cap | Modulus bits | Families on caller | Families on child | Maximum concurrent families | Sampled peak OS threads |
|---:|---:|---:|---:|---:|---:|
| 1 | 198 | 60 | 0 | 1 | 1 |
| 1 | 206 | 117 | 0 | 1 | 1 |
| 2 | 198 | 30 | 30 | 2 | 2 |
| 2 | 206 | 58 | 58 | 2 | 2 |

All eight release and diagnostic requests on the two disjoint PARI-certified semiprimes returned the expected exact factors. Both A4 checks returned status 2 for every result. Each cap used one resident process for both fixtures. The two-worker audit observed a total of one spawned child, and the second modulus entered with that same two-thread budget. The table reports a particular diagnostic run; parallel scheduling can change family counts. [Reproduction and assertions](yama_check.py) · [Observed factor pairs, worker counts and checksums](yama_check.json) · [Independent fixture generation](native_inputs.py)

From this directory on the comparison machine, run the following commands. The build requires the pinned upstream Git checkout, local Cargo registry, Rust toolchain, Clang and the GMP 6.3.0 installation located by the build script.

```sh
python3 -B yama_build.py
python3 -B yama_check.py
```

The resident runner selects this release by setting `PAIRPROOF_REFERENCES=/private/tmp/qs-early-square-yama` and using `retained1` or `retained2`. The independent confirmation protocol and its full input corpus determine any timing comparison.
