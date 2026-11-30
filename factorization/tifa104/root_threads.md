# Factoring one input with several requested workers

The balanced, one-input TIFA interface gave the stock 0.5.2 library a **1.039×** speedup when the thread request increased from one to six. The same change gave the root-product and smooth-power candidate a **1.037×** speedup. Over the same 132 products, the candidate was **1.094×** as fast as stock with one requested worker and **1.092×** with six. All 4,224 complete calls returned the two certified prime factors and recorded zero fallbacks. [Timing summary](root_threads-summary.tsv) · [Case timings](root_threads-cases.tsv.gz) · [Checks per run](root_threads-runs.tsv)

| Actual SIQS workers when six requested | Inputs | Stock 1 requested µs | Stock 6 requested µs | Candidate 1 requested µs | Candidate 6 requested µs | Stock / candidate at six requested (95% interval) |
|---|---:|---:|---:|---:|---:|---:|
| All inputs | 132 | 190.239 | 183.028 | 173.845 | 167.685 | 1.092 (1.084–1.099) |
| One, 72–99 bits | 112 | 148.124 | 148.818 | 134.067 | 133.010 | 1.119 (1.109–1.128) |
| Two, 100–104 bits | 20 | 426.081 | 374.599 | 396.602 | 361.861 | 1.035 (1.027–1.044) |

With the shared grid, factor-base sizes of 200 through 235 enable a second SIQS worker for the 100–104-bit group. There stock accelerated **1.137×** and the candidate **1.096×**, compared with their own one-worker runs. With six requested workers, the upstream selector returns the minimum of six, 64, and the configured base size divided by 100 and rounded down. Raw selector values of zero or one take the serial route. A separate run instrumented both the actual selector and successful pthread creation. Each input used a single relation-collection pass with the worker count shown in the table. The two-worker path used one newly launched thread and the caller. [Recorded worker counts](root_threads-caps.tsv) · [Upstream selector](https://github.com/milanje/tifa/blob/v0.5.2/lib/algo/src/siqs.c#L1840)

The experiment used the prior certified panel and identical generic scalar flags and tuning grid for all builds. Only the worker count in the public options structure changed between the paired drivers for each archive. Eight fresh-process passes rotated the four arms through four forward and four reverse orders. The metric is the mean across inputs of each input's eight-observation median wall time. Intervals use 4,000 input-level paired resamples stratified by bit width. The recorded thread CPU clock covers the caller only. Each service handles one input at a time. [Build and panel hashes](root_threads-freeze.json) · [Experiment](root_threads.py)

## Reproduction

Use a fresh build directory and output prefix. Supply the matched 0.5.2 stock tree, the directory of the root-product plus smooth-power candidate, and the extended-width balanced driver. Set the panel to the archived `root_product-inputs.tsv`, and supply the official grid named `siqs.tuning`.

```sh
for action in build measure trace summary; do
  python3 -B root_threads.py "$action" "$stock" "$candidate" "$driver" \
    "$gmp" "$flint" "$mpfr" "$panel" "$grid" "$build" "$prefix" || exit
done
```
