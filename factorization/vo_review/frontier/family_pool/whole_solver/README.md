# Measured parallelism within a single 130-bit request

On eight fixed balanced products, the portable Rust implementation of SIQS took **11.161 ms** with one worker, **7.510 ms** with two and **5.663 ms** with four. Four workers gave a **1.971×** speedup within Yamaquasi. Scalar full VO208 took **2.675 ms** on one worker in the same run and finished ahead of four-worker Yamaquasi on each input. Yamaquasi and VO implement SIQS with different polynomial, arithmetic and relation-handling code. [Full calls](calls.tsv) · [Build digests and aggregates](results.json)

| Solver | Sieve workers per request | Mean of input medians, ms | Speedup vs. one-worker Yamaquasi |
|---|---:|---:|---:|
| Yamaquasi 0.3.0 | 1 | 11.161 | 1.000× |
| Yamaquasi 0.3.0 | 2 | 7.510 | 1.486× |
| Yamaquasi 0.3.0 | 4 | 5.663 | 1.971× |
| Full VO, scalar | 1 | 2.675 | |

Each call passed the product alone, reconstructed the exact factor pair and checked both leaves with A4 v2 at its prime-expected 2⁻¹²⁸ target. All 128 timed calls matched the certified labels and returned A4 status 2 for both factors. The labels were checked outside the timer. The [130-bit input rows](../../../measure/gate_inputs.tsv) are the same eight used in the relation archive. We reused the first input once for warm-up in each arm. Four timed repetitions per arm and input used shuffled input order and a balanced method order in one resident process on an Apple M5 Max. Core frequency, affinity and host-wide idleness were uncontrolled. [Measurement driver](bench.py)

The Yamaquasi entry is its unmodified public `factor(n, Algo::Siqs, &prefs)`. It creates a fresh Rayon thread pool per call when the requested count exceeds one. Its caller coordinates outside that pool. The VO full scalar API retains its preallocated contexts across calls. Both interfaces paid their normal per-request work. Pool creation and teardown are inside the call clock. The benchmark uses generic Rust CPU settings, disables LLVM loop and SLP vectorization and uses the existing portable `wide` dependency build. The [pinned Rust solver](https://github.com/remyoudompheng/yamaquasi/tree/dd5868b72079cff56db12672eb454fead6c4ef55) and [existing VO build](../../../width130/README.md) are separate implementations. The direct measured results here do not time a parallel version of VO.

In a separate untimed pass over the eight inputs, the documented abort callback always returned false and counted distinct thread IDs. On the parallel SIQS path the worker-side callback immediately precedes a polynomial-family call. The count excludes the coordinating caller at settings two and four. All eight inputs showed exactly **two and four distinct participating pool threads**, respectively. The serial pass observed its caller for every input. These are observed participants over the lifetime of each call; instantaneous CPU occupancy was not sampled. Timed calls left the callback unset. [All 24 thread observations](workers.tsv) · [Upstream family loop](https://github.com/remyoudompheng/yamaquasi/blob/dd5868b72079cff56db12672eb454fead6c4ef55/src/siqs.rs)

To reproduce, supply the [existing portable source and dependency preparation](../../../../reference104/rustlib_build.py), pinned upstream checkout and local offline Cargo registry. The example adapter accepts only the eight fixed input words. From this directory run the following commands on the measurement platform.

```sh
python3 -B build.py --portable "$PORTABLE" --upstream "$YAMA" --wide "$WIDE" --cargo "$REGISTRY" --out "$BUILD" > "$RECEIPT"
python3 -B bench.py --yama "$BUILD/fixed_fixture.dylib" --vo "$VO_SCALAR" --a4 "$A4_LIB" --build "$RECEIPT" --out .
```
