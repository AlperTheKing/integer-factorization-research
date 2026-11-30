# Scalar factorization against TIFA 0.5.1

TIFA’s default single-input factorization averaged **252.238 µs** on the 132 published balanced semiprimes of 72–104 bits. The classical-scored Kleinjung MPQS took 316.217 µs and TinySIQS128 took 335.095 µs. TIFA had the lowest per-input median on 113 inputs, including every input from 96 to 104 bits. Classical MPQS won the other 19. None of the 2,376 factorizations needed the FLINT fallback. [Inputs and prime factors](../reference104/replication-inputs.tsv) · [Individual measurements](tifa-cases.tsv) · [Process totals](tifa-runs.tsv)

| Input bits | Inputs | TIFA default, µs | Classical MPQS, µs | TinySIQS128, µs |
|---|---:|---:|---:|---:|
| 72–104 | 132 | **252.238** | 316.217 | 335.095 |
| 96–104 | 36 | **482.482** | 619.994 | 609.126 |
| 100–104 | 20 | **553.104** | 715.751 | 691.117 |

In a separate matched session, the project’s dependency-free Rust MPQS took **1,717.330 µs** and TIFA took **242.640 µs**. TIFA was 7.08 times as fast and won on all 132 inputs. All 1,056 factorizations returned both expected primes without a fallback. A tenfold improvement over TIFA in this session would require at most 24.264 µs per input, or a 70.8-fold speedup over this Rust implementation. The corresponding target in the three-engine session is 25.224 µs. Both targets apply to this machine and panel. [Rust source](../rust104/src/reference.rs) · [Paired individual measurements](tifa-rust-cases.tsv) · [Process totals](tifa-rust-runs.tsv)

| Input bits | Inputs | TIFA default, µs | Direct Rust MPQS, µs | Rust / TIFA |
|---|---:|---:|---:|---:|
| 72–104 | 132 | **242.640** | 1,717.330 | 7.08 |
| 96–104 | 36 | **461.646** | 3,786.487 | 8.20 |
| 100–104 | 20 | **528.500** | 4,487.508 | 8.49 |

## Measurement

Each cell is the arithmetic mean of per-input median wall times in its own session. The three external engines ran in all six permutations. Rust and TIFA ran in four alternating orders, twice in each position. Each round used a fresh process per engine and the same reversed or rotated input order for all engines. Every engine worked on one number at a time in one software thread. The input set, widths and rotation rule come from the prior replication. [Original protocol](../reference104/replication-protocol.md) · [Timing and verification driver](tifa_compare.py)

The Rust service exposes its per-input elapsed time only. A dash in the CPU-time column marks that missing measurement. The per-input clocks include factor recovery, validation that both outputs are primes and verification of their product. They exclude reading the text manifest, conversion to the native input representation and comparison against the certified answers. TIFA uses its public `tifa_factor` entry point in complete-factorization mode with one thread and the default `TIFA_FACTOR_RANDOM` setting. Its only numeric input is the composite. It receives no factor-size information and does not share factors between inputs. Its implementation can try trial division, a short ECM stage and SIQS. Rust uses its direct MPQS with the ordinary Brent and exhaustive backups. Its own deterministic word primality test runs inside the clock. The external services use FLINT’s word primality test. [TIFA bridge](tifa_driver.c) · [Rust service](../rust104/src/main.rs) · [External control details](../reference104/tiny.md) · [TIFA source release](https://pypi.org/project/tifa-factor/0.5.1/)

Measured on an Apple M5 Max, macOS 27.2.1, under normal OS scheduling. TIFA, classical MPQS and TinySIQS128 used Apple Clang 21.0.0, `-O3 -DNDEBUG` and disabled loop and SLP vectorization. The build verified these flags on all 44 TIFA library sources and checked the preprocessor selected the scalar scan, group and bucket branches. No machine tuning table was supplied. The common GMP 6.3.0, FLINT 3.7.0-dev and system libraries retained their existing builds. Rust 1.100.1 used its generic CPU target and disabled loop and SLP vectorization. These figures include each implementation’s arithmetic and primality checks. [TIFA build and branch checks](tifa_build.sh) · [Other C builds](../reference104/build_no_vector.sh)

Median process walls for 132 inputs were 39.793 ms for TIFA, 49.001 ms for classical MPQS and 49.530 ms for TinySIQS128. TIFA’s first launch took 108.035 ms and the other five took 39.281–40.062 ms. In the Rust comparison the equivalent medians were 38.087 ms for TIFA and 230.033 ms for Rust. Rust’s first launch took 337.427 ms. All launches were retained. Separate fresh-process RSS runs gave median peaks of 5.539 MiB for TIFA, 5.992 MiB for classical MPQS and 3.953 MiB for TinySIQS128. The Rust comparison used 3.500 MiB for Rust and 5.547 MiB for TIFA. [Three-engine RSS](tifa-memory.tsv) · [Rust comparison RSS](tifa-rust-memory.tsv)

## Reproduction

Download the pinned TIFA 0.5.1 source distribution. The build script checks its SHA-256 digest, `76da6e9cab306516ddc18ca35b97ff0d48a654ebbb2070b1b5206dd3c22112ce`. The measurement used CMake 3.31.6. Run the following from the directory containing the factorization experiments, with the source and library paths for the controls set as in the external control instructions. Supply an unused output directory for each build and an unused prefix for each measurement. [PyPI source archive](https://files.pythonhosted.org/packages/e6/f2/3050f06100ae3f8553e0dcd6436c9063ebf81d4c4eb1999c8102d481aa29/tifa_factor-0.5.1.tar.gz) · [Classical and Tiny source pins](../reference104/tiny.md)

```sh
sh reference104/build_no_vector.sh "$MSIQS" "$YAFU" "$CONTROLS" "$GMP" "$FLINT" "$MPFR"
sh hasse104/tifa_build.sh "$TIFA_ARCHIVE" "$TIFA_BUILD" "$GMP" "$FLINT" "$MPFR"
export CARGO_TARGET_DIR="$RUST_BUILD"
export RUSTFLAGS='-C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp'
cargo build --manifest-path rust104/Cargo.toml --release --locked --offline

python3 -B hasse104/tifa_compare.py reference104/replication-inputs.tsv "$TIFA_BUILD/tifa-service" \
  "$OUT/tifa" --controls "$CONTROLS/live/bench" "$CONTROLS/tiny-service"
python3 -B hasse104/tifa_compare.py reference104/replication-inputs.tsv "$TIFA_BUILD/tifa-service" \
  "$OUT/tifa-rust" --rust "$RUST_BUILD/release/factor104"
```

Append `--rss-only` to the two measurement commands to perform the separate RSS measurements. The source archive and manifest digests pin the inputs across builds. The four timed executables had the following SHA-256 digests on the measurement host.

| Service | Executable SHA-256 |
|---|---|
| TIFA | `ae17b862498f93bbe4dfa788b0edc911ae59ac401de31775fcc89d447038aca4` |
| Classical MPQS | `162ef562d95cc5e66f9fad94e790ccabf55a82c01ba00cfa317f871637bff83e` |
| TinySIQS128 | `6bd3f76c3fefd0720b39f1d9536c1967a3fdab81d48c5a69155e4509a616ea5d` |
| Direct Rust MPQS | `e56f799550e3fabdba00d2b0c5c40006c0823dcdc6afdd46354e649479ed5da8` |
