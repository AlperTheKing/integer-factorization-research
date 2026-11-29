# Three-period CRT and a short ascending prefix

Adding the modulo-23×29 period reduced the number of integer square tests from **826,023 to 207,233** across 198 fresh synthetic products. The sieve still traversed 250,450 blocks in both runs and reached the same 132 early splits. At the fixed 2²⁴ cap, complete time fell from 118.365 to 99.029 µs per product, **1.195×** (paired 95% interval 1.162–1.239). The two seeds gave 1.195× and 1.196×. The extra shared tables occupied 138,808 bytes and took 3.061 ms to initialize, in addition to 346,036 bytes and 0.625 ms for the two-period CRT. [Preregistered comparison](ext_bench_protocol.md) · [Independent input manifest](../results/hyper104-ext-inputs.tsv) · [Raw timings](../results/hyper104-ext-bench.tsv)

On the 66 products constructed with larger offsets the three-period search took 19.184 µs. The matched two-period search took 34.527 µs, a speed ratio of **1.800×** (1.714–1.879); local-list CRT took 32.573 µs, **1.698×** (1.467–1.964). The two-period to three-period ratios were 1.735× and 1.856× on the individual seeds. Against ascending progression at the same cap the ratio was 10.444× (6.853–14.891), and against direct classical-score MPQS it was 12.805× (10.514–15.812). The CRT controls establish how much of the gain comes from the additional period. [All paired comparisons by class and seed](../results/hyper104-ext-bench-summary.tsv)

Each cell is the equal-weight mean of four-sample per-input wall-time medians, in µs. Each class contains 66 products; the final column gives them equal weight. The short ascending search spans 2¹⁶ positions and the long search spans 2²⁴. The two-phase policies receive only the integer. If the short search misses, they pay for full long-search setup and revisit any overlapping work. The 279,176-byte ascending sieve shared tables took 0.857 ms to initialize. [Fixed schedules](ext_bench.inc) · [Complete-service timing harness](bench.c)

| Complete policy | Ordinary balanced | Close factors | Larger constructed offset | Equal mixture |
|---|---:|---:|---:|---:|
| Direct classical-score MPQS | 245.084 | 258.442 | 245.653 | 249.726 |
| Stock MPQS | 315.855 | 329.470 | 306.040 | 317.122 |
| FLINT | 1,407.654 | 1,441.830 | 1,519.862 | 1,456.449 |
| PARI | 712.439 | 720.433 | 711.439 | 714.770 |
| Short wheel | 259.976 | 10.495 | 261.316 | 177.262 |
| Short ascending progression | 242.934 | 8.563 | 243.573 | 165.024 |
| Long ascending progression | 752.711 | 8.514 | 200.362 | 320.529 |
| Long local-list CRT | 292.839 | 37.997 | 32.573 | 121.136 |
| Long two-period CRT | 287.426 | 33.141 | 34.527 | 118.365 |
| Long three-period CRT | 258.466 | 19.437 | **19.184** | 99.029 |
| Short progression, then local-list CRT | 291.102 | 8.433 | 33.907 | 111.147 |
| Short progression, then two-period CRT | 287.940 | 8.422 | 35.700 | 110.687 |
| Short progression, then three-period CRT | 262.185 | 8.538 | 20.631 | **97.118** |

The two-phase three-period search gained **1.140×** (1.113–1.176) over its two-period counterpart on the equal mixture, with seed ratios 1.127× and 1.154×. Against the same two-phase schedule with local-list CRT it gained 1.144× (1.117–1.180). Compared with immediate three-period search, the short prefix gained 1.020× (1.003–1.041) over the mixture. The close class always stopped in the common short pass and averaged 8.538 µs. All 66 larger-offset inputs needed the second pass, which increased their mean from 19.184 to 20.631 µs. All 66 ordinary products exhausted both passes and fell through to MPQS. The two-phase three-period policy took **262.185 µs on ordinary products versus 245.084 µs for direct MPQS**, an increase of 6.98%. The 2.571× ratio against MPQS on the equal mixture reflects its two-thirds constructed population. [Earlier ordinary-input crossover](bench.md) · [Matched results](../results/hyper104-ext-bench-summary.tsv)

All 10,296 timed calls, 2,574 warmups and their 12,870 conditioning calls returned both certified primes with multiplicity. For each of the 1,782 bounded search decisions the independent factor-label formula p+q−ceil(2√N) predicted the observed hit or miss and the precise offset. Every one of the 594 two-phase transitions matched the short bound, and all measured work counters for each two-phase call equaled the sum of the constituent searches actually executed. The two new seeds 104971 and 104981 shared no input with the preceding 594 products. [Validator](ext_bench_report.py) · [Earlier long-window experiment](crt_bench.md)

## Reproduction

From this directory, use the same library prefixes, sources and shared MPQS objects as the initial measurement. The previous generator retains its original seed pair by default. [Shared build instructions](bench.md)

```sh
out=/tmp/asal-hyper-ext-repro
forms=/tmp/asal-forms-repro
sh bench_build.sh "$forms" "$out" ext
python3 -B crt_bench_inputs.py --gp "$PARI_PREFIX/bin/gp" --seeds 104971 104981 > "$out/inputs.tsv"
"$out/bench" < "$out/inputs.tsv" > "$out/timed.tsv"
python3 -B ext_bench_report.py "$out/inputs.tsv" "$out/timed.tsv"
```
