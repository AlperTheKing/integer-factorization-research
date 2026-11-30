# Three Rust changes in TIFA on a second independent panel

With both binaries using the general default, the combined SIQS changes delivered **1.076×** the speed of stock TIFA on 132 fresh balanced semiprimes of 72–104 bits. With both binaries using the documented balanced-input hint the gain was **1.111×**. The first comparison isolates the changes under the general setting on these balanced inputs. The second isolates them under a setting that skips the short ECM prepass. All 6,336 measured factorizations returned the two certified primes without a FLINT fallback. [Summary by width](tail-holdout2-summary.tsv) · [Certified panel](tail-holdout2-inputs.tsv)

| Stock and candidate settings | Stock µs | Candidate µs | Speed ratio | Paired 95% interval | Input wins |
|---|---:|---:|---:|---:|---:|
| Default, default | 253.848 | 235.974 | 1.07574× | 1.06782–1.08382 | 128/132 |
| Balanced, balanced | 220.498 | 198.517 | 1.11073× | 1.10054–1.12136 | 131/132 |
| Default, balanced | 252.113 | 198.087 | 1.27274× | 1.23666–1.30237 | 127/132 |

The third row includes the effect of supplying the balanced-input hint. Each row comes from a separate paired session. Times are arithmetic means of eight-run medians per input. Intervals use within-width paired resampling on this input set. For the 36 inputs at 96–104 bits the same-hint ratios were 1.06891× with default and 1.09635× with balanced. Details, process walls and all observations are available for [default](tail-holdout2-default-cases.tsv), [balanced](tail-holdout2-balanced-cases.tsv) and [cross-setting](tail-holdout2-across-cases.tsv) runs.

The combined candidate uses the scalar Rust [word scanner](scan.rs), the [single-chunk sieve fill](fill.rs) and the [adaptive last candidate batch](tail.md). Two patches affect the same sieve translation unit, so they were composed before compilation. The factoring engine, existing arithmetic libraries and their build settings come from the [stock TIFA comparison](../hasse104/tifa.md). The candidate has the same single software thread and disabled Rust and C compiler vectorizers as the controls.

All four executables, the two harnesses, seeds 108419 and 108421 and all three comparison pairs were frozen before generating this panel. The generator checked for collisions against earlier published input manifests and PARI certified the 264 factor labels. Setting combinations and candidate code were fixed before observing any of the new timings. [Joint freeze](tail-holdout2-freeze.json) · [Timing harness and earlier protocol](bench_protocol.md) · [Second-panel driver](tail_holdout.py)

To reproduce, build the stock and balanced services and the three component builds from their respective source adapters. Then run the following from the directory containing the experiments. The four supplied services must exist before the driver can generate the panel. Its output prefix must be unused. [Balanced bridge](bench_hint.py) · [Scanner build](scan_build.py) · [Fill build](fill_build.py) · [Tail build](tail_build.py) · [Combined link](tail_combine.py)

~~~sh
python3 -B tifa104/tail_combine.py "$TIFA_BUILD" "$TAIL_BUILD" "$SCAN_BUILD" "$FILL_BUILD" \
    "$MERGED_BUILD" "$GMP" "$FLINT" "$MPFR"
python3 -B tifa104/tail_holdout.py "$TIFA_BUILD/tifa-service" "$BALANCED_BUILD/service" \
    "$MERGED_BUILD/service-default" "$MERGED_BUILD/service-balanced" "$LIBPARI" "$OUT/tail-holdout2"
~~~
