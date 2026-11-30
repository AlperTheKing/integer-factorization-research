# Verifying both returned factors with A4 v2

The factorization panel contains 80 balanced products and 160 distinct known primes from 72 through 96 bits. The panel generator checked each prime independently with PARI. A separate run measured the time to check both members of each pair in one thread. All four methods used the same GMP integers, scalar arithmetic implementation and a target of at most 2⁻¹²⁸ false acceptance for each fixed composite. A4 used its requested 128-bit target, SQFT3 used eight rounds under its stated bound, and Miller–Rabin used 64 independent rounds. The measured bridge used independent OS-sourced random draws. [Source and build](a4_pair_compare.py) · [Build and small-input checks](a4_pair_pins.json)

| Method | Mean pair time, µs | Time relative to A4 prime-first | Paired 95% interval |
|---|---:|---:|---:|
| A4 v2, prime-first | 66.66 | 1.000 | Reference |
| A4 v2, default scalar-first | 67.92 | 1.019 | 1.011–1.026 |
| SQFT3 | 107.01 | 1.605 | 1.549–1.664 |
| 64-round Miller–Rabin | 195.57 | 2.934 | 2.839–3.033 |

The pinned release used by the full factorization benchmark already selects prime-first. The official bridge builder sets its private `a4_prime_first` flag to 1 in the embedded source. The scalar-first challenger uses a separate DSO with the same pinned source, a private flag fixed at 0 and its own exported symbol. The program called SQFT3 and Miller–Rabin through the original pinned DSO. [Official bridge builder](../pairproof/a4_build.py) · [Verdict implementations](../pairproof/a4_bridge.c)

The pair clock starts after conversion to GMP and stops after both actual decisions. Seven rotated repetitions per pair and method gave 2,240 timed pairs. For each method the table averages the 80 pair medians. The intervals use 5,000 paired bootstrap draws that resample pairs within all ten seed-by-width strata, keeping the four observations of a pair together. Timing and initialization of the factor search, the product check, and the one-time loading of these libraries fall outside this separate measurement. [Raw measurements](a4_pair_calls.tsv.gz) · [Intervals by width](a4_pair_intervals.tsv)

Every one of the 4,480 timed decisions returned `2`, the bridge's probable-prime verdict. Independent PARI proofs establish the ground truth. The small fixture pairs `(2,97)` and `(9,15)` respectively returned `1` (exact prime) twice and `0` (composite) twice for all methods outside timing. The decimal `rust104 split` command handles factors fitting 64 bits and additionally resolves probable-prime results with its deterministic word-size check. The wider benchmark separately verifies distinct factors and their exact product, then calls A4 on each one. All 160 primes here exceed the word-size range. [Wide verification endpoint](../wider_sign/verify.c) · [Word-size CLI](../../rust104/src/cli.rs)
