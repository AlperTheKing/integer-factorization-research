# Native two-large-prime relation streams

The single-worker diagnostic completed 20 balanced semiprime factorizations from the previous independently certified panel. It used the two seeds, five widths from 144 through 192 bits, and index 0 and 1 in every seed–width cell. The only search-policy difference from the signed Rust-scored control is permitting up to two exterior primes. The diagnostic records the coordinates reached by this native program until it returns the two correct factors. All 40 returned factors passed the original A4 v2 checker. [Per-input counts and A4 results](capture_streams.tsv)

| Quantity | Count |
|---|---:|
| Complete native polynomial sieve fills | 81,082 |
| Sieve positions charged | 2,966,625,280 |
| Coordinates reaching exact cofactor classification | 1,326,388 |
| Smooth raw relations | 18,541 |
| One-exterior-prime raw relations | 107,470 |
| Two-exterior-prime raw relations, including four prime squares | 54,993 |
| Native cofactor rejections | 1,145,384 |
| Native unresolved splits and fingerprint duplicates | 0 |

The compact graph contains every admitted original relation in its arrival order. Its `seq` counts all evaluated coordinates, so rejected rows appear as gaps. `poly` counts each physical polynomial, including fills without an admitted edge. The relation records contain `x`, the signed unreduced numerator `y`, the ordered outside endpoints in decimal, native deduplication status and the actual prime powers in the signed factor-base product. An endpoint of 1 denotes an absent outside factor. For every admitted row we verified `y²−kN = (signed factor-base product) × lp1 × lp2`, tested primality of the outside endpoints independently with an integer sieve, and checked the per-stream totals against the native graph insertion counters. For every full candidate row we also reconstructed `y=dA·x+B` and the exact signed norm. [Chronological graph](capture_graph.tsv.gz) · [Boundaries and witnesses](capture_witnesses.tsv) · [Hashes](capture-check.json)

## What the rejected coordinates reveal

Let P be the largest factor-base prime, L the maximum allowed outside prime and R the native residual cap. All 20 streams had `R=P·L`. Among native rejections with residual at most R, all 1,122,128 were independently proved prime and larger than L. We separately factored composite word-size residuals in the interval `R<rest≤L²` and checked their products and prime constituents. This gave 18,514 primes, 498 composites outside the two-prime endpoint rules, and 4,244 further pairs of primes satisfying `P<p≤q≤L`. These 4,244 are hypothetical edges on coordinates actually evaluated. The native gate and termination time censored the coordinate set. A solver configured with a wider bound can evaluate different coordinates, reach a different dependency, and pay additional splitting and graph costs. [Per-input breakdown](capture_ranges.tsv) · [Independent classifier](capture_compact.py)

## Reproduction

Use the matching signed Rust-scored release and A4 driver identified by their hashes. On a fresh scratch directory, run the following from this directory. All full candidate and polynomial ledgers stay in scratch. The public graph, compact counts, witnesses and audit manifest cover the signed relations. The additional [blinded input tape](peel_compare-tapes.u64.gz) contains only bounded residual words and row positions for the two-arm arithmetic replay.

```sh
python3 capture_build.py --out /private/tmp/qs-twolp-capture
python3 capture.py --out /private/tmp/qs-twolp-capture --indices 2 --dest /private/tmp/qs-twolp-capture/final20
python3 capture_compact.py --src /private/tmp/qs-twolp-capture/final20
python3 capture_compact.py --verify-only
```

The full archive has SHA-256 `f1e8677d89729baaf04f454b3ae0cd9745284e7467ae9d629fc079822e5b3934`. Its companion archive includes every polynomial and interval charge. The optional scratch `capture_extension.tsv.gz` records the exact endpoint pairs, coordinate, numerator and signed factorization for each additional admissible edge. [Diagnostic instrumentation](capture_native.h) · [Collection and independent norm reconstruction](capture.py)
