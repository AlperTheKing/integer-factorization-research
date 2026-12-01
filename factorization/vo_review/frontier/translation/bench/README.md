# Complete factorization on balanced 130-bit inputs

The combined character selector and square-root lookup returned a complete factorization in **2.779 ms** on 30 fresh products of two 65-bit primes, compared with **2.845 ms** for default VO208. That is **2.30% less elapsed time**. The paired stock-to-combined ratio was **1.0235×**, with a descriptive 95% input-bootstrap interval of **1.0211–1.0258×**. The combined method finished sooner on all 30 inputs. The two previously used sets gave ratios of 1.0221× on ten inputs and 1.0248× on twenty inputs. [All complete timings](summary.tsv) · [Paired comparison by panel](ratios.tsv)

| Full service, fresh panel | Mean per-input median, ms | Stock / candidate within matching VO build |
|---|---:|---:|
| Stock VO, default build | 2.845 | 1.000× |
| Character selector, default | 2.822 | 1.008× |
| Character selector and root lookup, default | 2.779 | 1.024× |
| Stock VO, scalar build | 2.955 | 1.000× |
| Character selector, scalar | 2.938 | 1.006× |
| Character selector and root lookup, scalar | 2.881 | 1.026× |
| msiqs, native serial | 3.451 | |
| TIFA 0.5.2, stock general policy | 3.800 | |

The six VO builds, msiqs and TIFA each ran six times on 60 measured integers. Eight separate initial warm-up calls used index zero. All 2,880 timed results returned the two certified factors and passed both A4 checks. The native tables contain only the products. In separate diagnostic runs the six VO builds preserved the work counters on all 61 fixtures. This experiment measures warm one-worker performance on an Apple M5 Max. Core placement and unrelated OS activity were uncontrolled. [All 2,880 calls](calls.tsv.gz) · [Timing rules](protocol.md) · [Native equivalence checks](../native/check.json)

In separate fresh processes, peak resident growth over the A4-warmed baseline was 7.94–8.00 MiB for the combined default build and 7.83–7.84 MiB for stock default. Loading and explicitly initializing these libraries took 4.10–4.13 ms and 3.70–3.87 ms, respectively. There were two observations per configuration. The resident measurements include library pages and touched allocator pages. They exclude memory reused below a previous high-water mark. These observations also cover the first complete call and all 30 fresh inputs. [Raw process memory and setup observations](memory.tsv)

For a batch of the same 30 fresh products, the combined default service took **82.779 ms** with one resident worker and **43.128 ms** with two, a throughput ratio of **1.919×**. Stock took **84.879** and **44.162 ms**, respectively, or **1.922×**. At two workers the stock/combined ratio was **1.0240×**. All 720 timed outputs passed verification. A paired resampling interval over the six repeated batches was **1.0173–1.0269×**. Each worker processed separate integers. These are repeated timings of the same inputs and do not measure multi-worker latency of a single factorization. [All batch times](batch.tsv) · [Paired repeat summaries](batch-summary.tsv)

Run the stock reference build against the pinned upstream checkouts and the single-worker native TIFA 0.5.2 build from the earlier release comparison. Use the fixed-index VO libraries built by the neighboring character study. The timing and memory drivers check the stock, native and A4 library identities before loading. [Reference build and pins](build.json) · [TIFA release build](../../../width130/join/native/release052.py) · [Character-table build](../native/build.py)

```sh
python3 -B build.py --out "$REFS" --ms "$MSIQS_SOURCE" --tifa-src "$TIFA_SOURCE" --tifa-build "$TIFA_BUILD" --gmp "$GMP" > build.json
python3 -B run.py time --native "$NATIVE" --refs "$REFS" --a4 "$A4"
python3 -B run.py analyze
python3 -B memory.py --native "$NATIVE" --refs "$REFS" --a4 "$A4"
python3 -B batch.py time --native "$NATIVE" --refs "$REFS" --a4 "$A4"
python3 -B batch.py analyze
```
