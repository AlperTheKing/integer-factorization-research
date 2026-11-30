# Batch throughput of the combined package at 112–128 bits

With six independent workers, the combined library factored **2,188 inputs/s**, compared with **2,027 inputs/s** for stock TIFA. With one worker the rates were 547 and 505 inputs/s. The combined version completed the forty-input batch first in all eight paired rounds for both worker counts. The input panel is the same one used to test the wider fill table. These are additional throughput measurements on that panel. [Certified inputs](wide-inputs.tsv) · [Per-round measurements](wide-batch-runs.tsv)

| Implementation | Workers | Median 40-input batch, ms | Inputs/s | Speed ratio against stock with equal workers | Scaling over own one-worker rate |
|---|---:|---:|---:|---:|---:|
| Stock TIFA | 1 | 79.219 | 504.928 | 1.00000 | 1.00000 |
| Combined package | 1 | 73.070 | 547.421 | 1.08416 | 1.00000 |
| Stock TIFA | 6 | 19.737 | 2,026.620 | 1.00000 | 4.01368 |
| Combined package | 6 | 18.282 | 2,187.917 | 1.07959 | 3.99677 |

**Single-input latency** was 1,870.225 µs for stock and 1,725.021 µs for the combined package, averaging the eight-run median for each input with one worker. These in-service timers covered factoring and factor verification. The batch clock additionally covered fresh worker process launch, reading each shard, collecting its output and worker exit. At six workers, six different integers can be in flight simultaneously. One thread factors each integer. The near-fourfold change is throughput scaling across independent inputs. [Timing and workload summary](wide-batch-summary.tsv)

Both arms used the built-in parameters, balanced-input hint, and the same scalar arithmetic build. The combined archive contains the expanded fill table, root reflection, word scanner and candidate batching changes. Before timing, we froze the harness, panel and two binaries. Each of the four configurations occupied each launch position twice over eight rounds. The parent reversed the input list on odd rounds, rotated it by 47 positions per round and distributed the inputs round-robin. The six shards contained 7, 7, 7, 7, 6 and 6 inputs. The parent independently verified row order, factor labels and their product for all **1,280 factorizations** after the batch clock stopped. Every service call returned both certified factors without fallback. [Frozen hashes](wide-batch-freeze.json) · [Returned factors and in-service latency](wide-batch-factors.tsv) · [Archive builder](fast_build.py)

To reproduce, use the extended stock binary and the balanced service linked to the expanded static library, with fresh output paths. The build specializes the earlier Rust batch harness for the larger panel and eight rounds, preserving its subprocess and verification code. [Batch driver](wide_batch.py) · [Underlying Rust harness](throughput.rs)

~~~sh
python3 -B wide_batch.py build "$OUT/driver"
python3 -B wide_batch.py freeze "$STOCK" "$COMBINED" "$OUT/driver/throughput" "$OUT/freeze.json"
python3 -B wide_batch.py time "$STOCK" "$COMBINED" "$OUT/driver/throughput" \
  "$OUT/freeze.json" "$OUT/batches.tsv" "$OUT/factors.tsv"
python3 -B wide_batch.py summarize "$OUT/batches.tsv" "$OUT/factors.tsv" "$OUT/summary.tsv"
~~~
