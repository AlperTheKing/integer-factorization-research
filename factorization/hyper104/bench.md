# Complete factorization with bounded Fermat searches

On 132 synthetic products constructed with close prime factors, the compressed progression sieve factored the product in **8.096 µs**, compared with **9.015 µs** for a conventional wheel searching the same interval and **240.571 µs** for direct classical-score MPQS. This gives 1.114× over the matched wheel (paired input bootstrap 95% interval 1.075–1.161) and 29.71× over MPQS. The corresponding wheel ratios on the two independently seeded panels were 1.111× and 1.117×. All large wins against MPQS on this class depend on the factors' proximity. [Frozen protocol](protocol.md) · [Exact search and sieve](stage.md) · [Certified input manifest](../results/hyper104-inputs.tsv)

With factors constructed near one of eight prescribed rational ratios, a fixed sixteen-multiplier schedule split 78/132 inputs early. The compressed sieve completed factorization in **115.512 µs**, versus **192.141 µs** with the same multipliers, term count, arithmetic and MPQS fallback using the conventional wheel. The advantage was 1.663× (paired 95% interval 1.547–1.853), with seed ratios 1.682× and 1.646×. All the bounded stages missed all 132 ordinary balanced products. [All observations](../results/hyper104-bench.tsv) · [Seed, width and offset breakdowns](../results/hyper104-bench-summary.tsv) · [Independent mathematical check of every search outcome](coverage.md)

Every table entry is a complete two-prime factorization in µs, averaged over the per-input medians of six wall-clock measurements. The native single-thread run used macOS arm64 and Apple clang 21. The common prime tree occupies 48,793 bytes. Input-independent sieve tables occupy 279,176 bytes and took 0.977 ms to initialize. Per-input setup and failed-search fallback are included in the times. The 35,640 measurements, 5,940 warmups and their 41,580 conditioning calls matched both certified factors with multiplicity. Each reported hit count is per 132, in the same order as the three input columns. [Complete-service driver](bench.c) · [Factor and label validation](bench_report.py)

| Policy | Ordinary balanced | Close factors | Near rational ratio | Stage hits |
|---|---:|---:|---:|---:|
| Direct classical-score MPQS | 236.660 | 240.571 | 239.102 | — |
| Stock Kleinjung MPQS | 307.784 | 307.828 | 307.389 | — |
| FLINT | 1,431.086 | 1,406.515 | 1,410.941 | — |
| PARI | 713.670 | 721.863 | 722.906 | — |
| YAFU GMP Fermat, matched k=1 window | 2,285.184 | 2,041.495 | 2,286.907 | 0 / 132 / 0 |
| Hart, k=480i through i=4,096 | 294.483 | 270.633 | 267.690 | 0 / 15 / 15 |
| k=1, 256 positions, scalar | 231.951 | 111.120 | 235.248 | 0 / 75 / 0 |
| k=1, 65,536 positions, scalar | 260.068 | 10.153 | 263.953 | 0 / 132 / 0 |
| k=1, 65,536 positions, wheel | 246.416 | 9.015 | 249.258 | 0 / 132 / 0 |
| k=1, 65,536 positions, direct masks | 249.239 | 9.157 | 252.718 | 0 / 132 / 0 |
| k=1, 65,536 positions, compressed masks | 232.958 | **8.096** | 236.141 | 0 / 132 / 0 |
| Sixteen multipliers, scalar | 389.358 | 90.747 | 222.624 | 0 / 104 / 78 |
| Sixteen multipliers, wheel | 349.146 | 82.324 | 192.141 | 0 / 104 / 78 |
| Sixteen multipliers, direct masks | 251.998 | 61.103 | 123.292 | 0 / 104 / 78 |
| Sixteen multipliers, compressed masks | 242.304 | 58.853 | **115.512** | 0 / 104 / 78 |

The Hart control implements the published multiplier 480 and one ceiling-square trial per index. The YAFU control uses its pinned GMP Fermat code with the equivalent u=(p+q)/2 interval, including its per-call modular-sieve setup. The much faster native wheel supplies the stricter equal-window control. The separately measured CRT methods extend the comparison to 16,777,216 positions. [Hart](https://doi.org/10.1017/S1446788712000146) · [Pinned YAFU kernel](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/trialdiv.c) · [YAFU build wrapper](bench_yafu.py) · [Long-window CRT comparison](crt_bench.md)

## Crossover for the ordinary panel

The initial interleaving showed a 1.6% advantage over direct MPQS on ordinary inputs with zero early splits. A follow-up on those 132 products crossed direct MPQS, the compressed-sieve entry with its stage disabled, and the same entry with the stage enabled. Each of the nine ordered pairs of preceding and measured policies ran once per repetition in shuffled order. Every call performed exactly one full-size fallback with the same MPQS multiplier on that input. Mean times give each preceding policy equal weight. [Driver](bench_match.inc) · [Raw crossover](../results/hyper104-matched.tsv) · [Paired differences](../results/hyper104-matched-summary.tsv)

| Seed | Direct MPQS | Disabled | Enabled | Enabled minus disabled, paired 95% interval |
|---|---:|---:|---:|---:|
| 104911 | 242.964 | 244.079 | 243.238 | −0.841 [−2.276, 0.611] µs |
| 104917 | 228.141 | 227.862 | 228.704 | +0.842 [−0.148, 1.800] µs |
| Both | 235.553 | 235.970 | 235.971 | **+0.001 [−0.883, 0.882] µs** |

The crossover resolves no speed advantage on ordinary inputs. This is a measurement of the complete service. The sieve still executes operations when it finds no factor.

## Reproduction

From this directory, export the pinned library prefixes and YAFU source checkout used by the existing MPQS build. Build the shared objects and produce a fresh certified manifest before running. [Shared build](../forms104/bench.md)

```sh
out=/tmp/asal-hyper-repro
forms=/tmp/asal-forms-repro
(cd ../forms104 && sh bench_build.sh "$forms")
sh bench_build.sh "$forms" "$out" main
python3 -B bench_inputs.py --gp "$PARI_PREFIX/bin/gp" > "$out/inputs.tsv"
"$out/bench" < "$out/inputs.tsv" > "$out/timed.tsv"
python3 -B bench_report.py "$out/inputs.tsv" "$out/timed.tsv"
sh bench_build.sh "$forms" "$out/match" match
"$out/match/bench" < "$out/inputs.tsv" > "$out/matched.tsv"
python3 -B bench_match_report.py "$out/inputs.tsv" "$out/matched.tsv"
```
