# Complete factoring with local and periodic CRT sieves

On 66 constructed products with larger Fermat offsets, the periodic CRT search completed factorization in **32.984 µs** with a search length of 2²⁴. The best materialized local-list implementation took **37.931 µs**, giving 1.150× (paired 95% interval 0.993–1.314). The scaled-list bit index took 35.595 µs. The compressed progression took 191.727 µs, giving a larger 5.813× (3.778–8.436) comparison; direct classical-score MPQS took 247.412 µs. All search methods reached the same 66 factors. Local-list/periodic ratios for the two seeds were 1.254× and 1.067×. [Frozen protocol](crt_bench_protocol.md) · [Raw timings and counters](../results/hyper104-crt-bench.tsv) · [Width and seed summaries](../results/hyper104-crt-bench-summary.tsv)

Each row shows complete factorization time in µs, including fallback on misses. The three search columns are the fastest of the conventional wheel and compressed progression (always the compressed progression here), the fastest local-list implementation (always the word index here), and the fastest of the five tested CRT variants. The winner among CRT variants was periodic in every row except the far class at 2¹⁶, where the local index led. Machine, arithmetic, completion, input mix and factor validation are matched across each row. All inputs within a class received the same search length. [Fresh independently certified numbers](../results/hyper104-crt-inputs.tsv) · [CRT implementation](crt.c) · [Full-service driver](bench.c)

| Input class | Positions | Hits / 66 | Direct MPQS | Best wheel / progression | Best local CRT | Best CRT |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary | 65,536 | 0 | 232.979 | 234.665 | 231.960 | 231.678 |
| Ordinary | 1,048,576 | 1 | 232.979 | 263.666 | 241.038 | 237.675 |
| Ordinary | 16,777,216 | 2 | 232.979 | 758.243 | 275.672 | 273.311 |
| Close | 65,536 | 66 | 244.799 | 8.500 | 9.258 | 8.771 |
| Close | 1,048,576 | 66 | 244.799 | 8.467 | 16.180 | 11.840 |
| Close | 16,777,216 | 66 | 244.799 | 8.609 | 35.994 | 33.658 |
| Larger constructed offset | 65,536 | 0 | 247.412 | 246.137 | 243.623 | 243.623 |
| Larger constructed offset | 1,048,576 | 22 | 247.412 | 190.525 | 179.170 | 173.745 |
| Larger constructed offset | 16,777,216 | 66 | 247.412 | 191.727 | 37.931 | 32.984 |

On close inputs the progression enumerates increasing offsets and stops early. CRT visits the same bounded interval in residue-class order. A small solution offset can appear late in that traversal, which accounts for different operation counts despite identical decisions. At 2²⁴ on ordinary balanced products, 64/66 calls still fall back to MPQS. Even the fastest complete CRT policy averaged 40.332 µs longer than direct MPQS. Small differences in zero-hit interleavings should be read alongside the earlier matched crossover. [Original crossover](bench.md) · [All measured methods and work counters](../results/hyper104-crt-bench-summary.tsv)

All 4,158 bounded input/method decisions matched the independent calculation of the exact first proper square at p+q−ceil(2√N), including offsets and the returned prime up to complement. The 19,800 measured calls, 4,950 warmups and their 24,750 conditioning calls returned both certified factors with multiplicity. Each cell averages per-input medians from four single-thread measurements. In this process the CRT tables occupied 346,036 bytes and took 0.642 ms to initialize. The progression and wheel tables occupied 279,176 bytes and took 0.907 ms to initialize; the common prime tree occupied 48,793 bytes. All per-input construction and search costs are included. [Independent validator](crt_bench_report.py)

## Reproduction

From this directory with the library prefixes and shared objects prepared as in the first benchmark, run the following commands. [Shared build and environment](bench.md)

```sh
out=/tmp/asal-hyper-crt-repro
forms=/tmp/asal-forms-repro
sh bench_build.sh "$forms" "$out" crt
python3 -B crt_bench_inputs.py --gp "$PARI_PREFIX/bin/gp" > "$out/inputs.tsv"
"$out/bench" < "$out/inputs.tsv" > "$out/timed.tsv"
python3 -B crt_bench_report.py "$out/inputs.tsv" "$out/timed.tsv"
```
