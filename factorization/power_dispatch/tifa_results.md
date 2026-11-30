# Stock TIFA on uniformly sampled integers

Changing the complete factorization backend from PARI to stock TIFA reduced the mean request time on both 192–204-bit panels. Adding the new residual splitter to TIFA produced nearly identical times. Each panel contained 32 unconditional synthetic integers, eight per width, with three rotations per integer. All four arms used one thread, the same driver, exact output reconstruction and one A4 v2 check per distinct final factor. [Frozen protocol](tifa_protocol.md) · [Population and labels](ordinary_protocol.md)

| Mean complete request time in ms | Panel K | Panel L |
|---|---:|---:|
| PARI | 94.802 | 69.854 |
| Residual splitter with usual completion | 94.786 | 69.956 |
| Stock TIFA | 27.209 | 9.014 |
| Residual splitter with TIFA completion | 27.251 | 9.002 |

The clock includes native arithmetic, A4, reconstruction and IPC after a common warm-up. Each row averages the per-input median. Separate initialization averaged 4.26–4.31 ms for direct methods and 5.92–5.95 ms with the residual splitter. One input contributed 40.1% of K's total direct TIFA time and the slowest input contributed 15.4% on L. [K timing details](tifa_k_summary.tsv) · [L timing details](tifa_l_summary.tsv)

| Reference time divided by candidate time | K, paired 95% interval | L, paired 95% interval |
|---|---:|---:|
| PARI / TIFA | 3.484 [2.794, 6.029] | 7.749 [3.953, 15.319] |
| PARI / residual with TIFA | 3.479 [2.789, 6.044] | 7.760 [3.966, 15.416] |
| TIFA / residual with TIFA | 0.998 [0.988, 1.008] | 1.001 [0.988, 1.016] |

The residual splitter found a proper divisor on all 64 inputs. The combined method beat direct TIFA on 14 of 32 K inputs and 11 of 32 L inputs. Each panel's paired bootstrap interval for the total-time ratio includes parity. The benchmark supports stock TIFA as a comparison baseline for future work at these widths. [K paired results](tifa_k_ratios.tsv) · [L paired results](tifa_l_ratios.tsv)

All 768 requests returned the independently labelled factor vector within the three-second deadline. The common verifier made 4,224 A4 checks. TIFA handled all 576 of its assigned operands with zero PARI completion fallbacks. All 384 completed residual requests reproduced the split and number of pieces from the independent five-arm run. Four additional controlled failure-path fixtures exercised partial factorizations, multiplicity, prime input and fallback completion. [Cross-check](tifa_audit.json) · [Failure-path fixtures](tifa_partial_check.json) · [K raw timings](tifa_k_calls.tsv.gz) · [L raw timings](tifa_l_calls.tsv.gz)
