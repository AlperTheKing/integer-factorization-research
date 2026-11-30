# Reading the polynomial roots directly in a single sieve chunk

Reading the current polynomial’s roots directly gave a small further improvement over the earlier merged TIFA build. On 132 new 72–104-bit balanced semiprimes, using the same machine-tuned SIQS parameters on each side, the revised code was **1.008×** as fast as the merged default and **1.017×** as fast as the merged balanced setting. Against stock TIFA with the same table and mode, the ratios were **1.103×** and **1.124×**. [Frozen inputs](reflect-holdout-inputs.tsv) · [All pairwise comparisons](reflect-holdout-summary.tsv) · [Stock tuning experiment](tune.md)

| Input information supplied | Tuned stock, µs | Prior merged, µs | Direct roots, µs | Prior merged / direct roots | Stock / direct roots |
|---|---:|---:|---:|---:|---:|
| Integer alone | 272.295 | 248.657 | 246.766 | 1.0077 [1.0034, 1.0117] | 1.1034 [1.0949, 1.1122] |
| Balanced-input hint for all | 232.957 | 210.851 | 207.231 | 1.0175 [1.0100, 1.0238] | 1.1241 [1.1140, 1.1341] |

The revised code won 74 of 132 per-input medians against the previous default build and 100 of 132 in balanced mode. For all three methods, the median time for a fresh service to process the complete panel was respectively 44.891, 41.019 and 40.827 ms in default mode and 37.127, 34.476 and 34.181 ms with the hint. The differences include any effect of the rebuilt binary’s code layout. The experiments used one software thread on an Apple M5 Max. [Individual observations, compressed TSV](reflect-holdout-cases.tsv.gz) · [Complete process measurements](reflect-holdout-runs.tsv)

## Why the same sieve positions are reached

TIFA’s general sieve copies polynomial roots into mutable arrays. Each array entry gives the next hit relative to the current chunk. Advancing the root past a chunk supplies the starting point for the next one. The merged Rust path handles a half interval in one chunk when buckets are disabled and the factor base has at most 256 entries. Its scoring loop holds the advancing root in a local variable. No later chunk consumes that position. [Existing scalar fill](fill.rs) · [C integration](fill_build.py)

Let $r$ be either root in $[0,p)$. A positive-half slot $i$ corresponds to polynomial input $x=i$, so its first hit is $i=r$. A negative-half slot corresponds to $x=-i-1$, so its first hit is $p-1-r$. Each subsequent hit adds $p$. The direct-root path chooses one specialized loop per half. It skips the two initial root copies, the dense reflection when switching to the negative half, and the two copies after switching polynomials. Polynomial generation and the update of the first sieved prime still run. Only the active ranges between excluded primes read the roots. All other sieve contexts use the earlier mutable-array path. [Root reflection](reflect.rs) · [Patch and build](reflect_build.py)

The signed-coordinate oracle painted both roots of every active prime independently, using $x=r,r+p,\ldots$ on the positive half and $x=r-p,r-2p,\ldots$ on the negative half. All **91,454,088 score bytes** matched on the 132 development numbers. This covered 6,434 positive and 6,372 negative halves. Additional tests placed invalid sentinels in skipped root entries, exercised equal roots, and forced large factor bases and several chunks through the native path. These last two configurations verified both certified factors on each of two control inputs. [Oracle](reflect_oracle.c) · [Sentinel test](reflect_tests.rs) · [Counts by path](reflect-check.tsv)

## Measurement and reproduction

The development comparison used eight paired runs and the same official grid on both balanced services. The mean per-input median fell from 210.946 to 208.309 µs. We then froze three implementations in both policies before generating the independent panel using seeds 114211 and 114223. The original generator checked disjointness against stored manifests and certified each prime with PARI. Within each policy the six service orderings each occurred once. The table averages per-input medians. Brackets give 95% paired bootstrap intervals with resampling within each width. All 4,752 holdout results matched both sorted prime labels, with zero fallbacks. [Development summary](reflect-dev-summary.tsv) · [Frozen hashes and seeds](reflect-holdout-freeze.json) · [Holdout driver](reflect_holdout.py)

Build from the experiments directory using the stock and earlier merged artifacts from the previous study. Supply new output directories. The official table must be saved under its native filename `siqs.tuning`. [Earlier merged build](tail_combine.py) · [Official grid file](tune-grid.tuning)

```sh
python3 -B tifa104/reflect_build.py "$STOCK_BUILD" "$MERGED" "$TAIL" "$SCAN" "$FILL" \
  "$REFLECT" "$GMP" "$FLINT" "$MPFR"
python3 -B tifa104/reflect_build.py "$STOCK_BUILD" "$MERGED" "$TAIL" "$SCAN" "$FILL" \
  "$CHECK" "$GMP" "$FLINT" "$MPFR" --check
python3 -B tifa104/reflect_check.py "$CHECK/service-balanced" tifa104/tune-grid.tuning
python3 -B tifa104/reflect_bench.py "$MERGED/service-balanced" "$REFLECT/service-balanced" \
  "$GRID/siqs.tuning" reference104/replication-inputs.tsv "$OUT/dev"
python3 -B tifa104/reflect_holdout.py "$STOCK_DEFAULT" "$STOCK_BALANCED" "$MERGED" "$REFLECT" \
  "$GRID/siqs.tuning" "$LIBPARI" "$OUT/holdout"
```

Replaying the holdout leaves the archived manifest in place. The driver regenerates all 132 products and factor labels from the two frozen seeds, checks them against the stored rows, and writes results into the new output directory.
