# Short sieve intervals on individual balanced products

On 132 newly sampled 72–104-bit balanced semiprimes, the fastest root-guided policy took 340.90 µs per complete factorization. It sieved a contiguous half interval around alternating roots. The centred half interval took 426.79 µs and the same independent classical MPQS reference took 272.64 µs. The paired ratio for classical divided by the root-guided policy was 0.800×, with a pointwise 95% interval of 0.770–0.824×. This ratio was 0.787× and 0.813× on the separate seeds. [Frozen protocol](bench_protocol.md) · [Per-seed and width results](../results/window104-bench-summary.tsv)

| Complete method | Full | Half | Quarter | Eighth |
|---|---:|---:|---:|---:|
| Classical MPQS, independent kernel with its ordinary public table | 272.64 | 297.21 | 344.39 | 475.17 |
| Same public interval settings in the patched kernel, window feature disabled | 266.60 | 296.65 | 342.27 | 473.73 |
| Same polynomial schedule, centred window |  | 426.79 | 892.27 | 1,951.89 |
| Same polynomial schedule, alternating root |  | 340.90 | 446.19 | 818.51 |
| Same polynomial schedule, both roots |  | 350.81 | 482.79 | 885.51 |

Times are means of per-input six-run medians, in microseconds. Each seed contributes two products per exact width. Changing the public interval table also changes the polynomial generation parameters. It was faster than each fixed-schedule geometric change at the same fraction. The independent stock kernel averaged 317.17 µs, PARI 761.80 µs and FLINT 1,558.63 µs. Instantaneously choosing the fastest measured MPQS configuration separately for each known input gives 262.19 µs, a descriptive 1.040× against classical on this panel. [Original timings and full returned factors](../results/window104-bench-raw.tsv) · [Certified semiprimes](../results/window104-bench-inputs.tsv)

The both-root half policy visited 29,106,560 positions over 15,201 polynomials. The full disabled path visited 34,293,248 positions over 9,012 polynomials. The both-root eighth policy visited 29,028,928 positions over 49,827 polynomials. The half-interval pair therefore saved 15.1% of the visited positions and required 68.7% more polynomials, each with a fresh set of aligned factor-base roots. The separate fixed-trajectory enumeration measures the change in relation density. [Exact relation census](oracle.md) The centred eighth case required 41 FLINT fallbacks. Every other policy completed all 132 inputs using its native solver. In an optimistic diagnostic that sends those 41 misses directly to classical MPQS and charges zero for the abandoned work, the centred eighth would still take 744.76 µs. All 15,840 timed factorizations and all separate counted runs produced both certified factors. On 396 input-policy combinations the independent native audit agreed with the timed harness’s separate counter run on all five work counters and on fallback status. [Complete work counters and matched comparisons](../results/window104-bench-summary.tsv) · [Driver and policies](bench_modes.h)

A separate complete-coverage experiment retains the missing offsets and returns to them in blocks. It uses 132 additional independently generated inputs. [Complete replay timings](bench_replay.md)

## Measurement and memory

Each method ran on one thread with the same warmed reusable contexts throughout. The driver alternated separate conditioning contexts and rotated methods. It included multiplier selection, setup, root alignment, sieving, extraction, the output checks of the complete driver and any fallback. The initial one-time creation of the two classical kernel contexts took 266.1 µs on this run. The primary benchmark used count-free native objects for timing and a separately linked counted twin for its work ledger. Both share the same factorization logic. The driver compares every returned pair to the independent PARI-certified inputs. [Input generator](../adic104/bench_inputs.py) · [Complete timing driver](../adic104/bench.c)

A deployed statically configured policy needs one set of public parameter tables, 406 bytes. Interleaving the four public table settings takes 1,680 bytes of harness storage, including padding for one unused small-kernel row at each setting. The same patched contexts serve all short-window policies. Their private structures grew from 120,760 to 123,000 bytes for the smaller kernel and from 537,448 to 541,744 bytes for the larger kernel. Common separately allocated native sieve/relation storage has the standard bounds. The full-byte verification build has additional storage and was excluded from elapsed timings. The native builder uses the pinned scalar Kleinjung source and tests the selected interval bytes. [Native implementation](native_build.py) · [Previous native allocation measurements](../batch104/README.md)

## Reproduction

Export YAFU_SRC, GMP_PREFIX, FLINT_PREFIX, PARI_PREFIX and MPFR_PREFIX for the pinned libraries, and make their shared objects visible to the loader. From this directory run the following commands.

```sh
out=/tmp/asal-window-bench-repro
mkdir -p "$out"
python3 -B ../lp104/multiplier_build.py "$YAFU_SRC" "$out/ref" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B native_build.py "$YAFU_SRC" "$out/win" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
sh bench_build.sh "$out/ref" "$out/win" "$out/bench"
python3 -B ../adic104/bench_inputs.py --gp "$PARI_PREFIX/bin/gp" --seeds 105311 105323 > "$out/inputs.tsv"
"$out/bench" < "$out/inputs.tsv" > "$out/raw.tsv"
python3 -B bench_report.py "$out/inputs.tsv" "$out/raw.tsv" > "$out/summary.tsv"
```
