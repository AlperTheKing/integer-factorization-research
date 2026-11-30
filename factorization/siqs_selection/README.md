# Complete factoring across sieve providers and the cost of new relations

On 64 fresh uniform integers at 192, 196, 200 and 204 bits, the portable one-worker TIFA variant that traverses both signed sieve halves together above its original cutoff averaged **24.940 ms per complete factorization**, against **26.344 ms** for stock TIFA. The paired stock-to-variant ratio was **1.056×** (95% interval 1.032–1.094). When TIFA handed its last unresolved cofactor to stock full msiqs, the mean was 25.576 ms. The full-msiqs-to-variant ratio was 1.025× (0.987–1.091). Across the 40 transfer inputs at 160, 176, 208 and 224 bits, stock TIFA took 42.610 ms, the variant 41.595 ms and the service using full msiqs 40.532 ms. These are complete calls including independent factor checks on fixed integers. [All 2,912 calls, seven methods and paired intervals](challenge_results.md) · [Draw and comparison protocol](challenge_protocol.md)

The width of a remaining cofactor gave little additional speed when choosing between the two fixed providers. On the initial 64 integers even a hindsight choice of the quicker measured path for each input could have improved the mean just 1.033×. A real threshold at 176 bits was more useful for memory. On the fresh 64 primary inputs it used at most 14.95 MiB and averaged 24.993 ms, against 31.88 MiB and 24.940 ms for the fixed TIFA variant. Across the 40 transfer inputs two requests exceeded 16 MiB under this rule. The nine-prime root-table package activated for just two of 104 actual cofactors, giving about 1.09× on each corresponding complete request. [Training](selection_results.md) · [Observed active cofactors and whole-request timing](challenge_results.md)

## Independent complete solvers

In a separate four-rotation comparison, portable Msieve 1.53, FLINT and PARI received each original integer and ran their own front ends. Input-specific work and A4 were timed. The samples comprise the first three draws per panel and width from the same fresh population. Each of the 768 calls returned its independently checked factor vector. Observed means in milliseconds were:

| Population | Integers | Paired-fill TIFA variant | Msieve 1.53 | FLINT | PARI |
|---|---:|---:|---:|---:|---:|
| 192–204 bits | 24 | 28.05 | 206.25 | 94.11 | 102.96 |
| 160, 176, 208 and 224 bits | 24 | 35.94 | 504.65 | 167.23 | 100.04 |

The large Msieve-to-variant ratios (7.35× and 14.04×) include complete front-end and solver differences. The closer msiqs timings in the seven-way comparison constrain what can be attributed to the new sieve. Each panel here contains only 24 integers and some per-input times vary substantially. [Raw comparison and intervals](library_ratios.tsv) · [Whole-request times and memory](library_summary.tsv) · [Msieve archive and build](msieve_build.json) · [Protocol](external_protocol.md)

## New relations from unmatched large primes

Two existing rows with the same large prime have a natural quadratic-norm product. We prove that orienting and normalizing this product gives the same relation as the ordinary large-prime merge. Searching neighbouring lattice points produces genuinely different rows. On eight positive-discriminant streams of balanced 96-bit products, 149 additional smooth rows brought the first nontrivial square root forward on two inputs. Reconstruction using only information available at each step reproduced every endpoint. [Identity, arithmetic work and witnesses](norm.md)

Computing the neighbouring quotients incrementally made the scalar generation kernel 2.15× as fast. Classifying the 56,257 quotients through the stopping points with precomputed word reciprocals nevertheless took **4.594 ms**, while all eight complete reference factorizations with A4 took **2.179 ms**. The separate GMP batch classifier took 8.937 ms. Reducing the quotient-size limit to avoid most tests lost both earlier splits. [Proof and checked recurrence](lattice_walk.md) · [Measured cost relative to complete factoring](cost_results.md) · [Fixed-gate replication](gate_results.md)

## Parallel batches

With independent integers assigned to two single-worker processes, the 176-bit rule handled 62.71 integers/s on the 32-input Q/R subset, compared with 48.08 using one process. On the 24-input S/T subset it handled 35.72 and 29.72 integers/s respectively. Full msiqs behind the same prepasses handled 61.74 and 34.90 integers/s with two processes. Fixed round-robin queues include the time the faster worker waits for the slower worker's last integer. All 1,792 vectors and 9,216 A4 checks passed. Summing process peak memory gives 33.22 MiB (Q/R) and 34.16 MiB (S/T) for the 176-bit rule with two processes; those peaks can occur at different times. [Measured throughput and memory](parallel_summary.tsv) · [Paired block ratios](parallel_ratios.tsv) · [Inputs and protocol](parallel_protocol.md)
