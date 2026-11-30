# Building TIFA’s ECM plans at first use

On 66 new balanced semiprimes, TIFA’s default first factorization in a fresh process fell from **1.773 ms to 0.445 ms** when ECM plans were built as needed. The full request, measured from process creation through receipt of the result and process exit, fell from **6.152 ms to 4.820 ms**. The stock balanced-input setting finished the same requests in 4.785 ms and completed its library call in 0.381 ms. [Fresh inputs](cold-inputs.tsv) · [Raw measurements](cold-cases.tsv) · [Summary](cold-summary.tsv)

| One request in a fresh process | Stock default, µs | On-demand default, µs | Stock balanced, µs | Default speed ratio with on-demand plans |
|---|---:|---:|---:|---:|
| Library wall | 1,772.927 | 444.897 | 380.735 | **3.985×** [3.923, 4.050] |
| Library thread CPU | 1,773.267 | 445.185 | 380.993 | 3.983× [3.921, 4.048] |
| Full process wall | 6,152.466 | 4,819.912 | 4,784.942 | **1.276×** [1.271, 1.282] |
| Full child-process CPU | 4,870.485 | 3,558.962 | 3,508.674 | 1.369× [1.364, 1.373] |

The stock default allocates plans for curve levels through 60 bits when it first initializes the ECM schedule. Changing its eager threshold to zero sends these levels through TIFA’s existing locked plan cache. The factorization still uses the default trial division, p−1 and ECM schedule and SIQS. The stock balanced setting, given explicit information about the input distribution, bypasses the p−1 and ECM prefix. The on-demand change won on both wall clocks for each of the 66 inputs against the stock default. Its library time averaged 17% longer than the stock balanced setting. [Change and build](lazy_build.py) · [Balanced option](bench_hint.py)

In a persistent service on the separate 132-input development panel, mean per-input median wall time was **265.427 µs** for stock and **266.419 µs** on demand. The ratio was 0.9963 [0.9938, 0.9987]. The median time to launch a service, factor all 132 numbers and return all answers was **42.208 ms** for stock and **40.727 ms** on demand. With many requests per process, most requests already benefit from retained ECM plans in both versions. On this panel the 1.481 ms difference in whole-process time coexisted with a 0.37% increase in typical per-input work time. [Sustained per-input measurements](cold-sustained-cases.tsv) · [Process totals](cold-sustained-runs.tsv) · [Sustained intervals](cold-sustained-summary.tsv)

## Protocol

Freeze all three executable hashes, the measurement code and the samplers before generating the new panel. Seeds 109211 and 109223 each supply one balanced product of every width from 72 to 104 bits. PARI certifies both prime labels. The generator checks all available earlier input manifests for overlap. Every call receives one composite. Factor recovery, product validation and primality checks take place inside the library clock. The bridge additionally compares both output factors with the certified labels before printing its result. Labels never enter the factoring routine. [Frozen hashes](cold-freeze.json) · [Measurement driver](cold.py) · [Bridge](../hasse104/tifa_driver.c)

Each of the six permutations of the three services occurred once for every input, giving 1,188 fresh child processes. Orders were offset across inputs and inputs deterministically shuffled per round. Each launch recreated all process-local plans. The operating system could retain file pages and shared-library caches. An external monotonic clock included process creation, input and output transfer and exit. Cumulative child resource usage supplied user plus system CPU time around each launch. The bridge independently measured thread CPU and monotonic wall time for the first library call. The same Apple M5 Max, single-threaded scalar TIFA and standard macOS scheduler were used throughout. [Build details](../hasse104/tifa.md)

A table cell averages the six-measurement per-input medians over 66 inputs. The bracketed 95% intervals use 4,000 paired bootstrap resamples within width. They describe variation over this panel. The sustained check used eight alternating paired rounds with a new process per 132-input service run. Every one of the 1,188 fresh-process and 2,112 sustained results matched both expected primes. Both studies recorded zero fallbacks. [Sustained protocol](bench_protocol.md)

From the experiments directory, build the ordinary scalar TIFA service with the existing build script. Build the on-demand service and balanced bridge, then run the frozen study. Output paths below must be unused. For a relocated PARI installation, point the platform dynamic loader to its GMP library when generating the panel. [Stock build](../hasse104/tifa_build.sh)

```sh
python3 -B tifa104/lazy_build.py "$STOCK_BUILD" "$LAZY_BUILD" "$FLINT" "$GMP" "$MPFR"
python3 -B tifa104/bench_hint.py "$STOCK_BUILD" "$HINT_BUILD" "$FLINT" "$GMP" "$MPFR"
stock="$STOCK_BUILD/tifa-service"
lazy="$LAZY_BUILD/service"
balanced="$HINT_BUILD/service"
python3 -B tifa104/cold.py freeze "$stock" "$lazy" "$balanced" "$OUT/freeze.json"
python3 -B tifa104/cold.py generate "$stock" "$lazy" "$balanced" "$OUT/freeze.json" "$OUT/inputs.tsv" "$LIBPARI"
python3 -B tifa104/cold.py measure "$stock" "$lazy" "$balanced" "$OUT/freeze.json" "$OUT/inputs.tsv" "$OUT/cases.tsv"
python3 -B tifa104/cold.py summarize "$OUT/cases.tsv"
python3 -B tifa104/bench.py time "$stock" "$lazy" reference104/replication-inputs.tsv "$OUT/sustained"
python3 -B tifa104/bench.py summarize "$OUT/sustained-cases.tsv"
```
