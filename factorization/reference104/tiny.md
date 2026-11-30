# TinySIQS128 and classical MPQS on balanced semiprimes

On 132 published semiprimes of 72–104 bits, the classical-scored Kleinjung MPQS averaged **319.513 µs** per complete factorization. Jacobsen’s TinySIQS128 averaged **340.770 µs**, or 1.067 times the classical time. Both factoring kernels were rebuilt with clang loop and SLP vectorization disabled. In the 96–104-bit subgroup the ranking reversed, with TinySIQS128 averaging 604.567 µs and classical MPQS 619.622 µs. The 1,584 timed outputs all matched both certified primes. Neither method used the fallback. [Certified inputs](../rust104/replication_inputs.tsv) · [Per-input measurements](no-vector-cases.tsv) · [Pinned TinySIQS128 source and interface](https://github.com/danaj/msiqs/tree/9aae19efead320e4848464997c29c5fea3baaef4/embedded)

| Product bits | Inputs | TinySIQS128, µs | Classical MPQS, µs | Tiny / classical | Inputs faster with Tiny |
|---:|---:|---:|---:|---:|---:|
| 72–79 | 32 | 137.520 | 110.385 | 1.246 | 1 |
| 80–87 | 32 | 224.610 | 182.079 | 1.234 | 0 |
| 88–95 | 32 | 363.407 | 328.452 | 1.106 | 4 |
| 96–104 | 36 | 604.567 | 619.622 | 0.976 | 18 |
| 72–104 | 132 | 340.770 | 319.513 | 1.067 | 23 |

Each cell averages the per-input medians from six runs, giving each input equal weight. Among the 20 inputs of 100–104 bits, TinySIQS128 averaged 689.929 µs and classical MPQS 703.357 µs. Choosing the faster measured median for every input with hindsight would give a factor of 1.040 over classical MPQS on the full panel. The experiment used the previously published Rust MPQS panel and the existing factorization policies. [Previous single-thread and parallel study](../rust104/replication.md)

## Timing and arithmetic

The benchmark ran on an Apple M5 Max using one software thread under normal macOS scheduling. It launched six fresh processes per method in alternating order. Each process received the 132 inputs, reversing and rotating their order across rounds. The per-input clock includes number-specific setup, recovery of both factors, product and word-primality verification, and full FLINT factorization on a miss. TinySIQS128 receives only the modulus, including through its normal primality pretest. Its adapter divides by the returned proper divisor to recover the second factor. Both executables and the driver check the returned factors against the labels outside the per-input clock. The services use the same monotonic Mach wall clock and separately record thread CPU time. [Tiny adapter](tiny_driver.c) · [Classical service](../allrelations104/service_bench.c) · [Alternation and verification](compare.py)

The median elapsed time for a complete 132-input process, including launch, setup, I/O and exit, was 50.612 ms for Tiny and 49.123 ms for classical MPQS. The classical service initializes 16 contexts for eight policies and two widths at startup. Tiny initializes its factoring structures at each call. In four separate process-memory runs, the highest observed resident sets were 4.125 MiB for Tiny and 6.031 MiB for the classical service. [Process timings](no-vector-runs.tsv) · [Resident sets](no-vector-memory.tsv)

Apple clang 21.0.0 compiled both services with `-O3 -DNDEBUG -fno-vectorize -fno-slp-vectorize`. The YAFU build also defined `KMPQS_NO_SIMD` to select its portable source paths. The compiler invocations covered the stock archive (`kmpqs`, `kmpqs1`, `kmpqs3`, `tinyprp`, `limb2`, `ytools`), both classical-scored kernels selected by `--once 1`, both instrumented service kernels, the drivers, and `tinysiqs128.c`. Replaying the logged invocations with `clang -###` confirmed the same `arm64-apple-macosx27.2.0` target and default `apple-m1` CPU for each translation unit, with both LLVM vectorizers disabled. Both binaries record macOS 27.2 as the minimum and SDK version. The M5 Max ran code built for that default CPU. [Build helper](build_no_vector.sh) · [Classical service build](../allrelations104/service.md)

Both processes dynamically linked the same prebuilt GMP 6.3.0, FLINT 3.7.0-dev and macOS system libraries. Compiler controls apply to the locally built C translation units. Library internals retain their own machine-code choices. Both services call FLINT for primality verification even though full FLINT factorization ran zero times. These timings characterize the measured complete services, binary builds and input panel.

## Replication on two fresh seeds

After observing the upper-width reversal, we fixed the builds, subgroup boundaries and a width rule before generating 132 new balanced products. Seeds 107041 and 107053 contributed two inputs each at every width. PARI 2.19.1 proved all 264 distinct prime labels. The 132 new products were disjoint from 3,756 distinct moduli in 24 earlier public manifests. All 1,584 timed outputs again matched both certified labels, with zero fallbacks. Both executable hashes matched before and after the run. The full panel again favored classical MPQS, and the upper-width groups again favored TinySIQS128 on average. [Prior protocol](replication-protocol.md) · [Certified fresh inputs](replication-inputs.tsv) · [Per-input observations](replication-cases.tsv)

| Fresh input range | Inputs | TinySIQS128, µs | Classical MPQS, µs | Tiny / classical | Inputs faster with Tiny |
|---:|---:|---:|---:|---:|---:|
| 72–104 bits | 132 | 335.376 | 319.146 | 1.051 | 25 |
| 96–104 bits | 36 | 608.519 | 624.421 | 0.975 | 16 |
| 100–104 bits | 20 | 690.849 | 721.000 | 0.958 | 10 |

Choosing Tiny at 96 bits and above and classical MPQS below that threshold gives a **modeled 314.809 µs** per fresh input, 1.36% below the fixed classical mean. The corresponding first-panel figures were 315.407 µs and 1.29%. This uses each chosen engine’s complete internal per-input median. A combined service’s dispatch overhead, shared context and cache costs remain unmeasured. In the separate executable runs the median full-process times were 49.514 ms for Tiny and 49.090 ms for classical MPQS. The largest observed resident sets were 4.141 MiB and 6.000 MiB respectively. [Fresh process timings](replication-runs.tsv) · [Fresh resident sets](replication-memory.tsv)

## Earlier comparison

The first run disabled both clang vectorizers in Tiny and used `KMPQS_NO_SIMD` in the classical build. The classical build left clang’s automatic vectorization at its `-O3` defaults. Its original measurements remain available. Tiny averaged 321.572 µs and classical MPQS 283.650 µs, with a Tiny/classical ratio of 1.134 and Tiny ahead on 14 inputs. All 1,584 outputs matched both factors with zero fallbacks. Tiny’s 43,432-byte Mach-O `__TEXT,__text` section was byte-for-byte identical in the two builds, and its elapsed times differed between runs. This limits attribution of changes in absolute time to the compiler settings alone. [Earlier per-input data](tiny-cases.tsv) · [Earlier process timings](tiny-runs.tsv) · [Earlier resident sets](tiny-memory.tsv)

## Reproduction

Use unmodified checkouts of `danaj/msiqs` at `9aae19efead320e4848464997c29c5fea3baaef4` and YAFU at `aa04cda61605377f0bc1ea12c167d45aa9ebe0d0`. From the implementation directory containing `reference104` and `rust104`, set both source paths and the library prefixes. The helper creates a fresh output directory and records every compiler invocation in `compiler.log`. The following deployment target reproduces the measured macOS build. [YAFU source revision](https://github.com/bbuhrow/yafu/tree/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0)

```sh
build=$(mktemp -d)/comparison
CLANG=/usr/bin/clang MACOSX_DEPLOYMENT_TARGET=27.2 sh reference104/build_no_vector.sh \
  "$MSIQS_SRC" "$YAFU_SRC" "$build" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B reference104/compare.py rust104/replication_inputs.tsv \
  "$build/tiny-service" "$build/live/bench" "$build/no-vector" --memory
```

| SHA-256 | Tiny executable | Classical executable |
|---|---|---|
| Both vectorizers disabled | `6bd3f76c3fefd0720b39f1d9536c1967a3fdab81d48c5a69155e4509a616ea5d` | `162ef562d95cc5e66f9fad94e790ccabf55a82c01ba00cfa317f871637bff83e` |
| Earlier build | `ee878c777a596044c24f96046c584546f4aeeac45d609a8d9d9e5ec555be5f73` | `d97457aac6c6e002e638856590f5bc90598367bdbd0fcdf4238d8cfa6bbcf8bb` |

The input manifest SHA-256 was `935eb2db111783c6f9e845e17fb7cf39b05f6df3009991a278c70a5f3d1a7cda` in both runs.

For the fresh replication, the protocol SHA-256 was `08429a1a8fdb4f44a915b00b6ff8879131828f9f786ab87dbb22284baae72cf7` and the second manifest SHA-256 was `97e815a1d33d31a598a565662ba4d9bc2d86e22ac727ee97c131651fb1a564b9`. Supply the path to the PARI shared library to regenerate the labels and check earlier public inputs, or use the published fresh manifest directly with the comparison runner. [Certification and disjointness checks](replication_inputs.py)

```sh
python3 -B reference104/replication_inputs.py "$LIBPARI" > "$build/replication-inputs.tsv"
VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  python3 -B reference104/compare.py "$build/replication-inputs.tsv" \
  "$build/tiny-service" "$build/live/bench" "$build/replication" --memory
```
