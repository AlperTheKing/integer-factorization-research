# VO-SIQS208 and msiqs timing records

The first comparison uses two disjoint generated sets and the ten previously published 200-bit numbers. Each of four methods was called four times per input. The second comparison uses another 24 independently generated inputs and four methods in a balanced Williams order. The 60 new products across both studies use 120 distinct proven-prime labels, all disjoint from the supplied reference, development and holdout labels. [First protocol](protocol.md) · [Follow-up protocol](gate_protocol.md) · [Overall findings](../README.md)

| Observation | Data | Summary |
|---|---|---|
| Original VO208 scalar, two Rust variants, serial native msiqs | [736 timed calls](calls.tsv.gz) | [Mean, median, paired bootstrap and wins](summary.tsv) |
| Original scalar, filter bypass, default-optimization build, serial native msiqs | [384 timed calls](gate_times.tsv.gz) · [Work counters](gate_work.tsv) | [Time and relation counts](gate_summary.tsv) |
| Independent batches of eight on one or two resident processes | [48 batch times](batches.tsv) | Batch medians below |

The warm per-input clock begins before conversion to the solver's fixed-width input representation and ends after reconstructing the exact product and obtaining both A4 verdicts. Labels are used only after that clock stops. A4 v2 uses its prime-expected path at a target of 2⁻¹²⁸ per call. Factor labels for fresh inputs were separately proved using FLINT. The direct VO API returns a divisor using a retained context. The upstream msiqs API converts through GMP, performs its normal preliminary checks, allocates its result and returns a partition. Both use their supported one-worker path. This comparison measures the cost to a caller of those APIs. Calls with non-null statistics and library loading occurred outside timed rows. All relation counters in the first raw table were collected in that separate preflight.

Summary times are means or medians of the four-call medians for each input. Ratios and their 95% percentile intervals resample complete input pairs, 10,000 draws. The two groups of six are pooled only in rows marked `fresh` in the paired summary. The first four-arm experiment balanced positions, with a cyclic order that did not balance every predecessor. The follow-up balanced both position and predecessor. Intervals describe variation across the measured inputs. The host session did not reserve a core or establish total system idleness. [Retrospective ceiling on selecting between two solvers](routing.md)

The batch test uses the follow-up inputs with the two unchanged scalar VO and native msiqs references. The parent sends each integer to a persistent worker, waits for checked factor pairs, and times this entire service including queue transfer. Each pool was ready and warmed before collection. Medians of four batch elapsed times, milliseconds:

| Bits | VO, 1 worker | VO, 2 workers | msiqs, 1 worker | msiqs, 2 workers |
|---:|---:|---:|---:|---:|
| 130 | 22.16 | 11.92 | 27.64 | 15.06 |
| 160 | 172.51 | 92.67 | 178.52 | 96.63 |
| 200 | 2525.12 | 1328.22 | 2459.04 | 1342.81 |

The wide ablation also estimates the time available for a lossless filter. For input $i$, let $t_i$ be the original median extraction time and $P_i,P'_i$ the original and bypassed polynomial counts. If extraction time scaled linearly with polynomials at each input's original average cost, the gross saving from the shorter streams would be $\sum_i t_i(1-P'_i/P_i)$. Dividing by the observed count of original rejects gives **23.0 ns per rejected candidate at 130 bits, 47.9 ns at 160 bits and 67.4 ns at 200 bits**. The corresponding gross reductions would be 2.54%, 3.38% and 2.00%. Changes in average polynomial cost or in the sequence of accepted relations can move these estimates. This model gives an engineering budget specific to these eight inputs per width. [Reference work counts](gate_work.tsv) · [Paired extraction times](gate_times.tsv.gz)

## Reproduction

The recorded macOS arm64 session used Apple clang 21.0.0 (clang-2100.4.1.1), rustc 1.100.1 and GMP 6.3.0. The default-optimization VO arm uses clang `-O3`; its scalar controls explicitly disable loop and SLP vectorization. The external msiqs reference uses its published native serial flags, `-O3 -march=native -falign-loops=32 -UPSIQS`. No SME2 code was added. Source and library digests are recorded in the [reference build receipt](build.json) and [initialization record](calls.tsv.json). The individual one-off initialization figures there include loader time and are not cold-start benchmarks. [msiqs revision](https://github.com/danaj/msiqs/tree/9aae19efead320e4848464997c29c5fea3baaef4)

Run from this directory. `VO_SOURCE` is the supplied directory containing the pinned C and header. `VO_HOLDOUT` is the published five-column holdout208 TSV. `MSIQS_SOURCE` is the pinned msiqs checkout. `A4_LIB` is the built library file and `GMP` is its dependency prefix. Pre-generated inputs and compressed raw observations are included. To regenerate the inputs set `FLINT_LIB` to its FLINT shared library.

```sh
python3 ../reciprocal/build.py --source "$VO_SOURCE" --out /tmp/vo-review
python3 build_ms.py --source "$MSIQS_SOURCE" --gmp "$GMP" --out /tmp/vo-review/msiqs.dylib
python3 run.py --build /tmp/vo-review --a4 "$A4_LIB" --msiqs /tmp/vo-review/msiqs.dylib --holdout "$VO_HOLDOUT" --output calls.tsv.gz
python3 summarize.py
python3 routing.py
python3 gate_panel.py build "$VO_SOURCE" /tmp/vo-gate
python3 gate_panel.py measure /tmp/vo-gate /tmp/vo-review/msiqs.dylib "$A4_LIB"
python3 gate_summary.py
python3 throughput.py /tmp/vo-gate/base.dylib /tmp/vo-review/msiqs.dylib "$A4_LIB"
```

The original source replay, the independent certificate, and both panel summaries can also be verified separately. [A4 build instructions](../../reference104/pairproof/README.md) · [Matched polynomial witnesses](../filter/README.md) · [Standalone certificate](../certificate/README.md)
