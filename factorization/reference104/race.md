# When a second factoring method helps on the same integer

On a fresh 96-bit mixture, running a bounded order/elliptic-curve search alongside a quadratic sieve returned both certified factors in **132.007 µs**, against **163.886 µs** for retained TIFA with a two-thread cap. Across all three widths, 96, 112 and 128 bits, the same race averaged **454.101 µs** and two-thread TIFA **435.754 µs**. We also implemented a helper that switches to the existing sieve on an unsuccessful curve search. It lowered the all-width race time to **446.082 µs**, with the advantage concentrated at 128 bits. All figures in this paragraph use the second experiment's 288 distinct products. [Complete classes and controls](race_join-summary.tsv) · [Matched 96-bit results](race_join-width96.tsv)

## Two ways to spend the second thread

The underlying approaches have complementary costs. Pollard $p-1$ succeeds when a local order divides its exponent. ECM varies the local group across curves and often extracts small factors quickly. The self-initializing quadratic sieve (SIQS) works toward a congruence of squares shared across many relations, even when the two primes are large. Running several factorers on the same input and accepting the first factor has prior art, including primefac's simultaneous ECM and multiple-polynomial sieve. Assigning separate sieve polynomials to different workers also has prior art. Our question is whether the helper's time after its last curve can contribute to the **same ongoing matrix**, without restarting either path. [Lenstra](https://annals.math.princeton.edu/1987/126-3/p09) · [primefac](https://pypi.org/project/primefac/2.0.9/) · [Boender and te Riele](https://ir.cwi.nl/pub/1367)

The **race** starts a sieve-first TIFA path on the calling thread and a bounded $p-1$/ECM prepass on a persistent second thread. The order test uses the native unbalanced schedule, including $p-1$ bounds 315 and 15,750. If that test misses, the full curve budgets are 7, 18 and 26 curves at total widths 96, 112 and 128. Each path can request cooperative cancellation after verifying a proper factor and proving the primality of both outputs. The measured job waits until both workers have retired. No worker can continue processing one input during the next input's timer. [Rust coordinator](race_service.rs) · [Native entry points](race_native.c) · [Native schedule and bounds](shape_budget-levels.tsv)

With **worker donation**, the first thread immediately starts the balanced sieve. The helper starts the identical bounded prepass. If the curves miss, the helper takes an offered sieve job and publishes accepted relations into the caller's matrix. If it is still running curves when the caller finishes the current collection round, an unclaimed job can be withdrawn. The worker never reads an expired polynomial buffer. A mutex and condition variable distinguish offered, running and completed jobs. The caller waits for an active job before recycling its data, and wakes the helper to retire before returning a result. At most two software threads compute. The instrumented donor collector enables two sieve streams even at 96 bits, where TIFA's default cap can choose one. A matched control runs that exact collector with its helper immediately available and no ECM. Even an unclaimed offer incurs the two-stream sieve setup and changes the per-worker collection budget. The comparison with the original race includes this layout change. [Rust handoff](race_join_service.rs) · [Scoped native callback](race_join.c) · [Exact changes to the native sieve](race_join_build.py)

An idealized work calculation explains when the second version could help. Suppose the sieve needs $W$ units on one worker, an unsuccessful curve search takes $t$, and all remaining sieve work splits perfectly once the helper joins. The plain race finishes at $W$. The donor finishes at $W-(W-t)_+/2$. If ECM finds a factor before $W$, both versions can finish at that hit instead. The possible saving therefore concentrates on **misses that finish appreciably earlier than the sieve**. Polynomial generation, matrix solves, synchronization, different sieve trajectories, cancellation and the second worker's setup all enter the real run. No ideal speed ratio is used as a timing observation.

## Results on new inputs

Each panel gives equal weight to twelve strata. Total widths are 96, 112 and 128 bits. The smaller prime is 20, 26, 32 or half the product width (balanced). The solvers receive only the modulus. The first experiment uses 192 distinct cases and 12,288 complete calls. The second uses 288 disjoint cases and 17,280 complete calls. In each experiment half of the cases belong to each of two independent seeds. A further twelve cases per experiment warm the resident process. Four runs per input and method enter each input's median. The reported aggregate is the mean of these medians. Paired 95% intervals resample complete inputs within panel, width and shape. [First protocol](race_protocol.json) · [Confirmation protocol](race_join_protocol.json) · [Frozen confirmation inputs](race_join-inputs.tsv)

| Method on one modulus | First 192, wall µs | Next 288, wall µs | Next 288, total CPU µs |
|---|---:|---:|---:|
| Retained TIFA, 1 thread | 577.635 | 567.229 | 567.281 |
| Same bounded prepass then same sieve, in series | 630.082 | 645.606 | 645.582 |
| Bounded prepass and sieve racing, 2 threads | 442.780 | 454.101 | 789.024 |
| Donate helper after unsuccessful curves, 2 threads | — | 446.082 | 831.891 |
| Retained TIFA, cap 2 | 449.090 | 435.754 | 635.144 |
| Retained long-ECM policy, cap 2 | 470.700 | 472.612 | 723.535 |
| Stock TIFA, cap 2 | 468.431 | 454.994 | 669.056 |
| Retained TIFA, cap 4 | 421.857 | 402.820 | 716.825 |
| Mainline msiqs, cap 4 including coordinator | 987.458 | 985.901 | 2,266.745 |
| FLINT general, cap 2 | 1,607.017 | 1,730.216 | 2,309.432 |

The race won 1.304× over the matched one-thread general service on the first panel, but only 1.014× over retained TIFA with two requested threads (95% interval 0.946–1.094). On the 288 confirmation inputs the ratio of retained two-thread TIFA time to donor time was **0.977×** (0.926–1.033). Donating versus keeping the helper idle after an ECM miss gave 1.018× (1.002–1.035). That ratio was 0.998× and 1.037× on the two confirmation seeds. The donor consumed **31.0% more aggregate CPU** than retained two-thread TIFA in the confirmation. Median whole-process peak resident memory across the 12 confirmation blocks was 7.41 MiB for the donor, 6.92 MiB for the race and 6.52 MiB for retained two-thread TIFA. [Primary comparisons](race-ratios.tsv) · [Confirmation comparisons](race_join-ratios.tsv) · [Peak resident memory](race_join-rss.tsv)

The helper entered the sieve on **332 of 1,152** timed donor calls. It contributed **17,658 retained smooth rows** after the immediate duplicate check on the absolute sieve root. Linear dependencies can still reduce the rank gained from these rows. Active assistance primarily occurred on balanced inputs, on 256 of 288 balanced calls, and on 68 calls with a 32-bit smaller prime. ECM won on 197 distinct inputs and the sieve won on 91; the same auxiliary search in series had the same 197 hits. The donor and the race both returned all certified pairs, with zero emergency fallback. If both paths find a split close together they may both enter the exact verifier before the winner is published. The interval from the first verified answer to full return includes the remaining checks and scheduling. Its mean per-input median was 15.293 µs for the donor and 8.617 µs for the simple race. [Call counters and emitted prime pairs](race_join-calls.tsv.gz) · [Independent verifier](race_verify.py)

### The repeatable 96-bit effect

The simple race was faster than the retained two-thread general implementation on both the discovery and confirmation 96-bit mixtures. Confirmation gave **1.242×** (1.179–1.317), with seed-specific ratios 1.171× and 1.307×. The 96 inputs included 24 in each class. The smaller-prime label was hidden in every run. Each cell below reports the actual full-call mean. [Discovery check](race-width96.tsv) · [Confirmation stratification](race_join-width96.tsv)

| Smaller prime on 96-bit input | Race, µs | Retained TIFA cap 2, µs | Retained / race |
|---|---:|---:|---:|
| 20 bits | 30.739 | 21.961 | 0.714× |
| 26 bits | 67.904 | 109.759 | 1.616× |
| 32 bits | 185.288 | 231.682 | 1.250× |
| 48 bits (balanced) | 244.095 | 292.142 | 1.197× |

At 96 bits the retained general library's native cap allows the sieve to run serially with this grid. This is a valid comparison between two complete services allowed two threads. It is not evidence of an arithmetic advantage over two fully active sieve workers. Sieve-first TIFA alone also does well when primes are balanced. The two-thread race spends extra time when a 20-bit prime is easy to find with the initial prepass. At 128 bits, donation improved on the ordinary race (858.0 versus 908.4 µs) and retained two-thread TIFA completed in 821.1 µs. These crossovers depend on the actual population. [Measured native thread limits](../tifa104/root_threads.md) · [Complete subgroup comparisons](race_join-summary.tsv)

A width-only policy observed in the first study ran the original race at 96/112 bits and two-thread general at 128. Fixed before confirmation, its actual dispatch cost 427.243 µs against 435.754 µs for the general control, or 1.020× (1.002–1.038). The ratios were 1.040× and 1.002× on the two independent seeds. Its pooled saving came from the 96-bit mixture. The donor width policy, using the original race at 96 and the donor at 112/128, took 444.509 µs. A default change across widths is unsupported. [Confirmation policy definition](race_join_protocol.json) · [Full ratio table](race_join-ratios.tsv)

A seven-method rerun included PARI factorint and portable Rust Yamaquasi Auto, with both prime proofs timed. At 96 bits the two-thread race averaged 139.357 µs, retained two-thread TIFA 171.501 µs and single-thread Yamaquasi 611.160 µs. Yamaquasi with two requested workers won the 96-bit subgroup with a 32-bit smaller prime in this rotation. Across all widths the prespecified width policy took 446.244 µs and retained two-thread TIFA 459.938 µs. [External methods, subgroup exceptions and complete records](race_extra.md)

### Cost of certifying the two factors

A separate replay supplied an already known divisor to the same exact validation function and checked its complement in all 1,440 calls. On the 24 cases with a 20-bit prime and a 128-bit product, the validator alone averaged 266.019 µs, compared with 291.240 µs for the complete width-based solver. On 72 balanced products it averaged 1.011 µs against 977.797 µs for the complete solver. Improving search addresses nearly the entire measured time on the balanced class. On the former class the ratio of complete time to validation time was 1.095× even with search treated as free. These timings came from separate runs. [Verification costs by width and shape](race_validation.md)

A separate scheduling analysis identifies the most productive way to use more sieve workers in 66 smaller archived instances. Concentrating the workers on disjoint polynomials of a single multiplier attained the minimum even among schedules allowed to move workers between four recorded families. That result concerns a prefix model that charges sieve positions and omits synchronization and linear algebra. [Scheduling model, exact exclusions and data](../multimult104/parallel_prefix.md)

## Throughput when several integers are available

The same confirmation inputs were partitioned among independent processes under fixed total worker budgets. Each timed batch returned all factors of 288 products of a single width, with 96 distinct inputs used three times in independently shuffled orders and no result cache. Four rotations used fresh processes for each configuration. The timer includes process launch, input and output, checking the returned factors against the certified labels, and clean exit. The table gives 864 outputs divided by the median across rotations of the sum of the three width-batch durations. These end-to-end figures include the Python driver's elapsed time. [Batch driver](race_throughput.py) · [Individual rotations](race-throughput.tsv)

| Method | Simultaneous inputs | Thread cap per input | All widths, outputs/s |
|---|---:|---:|---:|
| Retained TIFA | 1 | 1 | 1,592 |
| Retained TIFA | 2 | 1 | 2,895 |
| Retained TIFA | 1 | 2 | 2,060 |
| Race | 1 | 2 | 1,984 |
| Donate | 1 | 2 | 1,991 |
| Width policy | 1 | 2 | 2,093 |
| Retained TIFA | 4 | 1 | 4,831 |
| Retained TIFA | 2 | 2 | 3,740 |
| Retained TIFA | 1 | 4 | 2,260 |
| Race | 2 | 2 | 3,498 |
| Donate | 2 | 2 | 3,600 |
| Width policy | 2 | 2 | 3,719 |

At 96 bits alone, one two-thread race handled 6,056 outputs/s and two independent scalar TIFA processes handled 8,471 outputs/s. Concentrating two workers on one request reduced its latency on this population. Separate scalar requests made better use of those workers when multiple inputs were available.

## Measurement and reproduction

Runs used the same Apple M5 Max with scalar, generic Rust compilation and both loop vectorizers disabled. Each block ran one input at a time with all native return checks and no overlap between requests. TIFA used its trained grid at 96 bits and built-in choices at 112 and 128. The general and balanced TIFA policies, as well as pinned mainline msiqs, are distinct programs or configurations. Native TIFA caps include the calling worker. In mainline msiqs the cap of four admits three sieve workers plus their coordinator. FLINT used its public general interface. The independent Python verifier re-proves the input factors with FLINT, checks output and counter invariants, and reconstructs all primary ratios from raw timings. The initial run compared every emitted pair before archiving its counters; the confirmation also archives those results per call. Process startup and resident precomputations are excluded from the per-input timer. No hardware affinity or exclusive host reservation was used. [Reference runner and thread accounting](parallel_ref.c) · [Build pins](race-freeze.json) · [Confirmation pins](race_join-freeze.json)

Build the existing TIFA release, retained arithmetic package and wide-range libraries per the prior reference experiment. RELEASE is the release build's parent layout used by hybrid_range_build.py, PACKAGE contains libtifa-root-product.a and its matching siqs.c/object, and WIDE contains build.json. GRID points to the trained siqs.tuning file, PARI to libpari.dylib and FLINT to the FLINT dynamic library. Use fresh paths for NATIVE, REF, FIRST, JOIN and CONF. The original native [primary build manifest](race-native-build.json) and [donor build manifest](race_join-native-build.json) also record the input sieve source and, for the donor, the reused factorization object. The donor build records that object after linking. From this directory run the following commands. [Prior reference build](hybrid_range.md) · [Matched-build helper](race_build.py) · [Native references](parallel_ref.py)

~~~sh
python3 -B race_build.py "$RELEASE" "$PACKAGE" "$WIDE" "$NATIVE"
python3 -B parallel_ref.py "$WIDE" "$REF" "$GRID"
for step in freeze measure analyze; do
    python3 -B race_study.py "$step" "$NATIVE" "$REF" "$GRID" "$PARI" "$FIRST" || exit 1
done
python3 -B race_join_build.py "$RELEASE" "$PACKAGE" "$WIDE" "$NATIVE" "$JOIN"
for step in freeze measure analyze; do
    python3 -B race_join_study.py "$step" "$NATIVE" "$JOIN" "$FIRST" "$REF" "$GRID" "$PARI" "$CONF" || exit 1
done
python3 -B race_verify.py "$FIRST" --confirmation "$CONF" --flint "$FLINT"
python3 -B race_width.py "$CONF/race_join-calls.tsv.gz"
python3 -B race_throughput.py "$FIRST" "$CONF" "$REF" "$GRID" "$THROUGHPUT_TSV"
~~~
