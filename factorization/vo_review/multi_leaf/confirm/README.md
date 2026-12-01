# Confirmation on fresh two-, three- and four-prime products

Continuing the native sieve after its first split reduced complete time against stock VO on each of eight new four-prime products. Stock VO took **2.980 ms** and the retained version **2.797 ms**. General-policy TIFA led this same class at **0.600 ms**. On the two- and three-prime classes the paired interval for the retained comparison with stock VO included equal performance. All 384 timed calls returned the complete certified list, reconstructed the exact input and passed A4 on each of the 1,152 leaves. [Raw observations](calls.tsv) · [All paired comparisons](summary.tsv)

Mean input medians in milliseconds, four repetitions per input and eight inputs per class. The last column divides the best fixed comparator's time by retained time. Values above one favor retaining the original sieve. Brackets give paired 95% percentile intervals resampling inputs within the two seed groups.

| Factors | Retained VO | Stock default VO | TIFA general | Native serial msiqs | Best fixed / retained |
|---:|---:|---:|---:|---:|---:|
| 2 | 2.909 | 2.897 | 3.870 | 3.448 | 0.996 [0.991, 1.0001] |
| 3 | 2.661 | 2.671 | 3.511 | 3.212 | 1.004 [0.990, 1.017] |
| 4 | 2.797 | 2.980 | 0.600 | 3.479 | 0.215 [0.199, 0.228] |

The one-worker APIs ran interleaved on an Apple M5 Max, with each method occupying each position once per input over four repetitions. The host did not reserve a CPU core. The fresh fixtures have exactly 130 bits and balanced prime sizes within each class. The two independent seeds each contribute four inputs per class. Their factors are all distinct from the original study and from one another. FLINT proved each label during generation. The fixed corpus contains only 24 inputs and does not specify the frequency of these classes in other workloads. [Frozen protocol](protocol.md) · [Fixtures](inputs.tsv)

On every semiprime the retained path stopped at the same first proper divisor returned by the ordinary sieve, checked that both pieces were prime and used zero extra dependencies or polynomials. On the three-prime cases it used one to six additional dependencies and one to five further polynomials; on the four-prime cases it used two or three additional dependencies and one to five further polynomials. The normal retained policy recovered all prime leaves in every case. In a separate untimed check, a forced cap of zero triggered ordinary recursive factorization of an unresolved block on each of the 16 inputs with more than two factors. [Diagnostic counters and fallback checks](work.tsv)

## Reproduce

Run the commands below from this directory. Use the stock source and library dependencies from the [full-API build](../reference/build.py) and the [retained build](../retained/build.py). Both builds verify the chosen fixture digest. The adapters receive the public input index and contain only the integer products. Validation compares the sorted factors with the labels after the timed call. [Reference build receipt](reference_build.json) · [Retained build receipt](retained_build.json)

```sh
python3 -B fixtures.py > inputs.tsv
python3 -B ../reference/build.py --panel confirmation --out "$REF_BUILD" --vo "$VO_SOURCE" --ms "$MSIQS_SOURCE" --tifa-src "$TIFA_SOURCE" --tifa-build "$TIFA_BUILD" --flint "$FLINT" --gmp "$GMP" > reference_build.json
python3 -B ../retained/build.py --panel confirmation --out "$RETAIN_BUILD" --vo "$VO_SOURCE" > retained_build.json
python3 -B run.py --references "$REF_BUILD" --retained "$RETAIN_BUILD" --a4 "$A4_LIB"
```
