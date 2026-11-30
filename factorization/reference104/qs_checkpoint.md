# Can slow early sieve progress justify another ECM level?

On 384 new mixed semiprimes, choosing more ECM when the first quadratic-sieve batch produced few usable rows per scanned position took **602.711 µs** per complete factorization. Observing the same batch and continuing the sieve took **601.095 µs**. Their speed ratio was **0.9973×** (paired 95% interval 0.9710–1.0279). The 36 inputs that triggered the gate contained six of the 32 available additional splits. The gate identified costly sieve instances but selected too few instances that the additional curves could split. [Per-input observations](qs_checkpoint-per-input.tsv) · [Paired intervals](qs_checkpoint-ratios.tsv)

| Measured complete service | Times reaching the checkpoint | Extra blocks | Early splits from block | µs/input |
|---|---:|---:|---:|---:|
| Retained TIFA loaded from the existing library | — | 0 | 0 | 616.374 |
| Same checkpoint binary, continue SIQS | 155 | 0 | 0 | 601.095 |
| Same binary, always try the next ECM level | 155 | 155 | 32 | 581.249 |
| Same binary, try the learned low-progress gate | 155 | 36 | 6 | 602.711 |
| Same binary, use a fixed input hash at training firing rates | 155 | 41 | 13 | 574.209 |

The original TIFA control and the instrumented binary differ in linking, object layout and instrumentation. Giving credit to the gate for their timing difference would misattribute the effect. Its ratio against original TIFA was 1.0227× (0.9956–1.0539), while simply continuing SIQS in the same instrumented binary reached 1.0254× (1.0232–1.0277) relative to the original. The fixed hash ran more blocks and happened to find more factors. The expected cost of drawing exactly the same number of inputs as the progress gate uniformly within each width was **593.916 µs/input**, calculated from the two directly timed every/never responses per input. This last comparison is a randomized counterfactual. The Rust progress gate, input-hash control, always, never, and retained-library controls all ran as complete native services. [Measured and matched-rate comparisons](qs_checkpoint-summary.tsv) · [Verified calls](qs_checkpoint-holdout.tsv.gz)

## What the first batch exposed

All calls began with the ordinary retained TIFA policy, including the same Pollard and ECM prepass. The 155 products that reached the first complete native filter batch generated 8,275 usable rows there, of which 735 came from matched large cofactors. The table retained 47,437 distinct partials summed across inputs. The scanner had visited 130,779–2,691,939 actual coordinates per input by this point, including partly scanned chunks. The 36 gated products had **1,360 µs** of mean work remaining under ordinary continuation compared with **815 µs** for the other 119. However the next-level ECM block cost **208 µs** on average in the gated group and the mean of the remaining work times its hit indicator there was only **183 µs**, before charging completion after a successful split. This explains why predicting prolonged sieving can still give a poor switching decision. [Additional block and remaining times](qs_checkpoint-summary.tsv)

| Total bits | Reach / split with a 20-bit factor | With a 26-bit factor | With a 32-bit factor | With balanced factors |
|---:|---:|---:|---:|---:|
| 96 | 0 / 0 | 8 / 8 | 22 / 5 | 32 / 0 |
| 112 | 0 / 0 | 0 / 0 | 18 / 8 | 32 / 0 |
| 128 | 0 / 0 | 0 / 0 | 11 / 11 | 32 / 0 |

Each input class has 32 holdout products. Only the independent checker used their factors and the generating class. Conditioning on a width and failures alone along a fixed sequence of curves yields a single cutoff. Each survivor has the same sequence of failed tests. The observable studied here added within-width information from the sieve itself. [Earlier three-width ECM budgets](shape_budget.md) · [Lenstra on factor-size dependence](https://pages.cs.wisc.edu/~cs812-1/Lenstra1987.pdf) · [Kautz et al. on run-time observations in dynamic search policies](https://www.microsoft.com/en-us/research/publication/dynamic-restart-policies/)

## Design and reproduction

The single-thread native gate fires after the first ordinary candidate filter, with the actual sieve, table of partials and collected rows still live. The score uses all accepted rows, including large-cofactor pairs, divided by scanned positions. At 96, 112 and 128 bits an additional level used the release's next three curves at bound 200, four at bound 400, and seven at bound 800, with the original curve indices and native plans. An early proper factor passes through the original factoring machine and exact verification. On a miss the original sieve resumes in place. Every result was checked by FLINT primality, product reconstruction, and comparison with the independently PARI-certified factors. [Rust decision](qs_checkpoint.rs) · [Native instrumentation and next-level definition](qs_checkpoint_build.py) · [Matched driver](qs_checkpoint.c)

On 192 development products from the earlier shape study, 73 reached the checkpoint. Of three prespecified nonconstant gates at the lower quartile, median and upper quartile of progress, the lower quartile lost the least time. All three estimates were negative. The deployed gate retained this nonconstant choice to test the signal independently. Its width-specific thresholds were fixed before running the new 384 inputs generated from four new seeds. All 1,536 timed training decisions and 19,200 timed confirmation decisions agreed with the certified labels. The holdout repeated each of five policies ten times per input in one resident process per width with shuffled input order. Each method received the same input-specific factoring and primality task. Intervals resample paired inputs within seed, width and factor-size class. They describe this mixture and software on the Apple M5 Max. No single-integer parallel result was measured. [Frozen design](qs_checkpoint-freeze.json) · [Training calls](qs_checkpoint-train.tsv.gz) · [Thresholds](qs_checkpoint-policy.json) · [Holdout inputs](qs_checkpoint-inputs.tsv)

From this directory, use the TIFA 0.5.2 release build, the retained power-eight root-product package, the complete wide build, its combined shared library, the original 96-bit tuning grid and the PARI library. The 112- and 128-bit runs use packaged sieve settings. The stable resident build and study directories must be new. The check takes seconds once native dependencies have been built. [Matching libraries and build instructions](hybrid_range.md) · [Trial harness](qs_checkpoint_study.py) · [Summary calculation](qs_checkpoint_summary.py)

~~~sh
python3 -B qs_checkpoint_build.py "$release" "$package" "$wide" "$build"
for phase in freeze train fit holdout; do
  python3 -B qs_checkpoint_study.py "$phase" "$build" "$wide/combined.dylib" "$grid" "$pari" "$results" || exit
done
python3 -B qs_checkpoint_summary.py "$results"
~~~
