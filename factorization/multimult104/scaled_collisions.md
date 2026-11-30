# Scaled collisions between MPQS roots

On 66 published balanced 72–104-bit semiprimes, small multiples of the recorded MPQS roots produced a proper factor on **4 inputs**. All four witnesses use distinct multiplier families. On one 83-bit input, even the complete signed prime-parity matrix of the four recorded prefixes has no factor-producing dependency, yet a single difference of two scaled roots yields a divisor. This exact example demonstrates a way around that particular matrix bound. [Four-family parity results](../results/multimult104-frontier-short-replication.tsv) · [Witness and census checker](scaled_collisions.py)

For each of four multiplier families we used every physical position in its first four existing polynomials. At index $i$ the integer root is $Y=A(i-\mathrm{disp})+B$. An exploratory pass tried $c\in\{1,2,3,5,7\}$ after checking unscaled roots. A pair succeeds when either $\gcd(c_1Y_1-c_2Y_2,N)$ or $\gcd(c_1Y_1+c_2Y_2,N)$ is a proper divisor. The census covered 3,787,776 positions. Searching unscaled $Y_i\pm Y_j$ gave zero hits. Searching unscaled $Y_i/A_i\pm Y_j/A_j$ modulo $N$ also gave zero. All recorded $A_i$ were invertible modulo $N$. [Trace generation and polynomial geometry](trace.md)

| Seed / case | Bits | First root | Second root | GCD sign | Returned divisor | Positions in the two witness prefixes | Rank-1 first unrestricted parity witness |
|---|---:|---|---|:---:|---:|---:|---:|
| 105211 / 1 | 73 | 3 × (1, 2, 1012) | 7 × (4, 4, 3354) | + | 61,138,839,119 | 17,936 | 17,013 |
| 105211 / 2 | 74 | 2 × (1, 4, 1628) | 1 × (2, 3, 2361) | + | 97,168,653,209 | 16,791 | 16,610 |
| 105223 / 0 | 72 | 3 × (3, 1, 2464) | 7 × (4, 1, 1388) | + | 61,908,183,137 | 3,854 | 10,917 |
| 105223 / 11 | 83 | 3 × (2, 2, 920) | 7 × (3, 2, 531) | − | 1,439,215,560,689 | 7,597 | 28,935 |

A tuple denotes (family rank, polynomial number, physical index). Family ranks and polynomial numbers start at 1, physical indices at 0. The prefix counts charge every position up to each of the two displayed rows in its own family. They omit the cost of finding the winning families, scales and positions. [Rank-1 primary first positions](../results/allrelations104-unrestricted.tsv) · [Rank-1 replication first positions](../results/allrelations104-unrestricted-replication.tsv)

For the last row, $N=5209195605149846884835693$, $Y_1=-6953394551874$ and $Y_2=-17577784066363$. The ordinary integer gcd of $3Y_1-7Y_2=102184304808919$ and $N$ is $1439215560689$. The other sign gives 1. None of the 625 whole-polynomial prefix allocations from those same four families produced a factor by the unrestricted parity test, even with arbitrary prime-support sizes. A collision at just one unknown prime factor suffices for this gcd. Equal magnitudes of two signed norm products with the same sign already make a square when multiplied and are covered by the parity test. Modular collision searches using products of differences and multipoint evaluation have established precedents in integer factorization. [Unrestricted prefix experiment](README.md) · [Hittmeir, *A babystep-giantstep method for faster deterministic integer factorization*](https://doi.org/10.1090/mcom/3313)

## What four hits could save

For the existing classical MPQS service, the equally weighted mean of six-run per-input median wall times was 228.315 µs over these 66 inputs. Set all four successes to zero total cost, charge zero collision-search cost on every miss, and use the same measured fallback for the other 62. The resulting mean is 224.386 µs, an optimistic **1.017507× ceiling** for precisely this hit set and fallback. This arithmetic model uses the recorded `unrestricted` policy's `classical` rows. It includes no online collision-finding implementation or timing. [Primary wall-time samples](../results/allrelations104-unrestricted-cost.tsv) · [Replication wall-time samples](../results/allrelations104-unrestricted-rep-cost.tsv)

## Reproduction

Generate the two published trace panels using the existing exporter. The checker reads the eight native `SEED-rRANK.txt` files and generates their first four affine root sequences. Witness-only mode verifies all four gcds from those sequences and their moduli without reading prime labels. The full census uses the separate published prime labels to bucket scaled values modulo each factor up to sign. Two different signed residues modulo $N$ in one bucket give a proper gcd. This avoids a quadratic pair search in this retrospective classification. [Trace exporter instructions](trace.md)

~~~sh
python3 -B factorization/multimult104/scaled_collisions.py "$TRACE_DIR" --witnesses-only
python3 -B factorization/multimult104/scaled_collisions.py "$TRACE_DIR"
~~~
