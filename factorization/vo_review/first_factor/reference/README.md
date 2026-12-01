# Single-worker measurements on matched 130-bit products

Stock general-policy TIFA had the lowest mean time to return the complete factorization in each of the three groups. Its lead over default VO grew from 2.06× on products with one 32-bit factor to 5.13× on products with four 32–33-bit factors. TIFA finished before VO on 14, 19 and 20 of the 20 products respectively. Each group contains the same 20 smallest prime factors. [Fixed inputs](../inputs.tsv) · [Paired comparisons](ratios.tsv)

| Timed service, ms | One small prime | Two small primes | Four small primes |
|---|---:|---:|---:|
| Complete TIFA | 1.311 | 0.839 | 0.578 |
| Complete default VO | 2.703 | 2.974 | 2.965 |
| Complete native msiqs | 3.353 | 3.386 | 3.408 |
| Complete FLINT | 8.403 | 7.082 | 6.843 |
| First proper split, TIFA | 1.236 | 0.367 | 0.136 |
| First proper split, default VO208 | 2.634 | 2.622 | 2.570 |

TIFA returned a first split 9.09× sooner on average with four small primes than with one. The matched-block percentile bootstrap interval was 4.60–15.26×, and four small primes gave the shorter time in 19 of 20 blocks. The complete service showed a smaller mean ratio of 2.27× (1.20–3.45×). Four small primes gave the shorter complete time in only 9 of 20 blocks. A few slow two-prime products account for the difference between the average and the per-block wins. Default VO208's first-split times differed little across the same groups. Its one-to-four ratio was 1.025× (0.968–1.084×). The intervals resample the twenty matched blocks 10,000 times, calculating the ratio of the two mean per-input medians on every draw. They describe variation across this panel. [Per-call data](calls.tsv.gz) · [Summary](summary.tsv) · [Bootstrap calculation](ratios.py)

## Timed work

Each native adapter receives an index into a table containing only the products. Each of the 60 products was presented four times to each service. We shuffled product order for each repetition and rotated service order within each product. We warmed each service on one product per shape before timing. Each table entry averages the twenty per-input medians. The four complete services use their original APIs, including the recursive CLI collector for serial msiqs. Their wall clocks include retrieval, sorting, exact product reconstruction and the same A4 primality check on all leaves. All 960 complete outputs matched their certified labels, and all 2,880 leaf checks returned A4 status 2. The checks against the labels ran after timing. [Timing driver](bench.py) · [Complete adapters](../../multi_leaf/reference/bridge.c)

The first-split services return one nontrivial divisor. The clock includes retrieval of the divisor, exact division for the cofactor and product reconstruction. We checked all 480 pairs against the products of subsets of the certified labels. TIFA used its native `FIND_SOME_FACTORS` mode with `TIFA_FACTOR_RANDOM` and one worker. In this mode, `process_found_factors` returns `SOME_FACTORS_FOUND` directly. TIFA can supply more than one value internally. The adapter returns the first proper candidate. Default VO used `vo_siqs208_factor` directly. The msiqs partition call can continue refining factors using more dependencies, so the table includes its complete service. [Matched adapter](bridge.c) · [Earlier msiqs partition audit](../../multi_leaf/reference/README.md)

We used the same single-worker native builds as the earlier comparison on this Mac. The benchmark ran after the local trace worker yielded the CPU. OS core placement and background system load were uncontrolled. The factor widths and selection condition for the four-prime products limit extrapolation from these twenty blocks. [Panel protocol](../protocol.md) · [Source and native library digests](build.json)

## Reproduction

Run from this directory on macOS with the source and library locations used by the [previous native comparison](../../multi_leaf/reference/README.md).

```sh
python3 -B build.py --out "$BUILD" --vo "$VO_SOURCE" --ms "$MSIQS_SOURCE" --tifa-src "$TIFA_SOURCE" --tifa-build "$TIFA_BUILD" --flint "$FLINT" --gmp "$GMP" --a4 "$A4_LIB" > build.json
python3 -B bench.py --build "$BUILD" --a4 "$A4_LIB"
python3 -B ratios.py > ratios.tsv
```
