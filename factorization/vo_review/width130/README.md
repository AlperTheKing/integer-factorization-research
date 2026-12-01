# How the smaller prime affects the 130-bit result

VO's full default build finished the ten balanced 65 × 65-bit products in **2.670 ms per input**, ahead of serial msiqs at 3.256 ms, stock general-policy TIFA at 3.677 ms and FLINT at 8.600 ms. TIFA finished each of the twenty products with an 18- or 28-bit smaller prime sooner than VO. All 1,260 timed calls returned the exact labelled pair and both A4 verdicts passed.

Times in milliseconds include reconstruction and both A4 calls. Each cell averages ten input medians, with three interleaved calls per method and input. The smaller prime's bit length is a label for grouping results after timing. Every implementation received only the product.

| Factor bits | Full VO scalar | Full VO default | msiqs | TIFA general | FLINT |
|---|---:|---:|---:|---:|---:|
| 18 × 112 | 3.012 | 2.911 | 3.468 | **0.082** | 0.440 |
| 28 × 102 | 2.960 | 2.834 | 3.745 | **0.282** | 6.241 |
| 38 × 92 | 3.079 | 2.931 | 3.432 | 3.121 | 9.047 |
| 48 × 82 | 2.853 | 2.764 | 3.360 | 3.447 | 8.972 |
| 58 × 72 | 3.049 | **2.890** | 3.457 | 3.915 | 8.906 |
| 65 × 65 | 2.799 | **2.670** | 3.256 | 3.677 | 8.600 |

Default VO took 35.70 times as long as TIFA in the 18-bit row and 10.05 times as long in the 28-bit row, comparing the means of the full API times. In the 38-bit row the two groups of five disagreed on the faster implementation. At both 38 and 48 bits the paired 95% interval of the full VO/TIFA time ratio included 1 (0.771–1.219 and 0.690–1.043). At 58 and 65 bits VO beat TIFA and msiqs on all ten inputs in each row. At 65 bits the full VO/msiqs ratio was 0.820 (0.791–0.850). The direct default VO sieve took 2.665 ms in the balanced row, close to the 2.670 ms full API. [Full summaries including both sieve builds](summary.tsv) · [Paired intervals and wins](pairs.tsv) · [Raw calls](calls.tsv.gz)

These are warm single-worker measurements on one Apple M5 Max. Core affinity and whole-machine idleness were uncontrolled. The default VO build uses Apple clang 21 with `-O3`, and the scalar build also disables loop and SLP vectorization. The bridge calls the full CLI factor routine in process with its normal preliminary and recursive checks. Sieve-only timings use the original VO208 entry point in the same binaries. msiqs used its serial native build. TIFA 0.5.1 used its stock native build, general input hint and one worker. FLINT 3.7.0-dev used `fmpz_factor` with one worker. Resident solver contexts are retained, and library loading, context initialization and one separate warm-up input are excluded. The native libraries have different arithmetic implementations. This study does not measure peak memory, cold starts, multicore scaling or hardware-independent operation counts.

The 60 products come from two seeded groups of five per factor width. Every product has exactly 130 bits, and FLINT proved primality of both labels before timing. A4 v2 uses its prime-expected path at a target of 2⁻¹²⁸ on each leaf. The smaller prime's width is unknown before factorization, so these strata alone do not supply a routing rule. [Protocol](protocol.md) · [Input manifest](inputs.tsv) · [Library hashes](build.json)

Further experiments measured the process memory consumed by the five full APIs, derived and verified exact bounds on selecting among them, and applied a fixed time allowance to a new set of 60 inputs. [Single-process memory](resource/README.md) · [Selection bounds](selection.md) · [Independent confirmation](deadline/README.md)

## Reproduce the measurements

From this directory, build the three fixture adapters using the supplied VO sources, stock TIFA build, GMP and FLINT prefixes. The msiqs adapter and A4 build are shared with the earlier experiments. [msiqs build](../measure/build_ms.py) · [A4 build](../../reference104/pairproof/README.md)

```sh
python3 build_vo.py --source "$VO_SOURCE" --out "$BUILD"
python3 build_flint.py --flint "$FLINT" --out "$BUILD/flint_pair.dylib"
python3 build_tifa.py --src "$TIFA_SOURCE" --build "$TIFA_BUILD" --gmp "$GMP" --out "$BUILD/tifa.dylib"
python3 ../measure/build_ms.py --source "$MSIQS_SOURCE" --gmp "$GMP" --out "$BUILD/msiqs.dylib"
FLINT_LIB="$FLINT/lib/libflint.dylib" python3 fixtures.py
python3 bench.py --vo-scalar "$BUILD/vo_full_scalar.dylib" --vo-default "$BUILD/vo_full_default.dylib" --flint "$BUILD/flint_pair.dylib" --tifa "$BUILD/tifa.dylib" --msiqs "$BUILD/msiqs.dylib" --a4 "$A4_LIB" --out .
python3 summarize.py
```
