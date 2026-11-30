# Cold-batch throughput with one and six workers

Use the same 132 distinct certified 72–104-bit semiprimes and the same generic binaries as in the single-input Rust MPQS and TIFA comparison. Run four fresh batches for each combination of engine and worker count. A worker is a separate process running exactly one factoring thread, kept alive for its entire input shard. Each batch processes every integer once. The one-worker shard has 132 inputs and the six-worker shards have 22 each. [Manifest](../reference104/replication-inputs.tsv) · [Builds and algorithm settings](tifa.md)

Start with the published row order. In round \(r=0,1,2,3\), reverse on odd rounds, then rotate left by \(47r\bmod132\). Assign positions round-robin to worker indices. Prepare identical regular-file input streams for both engines before timing. The sixteen launches follow the design below, with A = Rust/1, B = TIFA/1, C = Rust/6, D = TIFA/6. Each combination occupies each position once, and each ordered pair of distinct combinations occurs once in adjacent positions within a round.

| Round | Order |
|---:|---|
| 0 | A B D C |
| 1 | B C A D |
| 2 | C D B A |
| 3 | D A C B |

Use a monotonic wall clock from immediately before spawning the parent-side worker helpers to completion of all child processes and collection of their output. Include launch, scheduling, text I/O, workers' internal checks and process exit. Validate factors, product, per-row identifiers, route flags and exact counts again in the harness after the clock stops. The Rust method is serial direct MPQS with its ordinary Brent and exhaustive-trial backups. For TIFA use the complete public default and its FLINT fallback. Both services receive the same labeled test records, and each factoring routine receives only the composite. Configure one OpenMP thread, TIFA's single-thread option in its bridge, and an empty tuning directory. Keep all batches, including the first. No cache flushing, worker affinity or OS placement is requested. Fresh workers do not imply a cold filesystem or hardware cache.

Report batch wall times, completed inputs per second, fallback counts, and the medians of the four observed wall times for each combination. Define speedup as median one-worker wall divided by median six-worker wall. Since all 132 inputs are fixed across runs, throughput corresponding to a median wall is \(132/\operatorname{median}(\text{seconds})\). These measurements cover independent inputs. No number is split across workers. The harness uses the same regular-file input and piped-output pattern as the existing worker control. The four-round schedule, the TIFA output contract and the current replication manifest require a separate entry point. [Earlier worker comparison](../rust104/worker_control.rs)
