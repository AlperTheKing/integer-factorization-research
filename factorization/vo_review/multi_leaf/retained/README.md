# Continuing the same sieve after its first proper divisor

On 12 three-prime products and 12 four-prime products of 130 bits, the retained VO208 sieve completely separated every input before its extra-work limits. Its mean times were close to those of the original recursive full VO service. Both stratified paired 95% input-bootstrap intervals include one.

| Prime factors | Inputs | Full stock VO | Full retained VO | Stock / retained time | Paired 95% interval | Inputs faster with retention |
|---|---:|---:|---:|---:|---:|---:|
| 3 | 12 | 2.989 ms | 2.960 ms | 1.010× | 0.999–1.020 | 8 |
| 4 | 12 | 2.980 ms | 2.911 ms | 1.024× | 0.992–1.056 | 7 |

Each time is the arithmetic mean of the input-level medians of eight calls. Both methods ran in the same warmed process, alternating their positions at each input. The normal full CLI factor routine, result transfer, exact reconstruction and an A4 check on each leaf are inside the clock. The frozen factor labels are checked after timing. The corpus contains two independently seeded panels of six products per multiplicity. Each input was timed with both methods. The bootstrap resamples six complete input pairs within each seed. On these inputs the extra time after finding the first divisor and the cost of recursively resolving its two children are both small. No winner can be inferred from these timings. [Raw paired measurements](calls.tsv) · [Per-panel ratios](summary.json)

## What was retained

The stock VO CLI returns its first proper divisor and invokes its recursive routine on that divisor and its complement. The experimental version keeps its original polynomial stream, relation pool and elimination pivots active. Its native dependency handler already evaluates the gcds from each modular square congruence. Each newly discovered proper divisor refines the current unresolved blocks by ordinary gcd. The Rust routine caches the original VO primality verdict on each new block and ends the collection when every block passes. The partition receives neither known factors nor the number of factors. Refining multiple divisors from a sieve matrix is established practice. Stock msiqs in particular implements continuation on the same basis after a partial factorization. [Pinned msiqs BIDS implementation](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs.c#L5874)

After its first proper divisor the fixture build allows up to 512 further polynomials or 24 further dependency evaluations, or the original engine's earlier resource stop. An unresolved block goes through VO's ordinary recursive factorization and the caller pays for it. The Rust partition uses 128-bit arithmetic on proper blocks. If a proper split exceeds that range, the ordinary native path completes the factorization. All prime factors in this fixed study fit VO's deterministic 64-bit leaf test. The final leaves were independently checked against the FLINT-proven labels and with A4. The 24 fixtures entered through a case index and only the original input words were embedded in the adapter.

The three-prime inputs needed **0–8** further polynomials and **1–3** further dependency evaluations after their first proper divisor. The four-prime inputs needed **1–10** and **2–7**, respectively. All first divisors and all first/last dependency and polynomial counts matched the separately observed chronological congruences. In a separate untimed build, a zero-extra-dependency limit exercised the ordinary recursive fallback on all 24 inputs, with the same complete outputs. The test yielded one remaining composite block on 20 inputs and two remaining composite blocks on four. [Work counters and forced fallback](work.tsv) · [Independent observer](../observed/dependencies.tsv)

The original C arithmetic uses the default compiler optimization from the stock VO control. The Rust partition uses a generic CPU target with loop and SLP vectorization disabled. The unchanged stock full service passes a null statistics pointer to the sieve; the retained service meters polynomial and dependency counts using native statistics for its limits. Both include their normal per-call costs. The measurement used one active factor worker on macOS arm64. Input order was reshuffled per repetition. Machine-wide idleness and fixed core affinity were uncontrolled.

## Checking the cost of native counters

A second run added a stock control with native statistics enabled for the original root sieve, retaining stock's first-split recursion. All three arms used default native compiler flags with VO phase clocks disabled. The retained binary was byte-identical to the first comparison. Six calls per input and arm covered all six arm orders. All 432 calls reconstructed the labelled prime leaves and passed A4.

| Prime factors | Stock, ms | Stock with counters, ms | Retained, ms | Counter-on / counter-off | Counter-on stock / retained |
|---|---:|---:|---:|---:|---:|
| 3 | 2.997 | 3.007 | 2.972 | 1.0032 (0.9988–1.0075) | 1.0119 (1.0037–1.0201) |
| 4 | 3.007 | 3.007 | 2.919 | 0.9998 (0.9961–1.0041) | 1.0303 (0.9990–1.0623) |

Parentheses give stratified paired 95% bootstrap intervals over input-level medians. Counter-on and counter-off stock differed by at most 0.32% in their group means. In this second run the ordinary stock/retained ratios were 1.0087 and 1.0305; their intervals both included one. The small positive interval for three-prime inputs applies to the matched counter-on comparison. [432 calls](stats_calls.tsv) · [All paired comparisons](stats_summary.json)

## Reproduction

Use the existing [native reference build](../reference/build.py), its stock default VO dynamic library, and the common A4 dynamic library. This script checks and copies the original source into a build directory, then compiles the bounded fixture adapter and zero-budget fallback control there. It exports the fixed case API plus a diagnostic reader. Run on Darwin from this directory.

```sh
python3 -B build.py --vo "$VO_SOURCE" --out "$RETAIN_BUILD" > build.json
python3 -B time_fixture.py --stock "$REF_BUILD/vo_default.dylib" \
  --retained "$RETAIN_BUILD/retained.dylib" --forced "$RETAIN_BUILD/forced.dylib" \
  --a4 "$A4_LIB"
python3 -B stats_control.py --stock "$REF_BUILD/vo_default.dylib" \
  --stats_stock "$RETAIN_BUILD/stats_stock.dylib" --retained "$RETAIN_BUILD/retained.dylib" \
  --a4 "$A4_LIB"
```
