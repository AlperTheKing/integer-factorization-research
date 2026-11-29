# Complete factorization with half-integer quadratic norms

On 264 balanced synthetic products of 72–104 bits, using the half-integer basis at the scored multiplier found 42 proper factors within the fixed polynomial budget. The integer basis at the same multiplier found 29. The half-integer basis added six successes on the development panel and seven on the fresh replication, retaining all 29 integer-basis successes on these inputs. Total time per completed factorization increased from 760.548 to 770.262 µs. Direct classical-scored Kleinjung MPQS averaged 247.129 µs. [Frozen protocol](order-protocol.md) · [Kernel](order_panel.inc) · [All input-level timings and stage outcomes](../results/cfrac104-order-bench.tsv)

| Policy | Development splits /132 | Fresh splits /132 | Development µs | Fresh µs |
|---|---:|---:|---:|---:|
| Matched classical-scored MPQS | — | — | **254.555** | **239.702** |
| Original Kleinjung MPQS | — | — | 327.244 | 306.746 |
| Width-based ECM/MPQS, classical score | — | — | 338.313 | 326.433 |
| FLINT | — | — | 1,436.307 | 1,432.763 |
| PARI | — | — | 720.007 | 704.192 |
| k=1, contiguous integer norms | 0 | 0 | 497.703 | 487.736 |
| k=1, selected convergents, integer basis | 12 | 10 | 754.331 | 742.570 |
| k=1, selected convergents, half-integer basis where applicable | 14 | 15 | 749.307 | 736.079 |
| Scored k, contiguous integer norms | 0 | 0 | 520.304 | 503.083 |
| Scored k, selected convergents, integer basis | 12 | 17 | 771.619 | 749.477 |
| Scored k, selected convergents, half-integer basis | 18 | 24 | 781.411 | 759.112 |
| Scored k, contiguous half-integer norms | 0 | 0 | 547.360 | 530.107 |

The scored half-integer search split 41 of 64 products in the 72–79-bit bracket and one of 64 in the 80–87-bit bracket. It split none of the 136 larger products. Its sole split above 79 bits was 1,486,210,618,388,761,211,437,009 = 797,867,440,661 × 1,862,728,747,469, on polynomial 57. Even in the 72–79-bit bracket, where the stage succeeded most often, it averaged 626.821 µs per complete factorization against 77.180 µs for the paired direct MPQS.

With k=1, the half-integer basis added seven successes over the integer basis and retained all 22 earlier successes. At the same scored k, the half-integer basis generated 2,944 paired partial relations and reached 77 dependencies. The integer basis generated 2,464 pairs and reached 57 dependencies. The timing ratio of integer to half-integer versions was 0.9874, with paired 95% bootstrap limits 0.9820–0.9938. All seven front ends together covered 49 distinct inputs. Granting free complete answers on these 49 and charging the observed input-specific matched-control times on misses gives 233.655 µs, or **1.0577×**. Applied only to the fresh panel this model yields 1.0652×. [Width strata, paired comparisons, operation counts and ceiling](../results/cfrac104-order-summary.tsv)

## Controls and verification

The development inputs reuse two fixed 66-product seed panels. Replication uses two previously unused equal-width panels, bringing the total to four independently seeded panels with 264 distinct inputs. PARI certified all prime labels and the native driver checked the labels again with FLINT. All 19,008 timed outputs, 3,168 warmups and 22,176 conditioning calls returned both certified primes with multiplicity one. Each of 1,848 separate untimed stage calls matched the timed early-divisor outcome on its input and supplied the counters. For every development input, the ordinary and integer k=1 paths also reproduced every prior counter, proper divisor and stopping polynomial. On all 129 inputs congruent to 3 modulo 4 the k=1 half-integer fallback and its integer control had identical counters and outputs. [Certified manifest](../results/cfrac104-order-inputs.tsv) · [Independent comparison of benchmark records](order_bench_report.py) · [Previous k=1 records](../results/cfrac104-norm-bench.tsv)

All policies run with the same fixed factor base length, relation capacity, interval length, maximum polynomial count and scalar build. The measured calls charge multiplier and basis selection, all input-specific setup and allocation, valuation sieving, elimination, divisor recovery and complete fallback. The input-independent root lookup and collector are resident across calls (341,266 and 398,256 bytes). The shared small-factor tree uses 48,793 bytes. Every new integer resets the relation collector. The matched control is allowed to skip the norm stage entirely. The per-process common setup timings appear in the raw timing file. The norm collector and its lookup are initialized before timings, so these are warm-process figures. The local arm64 host load averages just after completion were 1.37, 2.20 and 2.20. Wall and thread CPU observations are included. [Driver](bench.c) · [Shared collector and memory sizing](../subsum104/README.md)

## Reproduction

Use the documented [scalar build and library setup](bench.md) and its forms object directory. Run from this directory. The optional previous-run argument also verifies the unchanged k=1 paths.

```sh
out=/tmp/asal-cfrac104-order-rebuild
mkdir -p "$out"
(cd ../forms104 && sh bench_build.sh "$out/forms")
sh norm_build.sh order "$out/forms" "$out/bench"
python3 -B bench_inputs.py --gp "$PARI_PREFIX/bin/gp" --seed 104801 --seed 104803 --seed 104851 --seed 104857 > "$out/inputs.tsv"
"$out/bench" < "$out/inputs.tsv" > "$out/bench.tsv"
python3 -B order_bench_report.py "$out/inputs.tsv" "$out/bench.tsv" --previous ../results/cfrac104-norm-bench.tsv > "$out/summary.tsv"
```
