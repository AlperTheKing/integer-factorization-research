# How much can better candidate selection save?

On 30 new balanced 130-bit products, exact character and modular-root setup reduced mean complete VO208 time from 2.845 to 2.779 ms. Exhaustively comparing every sibling pair in the earlier eight traces also shows that freely reordering each family and copying one translated or reflected preceding row could reuse at most 9.11% of its prime-labelled tier marks. [Exact setup and row-reuse certificates](translation/README.md)

Grouping complete polynomial families across workers exposed a further constraint. On each of the eight inputs every productive dependency at the first four-worker step needed all four workers. With the original stored rows, even the cheapest needed 49–77 exterior pairs across workers. On the same inputs the Rust Yamaquasi SIQS reached 1.97× its single-worker speed at four workers, while scalar VO208 with one worker finished all eight sooner. [Exact costs of sharing, rank replays and complete solver measurements](family_pool/README.md)

On eight labelled 130-bit balanced products, scalar VO208 needed **4,494 polynomials**. With the same families and coordinate order, the earliest productive square dependencies using *all* eligible full and single-large-prime relations required **3,445 polynomials** in total. This gives an exact ceiling of **1.305× in polynomial count** for changing only which of those rows are available on these trajectories. A change in per-polynomial cost can move elapsed time by a different factor. [Prefix ranks for the first two inputs](full_rank.tsv) · [Ranks for the remaining six](confirmation_rank.tsv)

We examined all **46,018,560 positions** in those 4,494 polynomials. Of the 19,844 eligible relations, 13,332 reached storage. The high-bit selection missed 6,015, the subsequent residual-log cutoff discarded 486, and 11 remained when the engine had already found its factor. The fixed 255-candidate cap discarded zero eligible relations here. Of the 6,015 lost at the front end, 5,204 cross the original threshold when we retrospectively add only the first-hit contributions of omitted small primes. This last number leaves the original threshold uncentered. The execution trials below also remove the average-credit allowance when adding the actual contributions. [Independent Rust ground truth, exact exponent vectors and verification](truth/README.md) · [Instrumented source capture](capture/README.md)

## Earliest useful polynomial

| Input IDs | Stock | Exact eligible rows within stock high-bit selection | Every eligible row | Stock / all, polynomial count |
|---|---:|---:|---:|---:|
| First two | 1,204 | 1,163 | 945 | 1.274× |
| Other six, added after the first result | 3,290 | 3,217 | 2,500 | 1.316× |
| All eight | 4,494 | 4,380 | 3,445 | 1.305× |

For each eligible coordinate we checked the integer identity $(2Ax+B)^2-kN=2A Q(x)$ using the full signed prime factorization. Treat each prime of odd valuation and the sign as binary columns. A combination with zero parity vector yields two square roots modulo $N$. If those roots agree modulo one prime factor and are negatives modulo the other, the dependency gives a nontrivial split. The existing 2-primary signature routine computes one extra bit per row whose XOR on dependencies detects this case. Online elimination in physical order therefore identifies the first prefix that contains a productive dependency. Before that prefix every dependency is trivial for this purpose. The factor labels enter this retrospective check. The ordinary timed solvers receive the product alone. [Verifier](rank.py) · [Signature routine](../../subsum104/unrestricted_oracle.py) · [Model and prior studies](theory.md)

The stock prefixes ended at the polynomial recorded by the original solver on all eight inputs. A separate C replay supplied the exact eligible coordinates and their integer weights at each polynomial. It checked the coefficients against the live source, then let the unchanged relation handling and factor extraction proceed. The returned factor matched the labels and the engine stopped at **exactly the independently predicted polynomial on every input**. For the first two, the counts changed from 416 and 788 to 348 and 597. For the other six they changed from 442, 593, 626, 501, 387 and 741 to 335, 428, 498, 351, 304 and 584. [First replay work](primary_work.tsv) · [Confirmation replay work](confirmation_work.tsv)

## Time and preparation

Paired single-worker complete time in ms, averaged across per-input medians of eight repetitions. Each timed call includes full reconstruction and A4 at both leaves. The first prepaid control keeps the original sieve fills and obtains the correct coordinates from the supplied list. The second also skips the fills. All later work, including relation processing and square-root extraction, is paid. The ideal arms use input-specific information computed outside these warm times.

| Inputs | Original VO scalar | Native serial msiqs | Prepaid list, original fill | Prepaid list, skip fill |
|---|---:|---:|---:|---:|
| First two | 3.099 | 3.868 | 2.073 | 1.263 |
| Other six | 2.717 | 3.398 | 1.900 | 1.216 |

The original solver divided by the skip-fill control was 2.45× and 2.23× on the two sets. These are measured counterfactual ratios. They are neither achieved speedups from a new solver nor rigorous upper bounds on wall time. On the six confirmation inputs, producing the exact coordinates and score with the remaining replay work unchanged would have a break-even budget of **0.32–0.41 ns per position**, if charged uniformly over the required polynomials. [Primary paired times and budget](replay_summary.tsv) · [Confirmation paired times and budget](confirmation_summary.tsv) · [Raw primary calls](replay_calls.tsv) · [Raw confirmation calls](confirmation_calls.tsv)

