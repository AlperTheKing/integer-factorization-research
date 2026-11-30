# A measured bit-width switch for balanced 112–192-bit semiprimes

On 120 new generated semiprimes, a Rust selector used the retained TIFA engine below 150 bits and embedded msiqs at 150 bits and above. Its complete one-thread calls averaged **59.173 ms**, versus 73.856 ms for retained TIFA, 59.226 ms for mainline msiqs and 59.367 ms for embedded msiqs. Stock TIFA took 74.535 ms. The ratio versus retained TIFA was **1.248×** (paired 95% interval 1.206–1.294). The best fixed alternative, mainline msiqs, was statistically tied with the selector at **1.0009×** (0.9995–1.0023). The advantage from matching the engine to the width depends on the distribution of inputs. [All width means](hybrid_range-widths.tsv) · [Paired ratios](hybrid_range-ratios.tsv) · [Official TIFA release](https://pypi.org/project/tifa-factor/0.5.2/)

| Input bits | Stock TIFA, ms | Retained TIFA, ms | Mainline msiqs, ms | Embedded msiqs, ms | Measured selector, ms |
|---:|---:|---:|---:|---:|---:|
| 112 | 1.132 | 1.054 | 1.201 | 1.193 | 1.062 |
| 128 | 2.825 | 2.616 | 2.853 | 2.843 | 2.616 |
| 144 | 9.172 | 8.629 | 8.249 | 8.307 | 8.611 |
| 152 | 15.266 | 14.544 | 14.254 | 14.415 | 14.283 |
| 160 | 29.142 | 28.878 | 25.731 | 25.785 | 25.741 |
| 168 | 48.998 | 48.525 | 40.455 | 40.487 | 40.337 |
| 176 | 76.736 | 75.671 | 73.124 | 73.506 | 73.343 |
| 180 | 111.672 | 110.682 | 89.947 | 90.438 | 89.098 |
| 184 | 157.737 | 156.427 | 123.651 | 124.006 | 124.267 |
| 192 | 292.670 | 291.538 | 212.794 | 212.687 | 212.371 |

Each width has twelve different inputs. Retained TIFA had the lowest fixed-engine mean at 112 and 128 bits. Mainline msiqs had the lowest fixed mean from 144 through 184 bits among the sampled widths. Embedded msiqs led narrowly at 192 bits. The 144- and 152-bit boundaries remain uncertain on twelve inputs. At 176 bits mainline beat retained TIFA on eleven inputs, with an influential slow msiqs case. Each comparison at 160, 168, 180, 184 and 192 bits had a paired interval excluding equal times for the measured selector versus retained TIFA. These are implementation and machine results on balanced products. [All four observations per input and engine](hybrid_range-holdout.tsv.gz) · [Certified holdout](hybrid_range-inputs.tsv)

Relative to embedded msiqs, the measured selector ratio is 1.0033× (1.0019–1.0047). Replacing each selector time with its selected engine’s own direct-call median gives 59.362 ms, within 0.005 ms of always using embedded msiqs over this distribution. The direct and routed runs use separate processes; scheduling and between-run variation affect these small differences even when the same engine is selected. The direct means at each width reflect the large absolute cost of the 184- and 192-bit cases.

## How the threshold was chosen

Eight pre-existing balanced inputs at each of 112, 120, 128, 140, 160, 180 and 200 bits provided 56 training cases. PARI reproved the primality of both factors and the harness reconstructed every input. Each of the four engines ran every training number twice in reverse orders. We considered every fixed engine and every single switch between two different engines at a midpoint between consecutive training widths. For each candidate, we computed the ratio of its selected mean time to the fastest measured mean within each width, then averaged these seven ratios with equal weights. The minimizing rule used retained TIFA through 149 bits and embedded msiqs thereafter. The 150-bit cutoff lies halfway between the 140- and 160-bit training points. The size and factor labels of the test inputs were generated after the routing rule was written. At runtime the label and factor sizes are unavailable. [Training cases](hybrid_range-training-inputs.tsv) · [Training times](hybrid_range-training-widths.tsv) · [Raw training runs](hybrid_range-training.tsv.gz) · [Frozen route](hybrid_range-route.cfg)

For the independent holdout we drew two equal-bit-length odd primes by rejection sampling and kept products with the prescribed bit length. Three independent seeds generated four cases per width; PARI certified each prime. The test inputs differ from the archived training corpus and prior factorization panels. Every engine received only the hexadecimal modulus. Rust dispatch runs inside the timed bound and reads the actual GMP bit length. All native paths obtained both factors, checked exact primality with FLINT, checked their product, and sorted the factors before the clock stopped. The common FLINT complete fallback also lies inside the timed path. All 448 training calls and 2,400 holdout calls succeeded without fallback. [Frozen protocol and hashes](hybrid_range-freeze.json) · [Selector](hybrid_range.rs) · [Common service](hybrid_range_service.c) · [Matched study](hybrid_range_study.py)

The TIFA 0.5.2 services use their compiled SIQS parameters with an empty external tuning directory. Both get the public general-input hint. The retained library incorporates the previously tested scalar Rust sieve modifications and packed factor-base product. The independent references are the main development version and the distinct embedded implementation from the same upstream msiqs commit. Both used their default policies and one thread. All adapters use the same GMP/FLINT libraries; neither loop nor SLP vectorization was enabled in the tested factoring kernels. Each engine has isolated library symbols and each service loads only the libraries needed for its route. This prevents serial symbol collisions while making the routed process pay the memory cost of both loaded components. [Retained package](../tifa104/root_product_study.md) · [Pinned msiqs library API](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.h) · [Pinned embedded msiqs](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/embedded/README.md) · [Adapters](hybrid_range_adapter.c)

Each holdout cell reports the mean of within-input wall-time medians across four interleaved service runs. Pooled intervals resample inputs within each width 4,000 times. Widths have equal input counts. The clock starts after parsing the input and stops before serializing results. On three additional fresh processes with one input from each width, median peak resident memory was 26.94 MiB for stock TIFA, 25.59 MiB for retained TIFA, 11.19 MiB for mainline msiqs, 10.95 MiB for embedded msiqs, and 12.91 MiB for the mixed service. These measurements include the executable, loaded libraries and their allocations. [Peak process RSS](hybrid_range-rss.tsv)

## One and six independent workers

Thirty distinct held-out inputs, three per width, went through four services in both one-process and six-process configurations. Each batch paid for routing, preparing the shards, launching fresh processes, serializing inputs, factoring, collecting outputs and process exit. The parent checked the resulting factors against the certified labels after stopping its batch clock. All 1,920 outputs from 64 batches were correct with zero external fallbacks. Each input ran on one thread and six workers handled different inputs concurrently. [Predeclared schedule](hybrid_range-batch-freeze.json) · [Raw batches](hybrid_range-batch-runs.tsv) · [Individual factors](hybrid_range-batch-factors.tsv.gz)

| Engine | One worker, inputs/s | Six workers, inputs/s | Six / one, median batch throughput |
|---|---:|---:|---:|
| Retained TIFA | 13.48 | 61.09 | 4.532× |
| Mainline msiqs | 17.06 | 83.10 | 4.872× |
| Embedded msiqs | 17.05 | 83.23 | 4.882× |
| Measured selector | 17.07 | 83.91 | **4.914×** (4.867–4.985) |

The hybrid's six-worker advantage over retained TIFA was 1.373× (1.236–1.408). Versus mainline and embedded msiqs the ratios were 1.010× (0.994–1.015) and 1.008× (0.997–1.013). Each method got the same width-based load-balancing rule, estimating costs by log-linear interpolation between the lowest measured direct times in the training widths. The scheduler assigned longer estimated jobs first to the least-loaded worker and rotated ties by seed. The maximum predicted worker cost was 1.0001× the minimum in these six-worker batches. Actual loads vary with inputs. Intervals resample the eight matched batches and describe timing repeatability on this panel. [All intervals](hybrid_range-batch-summary.tsv) · [Worker loads](hybrid_range-batch-shards.tsv) · [Whole-batch runner](hybrid_range_batch.py)

## Reproduction

Use macOS on Apple Silicon, a C compiler, Rust, PARI, FLINT, GMP, and the corresponding upstream stock and retained static archives. The builder pins the mainline and embedded msiqs source commit and exports a single adapter symbol from each library. All measured source and binary hashes are in the protocol. The following reconstruction uses the published training manifest to recover the 40 historical wide samples selected from the larger corpus. The study automatically adds the 16 published 112- and 128-bit cases. The original run additionally checked fresh numbers against the full historical corpus. Use fresh build and result directories. [Builder](hybrid_range_build.py) · [Published 112/128-bit inputs](../tifa104/joint_holdout-inputs.tsv)

~~~sh
python3 -B - <<'PY'
import csv
with open("hybrid_range-training-inputs.tsv") as f, open("/tmp/range-training.tsv", "w") as out:
    w = csv.writer(out, delimiter="\t", lineterminator="\n")
    w.writerow(("bits","idx","N","p","q"))
    for r in csv.DictReader(f, delimiter="\t"):
        if r["seed"] == "0":
            w.writerow([r["bits"],r["id"]]+[int(r[k],16) for k in ("n_hex","p_hex","q_hex")])
PY
python3 -B hybrid_range_build.py "$release" "$combined_archive" "$msiqs" "$flint" "$gmp" "$mpfr" "$build"
for action in freeze training train choose new measure summary rss; do
  python3 -B hybrid_range_study.py "$action" "$build" "$pari" /tmp/range-training.tsv "$results" || exit
done
for action in freeze measure summary; do
  python3 -B hybrid_range_batch.py "$action" "$build" "$results" || exit
done
~~~

The measured router can also be run directly with a hexadecimal modulus per line on standard input. Point `TIFA_TUNING_DIR` at the empty directory produced by the builder. The benchmark wrapper expects products of two distinct primes.

~~~sh
TIFA_TUNING_DIR="$build/empty" "$build/runner" "$build" hybrid "$results/hybrid_range-route.cfg"
~~~
