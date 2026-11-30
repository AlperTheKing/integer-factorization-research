# Paired scalar TIFA comparisons

The development panel contains 132 previously published balanced products, four at each width from 72 to 104 bits. The holdout uses the same independent prime-pair generator and widths with new seeds 108211 and 108223. Selection uses development inputs only. Freeze the exact stock and candidate executables before generating the holdout. The generator certifies both prime factors with PARI and checks for overlaps with previously stored input manifests. The comparison driver validates the generated holdout against the fixed sampler before timing it. [Development panel](../reference104/replication-inputs.tsv) · [Generator](../adic104/bench_inputs.py) · [Comparison driver](bench.py)

Compare complete one-input services with one software thread. Use the stock TIFA scalar arithmetic build in both arms except for the improvement under test. For a workload declared to contain balanced semiprimes, the existing `TIFA_FACTOR_BALANCED` option provides the matched TIFA baseline. Compare the ordinary unhinted entry with a candidate that likewise receives only ordinary unhinted inputs. Each factoring call sees the input integer. The surrounding bridge checks the sorted factors against the manifest after its internal wall and thread CPU clocks stop. Product and prime verification run inside those clocks. [Stock build](../hasse104/tifa_build.sh) · [Verified C bridge](../hasse104/tifa_driver.c) · [Existing balanced option](bench_hint.py)

Each comparison uses eight paired rounds, alternating stock-first and candidate-first. One fresh process per service handles all 132 inputs in each round. The input sequence reverses every other round and rotates by 47 positions per round, identically in both arms. Keep all launches, times and fallback counts. Whole-process time separately covers startup, parsing, external label checks and output. Operating-system scheduling can affect measurements across sessions.

The primary statistic is mean per-input median wall time on all 132 inputs. Report stock divided by candidate, the two individual times and the number of input medians won by the candidate. The fixed upper subgroups are 96–104 and 100–104 bits. A 95% paired percentile interval uses 4,000 bootstrap resamples of inputs within width, holding the width distribution fixed. It describes input-sampling variation on this panel. Results remain specific to the tested implementation and machine.

From the experiments directory, run development comparisons with `python3 -B tifa104/bench.py time STOCK CANDIDATE reference104/replication-inputs.tsv OUT_PREFIX`. To generate and benchmark the independent panel use these commands with new output paths.

```sh
python3 -B tifa104/bench.py freeze STOCK CANDIDATE FREEZE_JSON
python3 -B tifa104/bench.py generate STOCK CANDIDATE FREEZE_JSON LIBPARI HOLDOUT_TSV
python3 -B tifa104/bench.py time STOCK CANDIDATE HOLDOUT_TSV OUT_PREFIX --file FREEZE_JSON
python3 -B tifa104/bench.py summarize OUT_PREFIX-cases.tsv
```
