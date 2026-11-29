# Selecting quadratic-sieve locations by known powers of two

Ordinary MPQS constructs an odd A and kN ≡ 1 (mod 8). For Q(x)=((Ax+B)²−kN)/A, the half of the indices giving odd Ax+B therefore satisfy 8 | Q(x). For 16 | Q and 32 | Q, two residue classes modulo 8 and 16 respectively suffice. The qualifying half of the first panel factored all 132 inputs natively, taking 282.98 µs on average. The complementary half took 734.19 µs despite having exactly the same per-polynomial footprint. The direct classical reference took 273.68 µs and the matched disabled build 257.18 µs. [First panel and all policies](../results/window104-stride-summary.tsv) · [Protocol](stride_protocol.md)

For an index i=r+st, where s is a power of two, each old physical root u modulo an odd base prime p transforms into (u+pj−r)/s, with j=(r−u)/p mod s in [0,s). The numerator is a multiple of s. Since u+pj is nonnegative and congruent to the least residue r, the resulting index lies in [0,p). We apply this formula to both split roots, the multiplier primes and the separate divisors of A. Sampling the original tiny-prime pattern and size threshold preserves the native score at every retained index. The counted binary checks every such byte against the original full sieve on the same polynomial. The unit check verifies 7,499,970 congruences independently, plus 98,304 polynomial/modulus patterns with shifted physical indices. [Marking](stride_paint.inc) · [Independent check](../results/window104-stride-check.txt)

## Does physical compression pay for the extra polynomials?

| First panel, 132 inputs | Complete µs | Polynomials | Marked positions, millions | FLINT fallbacks |
|---|---:|---:|---:|---:|
| Matched disabled | 257.18 | 8,814 | 33.75 | 0 |
| Qualifying half, full paint then suppress | 437.25 | 12,106 | 46.37 | 0 |
| Qualifying half, compressed | 282.98 | 12,106 | 23.19 | 0 |
| Complementary half, compressed | 734.19 | 37,911 | 84.57 | 0 |
| Divisible by 16, compressed | 440.09 | 20,816 | 21.37 | 1 |
| Divisible by 32, compressed | 1,321.95 | 48,646 | 35.53 | 30 |

The first study used seeds 105337 and 105349. The second used unseen seeds 105353 and 105359 to test a compressed representation throughout exact candidate evaluation and relation decomposition. The split is supplied in the original polynomial coordinates, preserving the original root-square congruence. We also tested a fixed schedule that restores the full native interval every second, fourth or eighth polynomial. Six wall and thread-CPU measurements per input use independent conditioning contexts with the counters and score audit compiled out. All reported numbers charge fallback and two-factor output verification. On this host the first-stage timed variant reserves 32,769 extra score bytes and up to 4,100 bytes of compressed roots per kernel context. The audit has an additional 65,536-byte validation array. [First raw measurements](../results/window104-stride-raw.tsv) · [Follow-up measurements](../results/window104-inplace-summary.tsv)

| Independent follow-up, 132 inputs | Complete µs | Polynomials | Marked positions, millions |
|---|---:|---:|---:|
| Direct classical MPQS | 251.40 | — | — |
| Matched disabled | 240.87 | 8,936 | 34.50 |
| Qualifying half, expand for exact evaluation | 270.82 | 12,349 | 23.91 |
| Qualifying half, compressed through evaluation | 263.19 | 12,349 | 23.91 |
| Full interval every second polynomial, otherwise qualifying half | 257.66 | 10,385 | 30.09 |
| Same with every fourth polynomial | 257.89 | 11,275 | 27.18 |

All follow-up methods completed without fallback. On every input the compressed and expanded even/odd implementations agreed on the ordered physical survivor fingerprints, polynomial counts, candidates, multiplier and factors. The fourth-polynomial hybrid also agreed with a separate full-paint-and-suppress implementation. In-place evaluation improved 270.82 to 263.19 µs within the restricted half. Extra polynomial work still outweighed the savings against the matched native control. The best hybrid's reference/actual ratio was 0.976× against the independent classical reference and 0.935× against the patched-disabled reference. [Full raw follow-up](../results/window104-inplace-raw.tsv)

## Reproduce

Set YAFU_SRC, GMP_PREFIX, MPFR_PREFIX, FLINT_PREFIX and PARI_PREFIX as in the previous [native study](../adic104/bench.md). Run the following from this directory with the libraries on the loader path.

```sh
out=/tmp/asal-stride-reproduction
mkdir -p "$out"
python3 -B ../lp104/multiplier_build.py "$YAFU_SRC" "$out/ref" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
python3 -B stride_build.py "$out/first" "$out/ref"
python3 -B stride_build.py --followup "$out/second" "$out/ref"
python3 -B ../adic104/bench_inputs.py --gp "$PARI_PREFIX/bin/gp" --seeds 105337 105349 > "$out/first.tsv"
python3 -B ../adic104/bench_inputs.py --gp "$PARI_PREFIX/bin/gp" --seeds 105353 105359 > "$out/second.tsv"
"$out/first/bench" < "$out/first.tsv" > "$out/first-raw.tsv"
"$out/second/bench" < "$out/second.tsv" > "$out/second-raw.tsv"
python3 -B stride_report.py "$out/first.tsv" "$out/first-raw.tsv"
python3 -B stride_report.py --followup "$out/second.tsv" "$out/second-raw.tsv"
cc -std=gnu11 -O2 -fsanitize=address,undefined stride_check.c -o "$out/check"
"$out/check"
```
