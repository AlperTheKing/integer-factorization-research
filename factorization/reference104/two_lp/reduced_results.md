# Reducing the SIQS factor base on fresh balanced products

The full factor base with one exterior prime gave the lowest overall mean at both worker caps. Halving the factor base reduced the time of the native two-exterior-prime method by 28% at one worker and 27% at two. Even after that improvement, the half-base two-prime method needed 121.95 and 69.32 ms per input. The full-base one-prime method used 88.00 and 49.47 ms. These means cover the same 36 fresh products, with an equal number at each of three widths. [Frozen design](reduced_protocol.md) · [Ground-truth labels](reduced_inputs.tsv)

| Method | One worker, ms | Two workers, ms | CPU one/two, ms | Peak block RSS one/two, MiB | One/two worker time |
|---|---:|---:|---:|---:|---:|
| Full, 1LP | 88.00 | 49.47 | 87.93 / 92.56 | 13.41 / 13.36 | 1.779 |
| Three quarters, 1LP | 90.98 | 50.54 | 90.91 / 95.43 | 8.33 / 9.12 | 1.800 |
| Half, 1LP | 107.33 | 59.33 | 107.24 / 112.72 | 6.83 / 7.33 | 1.809 |
| Full, 2LP | 169.07 | 95.54 | 168.93 / 179.99 | 14.27 / 14.47 | 1.770 |
| Three quarters, 2LP | 143.87 | 81.18 | 143.75 / 150.87 | 9.84 / 10.50 | 1.772 |
| Half, 2LP | 121.95 | 69.32 | 121.85 / 126.39 | 8.11 / 8.84 | 1.759 |
| Half, 2LP, doubled K | 123.14 | 69.36 | 123.04 / 129.37 | 9.00 / 9.62 | 1.775 |
| Signed TIFA | 96.50 | 53.79 | 96.42 / 100.06 | 24.56 / 23.91 | 1.794 |

Relative to its own full-base baseline, half-base 2LP gave a 1.386× speedup at one worker (paired 95% interval 1.376–1.398) and 1.378× at two (1.362–1.396). At the same half base, one-prime time divided by two-prime time was 0.880 (0.865–0.893) and 0.856 (0.840–0.869). For one-prime SIQS, halving the base increased latency at both caps. The full-base to half-base time ratios were 0.820 (0.809–0.833) and 0.834 (0.820–0.850). Doubling K on the half-size two-prime arm gave time ratios of 0.990 (0.985–0.995) and 0.999 (0.993–1.007), relative to unchanged K. [All matched comparisons](reduced_ratios.tsv)

Signed TIFA averaged 96.50 and 53.79 ms. Its time divided by full-base one-prime SIQS time was 1.097 (1.063–1.134) and 1.087 (1.052–1.126). By width, signed TIFA had the lowest observed means at 144 bits, three-quarter-base one-prime SIQS led narrowly at 168 bits, and full-base one-prime SIQS led at 192 bits at both caps. These are separate observations on 12 inputs per width. All aggregate results use fixed methods across the entire panel. [Width breakdown and nested timings](reduced_summary.tsv)

At two workers, full-base one-prime SIQS reduced elapsed time by a factor of 1.779 (1.764–1.789) while using 5.3% more CPU time per request. The half-base two-prime policy reduced elapsed time by 1.759 (1.746–1.772) and used 3.7% more CPU time. A separate setup-only ledger verifies the exact reduced factor-base count, k, factor-base limit P, exterior limit L, cofactor limit R, interval and relation target for all 42 formal and warm-up inputs. Its doubled-K half-base L is 82.95–96.79% of native full-base L. [Work and worker scaling](reduced_scaling.tsv) · [Setup ledger](reduced-parameters.tsv)

Each of 1,728 measured requests returned two distinct factors matching its synthetic input and satisfied the exact product check. Both actual A4 v2 prime-first decisions at the 2⁻¹²⁸ target passed every time, for 3,456 probable-prime verdicts (status 2). All 84 distinct formal and warm-up prime labels were separately proved with PARI before timing. One additional warm-up per block accounts for 144 unmeasured requests. Peak RSS is over complete resident blocks. The host load counter had a reading in 117 of the 144 blocks. The summary omits absent host readings; all wall, CPU, backend and A4 observations were present. After timing, the summary tool was corrected to handle the missing optional host readings. The latency calculations and predeclared comparisons were preserved. [Raw calls](reduced_calls.tsv.gz) · [Block receipts](reduced_blocks.tsv) · [Pins](reduced_measurement-pins.json)

Reproduce with `python3 reduced_panel.py`, `python3 reduced_benchmark.py --scratch /private/tmp/qs-reduced-independent`, and `python3 reduced_analyze.py`. Use the full and reduced native release builds, signed TIFA control and high-resolution split driver recorded in the pins. Each ratio compares means of three-rotation per-input medians. Intervals use 5,000 paired bootstrap draws within each width and seed stratum.

Run `python3 reduced_analysis_check.py` to reconstruct the exact originally frozen analyzer, verify both analyzer hashes, and check the archived observations and summaries. [Verification script](reduced_analysis_check.py)
