# Exact four-multiplier prefix costs for retained MPQS relations

Across 66 public balanced semiprimes of 72–104 bits, **zero inputs yielded a divisor within 10% or 20% of their single-multiplier reference cost**. One input yielded a divisor at exactly 50%. Every one of the 66 global minimum costs can be attained by a single multiplier. Giving an oracle all four recorded families and independent control over where each family stops produced the same minimum cost as the previously computed best pair on every input. A multi-family allocation can tie a reported minimum.

The unit of cost is one painted sieve position. A prefix consumes every position of every polynomial in it. Rank 1 uses its uncensored archival trajectory up to native success, including beyond the 128-polynomial observation cap when present. The denominator is the cost through the first whole rank-1 polynomial whose native retained rows produce an exact nontrivial divisor. The remaining three ranks use their actual recorded polynomial horizons. The oracle combines retained rows across different multipliers, factors each external cofactor into prime labels, and has hindsight over all prefix lengths and the known test factors. It measures this set of relations and these trajectories. [Native trace definitions and horizons](trace.md)

| Result | Seed 105211 | Seed 105223 |
|---|---:|---:|
| Inputs | 33 | 33 |
| Hits at 10% / 20% / 50% | 0 / 0 / 1 | 0 / 0 / 0 |
| Rank-1 positions to divisor, summed | 7,682,304 | 7,619,840 |
| Four-family minimum positions, summed | 6,998,272 | 7,362,304 |
| Ratio of totals | 1.098× | 1.035× |
| Inputs improved over rank 1 | 13 | 7 |
| Largest individual ratio | 2.000× | 1.824× |

The sole 50% case was the primary 94-bit input. An independently checked square dependency occurs by 258,048 positions, versus 516,096 positions for rank 1. Each exact ledger records the four prefix lengths, minimum position count, divisor, complementary factor, and physical row identifiers. [Primary fixed budgets](budget_primary.tsv) · [Replication fixed budgets](budget_replication.tsv) · [Primary global minima and witnesses](budget_exact_primary.tsv) · [Replication global minima and witnesses](budget_exact_replication.tsv)

## Exhaustiveness and independent verification

The augmented GF(2) row records all prime parities, the sign, and one CRT character. A span contains the singleton character vector precisely when it contains a factor-producing square dependency for a unit modulo this product of two distinct odd primes. We first enumerated two prefix lengths explicitly. For the remaining pair, insertion with a prefix ordinal on each row yields the smallest fourth prefix that can supply the singleton at each third prefix. We also computed a necessary third prefix with the entire fourth stream free, and the converse. Their sum is a lower bound, since both conditions must hold for every productive allocation. Prefix costs are increasing, and these bounds eliminate only allocations that cannot improve the incumbent. Exhaustive small fixtures compare this procedure against direct rank at every allocation. The 412 budget checks include varying position costs, tied minima, missing witnesses, and a witness requiring all four families. [Weighted search and self-check](budget.py)

A separate verifier used ordinary elimination. It split the four-dimensional grid of strictly cheaper prefixes into boxes, restricted each coordinate by the remaining budget, and tested the span at the upper corner. If this corner cannot produce a divisor, none of the smaller allocations in the box can do so. This certified the 66 global minima in 629 primary and 703 replication boxes. For the 10% question it also used direct rank at every coordinatewise-maximal affordable allocation, 4,703 and 3,859 respectively. All 8,562 were unproductive. The verifier read each reported support from the original retained rows, reconstructed its signed integer product, proved it an exact square, and obtained the claimed nontrivial factor by gcd. [Independent verifier](budget_verify.py) · [Primary certificates](budget_check_primary.tsv) · [Replication certificates](budget_check_replication.tsv)

## Reproduce

The four rank streams, original full-horizon rank-1 geometry, public factor labels and previous two-family frontier are the inputs. Use the primary or replication versions together. Run once without `--exact` for the fixed budgets and once with it for the global minima.

```sh
cd factorization/multimult104
python3 -B budget.py --self-check
python3 -B budget.py "$LABELS" "$ARCHIVE" "$PAIR_FRONTIER" "$R1" "$R2" "$R3" "$R4" > "$OUT/budgets.tsv"
python3 -B budget.py --exact "$LABELS" "$ARCHIVE" "$PAIR_FRONTIER" "$R1" "$R2" "$R3" "$R4" > "$OUT/exact.tsv"
python3 -B budget_verify.py "$OUT/exact.tsv" "$ARCHIVE" "$R1" "$R2" "$R3" "$R4" > "$OUT/certificates.tsv"
```
