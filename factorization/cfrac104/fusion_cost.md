# Cost of generating complete-quotient denominators

On the 198 balanced synthetic semiprimes of 72–104 bits used in the multiplier study, 4,096 denominator steps took 16.237 µs per input in the integer basis and 16.238 µs in the half-integer basis. The faster complete MPQS reference on these inputs averaged 237.214 µs. A full algorithm reaching 10× its throughput at this input weighting has a budget of 23.721 µs. The two recurrences alone used **68.45%** of that budget. At 16,384 steps they used approximately **2.74 times the full budget**. This measurement covers one scalar implementation on these inputs. [Paired observations](../results/cfrac104-fusion-cost.tsv) · [Results by seed and width](../results/cfrac104-fusion-cost-summary.tsv)

| Prefix length | Integer basis, µs | Half-integer basis, µs | Percent of 10× budget, integer / half |
|---:|---:|---:|---:|
| 64 | 0.254 | 0.254 | 1.07 / 1.07 |
| 256 | 1.019 | 1.021 | 4.30 / 4.30 |
| 1,024 | 4.061 | 4.066 | 17.12 / 17.14 |
| 4,096 | 16.237 | 16.238 | 68.45 / 68.45 |
| 16,384 | 65.068 | 65.170 | 274.30 / 274.73 |

Both timed prefixes receive the stock kernel's recorded multiplier. Every kN in this corpus is 1 modulo 8, so both orders apply to every input. Given D=kN, the implementation initializes the integer square root by a floating-point estimate with exact integer corrections. It then computes the denominator sequence for either √D or (1+√D)/2, retaining the final P, final Q and the sum of every Q modulo 2⁶⁴. The multiplier lookup and multiplication forming D occur before timing. Numerator updates, factor-base construction, smoothness tests, relation storage, matrix work and factor extraction occur outside the measured prefix. The component and the full reference therefore produce different outputs. [Native cost driver](fusion_cost.c) · [Full relation reuse experiment](fusion.py) · [Stock multipliers](../results/lp104-work.tsv)

For each new step put h=⌊(⌊√D⌋+P)/Q⌋ and P′=hQ−P. Expanding P′² shows that Q′=(D−P′²)/Q=Qprevious+h(P−P′). The C implementation uses this last expression with a signed 128-bit product. The largest observed k was 47 and N<2¹⁰⁴. Every positive complete-quotient denominator is at most 2⌊√D⌋+1 and the reduced midpoint P lies between 0 and ⌊√D⌋. In particular the floor-division numerator and hQ fit in 64 bits and the signed product fits in 128 bits. The independent replay used arbitrary-precision integers to divide D−P′² directly, demanding exact division and positivity at every step. It recomputed all 6,488,064 states needed for the longest prefixes across both bases, and compared every one of the 1,980 returned signatures at the five prefix lengths. [Exact replay and aggregation](fusion_cost.py)

The two full references use the original and classical multiplier scores in precisely the factorization entry points from the multiplier experiment. Both return two independently verified prime factors, with fallback allowed and checked. All 2,376 timed full factorizations matched the certified inputs without fallback. The same process timed all ten denominator series. Each input and method has one warmup and six timed repetitions in alternating rotated order. A complete reference call conditions every observation. The main comparison balances the two predecessor methods three times each for every input and method. Its full stock and classical means were 259.514 and 237.214 µs. A separate first run with an exclusively stock predecessor gave 249.756 and 269.065 µs and a 10× budget of 24.976 µs. The approximately 16.3 µs and 65.4 µs component costs at the two largest budgets persisted when changing the predecessor. Wall-time brackets enclose only the computation and the two monotonic clock reads. Thread CPU brackets also enclose the wall-clock reads. [Source of both full references](../lp104/multiplier.c) · [Stock-conditioned timing sensitivity](../results/cfrac104-fusion-cost-stock-condition-summary.tsv)

Run from this directory with the pinned scalar libraries and checkout from the [multiplier study](../lp104/README.md). Use a prepared multiplier build containing the stock library and both modified kernel objects.

```sh
out=/tmp/asal-fusion-cost-rebuild
mkdir -p "$out"
python3 -B ../lp104/multiplier_build.py "$YAFU_SRC" "$out/objects" "$GMP_PREFIX" "$FLINT_PREFIX" "$MPFR_PREFIX"
sh fusion_cost_build.sh "$out/objects" "$out/cost"
python3 -B fusion_cost.py ../results/lp104-inputs.tsv ../results/lp104-work.tsv > "$out/inputs.tsv"
"$out/cost" < "$out/inputs.tsv" > "$out/cost.tsv"
python3 -B fusion_cost.py ../results/lp104-inputs.tsv ../results/lp104-work.tsv --timings "$out/cost.tsv" > "$out/summary.tsv"
```
