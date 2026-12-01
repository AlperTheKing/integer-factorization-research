# Balanced 48-, 56- and 60-bit semiprimes

The Klein quotient reduced the number of map evaluations by factors of 3.81, 3.43 and 3.83 against the matched quadratic walk. Including both A4 checks, the quadratic walk took 1.10, 1.14 and 1.31 times as long as Klein. YAFU's scalar Edwards micro-ECM was faster than either walk at every width, and faster than FLINT. All 144 inputs split directly in Klein, quadratic Brent and Edwards. Every one of the 1,728 timed outputs matched the independently checked reference factors. [Frozen protocol](protocol.md) · [Public inputs](inputs.tsv) · [Reference labels](labels.tsv)

Times below are microseconds per input. Each number is the arithmetic mean, across 48 inputs at that width, of each input's median over three passes. Extraction includes setup, search and any fallback. Inclusive time adds reconstruction and two A4 calls.

| Bits | Klein extraction / inclusive | Quadratic extraction / inclusive | FLINT extraction / inclusive | Edwards extraction / inclusive |
|---:|---:|---:|---:|---:|
| 48 | 60.43 / 112.19 | 71.74 / 122.86 | 18.25 / 69.21 | 5.03 / 55.97 |
| 56 | 270.84 / 323.46 | 316.93 / 370.09 | 62.23 / 114.35 | 12.53 / 64.16 |
| 60 | 526.50 / 579.15 | 702.98 / 760.12 | 130.95 / 182.71 | 16.58 / 67.66 |

| Bits | Mean Klein / quadratic evaluations | Median Klein / quadratic evaluations | Quadratic-to-Klein inclusive ratio in pass order | Klein-to-Edwards inclusive ratio in pass order |
|---:|---:|---:|---|---|
| 48 | 1,263 / 4,814 | 1,083 / 4,695 | 1.077, 1.091, 1.085 | 2.009, 1.979, 2.037 |
| 56 | 5,547 / 19,001 | 5,059 / 18,595 | 1.141, 1.126, 1.147 | 5.039, 5.096, 5.052 |
| 60 | 10,359 / 39,636 | 8,943 / 34,671 | 1.327, 1.296, 1.302 | 8.422, 8.464, 8.649 |

The multievaluation quotient gains iterations and spends more per iteration. Against the fastest measured arm at 60 bits, Klein's extraction took 31.76 times as long, with an inclusive ratio of 8.56. All three passes gave the same ordering. The first pass took longer than the later passes. The machine was shared, with initial one-, five- and fifteen-minute load averages of 2.86, 3.09 and 3.23. Each method ran in one thread with no core pinning or frequency lock. These synthetic sizes and sample counts delimit the measurements. The protocol does not measure parallel scaling or establish a general record. [All summary metrics](summary.tsv) · [Raw measurements, gzipped TSV](timings.tsv.gz)

The independent arithmetic test compared 12,996 operand pairs and relabeled quotient outputs against ordinary unsigned 128-bit residues, with moduli up to $2^{63}-1$. A further 112 complete small-input walks agreed with the earlier residue implementation on divisor and iteration count. The separate results reader checks trial-division primality of every labeled factor, reconstruction, coverage, arm order balance, and repeat consistency. [Benchmark and tests](bench.rs) · [Results reader](summarize.rs)

## Throughput across independent inputs

The following separate batch measurement reuses the same frozen single-input code. The driver prewarms two persistent worker processes to isolate native library state, then either one or both workers process the entire panel between them. Each row reports the median across three timed passes per worker count. All 3,456 returned pairs passed the label audit. Wall time includes dispatch, repeated full input work with both A4 checks, and the completion signal. [Batch protocol](throughput_protocol.md) · [Worker and driver](throughput.rs) · [All 24 batch times](throughput.tsv)

| Method | One worker, ms for 144 | Two workers, ms for 144 | One worker, inputs/s | Two workers, inputs/s | Throughput gain |
|---|---:|---:|---:|---:|---:|
| Klein | 49.555 | 25.746 | 2,906 | 5,593 | 1.925× |
| Quadratic | 60.144 | 31.095 | 2,394 | 4,631 | 1.934× |
| FLINT | 17.753 | 9.209 | 8,111 | 15,637 | 1.928× |
| Edwards | 8.965 | 4.807 | 16,062 | 29,959 | 1.865× |

Klein's batch throughput scaled similarly to the quadratic and FLINT controls. At two workers Edwards processed 5.36 times as many inputs per second as Klein.

## Reproduction

The measurement used Darwin 27.2.0 arm64, Rust 1.100.1, FLINT 3.7.0 word factorization with proof requested, and the existing A4 v2 bridge at revision c2f7a3f89502dad6950535a50326cb00618bf7d9 with GMP 6.3.0. Its library SHA-256 was 53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae. The Edwards arbitrary-input curve schedule and its p−1 dependency came from YAFU revision aa04cda61605377f0bc1ea12c167d45aa9ebe0d0, using the project's existing scalar objects. [YAFU Edwards source](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/gmp-ecm/microecm_edw.c) · [Scalar object build](../../../word56/build_ecm.sh)

Set FLINT_LIB, A4_LIB, GMP_LIB and YAFU_OBJ to the native library and object directories. From this directory run the following on a compatible 64-bit macOS system. Generated comparison files are placed in a scratch directory.

~~~sh
rustc --edition 2021 -C opt-level=3 -C target-cpu=generic \
  -C no-vectorize-loops -C no-vectorize-slp -D warnings bench.rs \
  -L "native=$FLINT_LIB" -L "native=$A4_LIB" -L "native=$GMP_LIB" -l gmp \
  -C "link-arg=-Wl,-rpath,$A4_LIB" -C "link-arg=$YAFU_OBJ/microecm_edw.o" \
  -C "link-arg=$YAFU_OBJ/micropm1.o" -o /tmp/klein-wide
/tmp/klein-wide check
/tmp/klein-wide panel /tmp/kw-inputs.tsv /tmp/kw-labels.tsv
/tmp/klein-wide bench /tmp/kw-inputs.tsv > /tmp/kw-new-raw.tsv
rustc --edition 2021 -O -D warnings summarize.rs -o /tmp/kw-summary
/tmp/kw-summary /tmp/kw-labels.tsv /tmp/kw-new-raw.tsv
gzip -dc timings.tsv.gz > /tmp/kw-archived-raw.tsv
/tmp/kw-summary labels.tsv /tmp/kw-archived-raw.tsv
~~~

For the separate batch measurement, use the benchmark compilation command above with throughput.rs as the source and /tmp/klein-throughput as the output, then run the driver.

~~~sh
/tmp/klein-throughput bench inputs.tsv labels.tsv
~~~

The public input manifest SHA-256 is 31625d100c45dcdb5af88b8082692b02cf48b7dfab005eaa2e8536f94a0e844a. The separate labels hash is 951fed896ad3b9dd7b981a64aeb193d886090a0fc19daa9ca1d66699ce7b7f2a. The uncompressed raw timing hash is 682d350375d8125636c64d4546d29e80c8c53bcd133e14051664c150c0dea699.
