# Parallel time to the first factor-producing sieve dependency

For all 66 archived balanced products of 72–104 bits, the shortest parallel span over four recorded multiplier families was attained by using **one multiplier and dividing its polynomials among the workers**. This held with two and with four workers, even after allowing a scheduler to know the best prefixes and to reassign workers between multipliers after every polynomial. The identity of the fastest single family depends on the input. The fixed, highest-scoring multiplier matched the optimum on 48 of 66 inputs with two workers and 49 of 66 with four. Selecting the best multiplier in hindsight reduced the respective sums of spans by factors of 1.0655 and 1.0640. [Primary results](parallel_prefix-primary.tsv) · [Replication](parallel_prefix-replication.tsv)

The unit of span is one physical sieve position processed on a worker. Each complete polynomial takes as many units as it has positions. All workers have the same rate. They may sieve disjoint polynomials concurrently and publish all rows from a polynomial when it finishes. Factor-base preparation, polynomial generation, verification of individual hits, communication, matrix combination and final gcds are free. The model measures potential overlap in relation collection. Dividing different polynomials among parallel workers has long been standard practice in MPQS. [Boender and te Riele](https://ir.cwi.nl/pub/1367/1367D.pdf)

| Worker assignment and relation sharing | Sum of spans, 2 workers | Sum of spans, 4 workers |
|---|---:|---:|
| One worker per leading multiplier, separate matrices | 14,934,016 | 14,360,576 |
| Same assignment, shared matrix | 12,320,000 | 8,712,448 |
| All workers on the fixed top-scoring multiplier, shared matrix | 7,712,000 | 3,916,288 |
| All workers on the best single multiplier in hindsight | 7,238,144 | 3,680,768 |
| Minimum over all fixed worker allocations with a shared matrix | 7,238,144 | 3,680,768 |
| Minimum allowing worker reassignment with a shared matrix | 7,238,144 | 3,680,768 |

With one worker on each of the top four multipliers, pooling relations reached the first factor-producing dependency earlier than four separate matrices on every input. The ratio of summed spans was 1.6483×. Processing disjoint polynomials of the top-ranked family took a smaller span than that pooled search on every one of the same inputs. Through their pooled endpoints the four families had produced 62,905 retained rows. Among them, the number of repeated pairs of signed integer right side and root modulo $N$ up to sign was zero. With the leading two families, 47,662 rows also had zero such repeats. The performance difference in this model comes from which sets of relations become productive, rather than from rediscovering identical rows. Families can share parity columns without repeating numerical rows. The working parallel service and its hardware times are a separate measurement. [Exact native geometry and row representation](trace.md) · [Complete serial service and work counters](service.md)

## Scheduling and exclusion proof

For family $i$, the polynomial width $w_i$ was constant on each archived input. Its first $k_i$ rectangles in recorded order cost $k_iw_i$ positions. All rows reduce to signed integer square congruences modulo the original $N$, so use one numerical column per prime across multipliers and one for the sign. The secondary character from the two certified prime factors distinguishes dependencies that split $N$. Productive prefixes found by that criterion are checked by reconstructing an exact signed square and a proper gcd. We used the full rank-one archive and the original recorded horizon for the other ranks. A policy covers an ordinal prefix of each chosen family. Arbitrary subsets that skip earlier polynomials define a different search. [Sign character and gcd verification](README.md) · [Rank-one and other stream horizons](budget.md)

With $h_i>0$ workers fixed on family $i$, consecutive groups of $h_i$ polynomials finish at times $w_i, 2w_i,\ldots$. At each time, the shared collector takes the union of complete prefixes that have arrived. The separate collector can succeed once any individual family's prefix is productive. We enumerated all 10 nonnegative allocations summing to two workers and all 35 summing to four, including allocations leaving some families unused. The productivities immediately before the fixed equal-split and optimal stopping points and the square witnesses at those points are checked directly.

For dynamic reassignment suppose a shorter deadline $T$ is possible on $P$ workers. Necessarily $k_i\le P\lfloor T/w_i\rfloor$ for each family and $\sum_i k_i w_i\le PT$. The union of a larger prefix contains that of every smaller one. A branch-and-bound search therefore excludes a whole box when its maximal prefix cannot supply a factor. We applied it at one position below each best single-family span. The two displayed numerical inequalities and prefix productivity suffice to rule out a shorter deadline in 130 of the 132 input–worker cases, after 3,007 box tests over all 132 cases.

In the two remaining cases the surviving prefixes satisfied those necessary inequalities. In each box the search then checked whether the indivisible polynomial jobs actually fit on the specified number of workers. It places successively shorter jobs into all distinct remaining worker capacities. A final run of equal-sized jobs fits exactly when the sum of integer slot counts is large enough. When a box's upper corner fails packing the search subdivides it; an unpackable lower corner rules out the entire box. The 86 additional box tests excluded every cheaper productive packing on those two inputs. This proves optimality in the stated prefix and unit-cost model while allowing the scheduler to precompute all polynomial descriptions and to place jobs in any order. [Scheduling and proof checker](parallel_prefix.py)

An independent small-instance test completely enumerated all prefix subsets and all worker assignments for 60 four-family fixtures, with two and three workers. It matched the packing test on 5,338 prefixes and the existence of a productive feasible schedule at all 1,115 deadlines. [Small-instance verification](parallel_prefix_check.py)

## Reproduction

First obtain the four ranked trace files for each public seed and the full native rank-one archives following the trace and budget instructions. From this directory, use the corresponding full archive for each seed.

~~~sh
python3 -B parallel_prefix_check.py
python3 -B parallel_prefix.py "$TRACE_DIR" "$FULL_PRIMARY" 105211 | cmp - parallel_prefix-primary.tsv
python3 -B parallel_prefix.py "$TRACE_DIR" "$FULL_REPLICATION" 105223 | cmp - parallel_prefix-replication.tsv
~~~
