# Effect of individual integers on the early-factor comparisons

The primary timing counted each original integer once using its median across four complete service calls. Two of the twenty comparisons with unmodified TIFA changed direction when a single input was omitted. The effect is visible in the signed change in summed time, before division by the number of inputs. Positive differences below mean the candidate finished earlier. [Per-input medians](service_medians.tsv) · [All leave-one-out ranges](service_ratios.tsv)

| Panel and candidate | Input omitted | TIFA time (ms) | Candidate time (ms) | Difference on input (ms) | Difference across full panel (ms) | TIFA / candidate with input | TIFA / candidate without input |
|---|---|---:|---:|---:|---:|---:|---:|
| U/V, GMP-ECM prepass | u-224-0 | 2546.945 | 251.102 | +2295.842 | +1619.408 | 1.4364 | 0.8045 |
| W/X, msiqs/q9 option | w-200-3 | 339.089 | 322.402 | +16.686 | +9.192 | 1.0131 | 0.9803 |

The U/V panel has 64 inputs. On the other 63, unmodified TIFA used 676.434 ms less total time than the GMP-ECM service. In the independent 32-input W/X panel, GMP-ECM took 346.724 ms longer than TIFA, and every one-input omission retained that ordering. Two inputs with the largest penalties were x-240-1 (96.404 ms) and w-200-3 (86.049 ms).

For the msiqs option on U/V, two complete inputs contributed 654.769 ms (u-224-0) and 206.037 ms (v-224-0). Together they explain 82% of its 1050.292 ms net reduction relative to TIFA. Removing just u-224-0 left a TIFA/candidate ratio of 1.166. On W/X, removing w-200-3 left a 7.495 ms advantage for TIFA over the other 31 inputs.

Both sign-changing examples are even. After removing 2 from u-224-0 the remaining prime factors have 71 and 153 bits. The factors of w-200-3 are 2, 29 and two primes of 71 and 123 bits. The least prime factor of the original integer alone says little about the later work on these inputs. [Independently proved input labels](inputs.tsv.gz)

On u-224-0 the diagnostic run on the 223-bit cofactor observed 93 unsuccessful stock curves followed by a sieve call. GMP-ECM found the 71-bit factor on curve 72 and completed without invoking the sieve. On x-240-1 the two curve families found the same 54-bit factor, on curves 36 and 43 respectively. Both then exhausted 51 curves on a 180-bit cofactor before the terminal sieve. On w-200-3 both early families exhausted the same 51 curves on the same 194-bit residual. The reported latencies cover the whole original input; the diagnostic events count operations without assigning a time to individual stages. [Per-operation traces](route_events.tsv.gz) · [Exact times, factors and paired route records](early_attribution.tsv)

The stock diagnostic reached sieve widths 223, 205 and 194 on u-224-0, v-224-0 and w-200-3 respectively. The same width gate in the msiqs configuration selects ordinary msiqs on 223 and 194, and q9 on 205. This predicts the terminal implementation for each operand from the shared prepass and dispatch rule. Direct terminal traces for the independently timed msiqs service were outside this diagnostic. [Terminal selector](../siqs_selection/mainline.rs) · [Route audit design](route_protocol.md)

The accompanying table includes the two largest positive and two largest negative or smallest signed differences in each comparison, plus any remaining single-input reversal. Its stock columns describe the paired-sieve service with native prepass. An entry of `untraced` identifies a candidate without that diagnostic; `none` is an observed lack of events. Terminal entries give the cofactor width and its least prime divisor, obtained by matching the exact reached cofactor to the independently proved original factors. [Reconstruction script](early_attribution.py)
