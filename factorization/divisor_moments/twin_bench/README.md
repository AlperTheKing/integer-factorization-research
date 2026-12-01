# Price of finding an orthogonal twin that exposes a factor

The input-only scalar method split all 64 balanced 20-bit semiprimes in the previously frozen panel. Every successful split came from the exact orthogonal lattice search. None needed the fallback. Constructing the first four-square representation, reducing the lattice and finding a useful twin together took 11.376 µs per input, compared with 0.075 µs for FLINT word factorization. Common A4 v2 checks of the two returned primes and exact reconstruction of the input gave the inclusive times below. Each input contributes its median of six resident calls. [Frozen protocol](protocol.md) · [Raw timings and output factors](timings.tsv.gz) · [Rebuilt summary](summary.txt)

| Mean per-input median, µs | Twin search | FLINT word factorization | Twin / FLINT |
|---|---:|---:|---:|
| Extraction, including input-specific setup | 11.376 | 0.075 | 152.14 |
| Including A4 and product checks | 12.172 | 0.861 | 14.13 |

The six pass-level extraction ratios ranged from 38.75 to 172.92. Nanosecond-scale FLINT calls are sensitive to timer resolution, and the first pass had the smallest ratio. The ordering held in every pass. All 768 calls recovered the certified factors. The manifest was restricted to 20-bit products congruent to 1 modulo 3. These times apply to that population, this deterministic four-square construction, and the two measured implementations. Both arms return a complete prime pair on the stated semiprime promise. The A4 classifier received the same two primes in each inclusive clock.

The first representation used a total of 175,884 integer-square probes, median 1,245 and maximum 17,452. The lattice search visited 220 last-coordinate slices and 8,503 projected coefficient pairs overall. The per-input medians were two slices and 123 coefficient pairs, with maxima of 12 and 824. The inexpensive coordinate unit tests and the Gram parameter gcds produced zero splits. The program checks the content of each generated orthogonal quaternion product and stops at the first proper divisor. The abundance of useful twins on the exact shell does not make uniformly sampling that shell free. [Mathematics and independent enumeration](../quaternion_slices.md) · [Shared exact Rust lattice code](../twin_lattice.rs)

## Supplying the initial representation for free

After the primary result, a second paired test supplied exactly the original deterministic four-square representation before starting either clock. Each twin call still tested all three units, constructed and reduced its lattice, performed the Gram checks, and searched until the first proper content. All 64 inputs reached the same search stage and visited the same 8,503 projected pairs as in the primary run. Extraction averaged **1.575 µs versus 0.070 µs** for the matched FLINT control, a ratio of **22.38**. Including both A4 calls and reconstruction gave **2.379 µs versus 0.870 µs**, ratio **2.74**. In the first pass the extraction ratio was 6.88, and in the remaining five it ranged from 22.14 to 24.86. This isolates the price of the remaining work for this implementation and choice of representation. [Supplementary timings](free_alpha.tsv.gz) · [Supplementary summary](free_alpha_summary.txt)

An audit found that the original visitor emitted the same first-coordinate root twice at discriminant zero. The tested factor finder had always stopped on its first useful root, and the original set-based shell oracle had deduplicated both visits. The corrected public visitor emits that root once. The checker now explicitly rejects any repeated callback. Both sets of timings above were obtained by rebuilding and running after the correction. Per-input factor pairs, stopping stages and all reported search counts agreed across the pre-correction and corrected executions.

The process ran on an Apple M5 Max under macOS arm64 with stable Rust 1.100.1. The Rust build used a generic target and disabled loop and SLP vectorization. It called the same native FLINT and A4 word libraries as the earlier quartic study. macOS scheduled the single calling thread without CPU pinning. The warm-up used a 55 input for both arms. [Library and A4 build details](../../quadratic_images/structured/README.md)

Rebuild the summary from this directory with the following command.

~~~sh
python3 summarize.py
python3 summarize.py free_alpha.tsv.gz
~~~

To repeat the native test on a compatible 64-bit host, set FLINT_LIB and A4_LIB to the two library directories. The executable takes a manifest path and writes TSV results to standard output. Both arms receive only its integer column during timing. [Benchmark source](bench.rs) · [Input manifest](../norm_bench/inputs.tsv)

~~~sh
rustc --edition=2024 -D warnings -C opt-level=3 -C target-cpu=generic \
  -C no-vectorize-loops -C no-vectorize-slp \
  -L "native=$FLINT_LIB" -L "native=$A4_LIB" \
  -C "link-arg=-Wl,-rpath,$FLINT_LIB" -C "link-arg=-Wl,-rpath,$A4_LIB" \
  bench.rs -o /tmp/twin-bench
/tmp/twin-bench ../norm_bench/inputs.tsv > /tmp/twin-bench.tsv
~~~

For the supplementary test, add the argument `--cfg 'feature="free_alpha"'` to the rustc command and capture its TSV output separately. This compile-time switch leaves timed inputs uncached in the primary build.
