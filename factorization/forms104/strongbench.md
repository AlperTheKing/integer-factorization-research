# Stronger class-group attempts before complete factorization

The two balanced 72–104-bit cohorts contain 96 distinct semiprimes each. Every service takes the integer alone and returns its complete prime factorization. The direct control uses the classical Pomerance-scored Kleinjung sieve after small-prime removal. The matched control runs the same extra dispatch and composite/primality checks as the class-group methods before invoking that sieve. The positive definite forms use the short-basis word engine. [Frozen protocol](strongbench-protocol.md) · [Arithmetic](wordform.md) · [Service](strongbench.c) · [Stage implementation](strong.c)

| Complete method | First 96, µs | Other 96, µs | First-attempt splits over all 192 |
|---|---:|---:|---:|
| Direct classical MPQS | 232.668 | 246.380 | — |
| Empty attempt plus classical MPQS | 232.442 | 245.758 | 0 |
| k=1, B₁=128, B₂=65,536 | 321.767 | 333.942 | 1 |
| k=1, B₁=512, no continuation | 376.447 | 390.125 | 1 |
| k=1, B₁=512, B₂=65,536 | 416.400 | 433.299 | 6 |
| k=1,3,5,7, B₁=512, B₂=65,536 | 937.728 | 976.306 | 28 |

Times are means of six-observation per-input wall medians on one arm64 thread. Discriminant and seed setup, stage work, proper divisor handling, and complete fallback enter the timings. All 17,280 timed calls and 2,880 warmups returned the certified prime factors with the correct exponents. The strongest four-multiplier method split 16 of 96 inputs in the first cohort and 12 of 96 in the second. Granting free complete solutions on all 28 productive inputs and charging the original input-specific matched control on each miss gives 1.090× and 1.063× respectively. The remaining mean in the combined model is 222.203 µs, versus 239.100 µs for the matched control. This diagnostic pertains to these registered seed forms, discriminants, and finite bounds. [Per-input timing and proper divisors](../results/forms104-strongbench.tsv) · [All 15 policies and ceilings](../results/forms104-strongbench-summary.tsv)

The independent order audit also predicts every stage outcome. If o is the certified order of the first prime form, let t be its odd part, E=lcm(1,…,B₁), and r=t/gcd(t,E). With no continuation, r must equal one. With continuation, r may be any odd integer at most 65,536. If the unique top order-two element of the original cyclic subgroup exposes a proper divisor and this bound holds, powering by E's odd part, the continuation and the squarings recover that divisor. A class of odd order yields the principal form. The check predicted all 2,304 individual results **including which divisor** was returned, and the first successful k and divisor on all 192 sequential trials. [Exact order certificates](../results/forms104-orders.tsv) · [Audit program](strongbench_report.py)

Use the exported library and source variables from the parent benchmark, with working directory here.

```sh
out=/tmp/asal-forms-strong
sh bench_build.sh "$out"
sh strongbench_build.sh "$out"
"$out/strongbench" < ../results/forms104-service-inputs.tsv > "$out/timing.tsv"
python3 -B strongbench_report.py ../results/forms104-service-inputs.tsv ../results/forms104-orders.tsv "$out/timing.tsv"
```
