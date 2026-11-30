# Rust MPQS and TIFA batch throughput

On the same 132 balanced semiprimes of 72–104 bits, six persistent single-thread workers completed a fresh batch in **47.36 ms with Rust MPQS** and **12.34 ms with TIFA**. Relative to its own one-worker median, Rust scaled by 4.81× and TIFA by 3.08×. TIFA delivered 3.84 times the throughput of Rust with six workers on this machine. [Raw batch measurements](throughput.tsv) · [Frozen protocol](throughput_protocol.md)

| Engine | Workers | Median batch wall, ms | Four-batch range, ms | Inputs/s at median wall | Speedup |
|---|---:|---:|---:|---:|---:|
| Rust MPQS | 1 | 227.974 | 227.414–247.783 | 579 | 1.00× |
| Rust MPQS | 6 | 47.358 | 47.080–48.418 | 2,787 | 4.81× |
| TIFA | 1 | 38.033 | 37.664–38.262 | 3,471 | 1.00× |
| TIFA | 6 | 12.340 | 12.035–12.607 | 10,697 | 3.08× |

All 2,112 outputs matched the certified prime pairs. The Rust Brent and exhaustive-trial backups and the TIFA bridge's FLINT fallback were unused. The internally selected stages of TIFA's default algorithm were left enabled. Every process ran a serial factoring algorithm on its own shard. This experiment measures parallel throughput over independent integers. The four sample batches per cell include startup, parsing, workers' validation and all output collection under normal OS scheduling. The one-worker throughput ratio was 5.99× in TIFA's favor.

The run used the Apple M5 Max and the exact two binaries from the scalar comparison. The file SHA-256 digests were verified against its published pins. The included manifest had SHA-256 digest 97e815a1d33d31a598a565662ba4d9bc2d86e22ac727ee97c131651fb1a564b9. The standalone Rust driver needs no crates. From the directory containing the experiments, set the two binary paths to those produced by the scalar build instructions and run the following. [Scalar build instructions](tifa.md) · [Throughput driver](throughput.rs)

~~~sh
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp \
    hasse104/throughput.rs -o /tmp/factor-throughput
/tmp/factor-throughput "$RUST_BUILD/release/factor104" "$TIFA_BUILD/tifa-service"
~~~
