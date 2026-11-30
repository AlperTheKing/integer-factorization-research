# Which search should run first?

The first search in a sequence can determine the cost of completing a factorization even when the second search could have found a different proper divisor. In two prospective panels, the Rust bounded power-image search followed by Pollard–Brent on a miss had the shortest observed average complete time over the prespecified equal-weight mixture of seven families. The time ratios against Brent alone were **1.027×** (paired 95% interval 1.014–1.045) and **1.054×** (1.030–1.091). Against the image search alone they were **1.182×** (1.140–1.242) and **1.474×** (1.168–1.916). The size of the gain depends on the incidence and cost of the families. Every run returned all factors and multiplicities, made the same A4 checks, and verified the product. [Protocol and populations](protocol.md) · [Historical projection](prediction.md) · [Native composition](sequence.md)

| Mean complete time per input, one worker | Panel A | Panel B |
|---|---:|---:|
| Image then Brent, equal-family mixture | 7.602 ms | 3.781 ms |
| Brent then image, same mixture | 7.833 ms | 3.951 ms |
| Brent only, same mixture | 7.808 ms | 3.984 ms |
| Image only, same mixture | 8.982 ms | 5.574 ms |
| Direct PARI, same mixture | 9.099 ms | 5.757 ms |

On above-bound multipliers, image then Brent took 15.94 and 12.60 ms, against 15.97 and 12.57 ms for Brent alone. On the uniform 192–204-bit family the respective times were 36.28/13.08 ms and 36.22/13.09 ms. The observed effect in the mixture comes from choosing the cheaper first search on some families while retaining a fallback on the others. The 56 formal inputs per panel, three rotations, six methods and two caps produced 4,032 verified formal requests and 50,796 A4 decisions. A separate audit matched the actual divisor of each combined call to the first successful standalone probe on the exact integer and random seed. [A timings and memory](a_summary.tsv) · [B timings and memory](b_summary.tsv) · [A paired uncertainty](a_ratios.tsv) · [B paired uncertainty](b_ratios.tsv)

## Refining a divisor after Brent

For a proper divisor d, strip its maximal multiplicity m and set r=n/d^m. If c divides r and r/c is an exact m-th power, the same exponent is certified in n/c. Thus a first divisor can give the degree needed to find a different one that leaves a smaller factoring job. The Rust stage chooses a bounded residue search from m. A matched native alternative uses a second Brent call on r with the same budget as the original, then checks candidate factors by the same exact-root condition. Either stage keeps d if it cannot certify the substitution. The result still passes through the unchanged complete factoring and A4 pipeline. [Proof and finite coverage](valuation.md) · [Implementation and replay](refined_adapter.md) · [Matched second-Brent control](residual_brent.md) · [Fresh experiment design](refinement_protocol.md)

| Mean complete latency on independent 21–27-bit prime multipliers | Panel C | Panel D |
|---|---:|---:|
| Original image search then Brent | 15.54 ms | 20.31 ms |
| Additional search using the valuation | **8.22 ms** | 16.39 ms |
| Additional Brent on the smaller integer | 10.66 ms | **10.58 ms** |
| Direct PARI | 31.22 ms | 43.62 ms |

The valuation stage improved complete time relative to stopping at the original divisor by **1.89×** (1.07–3.70) and **1.24×** (1.14–1.48). Against the second Brent control, the direction changed across panels. The Rust search returned a different certified divisor on 7 of 24 above-bound formal calls in each panel. The second Brent policy returned one on 10 and 11. In the equal-weight eight-family mixture, the respective valuation/original improvements were 1.075× and 1.023×. All 6,144 formal factorizations and 67,728 A4 decisions matched independent prime labels. This experiment uses eight formal numbers per family per panel. [C costs and replacements](c_summary.tsv) · [D costs and replacements](d_summary.tsv) · [C paired intervals](c_ratios.tsv) · [D paired intervals](d_ratios.tsv)
