# Direct upstream msiqs on the transfer panel

On 18 previously studied balanced semiprimes, one-worker VO208 with the eight-prime configuration took 328.75 ms per input, against 368.01 ms for the native upstream serial msiqs public API. The ratio of summed input medians was 1.119×, with a 95% input-paired stratified bootstrap interval of 1.095–1.145. VO208 finished sooner on 17 of the 18 products. On the remaining 206-bit case (seed 6408739, index 0) the medians were 538.27 ms for VO208 and 537.58 ms for msiqs. [Results](summary.tsv) · [Paired ratios](ratios.tsv)

| Bits | Inputs | VO208 elapsed, ms | Upstream elapsed, ms | Upstream / VO208 | VO208 wins |
|---|---:|---:|---:|---:|---:|
| 198 | 6 | 250.24 | 287.58 | 1.149 | 6 |
| 200 | 6 | 277.41 | 314.31 | 1.133 | 6 |
| 206 | 6 | 458.61 | 502.13 | 1.095 | 5 |

The times are means of input medians over three rotations. The CPU times were 328.49 and 367.70 ms respectively. Peak resident memory including the warm request reached 24.42 MiB for VO208 and 15.20 MiB for msiqs. The host-wide busy reading, including the benchmark, had median 7.42% and range 6.47–15.79%. All 108 scored and 36 warm calls returned the expected ordered factors, correct product and two accepting A4 decisions. The input set had already informed the choice of the eight-prime configuration. [Protocol](protocol.md) · [Process records](blocks.tsv) · [Original output lines](receipts.jsonl.gz)

The upstream engine comes from commit `9aae19efead320e4848464997c29c5fea3baaef4`, built by the earlier native reference with `-O3 -march=native -falign-loops=32 -UPSIQS`. The fixed-input wrapper calls the archived adapter, which selects the documented serial `gmp_siqs` call with trial start 0 and automatic large-prime policy. The prebuilt VO208 engine uses its pinned compiler-default q8 build with the wider large-prime bound. The same Rust driver measures both from the request through the product and A4 leaf checks. To reproduce with the pinned local builds, run `python3 measure.py --prepare`, `python3 measure.py --run` and `python3 analyze.py` in this directory. [Engine build](../../first_factor/reference/build.py) · [API adapter](../../../reference104/parallel_ref.c) · [VO208 build](../../family_order/transfer/build.py) · [Pins](pins.json)
