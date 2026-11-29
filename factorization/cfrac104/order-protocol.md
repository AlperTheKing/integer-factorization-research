# Integer and half-integer quadratic orders in complete factorization

Compare seven bounded norm-polynomial searches against the same five complete services as the original continued-fraction study. Fix radius 256, 513 positions per polynomial and a maximum of 64 polynomials. Every continued-fraction policy selects a state from each consecutive block of 256 by the vertex-based rule and recenters its interval. Use 2 plus the first 72 admissible odd primes, including primes dividing k. Controls and candidates share one scalar process, certified factor labels, conditioning and complete fallback. [Timing procedure](protocol.md)

| Method | Multiplier | Norms |
|---|---|---|
| 5 | 1 | Ordinary contiguous integer-square intervals |
| 6 | 1 | Continued fractions in the integer basis |
| 7 | 1 | Continued fractions in the half-integer basis when N≡1 mod 4, integer basis otherwise |
| 8 | Scored | Ordinary contiguous integer-square intervals |
| 9 | Scored | Continued fractions in the integer basis |
| 10 | Scored | Continued fractions in the half-integer basis |
| 11 | Scored | Contiguous odd x with norm (x²−kN)/4 |

For the scored variants require kN≡1 mod 8 and choose among odd squarefree k through 31 by the fixed small-prime splitting and ramification score. Charge selection of k, construction of factor bases, interval state, sieving, relation handling, factor recovery and fallback. Distinguish the effect of choosing k from the effect of changing the quadratic order by reporting within-k comparisons.

Use development seeds 104801,104803 and previously unused replication seeds 104851,104857, each with two distinct certified products at every width from 72 to 104 bits. All 264 products are distinct. For every method run one warm-up and six timed calls per input, each preceded by the conditioned matched MPQS control. Report validation counts, early splits, mean per-input median wall and CPU microseconds separately for development and replication. Include paired bootstrap intervals against the matched control, intersections and differences in success sets, and the free-answer ceiling on their union with the input-specific control costs. The seven policies are fixed before timing either panel. Comparisons on the first two seeds reuse earlier observations of the k=1 ordinary and integer-basis families.
