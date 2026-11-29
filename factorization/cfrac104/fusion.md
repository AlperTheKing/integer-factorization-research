# Sharing continued-fraction relations with the running quadratic sieve

On 198 balanced 72–104-bit semiprimes, prepending up to 16,384 half-integer continued-fraction steps to the same signed relation matrix as the stock Kleinjung sieve reduced the total number of sieve polynomials needed for a proper factor from 14,687 to 6,010. The two figures count through the earliest productive polynomial with the same native accepted rows. The prefix alone split 109 inputs. Each of the other 89 required a relation combining the streams to reach its earlier stopping point. [Per-input replay](../results/cfrac104-fusion.tsv) · [Aggregates and width strata](../results/cfrac104-fusion-summary.tsv)

| Maximum half-integer steps per input | Sieve polynomials | Native survivors scanned through that polynomial | Split in CF alone | Earlier split requiring both streams |
|---:|---:|---:|---:|---:|
| 0 | 14,687 | 101,122 | 0 | 0 |
| 64 | 14,624 | 100,635 | 0 | 33 |
| 256 | 14,479 | 99,557 | 0 | 89 |
| 1,024 | 13,872 | 94,553 | 0 | 187 |
| 4,096 | 11,488 | 75,732 | 21 | 177 |
| 16,384 | 6,010 | 38,466 | 109 | 89 |

Every timed input of the prior multiplier study was eligible for both orders because its original Kleinjung multiplier k makes D=kN equal to 1 modulo 8. For an integer convergent a/b of √D, use x=a and v=a²−Db². For a convergent of (1+√D)/2, use x=a−b/2 in Z/N and v=a²−ab+(1−D)b²/4. Both satisfy x²≡v (mod N). In the latter case 4v=(2a−b)²−Db². Expanding the complete quotients supplies v by a signed single-word denominator. The sieve relations already obey the same congruence using their own modular roots. [Order identities and input conditions](order-math.md) · [Classical square-congruence framework](https://math.dartmouth.edu/~carlp/PDF/paper52.pdf)

Trial-remove primes from the actual native factor base including the special polynomial and multiplier primes. For each extra CF row keep the signed parity vector and any remaining cofactor below 2²⁰ as one column. Give the native accepted rows the same column for the same cofactor. Its primality is unnecessary for reconstructing a square with this rule. At every dependent insertion we form the ordinary signed product, check it is an exact integer square and test both gcds. A second test using characters at the two certified primes independently confirms whether the dependency will split N. The input factors are used only by this audit. If all dependency basis vectors give trivial gcds, their products also give trivial gcds, since the corresponding CRT sign pairs multiply modulo a global sign. Thus the first productive batch is exact under this relation rule. [Replay code](fusion.py) · [Native relation trace and controls](../lp104/graph.md)

For the first 104-bit input of the first seed we exported a complete certificate. Combining 25 CF rows and 123 MPQS rows yields 11,011,371,542,809,082,184,756,623,210,899 = 3,132,592,326,692,189 × 3,515,098,804,585,391. The first productive polynomial moved from 205 to 171. Rechecking the certificate needs only the listed roots, signed norms, N, integer square root and gcd. [Standalone witness](../results/cfrac104-fusion-witness.tsv) · [Certificate checker](fusion_witness.py)

## Measured native implementation

The complete native implementation consumed both CF rows and accepted sieve rows as the sieve ran. On 330 inputs its longest half-order prefix produced 180 factors before the sieve, with 150 further factors from the shared matrix. All complete runs returned the two certified primes. Mean time was 1,337.876 µs, compared with 288.441 µs for the same online collector at zero CF steps and 244.658 µs for the faster reference with classical multiplier scoring. The collector's peak extra workspace reached 288,706 bytes. The independent replay matched all 990 traced online stop decisions across five prefix limits, including the first productive polynomial and divisor. [Native performance and protocol](fused_bench.md) · [Direct C-to-Python verification](fused_check.md)

## Cost of the extra relations

On the same 198 inputs the faster complete MPQS reference in a separate balanced-predecessor timing experiment averaged 237.214 µs. Its 10× target is 23.721 µs. Generating 4,096 half-order denominators cost 16.238 µs. A fixed prefix of 16,384 cost 65.170 µs. These clocks cover the denominator recurrence alone. The complete algorithm also needs modular roots, smoothness detection, collection and factor recovery. [Component and complete-reference timings](fusion_cost.md)

For comparison with early termination, we charged each input only for the last measured prefix length actually crossed before its productive step. At 16,384 half-order steps the mean charge was 36.647 µs. An illustrative calculation scales each input's entire stock factorization time, including setup, by the smaller of its remaining fractions of native polynomials and survivors. It omits all other CF costs. Under those assumptions the 16,384-step total is 146.554 µs, corresponding to 1.619× against the faster measured reference. The timing model describes these fixed streams and assumes proportional native work. [Per-policy sensitivity calculation](../results/cfrac104-fusion-model.tsv)

## Reproduction

Start with the pinned original trace reproduced by the [large-prime experiment](../lp104/graph.md). Its SHA-256 is `101884a2a2b2bb9f2014144e59b41a9d54d07464366b786d06ae994d2f5a6f93`. Run from this directory.

```sh
python3 -B fusion.py ../results/lp104-inputs.tsv "$NATIVE_TRACE" ../results/lp104-graph.tsv > /tmp/cfrac-fusion.tsv
python3 -B fusion_summary.py /tmp/cfrac-fusion.tsv
python3 -B fusion_witness.py generate "$NATIVE_TRACE" /tmp/cfrac-fusion.tsv /tmp/cfrac-witness.tsv
python3 -B fusion_witness.py check ../results/cfrac104-fusion-witness.tsv
python3 -B fusion_model.py /tmp/cfrac-fusion.tsv ../results/cfrac104-fusion-cost.tsv
```
