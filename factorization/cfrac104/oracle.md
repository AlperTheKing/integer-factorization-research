# Exact reach of the continued-fraction relation streams

The independently reconstructed signed relations agree with all 924 timed native decisions on the 132 balanced products. This includes both selected multipliers, the exact first step giving a proper gcd and the returned prime up to exchanging complementary factors. For the 914 runs that exhausted their budget, the independent count of accepted rows and the nullity agreed as well. The native stage stops at its first divisor. The offline scan continues to the end to measure the entire span. [Per-input results and witnesses](../results/cfrac104-oracle.tsv) · [Reconciled summary](../results/cfrac104-oracle-summary.tsv)

| Retained rows and total budget | One stream | Two streams, isolated | Two streams, shared |
|---|---:|---:|---:|
| Every denominator fully factored, 2,048 steps | 0 | 0 | 0 |
| One large prime, B=251, 8,192 steps | 10 | 0 | 0 |
| Every denominator fully factored, 8,192 steps | 49 | 17 | 30 |
| One large prime, B=251, 32,768 steps | 47 | 31 | 38 |

Cells count distinct products split out of 132. With 2,048 unlimited rows per input, the single stream produced 147 independent signed-square dependencies across 52 inputs, all yielding trivial gcds. At 8,192 steps sharing the two streams' columns added 13 splits over keeping the streams separate when given complete denominator factorizations. At 32,768 steps the actual residual policy added seven splits by sharing. In both comparisons every shared hit also occurred in the equal-budget single stream. In the larger one-large-prime case, for example, the 82-bit input `2e595ada9ed50e7518fbb` (hexadecimal) splits at total step 27,987 using a certificate with rows from both streams, while separate matrices yield no split in 32,768 steps. [Exact matrices, first steps and witnesses](../results/cfrac104-oracle-extended.tsv)

The union of all timed and extended searches covers 50 inputs. Granting a free complete answer on each of them and charging each remaining input's own measured direct MPQS time yields 217.819 µs versus 253.740 µs, or 1.1649×. Under the same cost model, the three unrestricted 8,192-step policies cover 49 inputs and yield 1.1597×. These bounds depend on this finite set of rows, this corpus and this fallback. [Per-policy counts and free-answer calculation](../results/cfrac104-oracle-summary.tsv)

## Congruences and completeness

For D=kN let Aᵢ/Cᵢ be the ith convergent of √D, starting with i=0. Write Qᵢ₊₁ for the next positive complete-quotient denominator. The continued-fraction identity gives Aᵢ²−D Cᵢ²=(−1)ⁱ⁺¹Qᵢ₊₁. Thus x=Aᵢ mod N and v=(−1)ⁱ⁺¹Qᵢ₊₁ satisfy x²≡v mod N for every multiplier. The reference checks this congruence and gcd(x,N)=1 at every step. An independent small example suite calculates full integer numerators and denominators and checks the identity before modular reduction. [Reference recurrence](oracle.py) · [Exhaustive fixtures](oracle_check.py) · [Morrison and Brillhart, 1975](https://doi.org/10.1090/S0025-5718-1975-0371800-5)

Each retained row has one parity bit for its sign and one for each prime (including 2) whose exponent is odd. For the native policy, removing all p≤B leaves 1 or a prime at most B² on every retained row. The reference assigns that residual prime its own matrix column instead of implementing the native partial-relation pairing. In the unrestricted calculation FLINT fully factors each residual, proves its factors prime and the script checks exact reconstruction. Every sampled denominator then contributes a row. Two independent streams can use a separate matrix each or a single matrix with shared prime columns. The number of generated steps is identical for both choices. [Residual verifier](../lp104/graph_factor.c)

The online echelon basis keeps the source indices of every pivot. On a dependent insertion it reconstructs the signed product as an ordinary integer, verifies that the positive product is an exact square Y² and checks both gcds of X±Y with N, where X is the product of the convergent numerators modulo N. This also certifies negative results for a fixed finite stream. Every dependency is generated over GF(2) by these fundamental dependencies. The quotient X/Y is a square root of one modulo N. On symmetric difference of two dependencies, the two quotients multiply up to a global sign because each repeated row contributes x²≡v and √(v²)=|v|. Thus modulo the two global signs, this quotient is a homomorphism. If all fundamental dependencies map to the trivial pair, every dependency does. The argument requires the checked unit condition and applies to the specified positive signed-square construction.

## Reproduction

Run from this directory with the certified inputs and native benchmark table from the [timing protocol](protocol.md). The full-factor searches are untimed retrospectives on the same streams. The helper uses the existing FLINT build.

```sh
out=/tmp/asal-cfrac-oracle
mkdir -p "$out"
cc -std=gnu11 -O3 -I"$FLINT_PREFIX/include" -I"$GMP_PREFIX/include" -I"$MPFR_PREFIX/include" ../lp104/graph_factor.c -L"$FLINT_PREFIX/lib" -L"$GMP_PREFIX/lib" -lflint -lgmp -o "$out/factor"
python3 -B oracle_check.py
python3 -B oracle.py ../results/cfrac104-inputs.tsv --factor-helper "$out/factor" > "$out/oracle.tsv"
python3 -B oracle.py ../results/cfrac104-inputs.tsv --factor-helper "$out/factor" --extended --expanded-steps 8192 > "$out/extended.tsv"
python3 -B oracle_report.py ../results/cfrac104-bench.tsv "$out/oracle.tsv" "$out/extended.tsv"
```
