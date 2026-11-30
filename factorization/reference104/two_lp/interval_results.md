# Factor-base size and sieve interval on 24 fresh balanced products

Full-base one-large-prime SIQS gave the lowest mean elapsed time across the three widths, 87.88 ms at one worker and 49.10 ms at two. The best measured two-large-prime configuration used half the ordinary factor base and a proportionally reduced sieve interval. Its means were 116.99 and 67.20 ms. The original positive-multiplier msiqs control used 92.76 and 50.12 ms. [Prospective experiment](interval_protocol.md) · [Full timing table by width](interval_summary.tsv)

| Method | One worker, ms | Two workers, ms | One/two-worker peak RSS, MiB |
|---|---:|---:|---:|
| Full base, 1LP | 87.88 | 49.10 | 13.39 / 13.34 |
| Ordinary positive msiqs | 92.76 | 50.12 | 13.06 / 13.00 |
| Signed TIFA | 93.36 | 52.23 | 24.11 / 23.88 |
| Half base, 2LP, scaled interval | 116.99 | 67.20 | 8.03 / 8.63 |
| Half base, 2LP, original interval | 119.44 | 69.05 | 8.11 / 8.98 |
| Third base, 2LP, original interval | 126.13 | 75.44 | 6.86 / 7.30 |
| Third base, 2LP, scaled interval | 133.53 | 83.07 | 6.73 / 7.06 |
| Quarter base, 2LP, original interval | 163.93 | 99.24 | 6.23 / 6.64 |
| Third base, 1LP, scaled interval | 165.33 | 101.65 | 5.86 / 6.19 |
| Quarter base, 2LP, scaled interval | 170.70 | 105.39 | 6.13 / 6.41 |

At the half base, shortening the interval gave a 1.021× time ratio at one worker and 1.028× at two. The same change increased latency at the smaller bases. Keeping the interval and third base matched, allowing two exterior primes beat one exterior prime on all 24 inputs at one worker. All fixed configurations, controls and paired intervals are retained. [Paired ratios and win counts](interval_ratios.tsv)

| Reference time divided by candidate time | One worker, paired 95% interval | Two workers, paired 95% interval |
|---|---:|---:|
| Half 2LP original / scaled | 1.021 (1.010–1.034) | 1.028 (1.011–1.046) |
| Third 2LP original / scaled | 0.945 (0.928–0.962) | 0.908 (0.888–0.928) |
| Quarter 2LP original / scaled | 0.960 (0.944–0.977) | 0.942 (0.919–0.966) |
| Scaled third 1LP / 2LP | 1.238 (1.194–1.274) | 1.224 (1.185–1.256) |
| Full 1LP / scaled half 2LP | 0.751 (0.740–0.761) | 0.731 (0.723–0.738) |
| Ordinary msiqs / full 1LP | 1.055 (1.042–1.068) | 1.021 (0.995–1.045) |
| Signed TIFA / full 1LP | 1.062 (1.033–1.095) | 1.064 (1.040–1.091) |

On the eight 144-bit products, signed TIFA gave the lowest observed means at both worker caps, 7.12 and 4.43 ms. At 168 bits, full-base 1LP led at one worker at 39.42 ms, and TIFA led at two at 23.33 ms. At 192 bits full-base 1LP led at both, 215.85 and 117.82 ms. Each aggregate result in the table uses a single fixed method across every width. The 95% intervals resample products within seed and width. Repeats serve only to calculate per-input medians. The intervals describe these inputs, with no correction for multiple comparisons.

Full-base 1LP improved by a factor of 1.790 at two workers (1.776–1.803) while using 4.4% more process CPU time. The scaled half-base 2LP improved by 1.741 (1.730–1.752) while using 5.6% more CPU time. Resident peak memory is the maximum over complete method blocks. Host activity was available for 133 of 180 blocks. All nested backend, A4, CPU and elapsed observations were present. [Worker scaling and CPU costs](interval_scaling.tsv) · [Block receipts](interval_blocks.tsv)

There were 1,440 timed calls and 180 disjoint-input warm-up calls, in three rotations of ten arms at strictly one and two workers. The runner checked each exact product and both distinct factors, including 2,880 status-2 A4 v2 prime-first decisions among the timed calls at the 2⁻¹²⁸ target. Both prime labels of all 30 inputs were independently PARI-proved before timing. All 30 unfiltered products happened to choose a positive multiplier with the signed selector. These timings therefore cover the positive choices on this sample. Separate end-to-end checks exercised negative signed multipliers for each width. The positive control used the pristine upstream scalar DSO with one worker and the matched original positive selection with a caller-assisted second worker under the two-thread cap. [Input manifest](interval_inputs.tsv) · [Exact native configuration ledger](interval-native-parameters.tsv) · [Separate native checks](interval-native.md)

Run `python3 interval_panel.py`, `python3 interval_benchmark.py --scratch /private/tmp/qs-interval-independent`, then `python3 interval_analyze.py` after preparing the mounts in the release notes. The raw output includes per-factor A4 verdicts, actual factor pairs and nested durations. [Raw observations](interval_calls.tsv.gz) · [Source and binary pins](interval_measurement-pins.json)
