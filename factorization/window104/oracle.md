# Spatial concentration and factor-producing dependencies

On the 132 balanced 72–104-bit inputs, keeping the half of the interval closest in absolute polynomial value to zero produced a verified divisor on 83 inputs before the original MPQS stopped. Two block-aligned windows centred at the real roots also succeeded on 83, compared with 37 for alternating between the roots and one for the central half. The full interval succeeded on all 132. All quarter- and eighth-interval policies exhausted the recorded polynomials without a split. They could continue producing relations on additional polynomials. [Prespecified geometry](oracle_protocol.md) · [Per-input outcomes](../results/window104-oracle.tsv)

| Selected positions per polynomial | Positions across full traces | Smooth values | Eligible partials | Inputs split |
|---|---:|---:|---:|---:|
| Full | 34,006,528 | 14,732 | 319,111 | 132 |
| Half, smallest exact absolute values | 17,003,264 | 9,209 | 191,260 | 83 |
| Half, two real-root windows | 17,003,264 | 9,252 | 190,607 | 83 |
| Half, one alternating real-root window | 17,003,264 | 7,247 | 159,918 | 37 |
| Half, two outer quarters of the physical interval | 17,003,264 | 9,108 | 188,372 | 79 |
| Half, physical centre | 17,003,264 | 5,624 | 130,739 | 1 |
| Quarter, smallest exact absolute values | 8,501,632 | 5,882 | 115,885 | 0 |
| Quarter, two real-root windows | 8,501,632 | 5,864 | 115,602 | 0 |
| Eighth, smallest exact absolute values | 4,250,816 | 3,687 | 70,270 | 0 |
| Eighth, two real-root windows | 4,238,080 | 3,632 | 69,567 | 0 |

Relative to the full interval, the density of eligible rows increased 1.20× in the lowest-norm half, 1.46× in the lowest-norm quarter and 1.77× in the lowest-norm eighth. Complete factorization requires compatible relations whose product is a square and whose two modular roots differ at exactly one of the two prime factors. Higher density by itself did not supply enough such relations over the original polynomial sequence. The complete traces contain 8,983 polynomials. The all-eligible full-interval replay needed 5,490 of them to split all inputs. Each input retained its actual production stopping horizon, so the counts include all available rows even when a spatial policy ran out of polynomials. [Seeded totals and censored work](../results/window104-oracle-summary.tsv)

The 64-position block policies mimic the geometry of the native window solver, including clipping and overlap fallback, but allow every position with an eligible residual to reach the matrix. Eligible means fully smooth over the actual MPQS base or an opaque residual strictly above the largest base prime and below 2²⁰. The single-root window alternates from negative to positive starting at polynomial one. The twin-root window assigns any extra block to the positive root. For the exact-norm rule, equal values use ascending physical index. Eightfold block division can round below an exact eighth. [Placement and replay](oracle.py)

A separate calculation gives the first stage free and charges the independent classical reference's measured median time only for inputs missed within their original horizon. Under that *from-scratch* fallback convention, the resulting upper time ratio for half-width twin windows is 1.627× pooled, 1.504× on seed 105211 and 1.765× on seed 105223. The weighted ratio reflects the time to factor the particular missed inputs. This model makes no charge for either the search or the successful factorizations and does not model a solver that retains partial work when changing policy. The ratio is specific to this cohort, horizon and fallback. [Reference observations](../results/adic104-bench-sensitivity-raw.tsv)

## Independent checks

The replay separates smooth values and identical-residual pairs, eliminates signed parity rows, reconstructs every proposed square as an integer, checks the modular square congruence and tests a proper gcd. The independent verifier instead keeps each residual as a formal column and uses the two known prime labels to compute a CRT sign character on each row. A difference in signs on a parity dependency certifies a split. This computation reproduced the earliest productive polynomial, including every censored result, every slot count, and both relation counts in all 2,508 input-policy cells. The verifier computed exact-norm ranks by counting integer intervals satisfying |(Ai+B−A·disp)²−kN|≤t; the main replay sorted actual integer values. It independently compared integer-rounded algebraic root locations to the double-precision placements at all 80,847 combinations of polynomial, fraction and block policy. [Independent implementation](oracle_check.py) · [Certificates](../results/window104-oracle-check.tsv)

## Reproduction

Regenerate the original eligible-relation text in the [prime-power census](../adic104/oracle.md). The same 132-input trace is used here. All outputs are mathematical selections and counts.

```sh
python3 -B factorization/window104/oracle.py "$ORACLE_BUILD/relations.txt" \
  factorization/results/adic104-oracle.tsv /tmp/window-oracle.tsv
python3 -B factorization/window104/oracle_report.py /tmp/window-oracle.tsv \
  factorization/results/adic104-bench-sensitivity-raw.tsv /tmp/window-oracle-summary.tsv
python3 -B factorization/window104/oracle_check.py "$ORACLE_BUILD/relations.txt" \
  factorization/results/adic104-bench-inputs.tsv /tmp/window-oracle.tsv /tmp/window-oracle-check.tsv
```

## Filling the deferred halves

A second replay preserves every eligible relation. Within a batch of 1, 4, 16 or 64 polynomials, it examines the two root-centred half windows on each polynomial, then visits the remaining half of each polynomial before moving on to the next batch. The physical left-half-first control uses the same visit sizes and order. The recorded footprint charges the entire half-segment in which the first productive dependency appears. Every one of the 1,188 input/schedule combinations returned both certified prime factors. [Factors and stopping segments](../results/window104-oracle-deferred.tsv) · [Protocol](oracle_protocol.md)

| Order | Positions through first divisor | Half or full segments visited | Distinct polynomials visited | Full / selected positions |
|---|---:|---:|---:|---:|
| Original, full intervals | 21,275,904 | 5,490 | 5,490 | 1.000× |
| Twin halves, batch 1 | 21,114,496 | 10,888 | 5,490 | 1.008× |
| Twin halves, batch 4 | 21,012,992 | 10,827 | 5,560 | 1.013× |
| Twin halves, batch 16 | 20,719,360 | 10,654 | 5,848 | 1.027× |
| Twin halves, batch 64 | 19,535,232 | 9,989 | 6,997 | 1.089× |
| Left half first, batch 64 | 21,022,592 | 10,853 | 7,470 | 1.012× |

The largest batch saved positions on both seeds, with original/selected ratios of 1.084× and 1.095×. It required 1,507 additional distinct polynomials in the pooled run. These counts give the matrix all eligible rows and allow arbitrary free revisits. A live sieve incurs polynomial setup, marking, candidate verification and storage or recomputation costs. An independent verifier sorts the visits by batch, phase and original ordinal, constructs a signed CRT rank system using the certified factors and checks the earliest productive segment, charged positions and actual factor pair. [Seed and width details](../results/window104-oracle-deferred-summary.tsv) · [Independent certificate](../results/window104-oracle-deferred-check.tsv)

```sh
python3 -B factorization/window104/oracle_deferred.py "$ORACLE_BUILD/relations.txt" \
  factorization/results/adic104-bench-inputs.tsv /tmp/window-oracle.tsv /tmp/window-deferred.tsv
python3 -B factorization/window104/oracle_deferred_report.py /tmp/window-deferred.tsv \
  /tmp/window-deferred-summary.tsv
python3 -B factorization/window104/oracle_deferred_check.py "$ORACLE_BUILD/relations.txt" \
  factorization/results/adic104-bench-inputs.tsv /tmp/window-deferred.tsv /tmp/window-deferred-check.tsv
```
