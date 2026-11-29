# Complete factorization with continued fractions before MPQS

On 132 balanced synthetic semiprimes of 72–104 bits, the matched classical-scored Kleinjung MPQS took 253.740 µs per complete factorization. One continued fraction with trial bound 251 and 8,192 convergents split ten inputs before fallback and took 642.526 µs overall. All ten successes were in the 72–79-bit group. The strongest shared two-multiplier attempt took 647.016 µs and found no proper divisor. Each method received the integer alone. [Fixed protocol](protocol.md) · [Certified inputs](../results/cfrac104-inputs.tsv) · [All paired observations](../results/cfrac104-bench.tsv)

| Complete method | Seed 104801, µs | Seed 104803, µs | Splits before MPQS, both seeds |
|---|---:|---:|---:|
| Matched control, classical-scored MPQS | **250.998** | **256.481** | — |
| Original Kleinjung MPQS | 322.476 | 336.683 | — |
| Width-based ECM followed by classical-scored MPQS | 339.575 | 341.178 | — |
| FLINT | 1,482.448 | 1,402.561 | — |
| PARI | 735.280 | 713.239 | — |
| Single, B=127, 256 convergents | 255.019 | 260.764 | 0 |
| Single, B=127, 2,048 | 319.599 | 327.243 | 0 |
| Two independent, B=127, 2,048 | 318.287 | 323.689 | 0 |
| Two shared, B=127, 2,048 | 318.491 | 323.842 | 0 |
| Single, B=251, 8,192 | 639.112 | 645.939 | 10 |
| Two independent, B=251, 8,192 | 640.168 | 647.951 | 0 |
| Two shared, B=251, 8,192 | 644.498 | 649.533 | 0 |

The budgets count convergents over all streams together. At B=251 the two interleaved versions encountered exactly the same 351 smooth and 9,501 partial relations. Sharing produced 406 paired relations versus 295 separately. Of the 406, 120 paired partials from different streams. Both methods reached 51 dependencies. In the shared case, 19 elimination histories involved rows originating in both streams; a source represented twice in such a history can cancel in the dependency. Every final gcd in both runs was trivial. With a single stream, the same budget gave 118 dependencies and ten early splits. Reducing the single stream to 256 convergents at B=127 gave no splits and the lowest full-service time among the new methods. [Implementation](stage.c) · [Aggregated counters, times and paired ratio intervals](../results/cfrac104-bench-summary.tsv)

| Product bits | Inputs | Single, B=251, early splits | Single, complete µs | Shared, complete µs | Matched MPQS, µs |
|---|---:|---:|---:|---:|---:|
| 72–79 | 32 | 10 | 444.859 | 480.982 | 79.671 |
| 80–87 | 32 | 0 | 541.443 | 533.024 | 138.597 |
| 88–95 | 32 | 0 | 642.425 | 641.185 | 249.436 |
| 96–104 | 36 | 0 | 908.171 | 901.109 | 514.642 |

The union of all seven bounded policies solved ten distinct inputs, five on each seed. If their complete answers were free and all misses cost exactly their own measured matched-control time, the resulting mean would be 248.670 µs, giving a 1.0204× ceiling for those observed success sets and this fallback. The measured times charge all stage, relation collection, allocation, factor recovery and fallback work. [Per-input stage outcomes and two clocks](../results/cfrac104-bench.tsv)

## Measurement and verification

Two seeds contributed two new inputs per bit width. PARI proved all 264 prime labels. The driver independently rechecked the labels using FLINT, checked their local products and compared both returned primes and their exponents outside the timing interval. Every one of 9,504 timed factorizations, 1,584 warmups and 11,088 conditioning calls passed. Untimed CFRAC reruns reproduced the factor or failure of all 924 candidate-input pairs and produced the counters. A local arm64 build used Apple clang 21, FLINT 3.7.0-dev, PARI 2.19.1 and scalar YAFU at the pinned revision below. All methods ran in one process on one thread. The host load averages near completion were 3.50, 2.36, 2.09. The report includes thread CPU medians alongside elapsed time. [Benchmark driver](bench.c) · [Pinned upstream scalar sieve](https://github.com/bbuhrow/yafu/tree/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/kmpqs)

The common small-factor tree owns 48,793 bytes. Library, tree and sieve-context initialization were timed separately on process startup. All methods shared the initialized infrastructure, with each CFRAC call rebuilding its own streams, elimination rows and dynamically growing partial-relation tables. Tables start with 32 slots and double at 75% occupancy. At 8,192 iterations the common 16,384-slot upper bound for resident hash capacity applies across the collectors in both dual-stream modes. There is temporary old/new overlap when resizing. All per-input table allocation, initialization and teardown occur inside the timing brackets. No data-dependent preprocessing, advice, or caching across inputs enters any candidate path. [Shared service and initialization](../lp104/service.c) · [Hash tables and stage](stage.c)

## Reproduction

Export the YAFU, FLINT, MPFR, GMP and PARI prefixes and the dynamic loader paths as in the [preceding full-service build](../forms104/bench.md). Run from this directory. The construction uses an unmodified upstream checkout and the classical-score kernel generated by the earlier multiplier experiment.

```sh
out=/tmp/asal-cfrac104-rebuild
mkdir -p "$out"
(cd ../forms104 && sh bench_build.sh "$out/forms")
sh bench_build.sh "$out/forms" "$out/bench"
python3 -B bench_inputs.py --gp "$PARI_PREFIX/bin/gp" > "$out/inputs.tsv"
"$out/bench" < "$out/inputs.tsv" > "$out/bench.tsv"
python3 -B bench_report.py "$out/inputs.tsv" "$out/bench.tsv" > "$out/summary.tsv"
```
