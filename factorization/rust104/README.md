# Scalar and parallel factorization in Rust

On 132 additional inputs generated after the scalar implementation was frozen, increasing the batch pool from one to 18 workers improved throughput 10.14×. For a single number, six workers reduced the mean from 1,677.63 to 896.96 µs. The separate scalar C MPQS control took 289.50 µs compared with 1,695.65 µs for Rust in the scalar phase. In an identical external process layout at 18 workers, C produced 29,945 verified factorizations/s and Rust produced 5,821. [Post-freeze replication](replication.md) · [Equal worker counts for both implementations](worker_control.md)

A dependency-free Rust multiple-polynomial quadratic sieve (MPQS) split all 132 balanced 72–104-bit semiprimes. Its mean single-thread time was **1,553.1 µs**. The fastest one-number configuration averaged **827.7 µs** with six threads sieving successive polynomials, a **1.89×** improvement over the 1,560.4 µs scalar control in the same comparison. The established C MPQS on these same 132 inputs averaged **281.7 µs on one thread**. On this machine even the six-thread Rust implementation took about 2.94 times the single-thread C time per input. These are implementation-level measurements. [Rust timings](summary.tsv) · [Separate C measurements](external_control.tsv) · [Rust sieve implementation](reference.md)

On 18 physical cores, a batch of the same 132 inputs took **20.29 ms** with direct Rust MPQS, down from **205.33 ms** in the single-worker batch. This gives **10.12×** the throughput and 56.2% parallel efficiency. Individual speedups across the three matched repeats were 9.69×–10.40×. This gain applies to simultaneous independent requests. [Batch times including pool startup, work distribution and joins](batch-runs.tsv)

## One thread

A prefix attempts elliptic-curve factorization and then pays for the same complete Rust MPQS on every miss. The residue rule tries the base point first. At `B1=128`, both the base-only and residue rules split the same 83-bit input on their first point. All six prefix policies were slower than direct MPQS in the mean on this public panel. For the prespecified 20 inputs at 100–104 bits, direct scalar MPQS averaged 3,675.9 µs. [All 2,772 scalar results with certified factors](scalar-cases.tsv) · [Curve, twist and residue construction](../twist104/README.md)

| Scalar service | Mean µs per input | Inputs split before MPQS |
|---|---:|---:|
| Direct MPQS | 1,553.1 | — |
| Base point, B1=64 / 128 | 1,593.4 / 1,571.0 | 0 / 1 |
| Residue-selected pair, B1=64 / 128 | 1,593.1 / 1,582.1 | 0 / 1 |
| Suyama σ=11, B1=64 / 128 | 1,568.1 / 1,573.6 | 0 / 0 |

## Core count and workload

Batch times use the median of three independently started processes. Each factorization creates its own input-dependent sieve state. The batch column uses a bounded worker pool and covers all 132 inputs. The single-input column averages per-input median times for a single request with one shared relation collector. Both columns include setup, worker lifetime and output arithmetic checks. Cores are macOS-scheduled on an Apple M5 Max with 6 performance-level-0 and 12 performance-level-1 cores (18 physical, 18 logical). [Process CPU, RSS and repeated run times](one-n-runs.tsv) · [Verification of actual parallel sieve work](reference_work.tsv)

| Total workers | Direct batch ms | Throughput vs 1 worker | Direct single-input µs | Single-input speedup |
|---:|---:|---:|---:|---:|
| 1 | 205.33 | 1.00× | 1,560.4 | 1.00× |
| 2 | 126.95 | 1.62× | 1,596.6 | 0.98× |
| 4 | 65.02 | 3.16× | 1,007.3 | 1.55× |
| 6 | 40.32 | 5.09× | 827.7 | 1.89× |
| 8 | 34.52 | 5.95× | 956.9 | 1.63× |
| 18 | 20.29 | 10.12× | 863.1 | 1.81× |

Direct MPQS consumed exactly 17,239 polynomials at all six thread counts on this panel and returned the same proper divisor at every count on every input. At 18 threads it scheduled 18,342 polynomials, including work completed after an earlier polynomial supplied a factor. On the 100–104-bit inputs, one request averaged 3,683.3 µs at one thread, 1,876.4 µs at six, and 1,741.4 µs at eighteen. In the separate batch comparison of all input sizes, increasing workers from 1 to 18 raised median process CPU for the 132 inputs from 207.0 to 314.9 ms and median peak process RSS from 3,760 to 10,816 KiB. [Per-width and per-seed results](summary.tsv) · [Counters and implementation details](reference.md)

A second within-number experiment used four independent fixed starts. Both comparison arms always attempted the same four, selected the first successful result in the same order, joined every scheduled worker and invoked scalar MPQS once on a miss. Each arm split two of the 132 products before the sieve. Four starts in sequence averaged 1,618.4 µs, versus 1,625.5 µs in four newly created threads per request. The per-input sieve parallelism is what reduced latency here. [5,544 within-number results](one-n-cases.tsv)

## Verification and scope

