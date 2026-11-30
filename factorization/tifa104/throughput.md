# Balanced-input throughput with one and six workers

On the second independent holdout of 132 balanced 72–104-bit semiprimes, the merged TIFA implementation completed **12,980 inputs per second with six workers**, compared with **11,598** for stock TIFA. Both services received the same `BALANCED` factor-shape hint. With one worker, throughputs were 4,024 and 3,931 inputs per second. The measurements include process launch and factor output. [Prespecified holdout and methods](tail_holdout.md) · [Certified input manifest](tail-holdout2-inputs.tsv)

| Implementation | Workers | Median batch wall time, ms | Inputs/s at median batch time | Speedup over own one-worker time |
|---|---:|---:|---:|---:|
| TIFA 0.5.1 stock | 1 | 33.581 | 3,931 | 1.000× |
| Merged | 1 | 32.807 | 4,024 | 1.000× |
| TIFA 0.5.1 stock | 6 | 11.381 | 11,598 | 2.951× |
| Merged | 6 | 10.170 | 12,980 | 3.226× |

The stock-to-merged median time ratios were **1.024×** for one worker and **1.119×** for six. The merged service finished first in three of four one-worker rounds and all four six-worker rounds. Six-worker batch times ranged from 10.768 to 12.667 ms for stock and 9.460 to 11.314 ms for merged. Each worker factored its own sequence of inputs on one thread. The study does not measure parallel speedup for a single integer. Four rounds on one machine give limited precision for the throughput ratios. [All 16 batch measurements](throughput.tsv)

## Measurement and validation

Each batch processed all 132 moduli once. Fresh processes received either one 132-input shard or six 22-input shards. In round \(r=0,1,2,3\), the harness reversed manifest order on odd rounds, rotated left by \(47r\bmod132\), then assigned inputs round-robin. Label the four configurations A = stock/1, B = merged/1, C = stock/6 and D = merged/6. Round orders were ABDC, BCAD, CDBA and DACB. Each configuration occupied each position once. No host affinity or cache flushing was requested. The benchmark used the same Apple M5 Max and generic scalar executables as the paired holdout. An empty tuning directory and one thread per worker were enforced. Both executable SHA-256 digests matched their previously frozen values. [Original batch protocol](../hasse104/throughput_protocol.md) · [Executable hashes](tail-holdout2-balanced-freeze.json)

The parent-side monotonic clock covered spawning worker helpers and executable processes, regular-file input, factorizations, each service's validation, collection of its output and process exit. After the clock stopped the harness checked row order, identifiers, both prime factors and their product for **all 2,112 results**. No call used the FLINT fallback. The factor report preserves the returned values and routes for each worker. Each table time is the median of four batch wall times, and throughput is 132 divided by that median in seconds. [Raw factor outputs](throughput-factors.tsv) · [Rust harness](throughput.rs)

## Reproduction

Compile from the project root. The 132-input manifest is embedded at compile time. Supply the two frozen executables in the order stock, merged. The per-factor output must be a new file.

```sh
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp \
  factorization/tifa104/throughput.rs -o /tmp/tifa-throughput
/tmp/tifa-throughput "$STOCK_BALANCED" "$MERGED_BALANCED" /tmp/tifa-throughput-factors.tsv \
  > /tmp/tifa-throughput-batches.tsv
```
