# Single-prime modular collisions with a complete MPQS fallback

The collision searches split **zero of 132** independently drawn balanced semiprimes and **zero of 66** additional products with a broad prime ratio between 5 and 7. A separate constructed class has a witness modulo just one prime even though the true factor sum lies outside the bounded search. On its 66 short-offset products, one-pair product accumulation took **9.388 µs** and classical-scored MPQS took **245.823 µs**, a 26.18× ratio. A direct square check exploiting the same construction took **7.932 µs**, and elementary trial division near an inferred factor took **7.941 µs**. [Fixed designs and controls](bench_protocol.md) · [Matched measurements by class, seed and width](../results/collision104-bench-summary.tsv)

Let p and q denote the certified prime factors, p < q, and A = ⌈2√N⌉. For the constructed classes, p+q−A = 2(p−1)+j, with j from 0 to 127 or 128 to 2,047. The modular stage detects a collision because 2^(N+1−A) ≡ 2^j (mod p). No primality labels are passed to the algorithm. The same construction also gives q−p = A−2+j. Consequently the exact difference sieve can recover the factors from an integer square, and p lies in a short computable interval near (√2−1)√N. On the 66 larger-offset inputs the modular product took **19.743 µs**, compared with **8.002 µs** for the exact difference sieve. Both split every input. [Input construction](bench_inputs.py) · [Difference sieve](form.c) · [Bounds for the interval control](bench_protocol.md)

| Complete factorization, µs | Ordinary balanced | Factor ratio 5–7 | Constructed j < 128 | Constructed 128 ≤ j < 2,048 |
|---|---:|---:|---:|---:|
| Classical-scored MPQS | 242.721 | 252.379 | 245.823 | 230.290 |
| Stock MPQS | 304.897 | 338.462 | 311.721 | 300.264 |
| FLINT | 1,414.700 | 1,412.375 | 1,556.020 | 1,432.911 |
| PARI | 707.355 | 723.765 | 718.877 | 702.208 |
| Published filtered BSGS, 2²⁴ | 252.068 | 263.608 | 254.715 | 241.824 |
| Divisors near the inferred factor, 128 | 239.922 | 250.482 | 7.941 | 221.418 |
| Divisors near the inferred factor, 2,048 | 239.092 | 249.226 | 7.979 | 8.304 |
| Difference sieve, 128 | 237.909 | 247.091 | 7.932 | 226.851 |
| Difference sieve, 2,048 | 238.502 | 247.811 | 7.969 | 8.002 |
| Whole-pair product, 1 pair × 128 | 239.058 | 249.721 | 9.388 | 228.086 |
| Whole-pair product, 1 pair × 2,048 | 250.031 | 260.276 | 19.676 | 19.743 |
| Direct gcds, 9 pairs × 128 | 474.921 | 486.155 | 23.393 | 462.538 |
| Blocks of 32, 9 pairs × 128 | 254.160 | 263.677 | 9.775 | 241.664 |
| Whole-pair products, 9 pairs × 128 | 247.895 | 258.976 | 9.673 | 236.853 |
| Whole-pair products, 9 pairs × 2,048 | 342.782 | 352.444 | 19.992 | 19.998 |
| Geometric polynomial, 1 pair × 128 | 240.449 | 250.479 | 10.705 | 227.969 |
| Geometric polynomial, 1 pair × 2,048 | 249.272 | 260.825 | 19.490 | 19.467 |
| Geometric polynomial, 9 pairs × 128 | 252.523 | 263.229 | 11.073 | 239.687 |
| Geometric polynomial, 9 pairs × 2,048 | 311.935 | 322.910 | 20.070 | 20.065 |

The published filtered semiprime baby-step/giant-step comparison reached four ordinary products and none in the other classes. Among the 66 larger constructed offsets, the short tailored divisor interval also found two factors beyond the nominal 128 modular offsets, because its rounding bound conservatively enlarges the permitted factor interval. All short modular stages and the short difference search missed those 66. On zero-hit panels low-single-digit fluctuations in the fallback timing do not establish a factoring advantage. [Published semiprime method, Hittmeir §6](https://arxiv.org/pdf/2205.10074) · [Native BSGS and timing history](../hyper104/bsgs.md)

The measurements average four wall-clock samples by taking the median on each individual input, then the arithmetic mean across inputs. The 19 policies used the same process and one arm64 thread, with identical classical MPQS conditioning. The common prime tree used 48,793 bytes, the difference sieve used 7,372 shared bytes and the filtered BSGS tables used 267,840. Their last two initializations took 30.8 µs and 169.3 µs. Scalar collision products need no heap allocation. The geometric backend allocated 2,256 or 8,784 explicit scratch bytes per input at the given limits, in addition to implementation stack and GMP-internal scratch. All input-dependent preparation and cleanup are timed. [Whole-service driver](bench.c) · [Parameters and divisibility control](bench_policies.inc) · [Packed polynomial implementation](stage_poly.inc)

The 330 products are distinct from those in the preceding seven input manifests. PARI proved the two primes in each product, and FLINT checked them independently. All 25,080 timed calls, 6,270 warmups and 31,350 conditioning calls returned the certified factors. The separate Python validator rebuilt the baby powers modulo each prime, computed each target independently with modular exponentiation, and handled whole-modulus collisions through the integer-square condition. Across 4,950 bounded decisions it checked the factors, hit existence and any reported coefficient pair and localized offset. [Manifest](../results/collision104-inputs.tsv) · [Raw timing and counters](../results/collision104-bench.tsv) · [Independent verifier](bench_report.py)

## Reproduction

Use the library prefixes and pinned objects from the shared MPQS build. Set the macOS dynamic library search path for the relocated PARI installation as described there. [Dependency versions and base build](../forms104/bench.md)

```sh
out=/tmp/asal-collision104-repro
forms=/tmp/asal-forms-repro
(cd ../forms104 && sh bench_build.sh "$forms")
sh bench_build.sh "$forms" "$out"
python3 -B bench_inputs.py --gp "$PARI_PREFIX/bin/gp" > "$out/inputs.tsv"
"$out/bench" < "$out/inputs.tsv" > "$out/timing.tsv"
python3 -B bench_report.py "$out/inputs.tsv" "$out/timing.tsv"
```
