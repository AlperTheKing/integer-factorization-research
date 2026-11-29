# Exact signed-square reach of the convergent-selected norm intervals

From seed 104801 we fixed IDs 0,4,…,32 before reading their per-input results, giving one balanced semiprime at every fourth bit width from 72 through 104. At k=1 compare the contiguous intervals on either side of √N with the coefficient-selected convergent intervals at identical radius, number of polynomials and number of evaluation positions. For each family and radius the audit fully factored the absolute norm at every candidate position with FLINT and checked reconstruction. Usable square relations are then determined from every prime's exponent parity and the sign. [Input certificates](../results/cfrac104-inputs.tsv) · [Norm interval protocol](norm-protocol.md) · [Full-factor results and source indices](../results/cfrac104-norm-envelope.tsv)

| Radius, polynomial count | Positions per input | Fully factored contiguous, total nullity / inputs split | Fully factored selected, total nullity / inputs split | Selected with native filter, total nullity / inputs split |
|---|---:|---:|---:|---:|
| 64, 16 | 2,064 | 0 / 0 | 1 / 0 | 0 / 0 |
| 256, 16 | 8,208 | 0 / 0 | 0 / 0 | 0 / 0 |
| 256, 64 | 32,832 | 0 / 0 | 1,440 / 4 | 13 / 1 |

At the largest budget, the selected intervals split all four inputs of 72, 76, 80 and 84 bits, and none of the five larger inputs. Their first productive polynomials were respectively 29, 33, 51 and 45. The native residual filter retained 1,603 of the 295,488 positions and recovered the 72-bit input on polynomial 56. A separate matrix with that exact filter matched every native hit, miss and first successful polynomial in all 54 configurations. Native retained-row counts agreed on runs that exhausted the entire budget. [Independent matrix data](../results/cfrac104-norm-envelope.tsv) · [Aggregate checks](../results/cfrac104-norm-envelope-summary.tsv)

Charging zero for all four full factorizations found in the unrestricted calculation and the observed direct MPQS time on each of the other five gives 218.067 µs versus 262.169 µs, or 1.2022×. This cost calculation applies only to these nine inputs, these fixed polynomial pools and those input-specific fallback times. The unrestricted factoring is an offline diagnostic. No throughput advantage is implied by the four constructed witnesses.

## How absences and first successes were verified

The reference independently advances complete-quotient denominators by exact division, reconstructs every selected quadratic f(t)=at²+2bt+c and checks b²−ac=N. For the two convergent numerators u,v it checks u²≡a, uv≡b and v²≡c modulo N. Each candidate produces x=ut+v mod N, and the audit requires x²≡f(t) mod N and gcd(x,N)=1. It checks each distinct norm factorization returned by the proven-prime FLINT helper. Duplicate source occurrences retain separate matrix rows.

An odd-exponent prime column or sign column occurring exactly once forces the coefficient of its only row to zero in every signed-square dependency. Removing those rows recursively preserves the entire dependency space, including dependencies at earlier prefixes. Eliminate the surviving rows in original order, keeping row indices. For each fundamental dependency up to the first success, reconstruct the signed product as an ordinary integer, verify it is an exact positive square, and compute both proper-gcd candidates. After the first success, continue calculating rank to the end. The number of independent square dependencies is exact on this finite pool. If every basis dependency gives trivial gcds, the global-sign quotient argument rules out any productive combination. [Homomorphism argument](oracle.md) · [Reference implementation](norm_envelope.py)

## Reproduction

Run in this directory. Build the FLINT graph-factor helper as in the [continued-fraction audit](oracle.md) and make the raw native norm benchmark available as `norm_bench`. The script keeps the first 16 radius-256 polynomials as a prefix of the 64-polynomial pool.

```sh
norm_bench=../results/cfrac104-norm-bench.tsv
python3 -B norm_envelope.py audit ../results/cfrac104-inputs.tsv "$norm_bench" /tmp/asal-cfrac-oracle/factor > /tmp/asal-norm-envelope.tsv
python3 -B norm_envelope.py summary /tmp/asal-norm-envelope.tsv
```
