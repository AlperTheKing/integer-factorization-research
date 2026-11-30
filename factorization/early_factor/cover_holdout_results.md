# Independent whole-input test of exponent covers

On 48 new ordinary integers, replacing denseN with primitiveN changed mean complete-request time from 126.248 to 125.898 ms. The ratio was 1.0028, with a 95% paired stratified bootstrap interval of 0.9973–1.0074. PrimitiveN finished sooner on 23 of the 48 inputs. The estimates for the two independent panels were 1.0034 and 0.9986. These measurements leave the sign of the whole-service effect uncertain. [Pre-registered population and comparison](cover_holdout_protocol.md) · [Complete paired ratios](cover_holdout_ratios.tsv)

| Single-worker service | Mean time per input (ms) | Mean process CPU (ms) |
|---|---:|---:|
| Covers off | 126.018 | 125.867 |
| Dense65 | 125.860 | 125.716 |
| DenseN | 126.248 | 126.111 |
| Primitive65 | 125.905 | 125.779 |
| PrimitiveN | 125.898 | 125.778 |
| Scaled65 | 125.877 | 125.755 |
| ScaledN | 125.706 | 125.584 |
| Primes65 | 125.998 | 125.848 |
| Paired TIFA with original finite prepass | 125.899 | 125.756 |
| Full msiqs with q9 width gate | 100.775 | 100.669 |
| Rust Yamaquasi Auto | 309.917 | 309.598 |

The point estimate for covers off divided by primitiveN was 1.0009 (0.9981–1.0015). ScaledN had the smallest observed mean among the eight cover options. Its secondary comparison with off gave 1.0025 (0.9987–1.0037). The primitiveN/msiqs ratio was 1.2493 (0.9483–1.3282), with estimates of 1.3077 in Y and 0.9544 in Z. As a descriptive check, one 240-bit input, y-240-5, contributed 1010.300 ms to that summed difference. Omitting it reduces the pooled ratio to 1.0891. [Times and resource measurements](cover_holdout_summary.tsv) · [Per-input medians](cover_holdout_medians.tsv)

All 2,112 calls across eleven arms returned the independently certified factors. There were 11,396 A4 calls and no PARI fallbacks or timeouts. The first offline attempt to establish the reference labels exhausted PARI's initial 16 MiB stack. A clean retry with 256 MiB completed all labels before timing using the same frozen draws and identical proof procedure. PARI proved 183 distinct primes. [Proof receipt](cover_holdout_labels.json) · [Reference label retry](cover_holdout_label.py) · [Timing audit](cover_holdout_audit.json)
