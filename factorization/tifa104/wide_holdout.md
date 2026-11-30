# A wider factor-base table on fresh 112–128-bit inputs

Increasing the Rust sieve-fill table limit from 256 to 1,024 entries reduced mean factorization time from **1,937.789 to 1,832.619 µs** compared with the previous three-kernel package. The new package won on 39 of 40 inputs. Its speed ratio was **1.05739×**, with a paired 95% interval of 1.05057–1.06389. Against stock TIFA it won on all 40 inputs, at **1.06723×** (1.05846–1.07590). The earlier scope test found actual factor-base lengths of 310–400 in this size range. [Earlier diagnostics](ext.md) · [Widened implementation and validation](wide_build.py) · [Full summary](wide-summary.tsv)

| Bits | Inputs | Stock µs | Previous package µs | Wider table µs | Previous / wider, paired 95% interval | Stock / wider, paired 95% interval |
|---:|---:|---:|---:|---:|---:|---:|
| 112 | 8 | 1,043.818 | 1,019.435 | 961.708 | 1.06002 (1.04492–1.07521) | 1.08538 (1.05862–1.11478) |
| 116 | 8 | 1,341.315 | 1,320.203 | 1,252.724 | 1.05387 (1.03863–1.06902) | 1.07072 (1.04430–1.09899) |
| 120 | 8 | 1,719.195 | 1,699.307 | 1,614.450 | 1.05256 (1.02682–1.07439) | 1.06488 (1.05168–1.08143) |
| 124 | 8 | 2,242.594 | 2,253.000 | 2,117.474 | 1.06400 (1.05173–1.07784) | 1.05909 (1.03918–1.08102) |
| 128 | 8 | 3,432.190 | 3,396.997 | 3,216.737 | 1.05604 (1.04680–1.06484) | 1.06698 (1.05343–1.07960) |

The holdout used seeds 132853 and 132859, four independent products per seed at each width. PARI certified both distinct factors of exactly half the input width. All three executables, two sampling and timing helpers, the six engine orders and both comparisons were frozen before generation. Each engine occupied each slot twice. In each round a fresh process per engine handled the same 40 inputs. Across rounds the order of inputs was reversed and rotated. Engines received only the integer and balanced-input hint, with built-in parameters, one TIFA thread and one FLINT thread. All 720 calls returned both certified factors, with zero fallbacks. [Freeze](wide-freeze.json) · [Certified inputs](wide-inputs.tsv) · [All observations](wide-cases.tsv) · [Run receipts](wide-runs.tsv)

Times are arithmetic means of six-run median wall times per input. The primary comparison pairs the previous package with the wider table. The secondary comparison pairs stock TIFA with the wider table. The percentile interval uses 4,000 resamples of paired inputs within their width. It describes variation among the synthetic balanced products in this test on one machine. [Protocol and analysis code](wide_study.py)

To reproduce, prepare the two extended services from the [scope study](ext.md), then build the wider candidate using the earlier scope panel for score validation. Use a fresh writable prefix for the three-way experiment. The generator permits an existing checked-in copy of its own panel only after comparing all bytes to regenerated, certified records. It checks disjointness against the other input manifests.

~~~sh
python3 -B wide_build.py "$TIFA_BUILD" "$EXT_BUILD" "$TAIL_BUILD" "$SCAN_BUILD" \
  "$GMP" "$FLINT" "$MPFR" "$WIDE_BUILD" ext-inputs.tsv
for action in freeze generate time summarize
do
  python3 -B wide_study.py "$action" "$EXT_BUILD/stock" "$EXT_BUILD/merged" \
    "$WIDE_BUILD/service" "$LIBPARI" "$OUT/wide" || exit 1
done
~~~
