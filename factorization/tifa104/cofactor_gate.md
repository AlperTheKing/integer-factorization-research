# Cost of lowering the native SIQS candidate threshold

Lowering the native threshold by four increased mean factorization time by **8.3% at both 80 and 120 bits**. Lowering it by eight increased time by **43.7% at 80 bits and 40.9% at 120 bits**. Both changes reduced the number of sieve fills, but they admitted many more candidates for smoothness testing. The native cutoff was faster on every per-input median in all four comparisons. [Pairwise summary](cofactor_gate-summary.tsv) · [Input timings](cofactor_gate-cases.tsv.gz)

| Bits | Actual cutoff | Native LP | Mean µs | Native time / arm time (paired 95% interval) | Filled halves, all 8 inputs | Candidates offered | Smoothness batches |
|---|---:|---|---:|---|---:|---:|---:|
| 80 | 30 | Off | 84.065 | 1.00000 | 287 | 3,557 | 25 |
| 80 | 26 | Off | 91.073 | 0.92305 (0.88973–0.95744) | 248 | 8,009 | 56 |
| 80 | 22 | Off | 120.825 | 0.69576 (0.67500–0.71600) | 224 | 20,224 | 145 |
| 120 | 45 | On | 1,309.271 | 1.00000 | 1,560 | 18,445 | 63 |
| 120 | 41 | On | 1,417.688 | 0.92353 (0.90263–0.94308) | 1,194 | 34,084 | 119 |
| 120 | 37 | On | 1,845.268 | 0.70953 (0.68181–0.73999) | 970 | 67,489 | 231 |

At 120 bits, the larger change avoided 590 half fills, from 46.80 to 29.10 million marked positions. It also sent 49,044 additional candidates to the downstream smoothness routine. These counts measure the native score and native relation collector together for fixed cutoffs. They leave open whether a different screening rule can identify productive candidates more selectively. [Per-input fill and candidate counts](cofactor_gate-counts.tsv)

All timed arms used the same expanded BALANCED service executable on the eight 80-bit and eight 120-bit products of the joint panel. The 80-bit control used the official grid. The 120-bit control ran with an empty tuning directory and the native built-in parameters. For the 120-bit alternatives, a native probe obtained the values *after* the default threshold adjustments. We wrote those values to a single native configuration row and subtracted four or eight from the threshold only. At 80 bits we changed that same field in a copy of the official grid. A separate instrumented executable inspected the threshold actually set on each sieve, the large-prime flag, six other SIQS fields, the linear algebra method and the single-chunk allocation. All 48 diagnostic runs returned the certified factors in one context apiece. [Actual context settings](cofactor_gate-contexts.tsv) · [Frozen binaries, tables and protocol](cofactor_gate-freeze.json) · [Certified panel](joint_holdout-inputs.tsv)

The timing harness used all six engine-order permutations at each width and a common rotated and reversed input sequence. Each of the 288 timed calls returned both certified factors without fallback. The table averages each input's six-run median wall time. Percentile intervals use 4,000 paired resamples of the eight inputs at that width. The intervals address input variation on this panel. [Round receipts](cofactor_gate-runs.tsv) · [Study harness](cofactor_gate.py)

~~~
python3 -B cofactor_gate_build.py "$TIFA_BUILD" "$EXPANDED_BUILD" "$EXT_BUILD/driver.c" \
  "$GMP" "$FLINT" "$MPFR" "$OUT/diagnostic"
for action in prepare count time
do
  python3 -B cofactor_gate.py "$action" "$EXPANDED_BUILD/service" "$OUT/diagnostic" \
    "$OUT/configs" "$OUT/gate" || exit 1
done
~~~
