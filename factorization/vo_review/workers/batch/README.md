# Two workers on an 18-input batch

The batch contains six balanced products at each of 198, 200 and 206 bits. Each complete call reconstructs the two factors, verifies the original product and performs two A4 v2 decisions in the same pinned resident driver. The scheduler checks each returned pair against the two independently FLINT-proved labels. The previously built VO208 providers use eight-prime families and a wide one-exterior bound in both compilation modes. The scalar build disables loop and SLP vectorization. The Rust root-cache provider uses nine-prime families. [Original 18-input panel and build identities](../../family_order/transfer/README.md) · [Frozen batch protocol](protocol.md)

Run one instance on one product at a time or two single-worker instances on different products. For two instances, fixed alternating queues put every other item on the same process. A shared queue sends the next product as soon as an instance finishes. The Rust root cache also supports two workers cooperating inside one factorization while the other products wait. All configurations share a predetermined permutation in each of three rotations. Each new worker instance processes one common disjoint warm-up before the batch clock. The clock includes dispatch, outputs, verification inside each worker and scheduler delays between successive dispatches. All individual CPU and elapsed timings, both A4 verdicts, worker assignments, process high-water memory, warm-up costs and exit codes are included in the receipts. [Per-call receipts](receipts.jsonl.gz) · [Per-batch totals](blocks.tsv)

## Complete batch results

With 18 queued products, the default-optimization eight-prime VO208 service delivered **5.893 verified factorizations per second** by giving the next product to the first available worker. The median batch time was **3.054 s** across three orders (3.015–3.258 s) against **5.877 s** on one worker. The median paired speed ratio was 1.920×. The corresponding scalar VO ratio was 1.936×. Every configuration completed all 18 scored outputs per rotation, giving 540 scored and 48 warm-up calls with 1,176 successful A4 decisions. [Complete observations](receipts.jsonl.gz) · [Timings and memory](summary.tsv)

| Implementation | Allocation | Median batch, s | Products/s | Maximum sum of worker peak RSS, MiB |
|---|---|---:|---:|---:|
| VO scalar, q8 | One worker | 6.341 | 2.839 | 24.55 |
| VO scalar, q8 | Two inputs, alternating | 3.607 | 4.990 | 48.67 |
| VO scalar, q8 | Two inputs, next available | 3.276 | 5.495 | 48.80 |
| VO default optimization, q8 | One worker | 5.877 | 3.063 | 24.58 |
| VO default optimization, q8 | Two inputs, alternating | 3.369 | 5.343 | 48.70 |
| VO default optimization, q8 | Two inputs, next available | **3.054** | **5.893** | 48.80 |
| Rust root cache | One worker | 6.852 | 2.627 | 22.61 |
| Rust root cache | Two inputs, alternating | 3.844 | 4.683 | 44.41 |
| Rust root cache | Two inputs, next available | 3.588 | 5.016 | 44.50 |
| Rust root cache | Two workers per input | 3.806 | 4.729 | 27.27 |

At a descriptive ceiling of 32 MiB on the sum of worker peak RSS, the fastest observed configuration was the two-worker root-cache process at 4.729 products/s. At 48 MiB the two independent root-cache processes with a shared queue led at 5.016 products/s. At 64 MiB the two independently dispatched native VO processes led at 5.893 products/s. These selections apply to the measured configurations under the reported peak-sum convention. [Per-rotation batches](blocks.tsv)

## Separating load imbalance from changes in per-item cost

Take the 18 measured serial service durations from one solver in one rotation. If duration remains fixed when a job runs on either of two lanes, the minimum makespan over all possible assignments is

```
min over S of max(sum of durations in S, total duration − sum of durations in S).
```

To calculate it exactly, split the ordered list into halves of nine jobs and enumerate the 512 subset sums for each half. For each left subset, the minimizing right subset has the closest sum to the remaining gap to half the grand total. The predecessor and successor in the sorted right-hand sums suffice. An 18-bit mask identifies a minimizing first lane. The companion table also records makespans simulated under fixed alternating dispatch, next-available dispatch and the assignments observed in the real runs. Bit zero denotes the first scored request in that rotation. This is an exact scheduling calculation on recorded serial durations. Actual parallel jobs can take different times because of contention and scheduling. [Assignment certificates and predicted versus observed makespans](load.tsv)

The results use a fixed supplied panel on one machine. The range gives the smallest and largest complete batch times from the three orders. The CPU column sums scored subprocess CPU duration and excludes work done by the scheduling parent. Memory is the maximum over rotations of the sum of worker peak RSS, including initialization and warm-up. Peaks can occur at different times, and separately reported child RSS can include shared pages. [All statistics](summary.tsv)

The archived data can be checked with the Python standard library by running `python3 -B analyze.py` from this directory. To rerun timings, first restore the [published transfer providers and runner](../../family_order/transfer/README.md) and run `python3 -B run.py`. The harness checks the fixture and dependency hashes, requires no new build, and uses only the fixed transfer manifest.
