# Native subinterval arithmetic

Both scalar Kleinjung kernels generate their original ordered polynomials using the original full interval length, factor base and multiplier. For physical index i, displacement d, and coefficients A, B, the polynomial value is Q(i) = ((A(i−d)+B)²−kN)/A. The real zeros have indices d+(±√(kN)−B)/A. Floating point is used to pick an interval on the 64-position block grid. All modular roots, polynomial evaluations and returned prime factors retain the native exact calculations. [Geometry](native_geometry.h) · [Build from the pinned sources](native_build.py)

Each selected interval [s,s+w) has a local displacement d−s and modular roots shifted by −s mod p for every factor-base prime, active or available polynomial coefficient prime, and multiplier prime. The shift uses the evaluator’s existing reciprocal floor((2³²−1)/p), with one final correction. Cropping the original blockwise log-score table and translating the tiny-prime pattern preserve the original scores including their byte arithmetic. The scanner and trial division both use the local coordinates. The full polynomial generator retains the unshifted root arrays. In the small kernel, integer index bounds handle primes above half the new interval length in trial division. The ordinary matrix test runs once per polynomial after processing its selected region. Adjacent pieces of a two-window region each receive the native per-scan survivor capacity check. [Window calculations](native_steps.inc)

For a fraction 1/f the implementation selects floor((L/64)/f) blocks, with a minimum of one. The central window is aligned down to the block grid. The one-root window alternates between the negative and positive real roots, restarting at negative on each native retry. The two-root policy divides the selected blocks between the two roots, giving an odd residual block to the right root. Each root-centered start is rounded to the nearest legal block and clamped to the available interval. Overlap results in one window of the same total length centered on the midpoint of the two roots. Native full lengths always allow at least two selected blocks on the timed panel.

## Independent checks

The verification build calculates the ordinary full-polynomial score array, then computes each selected subinterval from its shifted modular roots and compares every byte to its corresponding position in the full array. For each fully smooth or admissible single-residual row before the native hash check, it reconstructs the exact signed integer product of all indexed factors and residual and checks equality to (Ax+B)²−kN with GMP. It also checks the native two- or three-word root representation against |Ax+B|. The accepted output factors are compared to the certified labels. [GMP check](native_audit.inc) · [Driver](native_check.c)

On the first 132-input panel, three geometry calls per input varied the width among halves, quarters and eighths. Across 396 calls, including 582 native attempts, the check compared 128,359,744 bytes from 129,610 generated polynomials and 299,393 exact relations. The native kernel returned both prime factors on 380 calls. All 16 native failures occurred for the central one-eighth policy and the timed complete service charged its fallback. The short-window scratch increased per-kernel context storage by 2,240 bytes at up to 96 bits and 4,296 bytes above 96 bits. The separate checker reserves an additional native-sized full score buffer. [Per-input verification ledger and memory](../results/window104-native-check.tsv)

Build from the repository root with the same library prefixes as used to generate the classical comparison. The builds use a clean pinned YAFU checkout and write to separate directories.

```sh
python3 -B factorization/window104/native_build.py "$YAFU_SRC" "$WINDOW_BUILD" \
  "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX" --check "$CLASSICAL_DIR/stock/libasal_kmpqs.a"
"$WINDOW_BUILD/native_check" < factorization/results/window104-bench-inputs.tsv
```

## Replaying the complement after several polynomials

A second private build adds batches of one, four or sixteen consecutive native polynomials. On the first visit it processes the two-root half of each interval, or the chronological left half for the control. It retains all accepted relations and native matrix state across visits. At the end of a batch it restores the original polynomial coefficients, roots, active-prime mask, and log-score intervals in polynomial order, and processes the unused blocks in ascending index order. Short final batches are flushed before a retry. Matrix factor checks can succeed after either half. A completed pair of visits covers every original block once; a successful final batch may leave unused complementary blocks. [State and index arithmetic](native_replay.inc)

The production build reserves all sixteen polynomial records for every mode. Its small and large kernel contexts occupy 158,328 and 610,608 bytes respectively. Independent warm baseline contexts occupy 120,760 and 537,448 bytes. The benchmark charges copying all live descriptor contents on both save and restore. Every input starts with an empty batch. [Complete replay verification ledger](../results/window104-native-replay-check.tsv)

On a second independent 132-input panel, the native checker ran two replay configurations per input while rotating the batch sizes. All 264 calls returned both certified factors. It checked 67,520,384 bytes, 136,388 exact signed relations and all 17,187 completed complementary visits. The independent audit regenerated the full native score array at both visits, compared its ordered 64-bit hash and marked each 64-position block to check exact nonoverlapping coverage. It also regenerated all 18,078 newly selected polynomials in separate forward-only kernel contexts and checked ordered fingerprints of their coefficients, interval parameters, multiplier and modular roots against the live blocked execution. [Forward-only replay](native_schedule.inc)

```sh
python3 -B factorization/window104/native_build.py "$YAFU_SRC" "$REPLAY_BUILD" \
  "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX" --replay --check "$CLASSICAL_DIR/stock/libasal_kmpqs.a"
"$REPLAY_BUILD/native_check" < factorization/results/window104-bench-replay-inputs.tsv
```
