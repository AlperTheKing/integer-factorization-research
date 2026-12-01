# Ordered two-stage work, finite buffers and a measured target

The eight frozen 200-bit stock streams contain 158,481 polynomials, 1,023,908 high-bit candidate positions, and 273,447 visits to the evaluator's second pass. Three admitted survivors were never visited before the stock stopping condition. The live cooperative benchmark partitions polynomial families. This separate calculation considers a different assignment. Assume one worker constructs polynomial scores and a second processes the selected positions in their original order. Even if total work is balanced exactly between the stages, short bursts of candidates can leave a worker idle. In a count-based schedule using two reusable polynomial snapshots, the ideal speed ratio ranges from **1.705 to 1.743** across the inputs if consumer work is proportional to high-bit count. The range is **1.480 to 1.571** if it is proportional to visited survivors. These are exact results in two explicit cost models. Elapsed-time evidence comes from the separately timed full implementations. [Input and event definitions](../../wide_residual/trace/README.md) · [Trace counts](traces.tsv) · [All buffer and stage weights](slots.tsv)

| Equal total work in the two stages | Two slots | Four slots | Eight slots | Unlimited slots |
|---|---:|---:|---:|---:|
| Consumer cost proportional to high-bit count | 1.705–1.743× | 1.928–1.948× | 1.971–1.983× | 1.994–1.996× |
| Consumer cost proportional to visited survivors | 1.480–1.571× | 1.783–1.839× | 1.903–1.931× | 1.990–1.996× |

Both alternatives assign the same production cost to every polynomial and one constant cost to each event of the specified type. Each fixture is normalized separately. The full table also gives consumer/producer total-work ratios 1/3 and 3. At either ratio even perfect overlap is limited to 4/3. The exact number of slots needed to reproduce the unlimited-time optimum at equal work was 28–63 with high-bit weights and 49–104 with survivor weights. Forcing the two-slot queue to drain at each family boundary gave 1.701–1.738× and 1.477–1.568× at equal work. Each range shows the smallest and largest outcomes across the eight fixtures. Individual stage operations, roots and row elimination can differ in cost. The archive includes no per-polynomial elapsed durations for those operations.

## Earliest finish and how much can be in flight

Index polynomials by i=1,…,P, with production duration sᵢ and ordered consumer duration eᵢ. Let B be the total number of reusable slots, including the consumer's active slot. A producer reserves a slot when it begins work and the consumer releases it after completion. Write Aᵢ for the producer's completion time and Cᵢ for the consumer's completion time, taking all times at nonpositive indices as zero. With no other work or synchronization overhead the earliest schedule satisfies

    Aᵢ = max(Aᵢ₋₁, Cᵢ₋ᴮ) + sᵢ
    Cᵢ = max(Cᵢ₋₁, Aᵢ) + eᵢ.

Each term is a necessary precedence constraint, and starting a stage as soon as both constraints allow attains equality, by induction. At split time at most B−1 later polynomials can be in preparation or in the queue, under this reservation-and-stop model. Their work is absent from the captured prefix and must be paid by a real implementation that performed it. With no buffer limit the longest path gives the exact finish time

    Cₚ = max over k of (Σᵢ≤ₖ sᵢ + Σᵢ≥ₖ eᵢ).

This identity accounts for the first producer start and last consumer drain. For an unknown ratio of the two constant event weights let t be the fraction of total work assigned to evaluation, T the number of events, and Tₖ their total through polynomial k. With equal production work per polynomial, dividing the finish time by total serial work gives the upper envelope of the affine functions

    (1−t) k/P + t (T−Tₖ₋₁)/T.

The slopes are strictly decreasing with k. Intersecting consecutive active lines yields the minimizing t exactly as a rational number, and its reciprocal finish fraction is the fastest hypothetical ratio at *any* continuous phase weight under this model. Even after this oracle choice, unlimited-slot ratios stayed below 1.998 on each trace for either event type. [Exact fractions and optimizing weights](envelope.tsv) · [Integer recurrence and independent longest-path check](pipeline.py)

## Storage and phase boundaries

The archive's active width is 61,440 one-byte scores and its two mutable root vectors have 5,200 four-byte entries apiece. An implementation snapshotting these three dense arrays needs **103,040 bytes per slot** for these arrays alone, in addition to descriptors, integer coefficients and collector storage. Copying both active root vectors once for every traced polynomial would copy **6,592,809,600 logical bytes** across all eight requests. Other representations can preserve the necessary state differently. Every high-bit candidate consumes its own score and the presieve tile contribution for the correct sibling. The root-dependent evaluator must see the same sibling's roots throughout its second pass. Each Gray-code step changes those roots and the tile offsets. A list of candidate positions by itself does not specify the evaluator input. This accounting measures a specified representation. Logical copy volume does not determine physical memory traffic or elapsed time.

In the pinned source, instrumented sieve time includes initialization of the score array, tier updates and the high-bit scan. Instrumented evaluation covers candidate processing including relation collection. The linear-algebra counter measures work nested within that evaluation. Counting both whole counters as disjoint overstates serial work. Elapsed time outside those intervals also includes per-family setup, inter-sibling root updates and the remainder of factor recovery. Production duration and rate cannot be estimated solely by dividing the total complete-service time by candidate count. The pinned archives provide X, polynomial coefficients, roots and positions for diagnostic reconstruction. Using those input-specific records from storage as free setup during a timed solver call would change the service.

## What would match the measured two-worker reference?

The separately published 12-input family comparison contains complete one-worker VO calls and complete two-worker Rust root-cache calls on identical products, with both A4 checks timed. Let V be a one-worker VO median, H the target two-worker median, and suppose that work at the one-worker rate decomposes as V=z+a+b. Here z is a serial section outside the overlap window, and a and b are the two worker loads in this window. Even with costless coordination, elapsed time is at least z+max(a,b). Consequently matching H requires both a and b to be at least V−H and requires z≤2H−V. Adding these inequalities across inputs gives necessary conditions for matching the arithmetic mean. Actual changes of per-stage rate, useful work, algorithms or stopping order fall outside this comparison.

The native wide nine-prime VO build averaged **316.297 ms** against **193.749 ms** for the two-worker Rust reference. The smaller of the two proposed VO stages would need to average at least **122.548 ms**, or **38.74%** of its complete serial time. Nonoverlappable work could average at most **71.201 ms**. On one of the 12 inputs even halving the one-worker median would miss that input's target by **6.011 ms**. The scalar eight-prime VO build requires a smaller-stage share of at least **41.57%** to match the same mean. These arithmetic targets are conditional on retaining the measured one-worker cost of each operation. [Matched per-input arithmetic](targets.tsv) · [Benchmark methods and memory](../../family_order/bench/README.md)

Run `python3 -B pipeline.py` and `python3 -B targets.py` from this directory to regenerate the tables. Both analyses read the frozen archives and perform no timing.
