# Retained TIFA throughput at 100–104 bits

On two panels of 100 independently sampled balanced semiprimes, the retained scalar TIFA 0.5.2 implementation factored a single input **1.080× and 1.084× faster** than native stock under the general-input API. When six single-thread processes handled independent numbers, the complete batch ran **1.035× and 1.043× faster** than stock. Moving the retained implementation from one process to six multiplied its own batch throughput by **3.574× and 3.555×**. The test used the same general services and tuned grid as the direct multiplier comparison. [Frozen settings and digests](combined_batch100-freeze.json) · [Per-metric intervals](combined_batch100-summary.tsv)

| Metric | Panel A | Panel B |
|---|---:|---:|
| One-worker mean core latency, stock / retained | 487.59 / 451.45 µs | 473.48 / 436.74 µs |
| Stock / retained core latency, 95% interval | 1.0801 (1.0717–1.0884) | 1.0841 (1.0750–1.0936) |
| One-worker batch throughput, stock / retained | 1,865 / 1,992 per s | 1,910 / 2,055 per s |
| Six-worker batch throughput, stock / retained | 6,881 / 7,121 per s | 7,006 / 7,306 per s |
| Retained / stock throughput with six workers, 95% interval | 1.0348 (1.0288–1.0402) | 1.0429 (1.0374–1.0494) |
| Retained six-worker / one-worker throughput, 95% interval | 3.5739 (3.5480–3.5893) | 3.5552 (3.5235–3.5666) |

Each batch began with one fresh process for all 100 inputs or six fresh processes for interleaved shards of 16 or 17 inputs. The parent-side clock covered worker startup, reading shard input, complete factorizations, output collection, and worker exit. Shard preparation and a separate parent check of every output row fell outside the batch clock. Each service passed only the integer to the general API, and each result was checked against its two PARI-certified prime labels. The run completed 128 batches and verified 12,800 factorizations with zero external fallbacks. The one-worker core latency uses the in-service clock around one complete solve. The six-worker number describes aggregate throughput of independent factorizations. [Panel A](moment_pair-a-inputs.tsv) · [Panel B](moment_pair-b-inputs.tsv) · [All batch wall times](combined_batch100-runs.tsv) · [Returned factors and in-service timings](combined_batch100-factors.tsv.gz)

The two services were stock TIFA 0.5.2 and the retained combination of scalar sieve changes, packed factor-base product and weighted smoothness testing. Both were previously frozen. The multiplier shortlist was excluded. At each panel, 16 ordered rounds balanced the positions of all four configurations. Each round alternated or rotated input order and assigned the same round-robin shards to both implementations. Batch rates equal 100 divided by median whole-batch time. Their 95% intervals resample the 16 matched rounds 4,000 times, preserving pairings. The one-worker latency is the mean of 100 per-input medians, with 4,000 input resamples stratified by bit width. The batch intervals measure repeatability on these panels on the local Apple M5 Max. [Rust throughput harness](throughput.rs) · [Study procedure](combined_batch100.py)

## Reproduction

Keep the original TIFA 0.5.2 general-service executables, the frozen 100-input panel manifests and the grid available. The service directory must contain the frozen binaries named `stock-default` and `combined-default`. Use fresh build and result paths.

~~~sh
for step in build freeze time summary; do
    python3 -B combined_batch100.py "$step" "$services" "$grid/siqs.tuning" "$build" "$prefix" || exit
done
~~~