Giving the primary two-input calculation its already captured grid and compiled Rust oracle, the actual mask construction, loading and two checked factorizations took **1.357 s**, versus about **0.0062 s** for the two ordinary VO calls. The full diagnostic reproduction, including instrumented capture, checks and classifier compilation, took **4.162 s**. These timings charge the implemented data-producing path. An implementation that streams candidates directly could have a different cost. The primary masks contain 86,464 bytes, and the six confirmation masks 244,896 bytes. The peak process RSS with Python, A4 and solver loaded was 39.09 MB for the original two-case arm and 39.14 MB for the skip-fill arm. [Stage costs in ns](preparation.json) · [Isolated process memory on macOS](replay_memory.tsv) · [Reproduction driver](charge.py)

## Input-independent selection trials

Three tests asked which part of the apparent headroom survives the actual cost of computing a score.

* **Paint the omitted small primes.** A scalar Rust pass uses known modular roots to add their first-hit contributions and removes the corresponding average allowance. It used 3,799 polynomials, down 15.5% from stock, but sent 56,515 candidates for evaluation versus 47,851. Mean time rose from **2.727 to 3.753 ms**. A control removing only the average allowance took 2.655 ms. The original default-optimization VO build took 2.615 ms in that run. [Proof, work and complete measurements](credit/README.md)
* **Generate the same candidates from intersections.** If one omitted prime can add at most $w$ points, a position whose score is below $128-w$ needs at least two distinct hits to pass. Chinese remaindering enumerates these intersections. On all 3,799 polynomials, this schedule reproduced the dense method's 56,515 sorted candidates. It took **14.997 ms** per complete call versus **3.746 ms** for dense marking and **2.714 ms** for original scalar VO in the same run. [Selection proof, work counts and observations](intersections/README.md)
* **Recompute norm thresholds only where the polynomial family permits a change.** Bounding the horizontal translation between family polynomials reduces midpoint calculations from 287,296 to 20,129 while preserving every resulting bin score. The equivalent dense midpoint version took 2.809 ms, the sparse version 2.772 ms and the original scalar engine 2.764 ms. The reduced operation count did not yield a complete speed advantage over stock. [Family bound and paired measurements](geometry/README.md)

The data locate a limitation of this VO configuration on the sampled class. Improving selection can advance the productive prefix, but the strongest complete implementation in these paid comparisons remained an existing VO build. The study holds the polynomial families, their order and the one-large-prime relation policy fixed. A new way to construct relations, or a different arithmetic cost per position, falls outside the count ceiling.

The one- and two-worker throughput comparison used resident processes, each handling a different labelled integer. Medians of ten complete eight-input batches, including reconstruction, A4 checks and queue transfer, are shown in milliseconds. Worker startup and the dedicated warm-up preceded each experiment. [100 raw batch observations](batches.tsv) · [Balanced driver](batch.py)

| Implementation | One worker | Two workers | Throughput ratio |
|---|---:|---:|---:|
| Original scalar VO | 22.08 | 11.81 | 1.87× |
| Original default-optimization VO | 21.38 | 11.77 | 1.82× |
| Explicit small-prime credits | 30.34 | 16.88 | 1.80× |
| Pair intersections | 120.13 | 65.61 | 1.83× |
| Serial native msiqs per worker | 27.73 | 15.30 | 1.81× |

## Reproduce

The [protocol](protocol.md) fixes the retrospective and timing comparisons. The original external VO source is identified by SHA-256. From this directory, the [capture instructions](capture/README.md) and [truth instructions](truth/README.md) reconstruct the large raw grids. Compact coefficients and complete eligible exponent vectors suffice for the prefix analysis.

```sh
python3 rank.py primary_polynomials.tsv.gz truth/complete/eligible.tsv.gz /tmp/primary-rank.tsv
python3 rank.py confirmation_polynomials.tsv.gz truth/confirmation/eligible.tsv.gz /tmp/confirmation-rank.tsv
python3 summarize.py
python3 summarize.py --panel confirmation
python3 replay.py build "$VO_SOURCE" /tmp/vo-frontier-replay
python3 replay.py pack primary_polynomials.tsv.gz capture/bases.tsv truth/complete/eligible.tsv.gz /tmp/vo-frontier-primary
python3 replay.py compare /tmp/vo-frontier-replay /tmp/vo-frontier-primary "$MSIQS_LIB" "$A4_LIB" /tmp/replay.tsv
python3 replay.py pack confirmation_polynomials.tsv.gz capture/bases.tsv truth/confirmation/eligible.tsv.gz /tmp/vo-frontier-confirm --panel confirmation
python3 replay.py compare /tmp/vo-frontier-replay /tmp/vo-frontier-confirm "$MSIQS_LIB" "$A4_LIB" /tmp/confirm.tsv --panel confirmation
```
