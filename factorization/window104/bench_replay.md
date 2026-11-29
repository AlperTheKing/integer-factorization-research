# Complete factorization with both halves of the sieve

On a second independent panel of 132 balanced 72–104-bit semiprimes, processing the twin-root half first and deferring the complementary half for 16 polynomials took 391.17 µs. The lower-half-first control took 299.16 µs and direct classical MPQS took 256.67 µs. The control-to-priority ratio was 0.765×, with a pointwise paired 95% interval of 0.755–0.775×. It was 0.761× and 0.769× on the two seeds. Both independent cohorts and all four width groups favored direct classical MPQS. [Requested family and frozen controls](bench_replay_protocol.md) · [Verified timings, counts and uncertainty](../results/window104-bench-replay-summary.tsv)

| Complete method | Wall time, µs | Newly generated polynomials | Positions actually marked |
|---|---:|---:|---:|
| Independent classical MPQS | 256.67 |  |  |
| Same patched kernel, ordinary full interval | 251.78 | 8,868 | 33,945,088 |
| Twin-root half only | 329.26 | 14,945 | 28,558,464 |
| Twin-root half first, blocks of 1 | 396.35 | 8,868 | 33,802,240 |
| Twin-root half first, blocks of 4 | 393.13 | 8,949 | 33,747,456 |
| Twin-root half first, blocks of 16 | 391.17 | 9,246 | 33,490,688 |
| Lower half first, blocks of 1 | 286.86 | 8,868 | 33,825,664 |
| Lower half first, blocks of 4 | 293.18 | 8,961 | 33,820,288 |
| Lower half first, blocks of 16 | 299.16 | 9,353 | 33,842,944 |

With 16-polynomial blocks, root priority saved 1.04% of marked positions relative to lower-half priority. Processing and centring the several disjoint ranges cost more than this saving. Against the ordinary full sieve, root priority saved 1.34% of marked positions and incurred 55.4% more elapsed time. These complete timings include all collection, matrix and verified factor output work. The separate oracle evaluates the stopping criterion itself. [Raw repetitions and factors](../results/window104-bench-replay-raw.tsv) · [Fixed-trajectory oracle work](../results/window104-oracle-deferred-summary.tsv)

The fresh panel used the same ordinary prime-pair distribution and contained no duplicate among the 2,700 previously recorded manifest labels checked during generation. Conventional public interval retuning on the independent kernel took 284.30, 331.02 and 436.50 µs at divisors two, four and eight. PARI averaged 711.17 µs, FLINT 1,422.65 µs and untouched stock Kleinjung MPQS 301.21 µs. All 11,880 timed calls obtained the certified pair. Every MPQS configuration completed all 132 inputs without fallback. Picking the fastest known timed MPQS configuration separately for each input, for free, gives 248.75 µs, an empirical 1.032× against direct classical. [Certified fresh panel](../results/window104-bench-replay-inputs.tsv) · [Paired summary](../results/window104-bench-replay-summary.tsv)

The deferred implementation generates each new polynomial once and saves its sieve/evaluator state for the second phase. Each of its complementary windows restores that state and aligns the sieve progressions. The 16 record slots increase private context size over the independent reference by 37,568 bytes in the smaller kernel and 73,160 bytes in the larger kernel. All replay modes share this storage ceiling. [Native replay](native_replay.inc) · [Reference memory measurements and complete driver](bench.md)

## Reproduction

Rebuild references as in the primary report. The following commands use the same library/source prefixes and full-output driver.

```sh
out=/tmp/asal-window-bench-repro
python3 -B native_build.py --replay "$YAFU_SRC" "$out/replay" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
sh bench_build.sh "$out/ref" "$out/replay" "$out/replay-bench" --replay
python3 -B ../adic104/bench_inputs.py --gp "$PARI_PREFIX/bin/gp" --seeds 105389 105401 > "$out/replay-inputs.tsv"
"$out/replay-bench" < "$out/replay-inputs.tsv" > "$out/replay-raw.tsv"
python3 -B bench_report.py --replay "$out/replay-inputs.tsv" "$out/replay-raw.tsv" > "$out/replay-summary.tsv"
```
