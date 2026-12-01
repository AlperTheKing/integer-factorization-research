# Which method first splits a matched 130-bit product?

Changing the other factors can reverse a speed ranking even with the total width and the smallest prime held fixed. On 20 products of a 32-bit and a 98-bit prime, complete TIFA averaged 1.311 ms and default VO 2.703 ms. On the matched four-prime products the times were 0.578 and 2.965 ms. The table values are means of per-input medians on one worker, including reconstruction and the same A4 leaf check. On a separate panel of ten balanced 130-bit semiprimes, VO averaged 2.670 ms and TIFA 3.677 ms. [Matched timing protocol and dispersion](reference/README.md) · [Balanced reference panel](../width130/README.md)

| Widths of prime factors | Root split by p−1 / ECM / SIQS | Mean ECM curves attempted | First split TIFA / VO, ms | Complete TIFA / VO, ms |
|---|---:|---:|---:|---:|
| 32 + 98 | 0 / 14 / 6 | 8.10 | 1.236 / 2.634 | 1.311 / 2.703 |
| 32 + 32 + 66 | 1 / 18 / 1 | 5.60 | 0.367 / 2.622 | 0.839 / 2.974 |
| 32 + 32 + 33 + 33 | 2 / 18 / 0 | 3.85 | 0.136 / 2.570 | 0.578 / 2.965 |

The 20 blocks each retain the same 32-bit prime across the three shapes. The second and third shapes also share the other 32-bit prime. Order the native steps as p−1, the eleven scheduled curves, then entry into SIQS. Going from the first to the last shape advanced the first successful step in 16 blocks and tied in four. In all 16 advances the returned divisor consisted entirely of newly introduced primes. Both successive transitions individually advanced ten times and tied ten times. These observations use the actual returned divisor at the root. Once a method returns a split, the remaining curves are unobserved. [Event-level observations and curve parameters](trace/README.md) · [Inputs](inputs.tsv) · [Root divisors](trace/roots.tsv)

## Finite count for the first p−1 attempt

The 20 original quartets supply 40 distinct 32-bit and 40 distinct 33-bit prime labels. Taking two of each gives 608,400 possible products. Exactly 495,503 have 130 bits. The native p−1 plan alone splits **44,986 of these (9.08%)**. Only two of the 80 labels were captured, both in stage two at different checkpoints. The expression below predicts the actual divisor or miss for each of the twenty original quartet calls, including both observed native p−1 successes. A separate calculation using direct Lucas traces and arbitrary-precision product lengths gave the same total. These recombinations reuse the observed primes. The counts describe this pool, and the only timed instances are the 60 in the matched panel. [Rust calculation](census.rs) · [Exact counts](census.tsv) · [Frozen panel design](protocol.md)

For a prime label p, let a be 2 raised to lcm(1,…,315) modulo p. Stage one detects a = 1. At stage two the upstream plan groups primes q between 315 (exclusive) and 15,750 (inclusive) by q = 210m ± j. Its Lucas difference compares the trace of a raised to 210m with the trace of a raised to j, where trace(x) = x + 1/x. Over a field, equal traces imply that the two elements are equal or reciprocal, since they are roots of the same monic quadratic with constant term 1. The difference therefore vanishes precisely when a raised to 210m − j or 210m + j is 1. This includes both exponents even if only one supplied a prime in the native plan. [Stock plan identification](trace/README.md)

The Chinese remainder theorem then identifies the factors in each gcd. A proper subset gives the product of its labels. If all labels hit in stage one the native attempt ends. If every label hits in the stage-two batch the native recovery routine visits the ordered pairs and returns the first proper accumulated gcd, or ends when the first nontrivial gcd is the full modulus. The Rust count implements both cases. This is an audit of a published-method implementation. Lenstra's original analysis explains the relationship between p−1 and ECM and why a small prime divisor can change the cost. [Lenstra (1987)](https://annals.math.princeton.edu/1987/126-3/p09)

Compile and run the fixed-panel calculation from this directory.

```sh
rustc -O census.rs -o /tmp/vo-fixture-census
/tmp/vo-fixture-census
```
