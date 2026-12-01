# Cost of the octahedral quotient walks

The chart-free Klein walk used 50.6 map calls on average on the 64 held-out 28-bit semiprimes. The matched quadratic Brent walk used 154.3. Extraction times were 1.964 µs for Klein, 2.006 µs for the quadratic walk and 0.776 µs for FLINT. The six paired pass-level Klein/quadratic extraction ratios ranged from 0.989 to 1.002. The data show a decrease in orbit length and near-equal overall extraction times for the two walks on this band. [Klein protocol](klein_protocol.md) · [Raw measurements](klein_timings.tsv.gz) · [Six pass ratios](klein_pass_ratios.tsv)

## Chart-free Klein map

Times are means of per-input medians in microseconds. Extraction includes setup, product splitting and the specified fallback. The inclusive time also checks reconstruction and both returned prime factors through A4. Hits count distinct inputs split directly by the named orbit search. [Full summary](klein_summary.tsv)

| Panel | Direct hits, Klein / quadratic | Mean calls, Klein / quadratic | Extraction µs, Klein / quadratic / FLINT | Inclusive µs, Klein / quadratic / FLINT |
|---|---:|---:|---:|---:|
| 20 bits, 64 inputs | 60 / 62 | 12.3 / 38.9 | 0.532 / 0.466 / 0.064 | 1.272 / 1.207 / 0.807 |
| 24 bits, 64 inputs | 62 / 63 | 23.6 / 79.6 | 0.956 / 0.974 / 0.249 | 2.366 / 2.378 / 1.657 |
| 28 bits, 64 inputs | 62 / 62 | 50.6 / 154.3 | 1.964 / 2.006 / 0.776 | 3.372 / 3.413 / 2.173 |
| 28 bits, both primes 1 mod 4, 15 inputs | 15 / 14 | 35.3 / 148.4 | 1.383 / 1.946 / 0.751 | 2.799 / 3.350 / 2.156 |

The last row is a prespecified subset of the preceding row. Here Klein took 28.9% less extraction time than the quadratic walk, with pass-level ratios between 0.701 and 0.775. FLINT took 45.7% less extraction time than Klein on the same inputs. Membership in this stratum was determined using the recovered factors. All 3,456 timed calls returned the certified pair.

## Chart-dependent construction

The initial experiment computed a four-square representation and a conic chart inside each timed call. The mean call counts for its projective walk fell below the quadratic counts in both bands. On these inputs the chart-dependent implementation took 21.7 and 55.4 times as long as the quadratic control for complete extraction. Every direct hit consumed at least one walk step. The data time chart setup and iteration together. All 2,304 calls returned the certified pair. [Initial protocol](protocol.md) · [Raw measurements](timings.tsv.gz) · [Full summary](summary.tsv) · [Six pass ratios](pass_ratios.tsv)

| Panel | Direct hits, projective / quadratic | Mean calls, projective / quadratic | Extraction µs, projective / quadratic / FLINT | Inclusive µs, projective / quadratic / FLINT |
|---|---:|---:|---:|---:|
| 20 bits, 64 inputs | 62 / 62 | 11.9 / 38.9 | 12.049 / 0.555 / 0.085 | 13.012 / 1.519 / 1.052 |
| 24 bits, 64 inputs | 64 / 63 | 17.9 / 79.6 | 59.196 / 1.068 / 0.340 | 61.022 / 2.896 / 2.168 |

## Reproduction

Both studies used the same pre-existing 1-modulo-3 balanced-semiprime [manifest](../norm_bench/inputs.tsv). The 28-bit rows were first used by the chart-free quotient study. Outputs used in validation never entered the orbit algorithms. The quadratic arm starts at 2 with map $x^2+3$. Each search has an input-independent ceiling of 384 map calls, Brent checkpoints and batches of eight differences. An early collision modulo the full product can finish a failed run before the ceiling. The code invokes the native FLINT word factorization on every failure, including its cost. Both standalone controls were remeasured in the same process as their respective candidate. Differences across the two sets of control timings illustrate the variation between runs.

The host was macOS 27.2.1 arm64, rustc 1.100.1, LLVM 23.1.5. The Rust code and common A4 C bridge used one caller and disabled loop/SLP vectorization. FLINT used its installed 64-bit native word-factor library. There was no core pinning, frequency lock or verified exclusive machine access. The FLINT and A4 libraries matched the [earlier build specification](../../quadratic_images/structured/README.md). [Rust harness](bench.rs) · [Arithmetic and walks](quotient.rs) · [Raw-data summarizer](summarize.rs)

| SHA-256 item | Value |
|---|---|
| Initial protocol | 53aa1f06af545910b107776e85de45ec060ef376a6e19319f8e139e04bcb7303 |
| Initial arithmetic before adding the Klein functions | fa87ffc40b6f3d30c8cfbf62aeb549912066015a0b5ce2c99d8ea05ae129beaf |
| Original harness before adding the study selector | 6eaf7fa9b1770c463b905c20aeb814ef56991a9bf5d4ca687a30124c3b8362af |
| Klein protocol | 0c4ce388a37e43fe363834d146f01f06f2acf8f48539ea9ccccbe947b8a56b8c |
| Arithmetic with Klein | 604d4f096d45b5aefc13235453ff436bba776e13e05bf4be3b86a5cd6b227972 |
| Harness with study selector | 8e97df3765acb2ad911b93b9972a15e48e59125110554344ccc73c77cc7e59cf |
| FLINT shared library | c80de11f3383c1d5cbe9fa9b1cc82a9c475e7bbfde5dfb7bf68f92a9f8781d7f |
| A4 shared library | 53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae |

From this directory, set FLINT_LIB and A4_LIB to the native library directories. The first build below selects the chart-dependent arm. For the chart-free study add the rustc arguments `--cfg 'feature="klein"'` to the build line. Capture the two outputs under distinct filenames.

~~~sh
rustc --edition=2024 -D warnings -C opt-level=3 -C target-cpu=generic \
  -C no-vectorize-loops -C no-vectorize-slp \
  -L "native=$FLINT_LIB" -L "native=$A4_LIB" \
  -C "link-arg=-Wl,-rpath,$FLINT_LIB" -C "link-arg=-Wl,-rpath,$A4_LIB" \
  bench.rs -o /tmp/quotient-bench
/tmp/quotient-bench ../norm_bench/inputs.tsv > /tmp/quotient-measurements.tsv
~~~

To reproduce the tables from the stored inputs, run the following commands and compare stdout and stderr with the corresponding summary and pass tables.

~~~sh
rustc --edition=2024 -D warnings summarize.rs -o /tmp/quotient-summary
gzip -dc timings.tsv.gz | /tmp/quotient-summary
gzip -dc klein_timings.tsv.gz | /tmp/quotient-summary --klein
~~~
