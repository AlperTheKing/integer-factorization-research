# How much does the smaller factor change the fastest method?

On blind 112-bit inputs, the retained general TIFA implementation returned two balanced factors in **975.786 µs** on average. With a 32-bit smaller factor in a product of the same width, TIFA's longer ECM policy finished in **125.981 µs**, against **520.182 µs** for the retained general policy. The speed ratio was **4.129×** (paired 95% interval 2.642–5.388). Both policies received only the product. Applying the longer ECM policy indiscriminately also increased the time on balanced products to **1,554.093 µs**. [All methods by width and shape](hybrid_shape-summary.tsv) · [Held-out timing records](hybrid_shape-holdout-cases.tsv.gz)

| Product bits | Smaller prime bits | Fastest fixed policy on the eight held-out products | Winner µs | Retained general µs | Retained / winner |
|---:|---:|---|---:|---:|---:|
| 96 | 20 | Retained general | 23.109 | 23.109 | 1.000× |
| 96 | 26 | One ECM curve, then retained | 95.377 | 129.885 | 1.362× |
| 96 | 32 | Longer TIFA ECM | 170.200 | 204.010 | 1.199× |
| 96 | 48 | Retained general | 298.885 | 298.885 | 1.000× |
| 112 | 20 | One ECM curve, then retained | 122.732 | 131.411 | 1.071× |
| 112 | 26 | One ECM curve, then retained | 173.351 | 279.846 | 1.614× |
| 112 | 32 | Longer TIFA ECM | 125.981 | 520.182 | 4.129× |
| 112 | 56 | Retained general | 975.786 | 975.786 | 1.000× |
| 128 | 20 | One ECM curve, then retained | 245.601 | 248.007 | 1.010× |
| 128 | 26 | Retained general | 272.796 | 272.796 | 1.000× |
| 128 | 32 | Longer TIFA ECM | 358.455 | 978.247 | 2.729× |
| 128 | 64 | Retained general | 3,113.284 | 3,113.284 | 1.000× |

The table selects the smallest measured mean after revealing the generating class. Each cell contains eight independently generated products. Several estimates have wide intervals. For example, the 128-bit products with a 32-bit factor give an interval of 0.991–4.475× for the longer ECM policy. The mean of per-input medians gives equal weight to each product. The individual win counts and intervals for all seven fixed policies are available in the full table. The class is unavailable to the measured dispatcher. [Certified labels and seeds](hybrid_shape-inputs.tsv) · [Measured rankings and uncertainty](hybrid_shape-summary.tsv)

## Input-only routing

We fitted a Rust width dispatcher on 96 different products, with eight examples of each of the 12 classes. Training minimized the mean complete time at each product width across seven fixed methods. These were stock and retained TIFA with the general policy, retained TIFA with the longer ECM policy, one upstream Yamaquasi ECM curve before retained TIFA, mainline msiqs, FLINT's general factorer, and PARI's general factorer. The longer TIFA policy was given to every input in that arm, including balanced products. TIFA 0.5.2 permits an ECM budget of 0.2 of the anticipated sieve cost in its general mode and 1.0 in its unbalanced mode. The other prefix tries one scalar curve with bounds 200 and 7,700. [Training observations](hybrid_shape-train-cases.tsv.gz) · [Complete training means](hybrid_shape-training.tsv) · [Earlier one-curve experiment](rustlib_prefix.md)

Training selected retained general at 96 and 112 bits and the one-curve prefix at 128 bits. On the disjoint held-out equal mixture, directly timed retained-general / routed speed ratios were 0.9954× (0.9897–1.0013), 1.0015× (0.9970–1.0063) and 0.9813× (0.9756–0.9859). In that order, the retained times were 163.972, 476.806 and 1,153.084 µs and the routed times were 164.724, 476.098 and 1,175.032 µs. Merely using total width to select among these seven methods did not yield a repeatable improvement for this mixture. [Frozen input-only policy](hybrid_shape-policy.cfg) · [Complete benchmark](hybrid_shape_study.py)

## Controls and reproduction

Every child received a newline-delimited stream of hexadecimal integers. All observations include input-specific factorization, exact FLINT prime checks on both factors, and multiplication and sorted complete output. The interpreter compared the printed pair to independently PARI-certified labels outside the per-input clock. The eight held-out observations per arm and product came from rotating process order. Development used seven rotations. Each process first solved a separate certified warm-up at that width. There were 4,704 timed outputs on training and 6,144 on holdout, all correct with zero external fallbacks. Sixty-four of the 96 held-out products had a prime cofactor exceeding 64 bits. The benchmark runs on one Apple M5 Max software thread with the official trained TIFA grid at 96 bits and packaged defaults at 112 and 128. The earlier portfolio comparison studied unrestricted integers and three-prime products. These experiments control the size of the smaller factor on semiprimes. [Freeze and build digests](hybrid_shape-freeze.json) · [Shared wide driver](hybrid_range_service.c) · [Earlier portfolio](../portfolio104/README.md)

Build the wide sidecars and the earlier scalar one-curve archive first, then run in an empty output directory. The study checks the frozen source and binary hashes before each phase. It generates distinct train, holdout and warm-up inputs, proves every prime label using PARI and checks for collisions against previously archived inputs. The configuration uses the positive integer product as the only runtime feature. [Build](hybrid_shape_build.py) · [Additional complete-output adapters](hybrid_shape_adapter.c) · [One-curve source](rustlib_prefix_curve.rs)

~~~sh
python3 -B hybrid_shape_build.py "$wide" "$tifa052" "$combined_archive" "$curve_archive" \
  "$flint" "$single_pari_prefix" "$gmp" "$mpfr" "$build"
for step in freeze train fit holdout summary; do
  python3 -B hybrid_shape_study.py "$step" "$build" "$grid" "$libpari" "$results" || exit
done
~~~
