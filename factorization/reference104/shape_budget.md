# Does spending longer on ECM improve general factorization?

TIFA's retained general policy beat a width-dependent ECM budget on both new mixtures of semiprimes. The first set averaged 552.20 µs per complete factorization with the retained policy and 568.45 µs with the fitted policy. The second averaged 541.82 and 567.65 µs. Every width contained the same number of products with 20-, 26- and 32-bit smaller factors and balanced products. The fitted policy did help one class in both sets. On 128-bit products with a 32-bit factor it sped up factorization by **2.246× and 1.804×**. Its longer scan slowed both sets of balanced 128-bit products. [Complete timings A](shape_budget-confirm_a-cases.tsv.gz) · [Complete timings B](shape_budget-confirm_b-cases.tsv.gz)

| Product bits | Selected ECM budget | Retained / fitted, set A | Retained / fitted, set B | Retained µs, A / B | Fitted µs, A / B |
|---:|---:|---:|---:|---:|---:|
| 96 | 0.299 | 1.002× | 0.995× | 178.68 / 153.60 | 178.34 / 154.33 |
| 112 | 0.669 | 0.946× | 0.956× | 448.62 / 469.36 | 474.37 / 490.91 |
| 128 | 0.669 | 0.978× | 0.948× | 1,029.31 / 1,002.50 | 1,052.64 / 1,057.69 |
| Equal mixture | by width | **0.971×** | **0.954×** | **552.20 / 541.82** | **568.45 / 567.65** |

Across all 192 confirmation products the retained/fitted ratio was **0.963×** with a paired 95% bootstrap interval of **0.912–1.028×**. The two sets establish a failure to reproduce the training gain. Sampling uncertainty still permits a small gain on the underlying mixture. On the 16 products in the 128-bit, 32-bit-factor class the pooled ratio was **2.023× (0.981–3.311×)**. On the 16 balanced 128-bit products the ratio was **0.867× (0.860–0.874×)**. [Paired intervals](shape_budget-summary.tsv)

Training had favoured spending more on ECM. At 112 bits the selected policy averaged 440.63 µs and the retained default 532.02 µs on development. At 128 bits those times were 1,080.18 and 1,198.39 µs. The small development panel overstated the value of the extra curves even though every panel followed the same generation rules. All three sets used different products. [Development timings](shape_budget-training.tsv) · [Frozen selection rule](shape_budget-freeze.json) · [Runtime configuration](shape_budget-policy.cfg)

## What changed in the search

The constant limits an estimated cost relative to TIFA's table of balanced sieve costs. The general prepass first tries Pollard's $p-1$ method, then steps through ECM levels with increasing curve counts and stage bounds. The stock release uses 0.2 by default and 1.0 under its unbalanced hint. The three intermediate settings change one constant in the retained TIFA implementation. They use the same curve sequence, scalar arithmetic, sieve and complete factor checks as the baseline. The selected policy sees only the product's bit length. A curve level stops early when it finds a factor. [Build](shape_budget_build.py) · [TIFA release](https://pypi.org/project/tifa-factor/0.5.2/) · [Upstream source](https://github.com/milanje/tifa)

If the initial $p-1$ attempt fails, TIFA's general scheduler admits **whole ECM levels**. The following entries give the maximum number of curves reached if every preceding attempt fails. They count neither the initial $p-1$ attempt nor any sieve work. At 96 bits the fitted budget performs exactly the same search as the general default. At 112 bits the fitted budget adds four curves at stage-one bound 400. At 128 bits it adds seven curves at bound 800. [Release-iterator diagnostic](shape_budget_levels.py) · [Maximum curves and stage bounds](shape_budget-levels.tsv)

| Product bits | 0.2 | 0.299 | 0.447 | 0.669 | 1.0 |
|---:|---:|---:|---:|---:|---:|
| 96 | 4 | 4 | 7 | 7 | 7 |
| 112 | 7 | 7 | 11 | 11 | 18 |
| 128 | 11 | 18 | 18 | 18 | 26 |

At 128 bits the fitted budget increased time on balanced products by factors of 1.157 and 1.149 on the two sets. On the 112-bit products with a 32-bit smaller factor the fitted policy's speed ratio changed from 0.882× to 1.120× between the two sets. Because the class contributes its absolute time to the overall mean, a gain on several inexpensive inputs may be outweighed by a loss on a few slower ones. Each class and panel contains eight products. [All cells and paired uncertainty estimates](shape_budget-summary.tsv) · [Earlier comparison of the short and long ECM policies](hybrid_shape.md)

## Protocol and scope

The five budgets were fixed in advance at $(1/5)5^{j/4}$ for $j=0,1,2,3,4$. The 96 development products came from the earlier shape experiment. Per width, training selected the budget with the lowest mean of per-product median times. Each new set had 96 products from an independent seed. A different product warmed each process. All solvers received only hexadecimal products. The benchmark checked the complete sorted factor pair against independently PARI-certified labels and included exact primality checks and reconstruction in the per-input timer. Every one of the 4,704 development and 12,288 confirmation outputs matched its certified reference, with no external fallback.

Stock TIFA and a separate one-curve prefix remained fixed controls on all three panels. Eight process-order rotations were used for each confirmation panel and seven for development. The Apple M5 Max used one software thread and the same scalar service, grid and CPU configuration as the earlier shape panels. TIFA used the trained grid at 96 bits and packaged sieve settings at 112 and 128 bits. The estimates cover these widths, distributions and implementations. The paired intervals resample inputs within each panel, width and generating class. The full results include the per-input win count as well as the ratio of mean times. [New factors, products and seeds](shape_budget-inputs.tsv) · [Original development inputs](hybrid_shape-inputs.tsv) · [Benchmark](shape_budget_study.py)

Build the shared libraries once with the preceding shape experiment, then build the three intermediate-budget variants. The fit writes its Rust routing configuration before either confirmation is timed. [Earlier build](hybrid_shape.md)

~~~sh
python3 -B shape_budget_build.py "$shape_build" "$tifa052" "$combined_archive" \
  "$gmp" "$mpfr" "$flint" "$budget_build"
for step in freeze train fit confirm_a confirm_b summary; do
  python3 -B shape_budget_study.py "$step" "$budget_build" "$grid" "$libpari" "$results" || exit
done
python3 -B shape_budget_levels.py "$tifa052" "$gmp"
~~~
