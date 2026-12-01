# Character lookups in the eleven-curve combined service

On the previously used panel of 120 semiprimes with six equally weighted smaller-factor widths, the TIFA 0.5.2 prepass followed by the revised VO208 terminal averaged **1.980 ms** per complete verified factorization. The previous 0.5.2 combination took **2.023 ms**, stock TIFA 0.5.2 took **2.202 ms**, and direct stock VO took **2.739 ms** in the same run. Compared with the previous combination, elapsed time fell **2.11%** (speed ratio **1.0216×**, paired stratified interval **1.0200–1.0232×**). The ratio against stock TIFA was **1.1120×** (**1.0896–1.1343×**). The intervals describe these inputs on this machine. [All four services by factor width](summary.tsv) · [Paired comparisons](ratios.tsv)

| Smaller prime, bits | Revised combined service, ms | Previous / revised | Inputs won against previous |
|---|---:|---:|---:|
| 18 | 0.078 | 0.983× | 5 / 20 |
| 28 | 0.140 | 0.991× | 8 / 20 |
| 38 | 2.245 | 1.020× | 14 / 20 |
| 48 | 3.073 | 1.023× | 20 / 20 |
| 58 | 3.114 | 1.025× | 20 / 20 |
| 65 | 3.232 | 1.021× | 20 / 20 |

The revised combination beat its predecessor on all sixty inputs in the three largest smaller-factor classes. Direct stock VO beat both combinations on every one of those sixty inputs. The character lookup applies when the TIFA prepass reaches VO. Inputs that split during the prepass complete before the new lookup. The repeat timings include library and code-layout variation. These 120 products previously served in the original combination study. The separate standalone VO comparison includes thirty new balanced products. [Earlier 120-input panel](../../../width130/join/README.md) · [Fresh balanced experiment](../bench/README.md)

Four interleaved repetitions give 1,920 timed complete results and 3,840 A4 checks. All returned both expected factors. The driver shuffles input order and gives each arm each of the four call positions once per input. It warms the services using the separate index zero, measures through exact reconstruction and A4, then checks the labelled pair outside the clock. Bootstrap intervals resample whole inputs within each width 10,000 times and preserve pairing across methods. The native rebuild checks hashes of the prior 0.5.2 object set and fixture list. The paired build check returned the same two factors for the old and revised service on all 181 indices. [Raw observations](calls.tsv.gz) · [Build evidence](build.json) · [Timing driver](replay.py)

Build using the native inputs documented in the build script, then run the following commands against the previous width-panel libraries.

```sh
python3 -B replay.py time --character "$COMBINED/join052_character.dylib" --native "$JOIN_LIBS" --stock "$STOCK_LIBS" --a4 "$A4"
python3 -B replay.py analyze
```
