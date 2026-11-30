# Complete factorization at the first batch-matrix sizes

Deferred reconstruction of incremental dependency supports had the lowest mean elapsed time over the 18 fresh balanced semiprimes. It used 420.22 ms with one worker and 233.51 ms with two. The ordinary positive-multiplier msiqs control used 431.10 and 242.57 ms. Its times divided by deferred times were **1.0259×** and **1.0388×**. Every matched input median favored deferred against that control at both caps. The measured advantage over the faster external control remains under 5%. [Frozen protocol](protocol.md) · [Per-width timings and nested costs](summary.tsv)

| Complete method | One worker, ms | Two workers, ms | CPU one/two, ms | Peak block RSS one/two, MiB |
|---|---:|---:|---:|---:|
| BIDS with deferred Rust support reconstruction | 420.22 | 233.51 | 419.88 / 435.87 | 18.53 / 19.11 |
| BIDS with eager support reconstruction | 424.93 | 241.50 | 424.58 / 443.68 | 18.52 / 19.09 |
| Matched ordinary batch solver | 433.36 | 243.69 | 432.99 / 445.07 | 15.28 / 13.89 |
| Earlier first batch solve, surplus four | 432.56 | 242.00 | 432.21 / 444.76 | 15.14 / 13.77 |
| External positive msiqs | 431.10 | 242.57 | 430.74 / 444.32 | 15.22 / 13.80 |
| External balanced TIFA | 524.89 | 286.51 | 524.45 / 537.90 | 52.42 / 50.92 |

The earlier four-column threshold had little effect on complete elapsed time. Its interval against the matched batch solver included equality at both caps. Extending eager BIDS to the batch band improved the measured mean by itself. Deferring the reconstruction of original row supports then improved the mean further. At 206 bits and two workers, eager BIDS used 317.68 ms; deferred used 295.94 ms, and ordinary positive msiqs used 304.19 ms. At 198 bits and one worker, eager BIDS averaged 333.28 ms and deferred 333.76 ms. The deferred policy had the lowest observed mean in the other five width/cap cells. Each cell has six distinct inputs, and the aggregate uses one fixed method across all widths. [All paired comparisons](ratios.tsv)

| Reference time divided by candidate time | One worker, paired 95% interval | Two workers, paired 95% interval |
|---|---:|---:|
| Matched batch / early first solve | 1.0018 (0.9994–1.0045) | 1.0070 (0.9992–1.0143) |
| Matched batch / eager BIDS | 1.0198 (1.0171–1.0227) | 1.0091 (1.0021–1.0154) |
| Eager BIDS / deferred BIDS | 1.0112 (1.0097–1.0130) | 1.0342 (1.0281–1.0407) |
| Matched batch / deferred BIDS | 1.0313 (1.0283–1.0347) | 1.0436 (1.0371–1.0505) |
| External positive msiqs / deferred BIDS | 1.0259 (1.0230–1.0286) | 1.0388 (1.0290–1.0483) |
| Balanced TIFA / deferred BIDS | 1.2491 (1.1778–1.3220) | 1.2270 (1.1611–1.2967) |

Two workers reduced deferred elapsed time by 1.800× (1.786–1.813), with 3.81% more CPU time per input. Peak RSS for the two-worker deferred process was 19.11 MiB; the positive msiqs process peaked at 13.80 MiB. All 108 blocks supplied a host-utilization reading. The three-rotation medians eliminate repeat-to-repeat fluctuations within each input before aggregation. Percentile intervals resample the two seed groups separately within each width and describe this small panel. [Worker scaling and CPU](summary_scaling.tsv) · [Process receipts](blocks.tsv)

The native 1LP band uses 4,677, 5,424 and 6,293 ordinary factor-base primes at 198, 202 and 206 bits, respectively. These exceed the usual eager BIDS ceiling of 4,095. The four matched implementations share upstream positive multiplier selection and polynomial geometry at these widths. The external msiqs control uses the pristine binary for one worker and its positive, caller-assisted strict two-worker build. Balanced TIFA uses its ordinary factory setup at these widths. Separate diagnostic runs confirmed the earlier threshold could trigger a real solve and that eager and deferred BIDS recovered identical original relation supports. [Native policy implementation](early_build.py) · [Disjoint deferred-support checks](deferred_check.json)

All 648 measured requests reconstructed their two distinct, independently PARI-proved factors. Each passed the exact product check and two actual A4 v2 prime-first decisions at the 2⁻¹²⁸ target, totaling 1,296 status-2 verdicts. The 108 warm-up requests are excluded from the timing summary. The test used 18 measured inputs and six disjoint warm-ups, with both independent factors generated anew at 99, 101 and 103 bits. Sixteen further functional checks covered the external controls at 198/206 bits and all four matched implementations in the earlier 144/168/192-bit range. The widened Rust/GMP runner also passed nine boundary and rejection checks, including a 256-bit input with a 255-bit returned prime. [Panel and factors](inputs.tsv) · [Actual A4 control checks](benchmark_controls-check.json) · [Runner boundary checks](benchmark_runner-check.json) · [Raw calls](calls.tsv.gz)

Run `python3 results_check.py` to verify the archived pairs, verdicts, coverage and reported point ratios. To recompute the bootstrap and resource summaries, run `python3 analysis.py`. For a new run, reproduce the native/deferred builds and wider runner, regenerate the panel, check the controls, freeze using `python3 benchmark.py --freeze` and use `python3 benchmark.py --run --scratch /private/tmp/qs-checkpoint-independent`. The archived 37 source, input and build hashes describe the measured instance. [Reproduction and archived pins](pins.json)
