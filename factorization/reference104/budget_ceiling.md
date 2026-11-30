# How much can choosing an ECM budget save?

On 192 balanced and unbalanced synthetic products, the retained TIFA implementation's default budget was the fastest fixed choice among the five tested ECM budgets at **547.013 µs**. Choosing separately at each product width after seeing the timings gave **546.769 µs**. Even choosing the best timed budget for each individual product gave **489.452 µs**, a **1.118×** retrospective speed ratio. This quantifies the opportunity within this menu on these products. [All estimates](budget_ceiling-summary.tsv) · [Original complete-factor timings and protocol](shape_budget.md)

| Information available when choosing among five budgets | Fit on 96 different development products, µs | Best choice using all 192 evaluation products, µs |
|---|---:|---:|
| Same budget constant on every input | 569.331 | 547.013 |
| Product width | 568.130 | 546.769 |
| Width and whether the product is balanced | 494.380 | 494.023 |
| Width and exact generating class | 494.256 | 493.656 |
| Individual input and its measured performance with every choice | — | 489.452 |

Each of the two evaluation panels had eight products in each of twelve cells. Widths were 96, 112 and 128 bits. Classes had a 20-, 26- or 32-bit smaller prime, or two equal-width primes. The table takes the median over runs on each product first, then the arithmetic mean across products. Each policy minimizes this mean within its information groups. All timings include completion and checking of the factorization. The two shape rows use the generating labels for free. A real solver would need an external source for the label or a predictor whose time and errors are included. The fixed and width-only fits use no factor labels. The per-input row uses hindsight.

## Does one bit of information suffice?

Several budget constants run the identical ECM schedule at a given width. Pooling repetitions of equivalent schedules before taking medians changes the retained baseline to **546.898 µs**. With a free balanced/unbalanced label, the schedule learned on the development set gave **494.203 µs**, a **1.107×** pooled ratio. Its ratios on the two separate panels were **1.135×** and **1.079×**. Using exact generating classes and fitting directly on the evaluation panels gave **493.861 µs**, just 0.342 µs lower. [Physical schedules](shape_budget-levels.tsv)

The development fit used the following short schedule for balanced inputs and long schedule for the other three classes. Holding the relative shares of those three classes equal, write $g$ for the mean saving from the long schedule on them, $d$ for its penalty on balanced inputs, and $b$ for the balanced share. Giving **every** input the long schedule pays when $(1-b)g-bd>0$. The reported break-even shares use the two evaluation panels and depend on this mixture.

| Width | Maximum curves, short / long | Saving on unbalanced, µs | Penalty on balanced, µs | Break-even balanced share |
|---:|---:|---:|---:|---:|
| 96 | 4 / 7 | 15.470 | 59.703 | 20.6% |
| 112 | 7 / 18 | 99.251 | 568.995 | 14.9% |
| 128 | 11 / 18 | 96.057 | 443.973 | 17.8% |

With physically distinct schedules, the individual hindsight estimate was **490.143 µs**. To test timing-selection noise, one calculation selected each product's schedule using even rounds and scored on odd rounds, then swapped the halves. The mean of the two held-out scores was **492.400 µs** versus a matched half-sample default of **548.272 µs**, a **1.113×** ratio. Both halves still refer to the same products. Stock TIFA and the separate one-curve prefix are controls from a wider experiment and fall outside the five-budget menu.

Run the following commands in this directory to regenerate both displays. The script checks the products, factor sizes, distinct panels, method completion, cell counts and repetition counts. [Analysis script](budget_ceiling.py)

~~~sh
python3 -B budget_ceiling.py | cmp - budget_ceiling-summary.tsv
python3 -B budget_ceiling.py --mixture
~~~
