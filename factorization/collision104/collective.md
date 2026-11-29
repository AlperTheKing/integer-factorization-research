# One polynomial across all 43 coefficient pairs

At 43 pairs and 65,536 offsets per pair, a collective polynomial reduced complete runtime on 66 ordinary balanced products from **4,180.909 µs** to **3,255.937 µs** against separate geometric evaluation, a factor of 1.284 (paired 95% interval 1.278–1.290). Both seeds gave essentially the same ratios, 1.285 and 1.283. Neither method found a factor before fallback on these 66 inputs. Direct classical-scored MPQS took **255.156 µs**. On products with larger constructed offsets, separate evaluation finished sooner, and ordinary trial division in the interval implied by the construction found both factors in **14.104 µs**. [Fixed protocol](collective_protocol.md) · [All paired estimates and counters](../results/collision104-collective-summary.tsv)

| Complete method, µs | Ordinary balanced | Constructed offset below 16,384 | Constructed offset 16,384–65,535 |
|---|---:|---:|---:|
| Classical-scored MPQS | 255.156 | 242.666 | 252.349 |
| Stock MPQS | 320.745 | 308.067 | 319.404 |
| FLINT | 1,416.232 | 1,439.171 | 1,504.046 |
| PARI | 712.915 | 704.531 | 712.084 |
| Published filtered single-sum BSGS, 2²⁴ | 263.441 | 249.579 | 260.913 |
| Trial near inferred factor, 16,384 | 254.288 | 9.565 | 238.524 |
| Trial near inferred factor, 65,536 | 264.305 | 9.809 | 14.104 |
| Separate geometric, 43 × 16,384 | 1,852.981 | 982.077 | 1,842.540 |
| Collective polynomial, 43 × 16,384 | 1,568.345 | 1,309.557 | 1,563.375 |
| Separate geometric, 43 × 65,536 | 4,180.909 | 2,403.365 | 2,156.825 |
| Collective polynomial, 43 × 65,536 | 3,255.937 | 2,991.914 | 2,994.428 |
| Ordinary product accumulation, 43 × 16,384 | 4,311.316 | 2,450.733 | 4,284.999 |

Each column comprises 66 products. The eligible modular methods recovered all short constructed products at either budget, and all long constructed products only at the larger cap. The inferred-factor interval is conservative and also found four of the large-offset products at the smaller cap. The published single-sum method exhausted its window on every input. At 65,536 the complete collective scan on a miss took one aggregate gcd, 172 packed convolutions and 461,904 bytes of explicitly allocated temporary memory. Separate geometric evaluation used 43 gcds, 51 convolutions and 53,328 explicit bytes. GMP internal temporaries are additional. The memory difference is part of the measured tradeoff. [Implementation and scratch accounting](stage.md) · [Certification and raw samples](../results/collision104-collective.tsv)

## Why a second coefficient pair solves about half the constructed inputs

The inputs were constructed to put a witness at the last pair (8,7). Among the 132 constructed numbers, the seventh pair (4,1) gave the first proper split on **31 of 66** short cases and **36 of 66** long cases. These were exactly the cases for which 2 is a quadratic residue modulo p, the smaller prime. Every other constructed case reached the last pair. The collective search paid for all targets on both classes. In the separate scan those 67 early exits saved 36 pairs apiece. [Independent per-prime verification](collective_report.py)

Write u = √p and t = (√(8q)−√(7p))². By construction the integer j = ⌊t⌋−2(p−1) lies in [0,L) and 8q > 7p. Set δ = √t−√2u and v = (2√q−√p)². Direct expansion gives

```text
t − 2p   = 2√2 uδ + δ²
v − 7p/2 =  √7 uδ + δ²/2.
```

For δ ≥ 0 the second difference is at most √(7/8) times the first. Thus v−7(p−1)/2 < 7/2 + √(7/8)(L−2), which is at most L for L ≥ 32. For δ < 0, t ≥ 2p−2 ≥ p, hence δ ≥ −2/((1+√2)u). It follows that v−7p/2 ≥ −2√7/(1+√2) > −7/2. The quantity 2√q−√p remains positive and does not exceed √(7p/2) in this case. In both cases the integer j′ = ⌊v⌋−7(p−1)/2 lies in [0,L). When 2 is a quadratic residue modulo p, its multiplicative order divides (p−1)/2. The pair (4,1) therefore has a local collision at j′ whatever the value of that order. The numerical verifier checks whether a proper divisor is returned if both primes collide at the same offset. The guarantee concerns the construction and a local collision modulo p.

The independent validator built 256 baby powers per prime and checked 256 giant steps for each coefficient pair, on both primes. It retained all exponent aliases and checked simultaneous hits against the integer-square test. All **1,584** bounded method decisions matched. The 9,504 timed calls, 2,376 warmups and 11,880 conditioning calls returned both certified factors. The timings are equal-input means of four-sample wall-time medians from one arm64 process/thread. [198 new inputs](../results/collision104-collective-inputs.tsv) · [Driver policies](collective_policies.inc)

## Reproduction

With the same dependencies and base MPQS objects as the initial comparison, run the following in this directory. [Base build](bench.md)

```sh
out=/tmp/asal-collision104-collective-repro
sh bench_build.sh "$FORMS_BUILD" "$out" collective_policies.inc stage.c ../hyper104/bsgs.c
python3 -B collective_inputs.py --gp "$PARI_PREFIX/bin/gp" > "$out/inputs.tsv"
"$out/bench" < "$out/inputs.tsv" > "$out/timing.tsv"
python3 -B collective_report.py "$out/inputs.tsv" "$out/timing.tsv"
```
