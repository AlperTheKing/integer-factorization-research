# Which bounded probes found a factor?

TIFA’s complete native prelude split 53 of the 144 fresh semiprimes. All 53 splits came from its elliptic curves. The two CADO policies split the same 14 inputs at the same stages. The 2/7 Lucas trace gave three first hits, the first elliptic curve gave nine, the second gave one and the fourth gave one. The other inputs reached the signed sieve. Both worker budgets produced identical stage counts and factor pairs. [Input-level outcomes](stage_calls.tsv) · [All stage counts](stage_summary.tsv)

| Width | Factor shape | Inputs | TIFA prelude hits | CADO fixed hits | CADO directed hits |
|---:|---|---:|---:|---:|---:|
| 144 | Balanced | 16 | 0 | 0 | 0 |
| 144 | One-third smaller factor | 16 | 4 | 1 | 1 |
| 144 | One-quarter smaller factor | 16 | 13 | 7 | 7 |
| 168 | Balanced | 16 | 0 | 0 | 0 |
| 168 | One-third smaller factor | 16 | 2 | 0 | 0 |
| 168 | One-quarter smaller factor | 16 | 16 | 4 | 4 |
| 192 | Balanced | 16 | 0 | 0 | 0 |
| 192 | One-third smaller factor | 16 | 2 | 1 | 1 |
| 192 | One-quarter smaller factor | 16 | 16 | 1 | 1 |

For these odd inputs coprime to three, the Jacobi switch selects the 6/5 Lucas trace precisely when the modulus is 7 modulo 12. Of 144 inputs, 32 satisfied this condition. A separate diagnostic ran each original CADO Lucas method alone, from the same untouched modulus, on every one of the 32. Each trace had zero proper splits on this subset. All three observed Lucas hits fell outside the switch subset. The new choice had zero coverage gains or losses on this sample before and after the ECM stages. [Separate primitive probe](stage_probe.cpp) · [Diagnostic driver](stage_check.py)

The stage audit made 864 full prefix calls and 64 standalone Lucas calls. It checked the factor product and both GMP A4 verdicts for every successful full or standalone call, and independently verified all panel prime labels with PARI. It records one row per input and worker budget. The stages describe outcomes with a fixed deterministic probe sequence. Independent formal timings measure performance.
