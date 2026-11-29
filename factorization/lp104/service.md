# Multiplier scores in complete factoring services

We tested twelve complete factoring services on two fresh cohorts of 288 integers. With equal weight for the uniform, balanced three-prime and balanced two-prime classes, the width-based ECM prefix followed by MPQS with the classical zero-moment multiplier score had the lowest measured time in both cohorts. It averaged 170.082 and 188.688 µs per integer, versus 183.568 and 204.705 µs with the unmodified upstream multiplier. The corresponding ratios against the control built from the same modified source layout were 1.0619 and 1.0747. [Primary results](../results/lp104-service-summary.txt) · [Fresh-cohort results](../results/lp104-service-repeat-summary.txt) · [Paired comparisons](../results/lp104-service-pairs.tsv)

| Workload and complete service | Primary, µs | Replication, µs |
|---|---:|---:|
| Balanced two-prime, direct stock | 252.247 | 324.599 |
| Balanced two-prime, direct same-layout rank 1 | 255.003 | 329.140 |
| Balanced two-prime, direct zero moment | 225.630 | 289.789 |
| Balanced two-prime, direct quarter moment | 221.032 | 288.891 |
| Equally weighted mixture, stock width prefix | 183.568 | 204.705 |
| Equally weighted mixture, same-layout width prefix | 180.618 | 202.776 |
| Equally weighted mixture, width prefix plus zero moment | 170.082 | 188.688 |
| Equally weighted mixture, width prefix plus quarter moment | 172.712 | 191.363 |

On the balanced two-prime class, direct quarter-moment selection led both cohorts. Its ratio relative to classical zero-moment selection was 1.0208 in the first cohort and 1.0031 on replication. Paired percentile intervals were 1.0065–1.0354 and 0.9821–1.0235. Relative to the matched rank-1 control, ratios of 1.1537 and 1.1393 had intervals of 1.1103–1.2004 and 1.0890–1.1907. The evidence for a distinct benefit from the quarter moment weakens on replication. Classical scoring with the width prefix led on uniform inputs in both cohorts. On balanced three-prime products, Edwards default led the first cohort at 106.274 µs and the YAFU size rule led the second at 100.428 µs. These intervals describe pairs of timings on a single shared host. [Per-class comparisons and intervals](../results/lp104-service-pairs.tsv)

Each cohort uses three distinct seeds with 32 integers from each of the three populations at every seed. Every service sees only the integer. A complete call includes small-prime removal on specialized paths, primality handling, every MPQS/ECM attempt, recursive completion and fallback. Perfect powers reuse the stock exact root detection. The altered score changes only the multiplier inside the two pinned kernels. The existing six-method controls keep their unmodified libraries. Rank 1 selects the stock multiplier from the same compiled object used for the other two scores. Service initialization warms both kernel widths in both builds. All methods use stock factor-base and interval tables. No table from the separate tuning study was installed. [Frozen protocol](service-protocol.md) · [Score construction](multiplier_build.py) · [Complete service](service.c) · [Shared recursion and fallback](../batch104/qs_policy.c)

All 576 integers are distinct across the two cohorts. The driver verifies the complete reference prime powers and compares every returned factorization, including all 41,472 timed and 6,912 warmup calls. A separate check compares twelve services to exact PARI on ten edge cases covering 1, primes, prime powers and inputs with small factors. Six rotated measurements of each input/method produce one median, then those input medians are averaged. Both wall and thread CPU samples are included in the raw tables. [Primary raw samples](../results/lp104-service.tsv) · [Replication raw samples](../results/lp104-service-repeat.tsv) · [Edge check](service_check.c)

The combined benchmark process took 8.95 and 7.52 ms to initialize. State initialization and the fixed warm-up calls for stock took 1.632 and 1.291 ms respectively in the two runs, versus 1.642 and 1.295 ms for the score-modified contexts. Native library setup took 5.216 and 4.580 ms, and common small-prime tree construction 0.458 and 0.357 ms. The tree initially owned 48,793 bytes. Stock and modified MPQS structures have the same size. Earlier allocator measurements for a warmed Kleinjung context pair gave about 2.43 MB. Each modified kernel has one read-only 3 × 25 × 2 array of 8-byte weights. The linked arm64 service has two local lp_weight symbols, totaling 2,400 bytes of weight tables. A fixed implementation needs one pair of kernel contexts. All input-dependent multiplier scoring is timed. [Prior context allocation measurement](../cm104/README.md) · [Table generation](multiplier_build.py)

Run in this directory with YAFU_SRC, FLINT_PREFIX, GMP_PREFIX, MPFR_PREFIX and PARI_PREFIX set to the same versions used elsewhere in this study. The POSIX shared library loader must be able to locate those libraries. [Build and flags](service_build.sh)

```sh
out=/tmp/asal-multiplier-service
sh service_build.sh "$out"
"$out/service-check"
"$out/service" > "$out/primary.tsv"
"$out/service" --seed 104623 --seed 104639 --seed 104651 > "$out/replication.tsv"
python3 -B ../portfolio104/analyze.py "$out/primary.tsv"
python3 -B ../portfolio104/analyze.py "$out/replication.tsv"
python3 -B service_pairs.py "$out/primary.tsv" "$out/replication.tsv"
```
