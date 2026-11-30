# What a wider fallback predicts on the archived E/F mixture

The preceding study timed a finite modular search, two budgets for stock Brent and a complete sequence containing the modular search followed by the shorter Brent. Its search covers 108 of 127 exponents from 2 to 128. All four methods received the same integers and random seeds in each rotation. Each completed the prime factorization, ran A4 on the distinct factors, and reconstructed the product. These calls let us estimate the effect of widening the fallback while retaining the **original 108-degree search**. [Archived design](../power_sequence/broad_protocol.md) · [Exact replay script](wide_projection.py)

For each integer, cap and rotation, let $T_F$ be the standalone modular method's complete elapsed time, $S_F$ the duration of its divisor probe, and $T_B$ the stock Brent method's complete elapsed time. Use $T_F$ when the modular probe returned a divisor and $S_F+T_B$ otherwise. An outer-solver bypass has zero search duration. This charges parsing, the outer perfect-power screen, downstream factoring and A4 exactly once in the modeled call. Aggregate the three per-input predictions by their median, then average the medians within the family. Each of the nine families has eight equally weighted formal inputs per panel.

| One worker, mean complete latency in ms | Measured wide Brent | Measured modular then short | Predicted modular then wide | Predicted modular then short |
|---|---:|---:|---:|---:|
| E, equal-family mixture | 45.246 | 51.240 | **38.161** | 51.013 |
| F, equal-family mixture | 61.498 | 65.102 | **54.383** | 65.224 |
| E, multiplier above the bound | 206.870 | 325.459 | **206.977** | 322.793 |
| F, multiplier above the bound | 187.257 | 284.870 | **187.360** | 285.124 |
| E, uniform 192–204 bits | 122.083 | 121.916 | 122.345 | 122.345 |
| F, uniform 192–204 bits | 284.707 | 283.704 | 284.665 | 284.665 |

Against wide Brent alone, the projected one-worker mixture ratios are **1.186× and 1.131×**. The out-of-range results suggest that the shorter Brent budget accounts for most of the earlier sequence's deficit there. At cap two, the corresponding mixture estimates are 38.123 and 54.429 ms, versus observed wide-only times of 45.202 and 61.656 ms. These projections are retrospective and specific to the published population weights. [All family results, both worker caps and per-input calibration errors](wide_projection.tsv)

**Calibration.** Substituting the shorter Brent budget predicts a sequence whose complete native measurements are already available. On all 864 paired formal requests, its observed divisor equaled the first available standalone divisor, including cases where both probes missed. The short-model calibration errors in the cap-one mixture means were −0.44% and +0.19%, and at cap two they were +0.10% and −0.32%. Across both caps and the 18 panel-by-family groups, mean errors ranged from −1.88% to +4.06%. Absolute discrepancies on individual three-run medians reached 15.38%. Matching a mean therefore allows materially different per-number times.

The model assumes complete times and probe durations transfer between separately run processes. It omits interactions with cache state, allocation, scheduling and the added dispatcher. It supplies no observed timing for the composed wider arm, for the additional 18 wheels, or for the new singleton and residual routes. The paired calibration checks the model where a combined measurement exists. The new prospective panels and actual calls test the proposed dispatcher itself. [E raw calls](../power_sequence/e_calls.tsv.gz) · [F raw calls](../power_sequence/f_calls.tsv.gz) · [Prospective protocol](protocol.md)
