# Ordering SIQS intervals by their distance from a real polynomial zero

On 40 generated 80-bit balanced semiprimes, visiting 250-coordinate intervals in order of increasing midpoint norm reduced the work to a proper factor from **2,001,397 to 1,765,668 coordinates**. All 38 productive inputs benefited. The other two have no productive dependency in the recorded relation class over the whole window. The reordered search touched all 480 halves and all 240 polynomials. Physical order only needed 348 halves and 184 polynomials. Even granting the exact stopping point and the selected intervals for free, scalar root projection and marking alone took **136.35 µs** per input. The current complete TIFA-based implementation took **83.87 µs**. [Per-input factors and stopping ranks](norm_chunks-fresh.tsv) · [Measured elapsed times](norm_chunks-time-summary.tsv)

## An input-only ordering

The original eight cases are the archived first-quarter 80-bit windows. The other 40 are the existing independently sampled 12-half 80-bit inputs. The schedule was fixed before computing its outcomes on either panel. Both reuse the previously defined class with at most two distinct outside primes of odd exponent, each at most 16,384. On the 40 cases, all prime divisors of the outside square part must also be at most 16,384. The earlier Kleinjung MPQS geometry experiments used per-polynomial root windows and an opaque single residual. This study instead orders disjoint intervals across TIFA polynomials and verifies the full bounded two-prime dependencies. [Fixed rules](norm_chunks-freeze.json) · [Archived trajectories and relation classes](square_tail.md) · [Earlier MPQS geometry](../window104/oracle.md)

With physical coordinate $i$, write $x=i$ on a positive half and $x=-1-i$ on a negative half. Let $z=dx$, $u=Az+B$ and $F(i)=(Az+2B)z+C$. The SIQS identity $u^2-AF=kN$ holds at every coordinate. The known leading coefficient $A$ factors over the native base, so $|F|$ measures the size left after removing this automatic factor. Each half is divided into consecutive blocks of 250. The primary rule ranks all blocks by $|F|$ at the arithmetic midpoint of the first and last coordinate. The doubled midpoint gives four times the norm by integer arithmetic. Ties use the physical order. Positions within a block retain ascending physical order. All coefficients for the fixed horizon can be obtained without the factors of the input. Their generation and the sorting cost are granted free in the work calculation.

| Order | Eight original inputs, visits | Forty replication inputs, visits | Replication splits within half the horizon |
|---|---:|---:|---:|
| Physical trajectory | 397,151 | 2,001,397 | 4/40 |
| Seeded random order of equal chunks | 392,017 | 2,003,260 | 3/40 |
| Midpoint order in successive groups of four halves | 382,355 | 1,928,321 | 6/40 |
| Midpoint order over all recorded halves | 363,114 | 1,765,668 | 12/40 |
| Increasing exact $|F|$ over every individual coordinate | 367,143 | 1,767,784 | 12/40 |

The work includes all recorded coordinates for the two unsuccessful inputs. Rounding the terminal chunk up to 250 raises the replication totals to 2,005,750 in physical order and 1,770,500 with midpoint order. All 48 inputs have distinct $|F|$ values within their recorded windows. Even exact norm order, with permission to recognize every eligible relation for free, split **none** of the inputs in the first quarter of that order. The earliest replication success occurred at 19,392 of 72,000 positions (26.93%). This excludes a productive dependency in those low-norm quarters for this relation class and these recorded polynomials. [Discovery results](norm_chunks-original.tsv) · [Replication results](norm_chunks-fresh.tsv)

For each schedule, incremental elimination on signed prime exponents followed by a positive integer square root and a proper gcd supplied the earliest productive position. A second check uses the difference between the two local root signs at the known prime divisors solely to verify the recorded result. It recomputes the prefix ranks for the pointwise order from integer sublevel intervals. In particular, $|F|\le t$ is equivalent to $kN-At\le u^2\le kN+At$. Taking the two integer square-root intervals for $u$ gives the counts, including possible ties. The two calculations agreed on every first productive coordinate and on all 240 final nullities. [Gcd extraction and schedules](norm_chunks.py) · [Independent local-sign and rank verifier](norm_chunks_check.py) · [Replication checks](norm_chunks-fresh-check.tsv) · [Discovery checks](norm_chunks-original-check.tsv)

