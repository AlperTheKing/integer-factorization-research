# Semiprime interval baby-step/giant-step

On the 66 constructed products with larger gaps in the first panel, filtered baby-step/giant-step (BSGS) took 15.54 µs for a complete factorization with a 2²⁴ window. The same binary took 32.84 µs with CRT method 4, 190.71 µs with the ascending progression-mask sieve and 246.51 µs with direct classical-scored MPQS. The 15.87× ratio to MPQS belongs to a published semiprime-specific approach. On the 66 ordinary balanced products, the corresponding figures for filtered BSGS and MPQS were 240.28 and 232.55 µs. [Original method, Hittmeir §6](https://arxiv.org/html/2205.10074#S6) · [Earlier deterministic BSGS and sieving](https://doi.org/10.1090/mcom/3313)

## What the timed stage does

Let N = pq with distinct odd primes. Write A = ⌈2√N⌉ and z = p+q−A. Since N+1−(p+q) = (p−1)(q−1), every unit modulo N satisfies the corresponding exponent congruence. We fix the unit 2 and write z = iD+j, 0 ≤ j < D. Store the residues 2^(−j) and search them with the giant residues 2^(iD−(N+1−A)). Every true z in [0,L) gives a collision. For each candidate, the program verifies the exact discriminant square, recovers the two integer roots, and checks their exact product and properness. This also works for tiny orders of 2. Hash buckets link **all** baby exponents, compare both limbs of the residue, and retain candidates inside the half-open window. Extra exponent aliases can increase work. The usual square-root search cost for list construction and giant steps excludes the cost of processing these aliases.

The plain method uses D = ⌈√L⌉. The filtered method forms the set of possible sums x+y mod W for xy ≡ N (mod W), W = 1440 = 2⁵·3²·5. The shift A converts these into allowed baby offsets mod W. Writing c for the number of allowed residues, D is the nearest positive multiple of W to √(LW/c), rounding ties upward. The giant step preserves the filter exactly. On the first 66 far inputs at 2²⁴, the filtered method used on average 486 baby entries and 186 giant lookups. Its 66 full-residue matches were all genuine. The full-residue chain also preserves spurious matches on smaller test cases.

The arithmetic uses two 64-bit Montgomery limbs, exact square verification, modular doubling/halving, and a direct inverse-power-of-two jump between successive admissible baby exponents. Per-input hash sizing, allocation, filling and cleanup are inside the timed call. The filtered method shared 267,840 bytes of input-independent residue tables; initialization took 186 µs in the first run. At 2²⁴ the per-input hash used 11,392–23,744 bytes across both panels (304–648 entries), averaging 18,397 bytes on the replication’s far class. This comprises 24 bytes per baby plus four bytes per bucket, with the next power of two at least twice the baby count. The filtered call also has a 2,880-byte local offsets buffer. By comparison the plain 2²⁴ hash used 131,072 bytes for 4,096 entries and its buckets. Figures exclude allocator metadata and the common fallback service. [Implementation](bsgs.c) · [Public range and counting interface](bsgs.h)

## First comparison

Both registered seeds 104951 and 104959 contribute 33 examples to each row. Timings are equal-input means of four-sample per-input wall medians in µs, for the full single-input service. The column headings give the ascending scan, the periodic CRT sieve and the two semiprime BSGS variants. The direct classical-scored MPQS reference took 246.48 µs on close, 246.51 µs on far, and 232.55 µs on ordinary inputs. All stages pay the same classical fallback when their range misses. [Protocol](bsgs_protocol.md) · [Input generation](crt_bench_protocol.md) · [Raw samples](../results/hyper104-bsgs.tsv) · [Full comparison with stock, FLINT and PARI and operation counts](../results/hyper104-bsgs-summary.tsv)

| Panel | Window | Early hits | Ascending mask | CRT4 | Plain BSGS | Filtered BSGS |
|---|---:|---:|---:|---:|---:|---:|
| close | 2^16 | 66/66 | 8.37 | 8.65 | 9.55 | 9.31 |
| close | 2^20 | 66/66 | 8.29 | 11.68 | 10.49 | 10.17 |
| close | 2^24 | 66/66 | 8.30 | 33.52 | 15.10 | 14.03 |
| far | 2^16 | 0/66 | 245.39 | 244.43 | 247.84 | 243.42 |
| far | 2^20 | 22/66 | 191.47 | 174.59 | 179.34 | 175.16 |
| far | 2^24 | 66/66 | 190.71 | 32.84 | 32.27 | 15.54 |
| ordinary | 2^16 | 0/66 | 233.51 | 232.34 | 234.66 | 231.51 |
| ordinary | 2^20 | 1/66 | 264.30 | 236.47 | 242.97 | 234.52 |
| ordinary | 2^24 | 2/66 | 763.61 | 272.06 | 278.94 | 240.28 |

## Replication and identical two-stage schedules

On fresh seeds 104971 and 104981 the filtered BSGS service took **15.02 µs** on the 66 larger-gap inputs. The improved CRT5 took **18.64 µs**. The seed-specific filtered BSGS versus CRT5 times were 14.60 versus 17.33 µs and 15.43 versus 19.96 µs. Adding the same ascending 2¹⁶ prepass to each long-range method preserved that ordering. Within the close class the prepass always found the factors, so all three composite schedules executed exactly the same algorithm. The fractions of a microsecond separating those three close means reflect timing variation. On all 66 ordinary inputs every early stage missed. [Replication protocol](bsgs_protocol.md) · [Certified replication manifest](../results/hyper104-ext-inputs.tsv) · [Replication raw samples](../results/hyper104-bsgs-ext.tsv) · [Per-seed and combined summaries](../results/hyper104-bsgs-ext-summary.tsv)

| Complete service, µs | Close | Far | Ordinary |
|---|---:|---:|---:|
| Classical MPQS | 257.13 | 245.59 | 245.58 |
| Ascending mask, 2^16 | 8.24 | 249.81 | 247.62 |
| Plain BSGS, 2^24 | 15.11 | 30.90 | 290.24 |
| Filtered BSGS, 2^24 | 13.63 | 15.02 | 251.17 |
| CRT4, 2^24 | 32.77 | 33.94 | 289.28 |
| CRT5, 2^24 | 18.92 | 18.64 | 261.14 |
| Ascending then filtered BSGS | 8.18 | 16.14 | 250.34 |
| Ascending then CRT4 | 8.17 | 35.17 | 289.55 |
| Ascending then CRT5 | 8.26 | 20.14 | 263.34 |

The first benchmark timed 15,048 complete factorizations and the replication timed 9,504. Every output matched both certified primes; each timed call also had a separately checked conditioning run. Python reconstructed the exact half-open interval membership on all 6,138 method/input rows and independently reconstructed each BSGS stride and baby/giant count. In the replication every combined method reported the exact sum of the corresponding standalone work counters on every path, including failed first stages. Memory and elapsed search costs for both stages were paid inside one service invocation. [Verifier](bsgs_report.py) · [Composite schedule](bsgs_ext.inc)

The standalone GMP cross-check covered 3,264 moduli of 3–104 bits for multiplication in Montgomery form, inverse-power jumps and positive/negative exponentiation. It also covered 9,024 small semiprime windows, 104 prime input cases, and both 2²⁸ paths on a 104-bit product. In 375 plain and 583 filtered cases, at least one candidate passed the group residue test but failed the exact factor check before the valid sum was reached. The ordinary optimized build and the ASan/UBSan build produced identical check output. [Test source](bsgs_check.c) · [Test counts](../results/hyper104-bsgs-check.txt)

## Reproduction

In this directory, use the same dependency prefixes and pinned factoring objects as the [complete-service build](../forms104/bench.md). Set FORMS_BUILD to its output directory. On macOS with a relocated PARI bottle, make its lib directory and the GMP lib directory visible to the dynamic loader as in the other benchmarks.

```sh
sh bench_build.sh "$FORMS_BUILD" /tmp/hyper-bsgs bsgs
/tmp/hyper-bsgs/bench < ../results/hyper104-crt-inputs.tsv > /tmp/bsgs.tsv
python3 -B bsgs_report.py ../results/hyper104-crt-inputs.tsv /tmp/bsgs.tsv

sh bench_build.sh "$FORMS_BUILD" /tmp/hyper-bsgs-ext bsgs-ext
/tmp/hyper-bsgs-ext/bench < ../results/hyper104-ext-inputs.tsv > /tmp/bsgs-ext.tsv
python3 -B bsgs_report.py ../results/hyper104-ext-inputs.tsv /tmp/bsgs-ext.tsv --extended

cc -std=gnu11 -O2 -Wall -Wextra -Werror -I"$GMP_PREFIX/include" bsgs_check.c -L"$GMP_PREFIX/lib" -lgmp -lm -o /tmp/hyper-bsgs-check
/tmp/hyper-bsgs-check
cc -std=gnu11 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -I"$GMP_PREFIX/include" bsgs_check.c -L"$GMP_PREFIX/lib" -lgmp -lm -o /tmp/hyper-bsgs-check-san
/tmp/hyper-bsgs-check-san
```
