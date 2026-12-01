# Two post-stripping residual-log checks discard valid one-large-prime relations

Removing just the two late checks restored **342 actual 1LP relations on 113 of 178** labeled balanced products. On the 128-bit inputs, every one of the 46 products had at least one such relation. The extra work outweighed the small decrease in polynomials processed. With both A4 checks included, removing the gate increased mean time by 3.94% at 100 bits and 1.91% at 128 bits. Both versions returned the supplied prime factors on every timed call. [Protocol](protocol.md) · [Per-input relation traces](trace.tsv) · [Per-input timing calls](calls.tsv.gz)

| Product width | Inputs | Inputs with a rescue | 1LP rows restored | Polynomials, original / removed | Complete time, original / removed, µs | Time ratio, removed / original (paired 95% interval) |
|---:|---:|---:|---:|---:|---:|---:|
| 60 | 66 | 34 | 53 | 1,079 / 1,079 | 78.152 / 78.500 | 1.0045 (0.9993–1.0097) |
| 100 | 66 | 33 | 69 | 9,355 / 9,343 | 344.530 / 358.121 | 1.0394 (1.0348–1.0438) |
| 128 | 46 | 46 | 220 | 27,777 / 27,704 | 2,865.109 / 2,919.804 | 1.0191 (1.0138–1.0238) |

For $N=707158487001301081$, reference input 4 at 60 bits, the second polynomial has a candidate at $x=242$. The post-strip remainder is **1,741,362,527 = 97 × 109² × 1,511**. The implementation's log is 46, the remaining sieve score 20, and the permitted ceiling 24. The comparison $46-20>24$ discards the candidate. Continuing through the same factor-base reductions leaves 1,511, which the original relation collector stores as a 1LP cofactor. The 60- and 100-bit rescues came from the narrow branch, and the 128-bit rescues came from the wide branch. No restored candidate reached storage as a full or 2LP relation on this sample.

To count rescues, an untimed copy evaluated the deleted condition and marked each candidate that would have been rejected. It counted a rescue only if that exact candidate subsequently reached relation storage. The disabled run encountered 1,010, 3,484 and 21,205 such would-be rejections at the three widths. Each variant terminates when it finds a factor, so their total stored relations can differ in either direction. At 128 bits the total was 89,777 versus 89,772 even though 220 individual suppressed rows were restored. Every observed solve finished on the first parameter-set attempt. [All totals and panel-specific estimates](summary.tsv)

The timed libraries were built from the identical pinned source and header using Apple clang 21, `-O3 -DNDEBUG -fno-vectorize -fno-slp-vectorize`. In the modified library the only source edit was deleting two identical `approx_log15_u64(q64) - S_rem` rejection conditions. The earlier `approx_log15_u128(Q) - S_rem - small_est` prefilter and all later cofactor classification steps remained active. The two diagnostic builds were separate from the timed binaries. The native bridge timed the default factor entry point, exact division and reconstruction of the pair, and A4 calls for both resulting leaves. The Python harness checked all 2,848 returned factor pairs and A4 verdicts. It alternated which method ran first on each input across eight passes, preinitialized contexts, and used input-level median times before averaging. Percentile intervals use 4,000 paired input resamples per group. These are measurements on one host; changing the heuristic may have a different cost on other distributions. [Build and source digest checks](build.py) · [Native clock boundaries](bridge.c) · [Library digests](libraries.json)

The input file contains 40 products from the public reference at 60 and 100 bits, 90 from the supplied VO holdout at the three widths, and 48 independently generated products with FLINT-certified prime labels. The public reference provided no 128-bit cases. [Inputs and exact labels](inputs.tsv) · [Generator](panel.py)

To reproduce, set `VO_SOURCE` to the directory containing the pinned `vo_siqs128.c` and `vo_siqs128.h`, and `A4_LIB` to the directory containing the project's `liba4pair.dylib`. The measured A4 library's SHA-256 is `53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae`. Both source revisions are checked by the build script, which writes only to its supplied output directory. From this directory:

```sh
python3 build.py --source "$VO_SOURCE" --out /tmp/vo128-post-gate-recheck --a4 "$A4_LIB"
python3 run.py --build /tmp/vo128-post-gate-recheck --inputs inputs.tsv --out /tmp/vo128-post-gate-output
python3 summarize.py --results-dir /tmp/vo128-post-gate-output
```

To verify the summary directly against the archived raw data:

```sh
python3 summarize.py | diff - summary.tsv
```
