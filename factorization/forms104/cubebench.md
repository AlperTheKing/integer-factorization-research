# Complete factorization after a four-form signed relation search

On the same 192 synthetic balanced products as the individual-form study, a search using four split prime forms, coefficient half-width eight and B=512 split 30 inputs before falling back to MPQS. Sixteen hits occurred on the first 96 products and fourteen on the other 96. This is a targeted follow-up on those cohorts. The two sets were not newly drawn for the signed search. [Frozen policy](cubebench-protocol.md) · [Native cube implementation](cube.c) · [Individual signed witnesses](../results/forms104-cube-probe.tsv)

The complete services use identical small-prime removal, primality checks and classical-scored MPQS recursion. The control skips the class-group stage in the same call site. For each timed observation the preceding call is always this no-op control on the same integer. Methods rotate across slots and reverse traversal on alternate inputs. All 6,912 timed calls, 1,152 algorithm warmups and 8,064 conditioning calls returned both certified prime factors. The separate probe ran all twelve (k,B) cells on all 192 inputs and agreed with every early exit of the timed algorithm. Every proposed divisor equals one of the independently certified primes. The table gives means of per-input six-sample medians in µs on one arm64 thread including fallback. [Timings](../results/forms104-cube-bench.tsv) · [Summaries and operation counts](../results/forms104-cube-bench-summary.tsv)

| Policy, coefficient half-width 8 | Splits before fallback, primary / replication | Complete µs per input, primary / replication |
|---|---:|---:|
| Classical direct MPQS control | — | **235.966 / 249.736** |
| B=32, k=1 | 0 / 1 | 405.032 / 418.630 |
| B=128, k=1 | 0 / 2 | 504.612 / 520.094 |
| B=512, k=1 | 5 / 3 | 916.809 / 940.131 |
| B=128, k=1,3,5,7 until first split | 4 / 7 | 1,315.262 / 1,327.237 |
| B=512, k=1,3,5,7 until first split | 16 / 14 | 2,808.430 / 2,935.865 |

Even granting zero-cost full answers on every input hit by any of the twelve cells leaves 224.957 µs per input across both cohorts when misses retain their measured MPQS cost. Relative to the matched control at 242.851 µs, this gives 1.080× under that model. The actual B=512 four-multiplier search took 2,872.148 µs including fallback. Its extra successful relations demonstrate coverage, while the costs and measured hit distribution keep it well below the target for a general speedup.

At B=512 the separate single-form search with residual-order limit 65,536 split 28 of the same 192 inputs. Of these, 24 were also split by the signed coefficient box, four were unique to that single-form search, and six were unique to the signed box. With its second stage disabled, the single-form search split three products, all included among the 30 signed-box hits. Granting free answers on the union of all 34 successes and charging the matched control on the remaining inputs gives 223.159 µs per input, a ratio of 1.088×. These comparisons use proper factors from the same four discriminants. [Single-form per-input returns](../results/forms104-strongbench.tsv) · [Signed-box per-input returns](../results/forms104-cube-probe.tsv)

## Reproduction

Use the same pinned libraries, checkout, ordinary benchmark build directory and certified inputs described in the [full benchmark report](bench.md). The cube binary compiles its scalar word arithmetic with the short-basis implementation and links precisely the same MPQS fallback objects. Per-input tables for the coefficient box and for the root generators are constructed during each attempt.

```sh
out=/tmp/asal-forms-repro
sh cubebench_build.sh "$out"
"$out/cubebench" < "$out/inputs.tsv" > "$out/cube-timings.tsv"
"$out/cubebench" --probe < "$out/inputs.tsv" > "$out/cube-probes.tsv"
python3 -B cubebench_report.py "$out/inputs.tsv" "$out/cube-timings.tsv" "$out/cube-probes.tsv" --strong ../results/forms104-strongbench.tsv
```
