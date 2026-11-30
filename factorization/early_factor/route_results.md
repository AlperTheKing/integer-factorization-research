# Early factor decisions on 96 ordinary integers

All 672 complete factorizations matched the independent PARI factor lists, including multiplicities and exact products. The seven runs per input produced 3,535 A4 checks and zero PARI fallbacks. The observer recorded 1,712 events at rotation-zero seed 42919. All 14 control runs on previous inputs matched the existing checked binaries on their common event fields. These are untimed decision counts. [Audit receipt](route_audit.json) · [Protocol](route_protocol.md).

| Primary U/V, 64 integers | Prepass calls | p−1 hits | ECM hits | Curves | SIQS entries |
|---|---:|---:|---:|---:|---:|
| Stock | 125 | 52 | 40 | 1,393 | 33 |
| Skip prepass | 59 | 0 | 0 | 0 | 59 |
| p−1 only | 98 | 52 | 0 | 0 | 46 |
| p−1 + GMP-ECM | 125 | 52 | 43 | 1,353 | 30 |

| Additional W/X, 32 integers | Prepass calls | p−1 hits | ECM hits | Curves | SIQS entries |
|---|---:|---:|---:|---:|---:|
| Stock | 69 | 24 | 30 | 724 | 15 |
| Skip prepass | 30 | 0 | 0 | 0 | 30 |
| p−1 only | 50 | 24 | 0 | 0 | 26 |
| p−1 + GMP-ECM | 72 | 24 | 34 | 678 | 14 |

On the 181 operand occurrences reached by both stock and GMP-ECM, both prepasses obtained a proper divisor 137 times, including 124 identical divisors. Stock alone found a divisor twice, GMP-ECM alone six times, and both missed 36 times. Their recursive paths produced 13 additional stock occurrences and 16 additional GMP-ECM occurrences. A4 checked 505 factors per arm. The p−1-only arm entered SIQS 72 times on 71 original inputs. [Same-operand comparisons](route_overlap.tsv) · [Original-input comparisons](route_input_overlap.tsv) · [Complete counts](route_totals.tsv).

Each extra stride variant tested the same 35 operands of 132–223 bits after the stock prepass, split as 26 in U/V and nine in W/X. All three returned zero proper divisors. Every reached stride outcome matched independent modular exponentiation and gcd evaluation. Their eventual SIQS calls and A4 counts matched stock on both populations. [Ordered events](route_events.tsv.gz) · [Per-input results](route_cases.tsv.gz).
