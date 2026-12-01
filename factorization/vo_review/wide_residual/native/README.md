# Four fixed 200-bit services

The 16 scored products have two labelled 100-bit prime factors. The eight archived products and eight fresh products form separate panels. Index 16 warms every process and contributes to the reported process memory high-water mark. All four services accept only a fixed fixture index. The Rust worker calls the unmodified upstream routines, divides the input by the returned factor with an exact remainder check, and runs the pinned A4 v2 at 128-bit assurance on both factors. It compares the two recovered factors with their independently established labels after stopping the clock. [Inputs](../inputs.tsv) · [Frozen protocol](../protocol.md)

VO stock calls its ordinary public factor entry point. The wide single-large-prime arm changes its existing large-prime multiplier from 26 to 104, keeping the remaining defaults. The double-large-prime arm sets the upstream double-large-prime switch and its exponent to 1.5, starting from the same defaults. Both public settings also change which positions the native sieve examines. A failed parameter trial pays for a full stock retry in the same clock and marks its row. The msiqs arm calls the unmodified serial complete factorizations API through the existing project bridge, which checks that it received two factors. It uses the same common exact-division and A4 endpoint. [Worker](worker.rs) · [Serial bridge](../../measure/ms_bridge.c)

The native VO build uses Clang with `-O3 -DNDEBUG`. The msiqs build uses its previously pinned `-O3 -march=native -falign-loops=32 -UPSIQS` settings. Differences between the two engines include their native arithmetic and compiler settings. The comparison of the three VO settings holds all native objects fixed. All four workers reside in separate processes. The scheduler submits one request at a time, rotates the four arm orders, and shuffles fixture order deterministically each repetition. There are three complete timed calls per arm per scored input. The separate diagnostic work run enables VO counters. Memory is each worker's own Darwin maximum resident set size, including initialization and A4. [Build identity](build.json) · [Scheduler](bench.py) · [Work counters](work.tsv.gz)

The summary takes each input's median complete endpoint time and averages those medians across the panel. Its paired 95% intervals resample whole input pairs 10,000 times. With eight products per panel the intervals describe uncertainty among those inputs. A VO-over-arm ratio above one favors the named arm. [Per-call observations](time.tsv.gz) · [Summary](summary.tsv) · [Process memory](time_rss.json)

Rebuild on macOS with a source-matched VO checkout, msiqs checkout, GMP prefix and A4 bridge. Build artifacts live outside the research tree.

```sh
python3 -B build.py "$BUILD_DIR" "$VO_SOURCE" "$MSIQS_SOURCE" "$GMP_PREFIX" "$A4_LIB" > build.json
python3 -B bench.py pilot "$BUILD_DIR/worker"
python3 -B bench.py time "$BUILD_DIR/worker"
python3 -B bench.py work "$BUILD_DIR/worker"
python3 -B summarize.py
```

The original double-prime arm admitted zero two-prime rows. Its cutoff L^1.5 falls below the square of the largest base prime for the archived fixtures. A post-hoc diagnostic used the full two-prime product range L² on six fixed indices (0,8,1,9,2,10), retaining the same stock objects and common endpoint. In one interleaved call per input with work counters on, it stored 139,664 two-prime rows and visited 57,402 polynomials against 109,206 for stock. The mean measured times were 1,207.125 ms and 269.324 ms respectively. These diagnostic calls use different instrumentation and repetition counts from the main timing panel. [Diagnostic observations](check_double.tsv.gz) · [Fixed-index runner](check_double.py)

```sh
python3 -B check_double.py "$BUILD_DIR" "$A4_LIB" "$GMP_PREFIX"
```
