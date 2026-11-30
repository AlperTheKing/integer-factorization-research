# Fresh 192-bit routing results

On 24 unconditionally generated balanced semiprimes, direct msiqs was the fastest one-worker comparator at 215.43 ms per factorization. The signed-score router averaged 217.06 ms. Direct balanced3 took 236.50 ms with one worker and led the fixed methods with two workers at 129.59 ms. The two-worker router calls balanced3 for every input and took 129.64 ms. [Protocol](route_protocol.md) · [Per-seed and pooled results](route_ratios.tsv)

| Input group | Cases | Workers | Fastest fixed method | Fixed / router time, paired 95% interval | Direct balanced3 / router time, paired 95% interval |
|---|---:|---:|---|---|---|
| Balanced, unconditional | 24 | 1 | msiqs | 0.9925 [0.9843, 0.9979] | 1.0895 [1.0422, 1.1442] |
| Balanced, unconditional | 24 | 2 | balanced3 | 0.9997 [0.9946, 1.0033] | 0.9997 [0.9946, 1.0033] |
| Balanced, negative score | 12 | 1 | balanced3 | 0.9978 [0.9965, 0.9990] | 0.9978 [0.9965, 0.9990] |
| Balanced, negative score | 12 | 2 | balanced3 | 0.9991 [0.9942, 1.0029] | 0.9991 [0.9942, 1.0029] |
| 64-bit × 128-bit | 8 | 1 | msiqs | 0.9382 [0.8484, 0.9973] | 1.0905 [1.0476, 1.1581] |
| 64-bit × 128-bit | 8 | 2 | general0 | 0.8993 [0.6143, 1.2189] | 1.0057 [1.0009, 1.0126] |

A ratio above one favors the router. Each figure uses the mean of input-specific medians across three rotations and counts two A4 factor checks. Intervals resample paired inputs within the two generation seeds and hold the reported comparator fixed. The fastest two-worker comparator on the asymmetric inputs changed between the two four-case seed groups. [Ratio calculation](route_audit.py) · [Raw calls](route_calls.tsv.gz)

The selector chose the negative branch for one of 24 unconditional timed inputs. On the two larger unconditioned screening samples, it chose that branch on 3/64 and 4/64 inputs. The additional 12 negative cases were selected expressly to measure that branch. On these cases the router repeats the sign decision already made inside balanced3 with one worker. Its mean wall time was 225.06 ms, compared with 224.57 ms for direct balanced3. [Input labels](route_inputs.tsv) · [Screening frequencies](route_frequency.tsv)

All 1,320 requested factorizations returned the exact two PARI-proven factors and both A4 v2 calls accepted. Independent replay reproduced 260 generated products and checked all 520 prime labels. All 30 measurement children exited successfully and returned peak resident memory. The median block peak for the router was 27.22 MiB with one worker and 24.36 MiB with two. Direct msiqs used 13.34 and 13.36 MiB, and direct balanced3 used 24.48 and 24.08 MiB respectively. [Independent audit](route_audit.json) · [Method and memory coverage](route_coverage.tsv)
