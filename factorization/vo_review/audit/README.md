# Independent audit of the supplied VO-SIQS benchmark

The supplied 200-bit holdout summary favors **msiqs**. On ten balanced semiprimes the median was 302.20 ms for msiqs, 386.13 ms for scalar VO and 369.26 ms for native VO. Relative to msiqs, VO took **27.77%** longer for scalar and **22.19%** longer for native. The corresponding excesses in mean time were **10.83%** and **5.18%**. On ten previously published reference inputs of the same width, scalar VO instead took 335.12 ms against 340.35 ms for msiqs. These are two different input sets. The timing harness used one repetition per input in both sets. [Audit script](audit.py)

## What the tables establish

The holdouts contain 240 products from 60 to 128 bits and 50 from 130 to 200 bits. We checked all 290 exact product widths and reconstructed each product from its supplied factors. All 580 factor labels are distinct and passed FLINT's exact `fmpz_is_prime`. There were zero shared products or factor labels between the holdouts and each of the two development files (160 and 50 inputs), or the 240-input reference file. The tuning sources read the development files. The holdout also served for reported component ablations and before/after version comparisons, so its later use cannot establish a single untouched evaluation of the final implementation.

| Holdout group | Fastest measured build by median | Fastest measured build by mean |
|---|---|---|
| 60 bits | TIFA default native | TIFA default scalar and native tie at displayed precision |
| 70–110 bits | VO at all five widths | VO at all five widths |
| 120 bits | TIFA balanced native | TIFA balanced native |
| 128 bits | VO native, 2.737 ms against 2.767 ms for TIFA balanced native | TIFA balanced native, 2.733 ms against 2.829 ms for VO native |
| 130, 140, 160, 180 bits | VO native at all four widths | VO native at all four widths |
| 200 bits | msiqs | msiqs |

At the published precision, the fastest of the two VO builds won 10 of the 13 widths by median and nine by mean against the listed methods. The scalar VO median beat the fastest non-VO build at seven widths: 70, 80, 90, 100, 110, 130 and 140. Scalar VO beat **scalar balanced TIFA** by median at all twelve widths above 60, including 120 and 128. A claim about those twelve comparisons is narrower than a lead over all tested builds. The public reference suite omits 128 bits, so it cannot support a separate 7/7 claim for the 70–128-bit range. The reference and holdout cover no widths between 201 and 208.

## Pairing and uncertainty

The Python driver runs one whole solver/width batch at a time in a fixed solver order on the same inputs. Each executable does a 300 ms spin and an untimed call on its first input. Repetitions for an input run consecutively. The holdout uses three repetitions at 60–110 bits, two at 120–128 bits, and one at 130–200 bits. For each solver the driver takes the median of the repetitions for each input, then reports the median or arithmetic mean across inputs. Each displayed speed ratio is the quotient of two **group medians** using scalar VO as denominator, including the column that names native TIFA.

The executable emits individual factors and durations. The supplied Python driver retains per-input times temporarily and writes only aggregate Markdown. The supplied `neon-factor/bench/` contains no input-level timing rows from this comparison. The reference program's separate timing archives use its reference dataset and cannot restore the missing VO/holdout pairs. The original 200-bit win count, distribution of the ten individual differences, median paired ratio, and paired confidence interval are **unavailable from the published aggregates**. The harness also does not enforce identical expected input/rep keys or a successful exit code before aggregating: a partial output can be summarized, and emitted failed rows contribute durations. Historical completeness cannot be independently certified from these tables. A fresh input-level run has a separate [measurement protocol](../measure/protocol.md).

## What was timed and built

- The VO wrapper times its complete recursive entry point. This includes internal primality screening, trial division, factor search, widened SIQS retry on exhaustion, and collection/sorting of the leaves. If the retry fails, the recursive routine appends its remaining argument. Output verification after the clocks stop checks for two leaves, their product, native primality predicates, and equality to the input labels. Benchmark output always records one try even if a wider retry was used. A4 is absent. The public APIs for TIFA, msiqs and the other references retain their own algorithms; their common driver's label, multiplication and GMP probable-prime checks also happen after timing. There is no common fallback solver across all arms.
- The VO Makefile requests `-O3 -DNDEBUG` for both builds and disables the loop and SLP vectorizers for scalar. Native uses default compiler vectorization and no explicit `-mcpu=native`. The supplied TIFA 0.5.1 build scripts disable both vectorizers, NEON/SSE feature macros, grouped sieve scanning and AVX512 for scalar; native uses the library's default release path. The serial msiqs driver uses revision `9aae19e` as documented in its build script, with `-O3 -march=native -falign-loops=32 -UPSIQS` and GMP. Startup and persistent table allocation are outside the measured inner calls.
- The report does not record binary hashes from the timing session. The local VO executables' modification times follow the aggregate report by about 2½ minutes. Current SHA-256 digests are `5c0398386c686de4bb684d6ab3540bcdc1a83baedfd676aaaf166ffce5317dc9` (scalar) and `9286c67209feba4316dd24866e7d1e850a6bc96e6ba0e6d07dd6877bebce8fbf` (native). These identify the supplied binaries for future comparisons without establishing historical binary identity. The audited report digest is `35472145ccbfd9469dbb5acd52bfac3f0bc04c68ba8138c779f2666627408de9`.
- Both wide predicate implementations in the supplied C source use the first **12** prime Miller–Rabin bases, although the README describes 15 for the upper path. Fixed tests at these 12 bases do not prove primality throughout 128 or 208 bits. The independently proved labels above establish the corpus's ground truth. [Sorenson and Webster](https://doi.org/10.1090/mcom/3134)

To reproduce the label, overlap, and ranking checks, pass the source directories to the script with a 64-bit FLINT shared library. To audit the original paired uncertainty if both original driver streams become available, also pass `--original-rows` followed by their TSV paths. The script checks every index, repetition, returned pair and rounded aggregate before computing a paired input bootstrap. It runs no factorization benchmarks.

```sh
python3 audit.py /path/to/neon-factor /path/to/claude-factor/baselines --flint /path/to/libflint.dylib
```
