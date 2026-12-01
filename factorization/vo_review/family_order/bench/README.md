# Complete latency on twelve new balanced 200-bit inputs

Each observation recovers two 100-bit factors, verifies their product and runs the same A4 v2 prime-expected test twice at the 2⁻¹²⁸ target. FLINT established the labels before timing. The solver receives the product alone. Two seeds produced six scored products and one separate warm-up each. Each method ran in its own resident process per seed and rotation. The three rotations interleave the order of compared methods and shuffle inputs. The clock includes parsing, per-input setup, storage of relations, recovery, verification and conversion of the results. Process initialization and warm-up have separate outer block measurements. One or two workers apply to a single integer. [Panel](inputs.tsv) · [Protocol](../protocol.md) · [All calls](calls.tsv.gz)

The VO arms use unmodified native source at its pinned digest. Stock uses its ordinary entry point. The other arms use an exterior bound of 104 times the largest base prime and the indicated family degree. Failed parameter trials pay for a full ordinary retry inside the clock. The Rust adapter exports only these 14 fixed fixture products, stores no factor labels and retains its native context across requests. Scalar VO disables loop and SLP vectorization in the native and Rust compilation. The additional q9 native reference permits the C compiler's default vectorization. Process peak memory includes loaded libraries, work buffers and the common driver. [Rust adapter](bridge.rs) · [Native build digests](build.json)

The mounted msiqs batch, previous Rust nine-prime initializer, balanced TIFA and pure Rust Yamaquasi are the frozen providers from the earlier confirmation studies. Their native arithmetic and compiler settings differ; direct q-to-q comparisons hold the build flags fixed. The original batch msiqs and Rust root-cache workers use the earlier caller-assisted two-worker configuration. The Yamaquasi provider was separately audited for its worker count. [Reference adapters and source provenance](../../../reference104/early_square/confirm_protocol.md) · [Root-cache sources and build](../../../reference104/family_yield/README.md) · [Yamaquasi worker checks](../../../reference104/early_square/yama.md) · [Pinned libraries](pins.json)

Each time in the summary is an arithmetic mean across the per-input medians of three repetitions. Paired percentile intervals resample six products within each of the two seeds 5,000 times. Peak memory is the maximum observed child RSS over the six process blocks. The intervals describe the sampled population and host. [Timing, CPU and memory](summary.tsv) · [Pairwise ratios](ratios.tsv) · [Worker block records](blocks.tsv)

To reconstruct the experiment on the specified macOS environment, build the earlier fixed reference providers first. Set FAMILY_BUILDS to their common temporary root if needed. The earlier common driver and A4 library must correspond to the referenced pins.

```sh
python3 -B build.py "$VO_SOURCE" "$FAMILY_VO" "$GMP_PREFIX" > build.json
python3 -B measure.py
python3 -B summary.py
python3 -B work.py "$FAMILY_VO"
```

All 468 scored calls and 78 warm-ups returned the independently labelled pair. For the same wide exterior bound, the eight-prime scalar VO policy finished sooner than the nine-prime scalar policy on 11 of 12 products. Their reference-over-candidate ratio was 1.01958 (paired interval 1.00966–1.02949). The default-optimization nine-prime VO build finished first by mean among the measured one-worker arms. At two workers within an individual request, the Rust root-cache build finished first among the four available parallel providers. [Single-input measurements](summary.tsv) · [Paired contrasts](ratios.tsv)

| Implementation | One worker, ms | Two workers, ms | Peak MiB, one / two |
|---|---:|---:|---:|
| VO stock, scalar | 339.928 | — | 23.33 / — |
| VO wide, eight-prime families, scalar | 331.594 | — | 24.22 / — |
| VO wide, nine-prime families, scalar | 338.087 | — | 24.33 / — |
| VO wide, ten-prime families, scalar | 343.941 | — | 24.53 / — |
| VO wide, nine-prime families, default optimization | 316.297 | — | 24.36 / — |
| Rust root cache, nine-prime families | 345.016 | 193.749 | 14.64 / 17.16 |
| Matched batch msiqs | 377.232 | 210.789 | 11.56 / 11.86 |
| Balanced TIFA | 428.977 | 241.553 | 36.59 / 35.98 |
| Yamaquasi SIQS | 1,281.344 | 732.717 | 46.58 / 48.41 |

For the root-cache implementation the measured one-to-two-worker ratio was 1.781× (1.765–1.797). Its process CPU time rose from 344.727 to 360.594 ms. The earlier audited Yamaquasi two-worker pool also increased throughput within a single request. The VO column covers the public single-worker API. [CPU and memory measurements](summary.tsv)

The untimed scalar counters expose the trade-off. Across 12 inputs, moving from nine coefficient primes to eight initializes **831 additional families**, visits **11,654 fewer polynomials**, and evaluates **11,134 fewer sieve candidates**. That is 14.02 fewer polynomial visits per additional initialization. These exact operation counts travel with the fixture and source. Converting them to time depends on the cost of an initialization, a polynomial, a candidate and the remaining linear algebra on the given machine. [Per-input counters](work.tsv)
