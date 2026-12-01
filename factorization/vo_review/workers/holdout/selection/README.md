# How much could perfect selection save?

On the **18 new balanced products**, a free perfect selector gained **1.020620×** over native VO208 at one worker and **1.014917×** over cooperative native VO208 at two. Choosing the method by width alone saved zero at both caps. The same 206-bit product accounted for 124.783374 ms of the 124.847665 ms total single-worker difference and the entire 48.742334 ms difference at two workers. The upstream serial method won on this product and on one 198-bit product by 0.064291 ms. The Rust root cache won the two-worker case. This identifies which measurements determined the ceiling without assuming the product could have been recognized cheaply in advance. [Fresh medians](../medians.tsv) · [Fresh certificates](holdout.json)

| Fresh, equally weighted inputs | Best fixed ms | Perfect selection ms | Equal-weight speedup | Maximum over width frequencies | Maximum over individual input frequencies |
|---|---:|---:|---:|---:|---:|
| Six one-worker methods | 343.310252 | 336.374271 | 1.020620× | 1.046601× | 1.184307× |
| Six two-worker methods | 184.244697 | 181.536789 | 1.014917× | 1.033864× | 1.146262× |
| All twelve methods with at most two workers | 184.244697 | 181.536789 | 1.014917× | 1.033864× | 1.146262× |

Both width-mixture maxima are attained by putting all mass on the six 206-bit products. All costs are medians of three resident requests. Strict worker caps exclude the auxiliary upstream configuration that also needs a coordinator. Cold processes have their own measurements. Each data set is handled under its own measured clocks and available methods. [Holdout benchmark protocol](../protocol.md)

In the separate one-worker YAFU comparison, VO208 finished first on every one of the same 18 products. Thus selecting between those two methods in that paired data set has exactly 1× headroom under any mixture of the products. The nominal two-worker YAFU comparison also uses a third OS thread for coordination. [Separate upstream YAFU comparison](../yafu/README.md)

## Earlier products

On the earlier 18 balanced products, allowing six one-worker implementations to compete for each input reduced the equal-weight mean from **327.315500 ms to 327.248546 ms**. The entire difference came from one 198-bit product on which the native family adapter finished 1.205166 ms before the pristine native VO208 build. On two workers, cooperative native VO208 had the lowest median on all 18 products. The closest runner-up on any product took 1.059050 times as long. These results use the archived complete request medians, with factor reconstruction and both A4 decisions inside the clock. [Previous per-input medians](../../one_input/medians.tsv) · [Exact individual and width certificates](previous.json)

| Matched portfolio | Best fixed implementation | Uniform input mix | Most favorable width mix | Most favorable individual input mix |
|---|---|---:|---:|---:|
| Six one-worker builds | Pristine native VO208 | 1.000205× | 1.000809× | 1.003445× |
| Four two-worker builds | Cooperative native VO208 | 1.000000× | 1.000000× | 1.000000× |
| All ten builds with at most two workers | Cooperative native VO208 | 1.000000× | 1.000000× | 1.000000× |
| Separate one-worker VO208 / upstream msiqs comparison | Pristine native VO208 | 1.000117× | 1.000251× | 1.001280× |

Each entry is the ratio of the best fixed implementation's mean latency to the mean from free, perfect per-input selection. At every choice of frequencies, the fixed implementation is chosen afresh for those same frequencies. The width-mixture column allows any nonnegative proportions at 198, 200 and 206 bits, including zero, with equal frequency for the six products within each width. Its single-worker maxima occur when all requests are 198 bits for the six-build portfolio and 206 bits for the separate upstream comparison. With a selector that can see only the width, the ratio is exactly one for every width mixture in these previous comparisons. The upstream comparison was clocked in separate blocks and has its own cost matrix. [Upstream comparison](../../upstream/README.md) · [Upstream certificates](previous-upstream.json)

## Why each maximum is exact

For input $i$ and implementation $a$, let $t_{ia}$ be the median complete time in nanoseconds. For any given mix, selecting the minimum $b_i=\min_a t_{ia}$ gives the lowest possible routing cost, since each individual choice costs at least $b_i$. Summing these minima and dividing the best fixed total by their sum gives the equal-input column.

For each width $w$, let $C_{wa}$ be the mean time for method $a$ at that width, and let $B_w$ be the mean of the individual minima. For width probabilities $p_w$, the ratio is

$$
R(p) = \frac{\min_a \sum_w p_w C_{wa}}{\sum_w p_w B_w}.
$$

To certify an upper bound $V$, exhibit method probabilities $q_a$ satisfying $\sum_a q_a C_{wa} \le V B_w$ **at each width**. Weight those inequalities by any $p_w$ and add them. The cheapest fixed method costs at most the weighted mixture of the methods, so $R(p)\le V$. A workload $p$ achieving equality proves that this upper bound is attained. The same argument using individual inputs in place of widths gives the last column. For a selector seeing only width, set $B_w=\min_a C_{wa}$ instead. The rational matrix-game solver constructs both witnesses after substituting $y_w=p_wB_w/\sum_v p_v B_v$. The checker recomputes the inequalities in the original nanoseconds from raw receipts without calling the optimizer. [Earlier implementation and worked example](../../../width130/selection.md) · [Calculation](ceilings.py) · [Independent checker](check.py)

All bounds describe medians measured on the specified finite portfolio and panel. Timing variation can change the order of close medians. A new implementation, shared intermediate work, per-run stopping or additional inputs give a different matrix. On an earlier 36-input, 130–200-bit comparison of two other settings, free per-input selection gave 1.0375× under equal weights. The separate 130-bit, 60-input panel with varied smaller-factor sizes gave 1.3402× for its five-method portfolio. [Earlier two-method comparison](../../../measure/routing.md) · [Earlier five-method comparison](../../../width130/selection.md)

Run from this directory. The first command reads published medians. The independent check reconstructs three-repeat medians from raw warm requests and verifies endpoint labels, the selection totals and every upper and lower witness.

```sh
python3 -B ceilings.py ../medians.tsv > holdout.json
python3 -B check.py holdout.json ../receipts.jsonl.gz ../fixtures/inputs.tsv
python3 -B ceilings.py ../../one_input/medians.tsv > previous.json
python3 -B check.py previous.json ../../one_input/receipts.jsonl.gz ../../../family_order/transfer/inputs.tsv
python3 -B ceilings.py --upstream-receipts ../../upstream/receipts.jsonl.gz > previous-upstream.json
python3 -B check.py previous-upstream.json ../../upstream/receipts.jsonl.gz ../../../family_order/transfer/inputs.tsv
```