Three repetitions of three separately timed phases yielded **24,948** complete factorizations. Every returned pair matched independently PARI-certified labels. Each factor was checked with deterministic 64-bit Miller–Rabin and the product checked inside the timed call. Brent and the final exhaustive backup were called zero times. Constructor and sieve parameters were adjusted during early correctness testing on these 132 inputs. They form a public development panel. A disjoint 66-input correctness check verified the final reference at all six thread counts. A separate post-freeze performance replication on 132 fresh products found 1,695.6 µs for direct Rust, 1,721.7 µs for residue-128 and 289.5 µs for the external single-thread C reference. The direct Rust 18-worker batch throughput ratio was 10.14× and direct single-input latency was 897.0 µs with six threads. [Primary protocol](PROTOCOL.md) · [Primary inputs](inputs.tsv) · [Replication measurements](replication_summary.tsv) · [Paired replication comparison](replication_paired.tsv)

The Rust kernel uses scalar integer arithmetic and no crates outside the standard library. The project was compiled with Rust 1.100.1, `target-cpu=generic`, both LLVM vectorization passes disabled and one codegen unit. The macOS benchmark executable links only `libSystem`. CPU and RSS are whole-process figures from `wait4`, whereas native latency uses monotonic `Instant` and excludes text I/O. Three repeated whole-batch times are reported with observed repeat ranges. For per-input latency, `summary.tsv` gives 95% pointwise bootstrap intervals for ratios of mean paired per-input median times, with 999 resamples of inputs. [Benchmark driver](bench.py) · [Summary and validation](report.py)

## Run on one number

The decimal `split` command accepts a semiprime below 2¹⁰⁴ with two prime factors that fit in 64 bits and prints them in ascending order. It runs the bounded MPQS on 1–32 workers, verifies the product and checks both factors with A4 v2 in prime-first mode at the 2⁻¹²⁸ target. A probable-prime verdict triggers a deterministic word-size primality test. A failed check or an exhausted search returns an error. The timing tables above use the original word-size validator. The newer resident comparison checks each factor through the A4 library. [Resident comparison](../reference104/cofactor_strategy/engine.md)

For in-process A4 checks on macOS or Linux, build the pinned bridge and set `A4PAIR_LIB` when running Cargo. The build records the library's directory in the executable's runtime search path. Keep the library there when running the command. Set `PRIMALITY_CHECKOUT` to the pinned source checkout and `GMP_PREFIX` to your GMP installation. Run both examples from this Rust project directory. [Pinned A4 release](https://github.com/AlperTheKing/fast-primality/tree/c2f7a3f89502dad6950535a50326cb00618bf7d9/speedup/anchor4/v2) · [Bridge build and source hashes](../reference104/pairproof/a4_build.py)

```sh
export A4_BUILD=/tmp/asal-a4pair
python3 ../reference104/pairproof/a4_build.py "$PRIMALITY_CHECKOUT" "$GMP_PREFIX" "$A4_BUILD"
case "$(uname -s)" in
  Darwin) export A4PAIR_LIB="$A4_BUILD/liba4pair.dylib" ;;
  Linux)  export A4PAIR_LIB="$A4_BUILD/liba4pair.so" ;;
esac
export CARGO_TARGET_DIR=/tmp/asal-rust104-native
export RUSTFLAGS='-C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp'
cargo build --release --locked --offline
"$CARGO_TARGET_DIR/release/factor104" split 3215464890731209977989 6
# 55686534509 57742233721
```

When `A4PAIR_LIB` is unset during the Cargo build, Rust uses only its standard library. The decimal command launches the released A4 executable once with both factors. At run time it reads `A4V2_BIN` or looks up `a4v2` on the command search path. This mode also reports an error when the executable is missing.

```sh
unset A4PAIR_LIB
make -C "$PRIMALITY_CHECKOUT/speedup/anchor4/v2" GMP_PREFIX="$GMP_PREFIX" target/a4v2
export A4V2_BIN="$PRIMALITY_CHECKOUT/speedup/anchor4/v2/target/a4v2"
export CARGO_TARGET_DIR=/tmp/asal-rust104-release
export RUSTFLAGS='-C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp'
cargo build --release --locked --offline
"$CARGO_TARGET_DIR/release/factor104" split 3215464890731209977989 6
# 55686534509 57742233721
```

## Reproduce the measurements

Run from this directory. Export `PARI_LIBRARY` pointing to the PARI shared library to regenerate the public labels. Its SHA-256 is `b7f09325ae236a5990d80906f5343e10dd2c4bc265c896a3528e1e6e1f9bbde1` for the generated TSV. The primary timing binary SHA-256 was `baeb9ce207817424338ab9b55331e85a8f7a8840a1ebb56783851ded24b52e7d`. The normal decimal command was added after clocks and calls the same frozen factoring kernels. On macOS, all 528 ordinary command invocations returned the certified pair. Each A4 build mode handled all 132 inputs at both one and six workers. The external C baseline runs as a separate experiment. [C anchor runner](external_control.rs) · [Reference QA, independent of external C](reference.md)

```sh
cargo test --release --locked --offline
RUST104_ECM_FIXTURES=../twist104 cargo test --release --locked --offline -- --ignored
out=$(mktemp -d)
python3 -B inputs.py "$PARI_LIBRARY" > "$out/inputs.tsv"
cmp inputs.tsv "$out/inputs.tsv"
bin="$CARGO_TARGET_DIR/release/factor104"
python3 -B bench.py "$bin" "$out/inputs.tsv" "$out" --phase scalar
python3 -B bench.py "$bin" "$out/inputs.tsv" "$out" --phase batch
python3 -B bench.py "$bin" "$out/inputs.tsv" "$out" --phase one-n
python3 -B report.py "$out" > "$out/summary.tsv"
```
