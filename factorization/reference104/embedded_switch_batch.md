# Whole-batch confirmation of SIQS-first TIFA and embedded msiqs

On a prespecified subset of 32 balanced 128–192-bit inputs from the third single-thread confirmation panel, six fresh workers running the frozen selector processed **77.07 numbers/s**. Fixed embedded msiqs processed **78.02/s**. The selector/fixed throughput ratio was **0.9878×** (paired 95% interval 0.9616–1.0213). For one fresh worker the corresponding ratio was **1.0253×** (0.9901–1.0341). The experiment leaves the whole-batch ranking unresolved at both worker counts. The previously established resident single-input result and these whole-batch results measure different operating conditions. [Resident confirmations](embedded_switch-summary.tsv) · [Whole-batch measurements and intervals](embedded_switch_batch-summary.tsv)

| Engine | One worker, inputs/s | Six workers, inputs/s | Six / one, matched median batch times |
|---|---:|---:|---:|
| Fixed embedded msiqs | 15.54 | 78.02 | 5.022× (4.797–5.092) |
| Frozen SIQS-first / embedded selector | 15.93 | 77.07 | 4.838× (4.732–5.042) |

Each worker handled independent inputs. Across eight whole-panel, one-worker processes per method, median peak RSS was **15.76 MiB** for the selector and **14.95 MiB** for fixed embedded. Across the individual child processes in the six-worker runs, median per-child peaks were 12.58 and 11.91 MiB, respectively. These child-level high-water marks were collected by the operating system at process exit. All 1,024 outputs from 32 batches matched the certified prime factors and expected route, and every factorization completed without external fallback. [Per-child memory and timings](embedded_switch_batch-shards.tsv) · [Returned prime factors](embedded_switch_batch-factors.tsv.gz)

## Batch and timing method

The third panel contains eight independently generated and PARI-certified balanced semiprimes at each of 128, 144, 152, 160, 168, 176, 184 and 192 bits. Four per width were selected mechanically by ascending sample ID and then seed, giving IDs 0 and 1 from each seed. Those 32 numbers, both library digests, the Rust-enabled runner and the unchanged route configuration were pinned before the first batch. The selector received only the modulus, computed its bit length, then called SIQS-first TIFA below 156 bits and embedded msiqs otherwise. The fixed arm used the same embedded library throughout. [Third-panel inputs](embedded_switch-inputs.tsv) · [Exact routing configuration](embedded_switch-route.cfg) · [Batch freeze and all 32 identities](embedded_switch_batch-freeze.json)

Eight rounds balanced the four combinations of algorithm and worker count in a Williams design. Each appeared twice in every timing slot. Every run started one or six fresh single-thread processes. The input-only scheduler used the smaller of the two training times in the original eight-width fit, sorted longer predicted jobs first, then assigned each input to the least-loaded worker with seeded tie order. All methods shared these weights and assignments. Timed batch work included scheduling, temporary input/output preparation and collection, worker creation, the entire verified factoring call, and child exit. The parent subsequently checked both returned labels, exact products, method selection, and fallback flags in the factor ledger. Repetition intervals resample the eight matched rounds 4,000 times and capture time variability on these inputs. [Training weights](sieve_switch-fit.tsv) · [Elapsed batch times](embedded_switch_batch-runs.tsv) · [Shard assignments and memory](embedded_switch_batch-shards.tsv) · [Every returned factor](embedded_switch_batch-factors.tsv.gz)

## Reproduction

Use the same built single-thread service and libraries as in the four-way dispatch study, the third-panel results directory containing the input manifest and route configuration, and the original SIQS-versus-msiqs fit table. Use an empty result directory. The first step freezes the inputs and binary digests before any throughput result. [Common build](sieve_dispatch.md) · [Batch implementation](embedded_switch_batch.py)

~~~sh
for action in freeze measure summary; do
  python3 -B embedded_switch_batch.py "$action" "$resident_build" "$third_panel" "$fit" "$out" || exit
done
~~~