## Single-thread elapsed time

| Eight counterbalanced repetitions on the same 40 inputs | Mean per-input median µs | Complete solver time / phase, paired 95% interval |
|---|---:|---:|
| Complete combined TIFA 0.5.2, balanced-input hint | 83.868 | — |
| Physical-prefix extended sieve, root projection and marks | 98.223 | 0.854 (0.832–0.876) |
| Midpoint-prefix extended sieve, root projection and marks | 136.354 | 0.615 (0.590–0.644) |
| Midpoint prefix, precomputed prime progressions, marks and clears only | 19.904 | 4.214 (4.041–4.396) |

For the midpoint arm, an ideal stop trims the last chunk. Before timing, all selected pieces are put back in physical order and adjacent pieces in each half merged. This reduces 7,082 chunks to 513 contiguous segments. Translating a segment beginning at $s$ replaces $B$ by $B'=B+A\delta$ and $C$ by $C'=C+2B\delta+A\delta^2$, where $\delta=ds$ on positive halves and $-ds$ on negative halves. Thus the existing scalar Rust projector can process local coordinates without changing their norms. The same Rust executable handles physical and midpoint segments. For 2,393,803 ordinary prime hits the geometric prefix retains 2,101,452 (87.79%). Its additional segments require more input-dependent root projections. The particular projected implementation was slower than the complete solver on all 40 numbers. A projector that caches or advances all translated roots differently would have to be measured separately. [Segment ledger and checksums](norm_chunks-marks.tsv) · [Original scalar projector](square_tail_project.rs)

The projected arms receive the native coefficients, selected segments and winning prefix for free. They time number-specific root lookup in warmed reusable tables, polynomial projection, array clearing and the score writes. The prepared arm also receives the already projected prime progressions and even the actual indices for one-hit primes. Independent progression checksums verified every input and arm. Candidate discovery, exact class checking, linear algebra, gcd extraction and fallback on the two misses are omitted from these phase times. The complete solver returned both certified factors in every one of 320 calls. The reported intervals resample the 40 paired per-input medians 4,999 times. The four arms rotate over eight rounds with reversed orders in the second half. [Raw observations](norm_chunks-times.tsv) · [Paired results](norm_chunks-time-summary.tsv) · [Preparation and measurement](norm_chunks_time.py)

## Reproduction

Use the scalar binaries, full residual streams and matching grid from the square-dependency experiment. The packed factor and grid paths below refer to the same balanced service used in the previous measurements. Run the commands in this directory.

~~~sh
oracle=/private/tmp/tifa104-cofactor-pilot/prime-oracle
original=/private/tmp/tifa-square-tail-all-output
fresh=/private/tmp/tifa-square-stage-v1/rough.txt
plans=/private/tmp/norm-chunks-fresh.plan
build=/private/tmp/norm-chunks-time-reproduction
results=/private/tmp/norm-chunks-results
mkdir -p "$results"
python3 -B norm_chunks.py original "$original" "$oracle" "$results/norm_chunks-original.tsv"
python3 -B norm_chunks.py fresh "$fresh" "$oracle" "$results/norm_chunks-fresh.tsv" --plans "$plans"
for panel in original fresh; do
  rough="$original"
  if [ "$panel" = fresh ]; then rough="$fresh"; fi
  python3 -B norm_chunks_check.py "$panel" "$rough" "$oracle" \
    "$results/norm_chunks-$panel.tsv" "$results/norm_chunks-$panel-check.tsv"
done
for op in prepare measure; do
  python3 -B norm_chunks_time.py "$op" "$plans" "$build" "$results" \
    /private/tmp/tifa104-tune-study/trained/grid/siqs.tuning \
    /private/tmp/tifa104-packed-numerator-v3/base-balanced \
    /private/tmp/tifa-square-project /private/tmp/tifa-square-stage
done
~~~
