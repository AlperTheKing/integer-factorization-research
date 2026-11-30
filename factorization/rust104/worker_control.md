# Matched process throughput on the 132 replication semiprimes

The classical C MPQS processed more verified factorizations per second than the Rust MPQS at every matched process count in all three repetitions. With 18 processes, it returned 29,945 verified outputs/s against 5,821 for Rust. The ratio of their median throughputs was 5.14×. The Rust and C programs respectively reached 9.88× and 8.84× their own one-process throughput on this panel. [Raw timings and verification counts](worker_control.tsv)

| Factorization processes | Rust outputs/s | Classical C outputs/s | C/Rust throughput | Range of three paired C/Rust ratios |
|---:|---:|---:|---:|---:|
| 1 | 588.9 | 3,388.8 | 5.755× | 5.689–5.843× |
| 2 | 1,075.1 | 6,147.2 | 5.718× | 5.674–5.743× |
| 4 | 2,025.0 | 11,568.6 | 5.713× | 5.674–5.828× |
| 6 | 2,901.9 | 15,670.6 | 5.400× | 5.359–5.418× |
| 8 | 3,410.2 | 17,633.0 | 5.171× | 5.083–5.591× |
| 18 | 5,820.7 | 29,945.3 | 5.145× | 4.837–5.822× |

The Apple M5 Max ran each engine through the same Rust launcher. A factorization process worked on one number at a time. For each repetition the launcher rotated the same frozen 132-input manifest by 0, 47 or 89 places, then assigned it round-robin to disjoint chunks. Each child received eight consecutive passes over its own chunk. Each engine recomputed every factorization. The 36 batches each yielded 1,056 answers, for 38,016 verified outputs on 132 distinct 72–104-bit products. Neither implementation invoked its backup. The controls traded execution order within configurations. Output rates use complete-batch elapsed times and the table gives the median of three rates. [Launcher](worker_control.rs) · [Certified replication panel](replication_inputs.tsv)

The input chunk files were prepared outside the timer. The timer included controller-thread creation, input file opens and reads, child process creation, full algorithm and initialization, output transfer and parsing, independent label and factor-product verification, and all joins. The Rust process ran `factor104 serial direct 1 0`, which emits ten data columns and a batch-time header. The classical process ran `bench --once 1`, which initializes contexts for eight policies and both bit-width kernels even though it runs only classical MPQS, and emits 23 data columns. The wrapper uses the children's returned factors and ignores their internal clocks. Both verified each pair against the public labels, while the factoring routines received the modulus. No persistent factor results were cached. The nonidentical service setup and output remain part of these end-to-end rates. [Rust service](src/main.rs) · [Classical service](../allrelations104/service_bench.c)

From this directory, build the Rust service as in its README and supply the classical service executable from the published C build. The SHA-256 digests of the Rust executable, C executable and input manifest in this run were `e56f799550e3fabdba00d2b0c5c40006c0823dcdc6afdd46354e649479ed5da8`, `d97457aac6c6e002e638856590f5bc90598367bdbd0fcdf4238d8cfa6bbcf8bb` and `935eb2db111783c6f9e845e17fb7cf39b05f6df3009991a278c70a5f3d1a7cda`. [Rust build instructions](README.md) · [Classical C build](../allrelations104/service_build.py)

```sh
rustc --edition 2021 -O worker_control.rs -o /tmp/rust104-worker-control
/tmp/rust104-worker-control "$RUST_FACTOR104" "$CLASSICAL_BENCH" replication_inputs.tsv > /tmp/worker-control.tsv
```
