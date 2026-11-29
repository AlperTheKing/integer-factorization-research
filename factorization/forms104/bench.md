# Complete factorization and the cost of an unsuccessful form search

Across 576 fresh synthetic 72–104-bit inputs, the nine registered class-group front ends produced zero proper divisors before the fallback. They reached a rough composite larger than 64 bits on 230/288 and 237/288 inputs in the respective cohorts. The remaining cases finished in the shared small-factor and primality paths. On all 192 balanced two-prime products, extending the diagnostic to both individual seed forms and the signed mixture for each of k = 1, 3, 5, 7 also produced zero splits. The 192 generated prime pairs were independently proved by PARI and reconciled against every native input. All 58,752 measured full factorizations and 9,792 warmups agreed with the certified answers. Ten edge fixtures covering 1, primes, powers and mixed composites passed all 17 services. [Frozen protocol](bench-protocol.md) · [Independent manifest](../results/forms104-service-inputs.tsv) · [All initial-split observations](../results/forms104-service-probe.tsv)

Each cohort has 96 uniform integers, 96 balanced three-prime products and 96 balanced two-prime products. Methods receive only the integer. The specialized paths share the same small-prime removal, word completion, primality checks, recursive splitting, memory ceiling and Pomerance-scored MPQS fallback. The scalar arm64 timings below are means of per-input six-sample wall medians, in µs per complete factorization. All input-dependent class-group work is included. The primary and replication processes allocated the same 48,793-byte common prime tree. Initializing the libraries and both warmed MPQS contexts used 9.193 and 7.995 ms respectively. Form powers and collision tables are constructed within the calls. [Services](bench.c) · [All timings and CPU results](../results/forms104-service-summary.txt) · [Replication](../results/forms104-service-repeat-summary.txt)

| Complete policy | Balanced two-prime, primary / replication | Equal three-population mix, primary / replication |
|---|---:|---:|
| Direct Pomerance MPQS | 252.020 / 268.983 | 173.010 / 212.591 |
| Width-based ECM followed by Pomerance MPQS | 330.549 / 347.323 | **158.658 / 187.725** |
| FLINT form arithmetic, B=32, direct fallback | 274.095 / 288.780 | 193.512 / 233.097 |
| Word form arithmetic, B=32, direct fallback | 260.095 / 273.933 | 183.178 / 221.078 |
| Word form arithmetic, B=32, six doublings, direct fallback | 245.461 / 259.617 | 172.925 / 209.450 |
| Word form arithmetic, B=128, direct fallback | 290.572 / 306.318 | 207.700 / 246.903 |
| B=32 extended through 1024, direct fallback | 272.010 / 285.977 | 192.931 / 231.058 |
| Signed products of prime forms, direct fallback | 300.726 / 318.766 | 213.519 / 256.136 |

The fastest fixed method on the equal mix was the existing width-based ECM/MPQS control in both cohorts. On balanced three-prime products the existing Edwards ECM control led at 82.746 and 126.236 µs. A separate individual-stage observation on every eligible balanced input measured an average of 23.854 / 24.146 µs for the word B=32 attempt and 32.323 / 31.750 µs for the corresponding FLINT attempt. These standalone observations were taken after the full-service comparison. With zero initial splits, a model granting a free complete answer on every observed hit and charging the same direct MPQS cost on each miss gives exactly 1.000× on both two-prime corpora. [Stage-specific counts and diagnostic costs](../results/forms104-service-probe-summary.tsv)

## Controlled comparison of the six-doubling branch

The six-doubling branch appeared faster than the direct fallback in the 17-way interleaving, while the trace showed that every input took the fallback. We repeated these 192 inputs in a three-method crossover. The controls were the original direct MPQS entry and the same compiled class-group entry with its stage disabled. The candidate used that entry with the six-doubling stage enabled. For every input in each repetition, all nine ordered pairs of conditioning and measured methods occurred once in a deterministically shuffled order. Mean times below average per-input medians within each predecessor and then give predecessors equal weight.

| Cohort | Direct MPQS | Same entry, stage disabled | Same entry, stage enabled | Extra µs for stage, paired 95% interval |
|---|---:|---:|---:|---:|
| Primary, 96 products | 232.497 | 232.801 | 242.099 | 9.298 [8.258, 10.379] |
| Replication, 96 products | 244.335 | 245.506 | 255.308 | 9.802 [8.789, 10.779] |
| Both, 192 products | 238.416 | 239.153 | 248.704 | **9.550 [8.847, 10.292]** |

All 20,928 measured or conditioning/warmup calls took exactly one initial rough-primality check and one KMPQS call on the same full input. For each input all calls used the same multiplier, produced the same native return status and returned the same two certified primes. The initial sign of the timing difference did not survive matching the call site and preceding method. The controlled estimate shows the cost of unsuccessful form searches. The experiment cannot identify a specific microarchitectural cause for the timing difference between interleaving designs. [Crossover driver](bench_match.c) · [Individual observations](../results/forms104-service-matched.tsv) · [Paired results and uncertainty](../results/forms104-service-matched-summary.tsv)

## Reproduction

Run in this directory with the pinned YAFU checkout and the GMP, FLINT, MPFR and PARI prefixes exported as in the preceding MPQS study. The input manifest and benchmark independently implement the same fixed generator. No input-specific data are retained between factorizations. The ordinary build uses the default word arithmetic. The crossover build adds call-count checks inside its timing brackets, equally for all three methods.

```sh
out=/tmp/asal-forms-repro
mkdir -p "$out"
python3 -B bench_inputs.py --gp "$PARI_PREFIX/bin/gp" > "$out/inputs.tsv"
sh bench_build.sh "$out"
"$out/check"
"$out/bench" --seed 104681 --seed 104693 --seed 104711 > "$out/primary.tsv"
"$out/bench" --seed 104723 --seed 104729 --seed 104743 > "$out/replication.tsv"
python3 -B ../portfolio104/analyze.py "$out/primary.tsv"
python3 -B ../portfolio104/analyze.py "$out/replication.tsv"
python3 -B bench_probe.py "$out/primary.tsv" "$out/replication.tsv" "$out/inputs.tsv" "$out/probe.tsv" --probe "$out/probe"
sh bench_match_build.sh "$out"
"$out/match" < "$out/inputs.tsv" > "$out/matched.tsv"
python3 -B bench_match.py "$out/matched.tsv" "$out/inputs.tsv"
```
