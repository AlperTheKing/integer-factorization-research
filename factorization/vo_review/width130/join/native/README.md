# Single-worker TIFA prefix with a VO208 root split

The five complete services use TIFA 0.5.1's general dispatcher on the same list of 181 indexed, 130-bit products. TIFA's trial division, primality and perfect-power checks run first. The root prepass tries its base-2 p−1 plan and then up to 0, 2, 4, 7 or 11 stock ECM curves in their original order. On a miss the existing VO208 sieve returns a candidate proper divisor. The adapter checks its range and divisibility and passes both parts to the same TIFA recursive collector that services a successful ECM split. A VO miss continues into the ordinary TIFA SIQS path. [Native bridge](bridge.c) · [Exact source modifications](build.py)

Each cap is a complete level prefix. The root sets the scheduler’s existing target parameter to 0, 15, 20, 25 or 30. An upstream level is eligible while its nominal factor width minus five is below that target. The same cost budget and early-success rule apply. The four ECM levels contain 2, 2, 3 and 4 curves. Below the 130-bit root the upstream dispatcher and all its bounds apply unchanged. Every strict divisor of a listed product has fewer than 130 bits. [Scheduler and effective bounds](../../../first_factor/trace/README.md)

Each dylib has a distinct install name and a private copy of the native TIFA objects. The timed variants compile the original curve scheduler without instrumentation. Their symbol tables export the three fixture functions for initialization, index-based complete factorization and shutdown. A process that loads one arm retains one VO208 context and TIFA’s usual lazy-initialized schedule. The published build recipe links the stock object files, compiles its two dispatcher edits in a temporary copy, and compiles the supplied VO208 C file with Clang `-O3`. The recipe checks the object-set digest, upstream source and library digests, VO header and fixture table. The table passed to native code contains only the integers. Building requires the cited upstream dependencies, including the TIFA 0.5.1 sources and their original native objects. [Build record](build.json) · [Upstream release](https://pypi.org/project/tifa-factor/0.5.1/)

## Route verification

The parallel set of observed binaries records the first native root method and actual number of root curves attempted. Each ordinary binary and its observed twin must return the two exact labels. A failed schedule must use exactly its cap. If p−1 or an ECM curve hits in the full schedule, every prefix that contains it must report the same method and number of curves. Shorter prefixes must reach VO, and a VO miss must fall through to SIQS. Invalid fixture index 181 is rejected. [Verifier](check.py) · [Training routes, including the separate warm-up](paths_train.tsv)

[Held-out route validation](paths_holdout.tsv) covered 120 products and 1,200 calls to the ordinary and observed binaries. The p−1 prepass split 23 roots. ECM contributed 12, 16, 20 and 24 more at successive caps. VO208 split the remaining 73 roots after all eleven curves.

In the 60 training inputs, p−1 split 11 roots. The cumulative number of additional roots split by ECM was 2, 4, 7 and 12 after the four successive caps. The remaining roots split successfully in VO208.

Run within this directory. The upstream trees must be supplied separately. The scripts find `neon-factor/src` and `claude-factor/baselines/build/{tifa-src,tifa-native}` beneath the project root or its parent. Alternatively set `VO_JOIN_DEPENDENCIES` to the absolute directory containing both trees. The 0.5.1 object set and GMP installation must match the pinned native build. Use the trained choice and recorded freeze before checking the held-out routes.

```sh
python3 -B build.py --out /tmp/vo-join130-native > build.json
python3 -B check.py --out /tmp/vo-join130-native --split train > paths_train.tsv
python3 -B check.py --out /tmp/vo-join130-native --split holdout > paths_holdout.tsv
```

## Native TIFA 0.5.2 control

The supplementary comparison rebuilds the PyPI 0.5.2 source archive with native Clang Release flags and the same GMP and CMake options as the 0.5.1 native build. The previously cached 0.5.2 reference disabled vectorization and sieve grouping. The two new libraries use freshly compiled stock 0.5.2 objects, distinct install names and the same fixed-index ABI as the primary comparison. Source inspection of `ecm_schedule.c` in this verified sdist gives a 130-bit budget of 671.656 modeled µs (0.2 times the log-interpolated SIQS cost). Three-limb costs use factor 1.82. The first 2 + 2 + 3 + 4 curves use 517.426 units cumulatively. The next seven-curve level would raise this to 1,503.502. The general prepass passes `partial_last_level=false`, so a miss tries exactly eleven curves. The elliptic-curve point arithmetic in 0.5.2 uses its own implementation. The stock service invokes the complete general API. The joined service preserves the 0.5.2 native prepass unmodified and replaces the root terminal SIQS by the same checked VO208 split and TIFA collector. Both services reproduced the exact prime pair on the separate warm-up and all 60 training fixtures before the supplementary clocks started. [Published source](https://pypi.org/project/tifa-factor/0.5.2/) · [Pinned build receipt](release052.json) · [Build recipe](release052.py)

After building the primary adapters and their fixed input header, run the supplement with the archived 0.5.2 source distribution.

```sh
python3 -B release052.py --out /tmp/vo-join130-native --archive /tmp/tifa104-upstream-052.tar.gz > release052.json
```
