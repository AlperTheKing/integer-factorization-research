# Testing both reported factors with A4 v2

The released A4 v2 prime-first entry point took **72.48 µs per pair** on 36 pairs drawn equally from the two SIQS studies. The two factors had 99, 101 or 103 bits each. Both studies had already checked every factor independently using PARI. The four comparators ran on the same machine through a pinned GMP build, using a nominal false-acceptance bound of 2⁻¹²⁸ per fixed composite. [Sampling and analysis plan](verifier_protocol.md) · [Library and input hashes](verifier_pins.json)

| Method | Mean pair time, µs | Time divided by A4 prime-first | Paired 95% interval |
|---|---:|---:|---:|
| A4 v2, prime-first | 72.48 | 1.000 | Reference |
| A4 v2, default order | 72.83 | 1.005 | 0.991–1.019 |
| SQFT3, 8 rounds | 117.23 | 1.617 | 1.532–1.711 |
| Miller–Rabin, 64 rounds | 235.75 | 3.253 | 3.070–3.444 |

The interval for the two A4 orders includes equal times. SQFT3 and Miller–Rabin took longer in both panels and at each of the three widths. Each output above is the mean of 36 within-pair medians over seven rotations. The interval resamples pairs within panel, seed and width. The clock covers both verifier decisions. [Recorded calls](verifier_calls.tsv.gz) · [Estimates by panel and width](verifier_summary.tsv)

All 2,016 timed decisions returned the probable-prime status. Each method also rejected all 36 original composite products, returned exact prime verdicts for 2 and 97, and rejected 9 and 15. The composite controls ran after all measured calls. The results quantify the cost of verifying a pair of factors after factor discovery. [Control outcomes](verifier_controls.tsv) · [Verifier harness](verifier_compare.py)
