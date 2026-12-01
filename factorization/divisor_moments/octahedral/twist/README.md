# Jacobi-selected differential twist

The Jacobi-selected walk found a divisor directly on all 64 previously measured 28-bit semiprimes. The classical Klein and quadratic walks each succeeded directly on 62. Selecting the twist and completing extraction took 8.8% more time than Klein, 25.3% more than the quadratic walk, and 2.48 times as long as FLINT. Each of the eight passes favored all three controls on extraction time. All 2,048 completed results reconstructed the input and passed A4 on both factors. [Fixed protocol](protocol.md) · [Raw data](timings.tsv.gz) · [Summary](summary.tsv) · [Pass ratios](pass_ratios.tsv)

| Method | Direct hits | Mean map calls | Extraction µs | With A4 µs |
|---|---:|---:|---:|---:|
| Jacobi-selected twist | 64 | 46.50 | 2.077 | 3.506 |
| Classical Klein | 62 | 50.63 | 1.909 | 3.335 |
| Quadratic Brent | 62 | 154.28 | 1.658 | 3.086 |
| FLINT | — | — | 0.837 | 2.260 |

The means in the two right columns give each input equal weight through its median of eight calls. The timed twist searched $a=0,\ldots,32$. On every input it found an admissible Jacobi symbol without extracting a divisor in the selector. The selected $a$ and frequencies were 0 (37), 1 (13), 2 (6), 4 (4), 5 (1), 6 (1), and 11 (2). A separate trial over the known factors checked afterward that exactly one factor admitted a square root of $-(a^2+1)$ for every selected value. The input product was the only information supplied to any timed method. [Factorization kernel](twist.rs) · [Timing harness](bench.rs)

For the local check, fix $h=a^2+1\ne0\bmod p$. We evaluated every projective line point, including infinity, for each prime $5\le p\le199$ and each $0\le a\le\min(32,p-1)$. We grouped inputs by the computed projective invariant and checked every regular fiber. The 632 charts of negative character yielded 7,940 regular fibers, each containing 8 points. The 656 positive-character charts yielded 2,612 regular fibers, each containing 24 points. The program also checked the conic equation and excluded the predeclared branch fibers. [Exact finite verifier](check.rs) · [Counts](fibers.tsv)

Hardware, native libraries and scalar compilation flags were shared with the [earlier studies](../benchmark.md). This run reused the 28-bit panel after the chart-free Klein study. Run the metric summarizer directly on the compressed data. Compile the native benchmark as in the earlier studies, from this directory with the Klein build option so the reference arm selects that map.

~~~sh
rustc --edition=2024 -O -D warnings -C overflow-checks=yes check.rs -o /tmp/twist-fibers
/tmp/twist-fibers
rustc --edition=2024 -D warnings summarize.rs -o /tmp/twist-summary
gzip -dc timings.tsv.gz | /tmp/twist-summary
rustc --edition=2024 --cfg 'feature="klein"' -D warnings -C opt-level=3 -C target-cpu=generic \
  -C no-vectorize-loops -C no-vectorize-slp \
  -L "native=$FLINT_LIB" -L "native=$A4_LIB" \
  -C "link-arg=-Wl,-rpath,$FLINT_LIB" -C "link-arg=-Wl,-rpath,$A4_LIB" \
  bench.rs -o /tmp/twist-bench
/tmp/twist-bench ../../norm_bench/inputs.tsv > /tmp/twist-run.tsv
~~~
