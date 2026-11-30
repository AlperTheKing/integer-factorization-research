# Four-probe sequences on 96-, 112- and 128-bit semiprimes

Adding the five cross probes yielded exactly the same optimal training sequence as allowing only the seven CADO probes, at every width. The two exported plans are byte-identical. The new probes contributed zero to the chosen algorithm. The primary blind ratio, CADO-only time divided by full-plan time, was 0.9963 (input-stratified 95% interval 0.9940–0.9989). Because both arms executed identical code and plans, the 0.37% difference measures run-order and timing effects. The interval captures input variation conditional on this run. It does not capture systematic machine effects. [Full plan](study-full.plan) · [CADO-only plan](study-cado.plan) · [Timing ratios](study-ratios.tsv)

### Complete factorization latency

Each entry is the mean, in microseconds, of the four-run median for each input. There were 64 distinct moduli at each width. Within each width, each of the four smaller-factor size strata contributed 16 inputs. All 13,824 measured complete requests returned the two independently PARI-certified labels, and each complete method called A4 v2 on both factors. The two-worker entries measure latency on one input at a time.

| Width | Full sequence, 1 worker | Unmodified TIFA, 1 | Retained TIFA, 1 | Full sequence race, 2 | Retained TIFA, 2 | Prior width switch, 2 |
|---|---:|---:|---:|---:|---:|---:|
| 96 | 221.0 | 235.5 | 222.0 | 208.2 | 221.6 | 178.5 |
| 112 | 520.9 | 417.4 | 390.5 | 508.5 | 327.0 | 350.2 |
| 128 | 1,595.4 | 1,098.0 | 1,024.7 | 1,506.6 | 718.3 | 711.3 |
| Equal mix | 779.1 | 583.6 | 545.7 | 741.1 | 422.3 | 413.3 |

The full sequence took 1.43 times the retained one-worker time (the registered reciprocal ratio was 0.7004, interval 0.6216–0.7875). At 96 bits the two were effectively tied on this panel, with a reciprocal ratio of 1.0045 (0.8872–1.1409). Retained one-worker TIFA was faster on both independently generated panel means. The two-worker full sequence race took 1.76 times retained two-worker TIFA's time (reciprocal 0.5698, interval 0.5137–0.6315). Its mean CPU time per input rose from 778.8 µs sequentially to 828.9 µs. The full sequence beat the standalone balanced sieve by 1.645× (1.525–1.797) and the upstream automatic CADO cofactor strategy with that same fallback by 7.756× (7.157–8.456). The latter is a different workload from the NFS relation-collection setting for which upstream cofactor strategies were developed. Times for FLINT, PARI, the independently built mainline gmp_siqs control and each other arm are included in the complete table. [Timings, CPU and prefix hits for all 18 arms](study-summary.tsv) · [CADO control configuration](facul_notes.md)

### What the prefix solved

| Smaller factor | Inputs | Solved by full prefix | Full sequence, µs | Retained TIFA, µs |
|---|---:|---:|---:|---:|
| 20 bits | 48 | 48 | 65.2 | 59.0 |
| 26 bits | 48 | 35 | 377.4 | 159.2 |
| 32 bits | 48 | 8 | 1,255.3 | 531.8 |
| Half of input width | 48 | 0 | 1,418.6 | 1,432.8 |

At 26 and 32 bits, especially, the prefix sent many moduli to the balanced sieve; retained TIFA finished those strata over twice as fast on average. In aggregate the short CADO prefix solved 91 of 192 moduli. Confirmatory policies used only the modulus width at runtime. Factor-size labels in this table are available from generation for analysis. [Raw blind measurements](study-blind-calls.tsv.gz)

With only the five cross probes available, training selected cross12 alone at all widths. In training it found all 12 inputs detected by twin and 19 additional ones, for 31 of 384. Across all five cross stages these were the only 31 distinct hits; all were also covered by the union of the seven CADO probes. On the blind sample cross12 found all four twin hits and 15 additional ones. The standalone cross12-plus-sieve arm found 19 of 192 moduli before fallback, versus 4 for twin. End-to-end, twin took 1.093× the cross12 time (1.045–1.152). Cross12 averaged 1,153.1 µs and retained TIFA averaged 545.7 µs. [Cross-only training fit](study-cross-fit.tsv) · [Prespecified contrasts](study-ratios.tsv)

### Reproduction and scope

With the pinned native dependencies available at the recorded paths, the clean-run commands in this directory are `python3 -B study_setup.py`, `python3 -B study_run.py pin`, `python3 -B study_run.py train`, `python3 -B study_run.py blind`, and `python3 -B study_analyze.py`. Completed runs protect their policy seal and raw blind data against replacement by the timing command. Running the last command alone regenerates the summary and paired intervals from the archived measurements. Training recorded 14,976 timed probe calls on 384 historical inputs. The plans were sealed before opening the 192 blind inputs. A4 was the runtime primality check; PARI supplied an independent exact label during generation. The claims concern these synthetic semiprimes, fallback and machine. The experiment did not measure parallel batch throughput or other widths. Machine-wide idleness was not instrumented. [Protocol](study-protocol.md) · [Corpus freeze](study-corpus-freeze.json) · [Binary freeze](study-binaries-freeze.json) · [Plan seal](study-plan-seal.json) · [Rust driver and validation](engine.md)

The frozen protocol referred to MSIQS as a TIFA control. The `msiqs1` comparison used the independently built mainline gmp_siqs implementation. [Adapter](../parallel_ref.c) · [Build](../parallel_ref.py)
