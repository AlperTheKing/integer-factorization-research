# Independent-request throughput on the fixed U/V queue

One or two resident processes completed the same 32 unconditioned integers from U/V in four balanced blocks. Each process used one software worker. The two-process configuration assigned separate integers round-robin. The clock included process startup, all splitting, A4 factor checks and complete outputs. [Population and frozen design](protocol.md) · [Schedule and binary hashes](throughput_pins.json)

| Service | One process (inputs/s) | Two processes (inputs/s) | Paired two / one speedup | Four-block range | Max summed peak RSS, one / two (MiB) |
|---|---:|---:|---:|---:|---:|
| Paired TIFA, native early search | 7.18 | 11.23 | 1.56 | 1.31–1.57 | 135 / 187 |
| Paired TIFA, GMP-ECM early search | 12.84 | 17.07 | 1.33 | 1.24–1.86 | 54 / 96 |
| Stride off | 7.18 | 11.21 | 1.56 | 1.32–1.58 | 135 / 187 |
| Stride operand | 7.18 | 11.23 | 1.56 | 1.32–1.59 | 136 / 188 |
| Full msiqs with the q9 width gate | 9.04 | 14.34 | 1.58 | 1.35–1.60 | 35 / 53 |

Rates are medians across blocks. Speedup divides the single-process wall time by the two-process time in each block before taking its median. The reported memory figure sums each worker's peak RSS within a wave; peaks may occur at different times. The GMP-ECM service had the highest observed rate on this queue. Its 1.79× single-process advantage over the matched paired TIFA service includes u-224-0, the favorable 71-bit factor hit that reversed its single-request U/V ranking when omitted. The two-process result measures throughput over a queue of independent inputs. [Matched block ratios](throughput_ratios.tsv) · [Effect of individual inputs](early_attribution.md)

All 40 waves completed within the cap. The 60 launched processes produced 1,280 verified factor vectors and 6,720 A4 checks, with zero PARI fallbacks. [Per-arm measurements and memory](throughput_summary.tsv) · [All wave timings](throughput_waves.tsv) · [Audit](throughput_audit.json)
