# Choosing a TIFA policy from previously completed factorizations

On 1,152 new semiprimes arriving in 24 stable streams, a scalar Rust selector used **956.073 µs** per product, compared with **1,006.145 µs** for retained general TIFA and **1,287.046 µs** for starting directly with the quadratic sieve on every input. General TIFA was the faster fixed policy on this combined workload. Its time divided by the selector's time was **1.05237×** (paired 95% interval 1.05094–1.05373). Six single-thread workers processing separate streams achieved **4,050 products/s**, versus **3,897** for general TIFA using the same six workers. [Resident results](history_switch-summary.tsv) · [Whole-batch results](history_switch-batch-summary.tsv)

The selector reads only the new integer. After it finishes and verifies a factorization, it records whether the two returned primes had equal bit lengths. This history supplies evidence about subsequent numbers when they come from the same source. A fresh stream starts with the general method. None of the 36 input streams supplied the current factors, source label or generating distribution to the solver. This use of previous answers is applicable when a stream's provenance persists across queries. For one isolated integer the selector always starts with ordinary TIFA. [Rust policy and exhaustive state test](history_switch.rs) · [Native service integration](history_switch_build.py)

| Input sequence | Distinct products | General TIFA, µs | Sieve first, µs | History selector, µs | General / selector |
|---|---:|---:|---:|---:|---:|
| All products have equal-width prime factors | 576 | 1,418.685 | 1,244.799 | 1,319.011 | 1.07557× |
| 25% equal-width, others have 20-, 26- or 32-bit smaller prime | 576 | 593.605 | 1,329.292 | 593.134 | 1.00079× |
| Equal mixture of the two kinds of stable streams | 1,152 | 1,006.145 | 1,287.046 | 956.073 | 1.05237× |
| Source composition changes halfway through a stream | 576 | 1,006.124 | 1,287.346 | 1,007.647 | 0.99849× |

The interval for the switching-source result was 0.97946–1.01958. The mixed stable streams never switched to the sieve. Each mixed stream was a shuffle of exactly 12 balanced and 36 other products. Since every switch threshold exceeds 12, a false switch was impossible on those particular streams. The balanced stable streams used it for 408 of 576 products, after gathering enough evidence at the start of each stream. If an external source had identified the two stable stream types for free, always using the sieve for the first and general TIFA for the second would have cost 919.202 µs. This illustrates the measurable cost of learning the source. A fixed comparator allowed to choose the better arm separately for each width in hindsight cost 1,003.180 µs on the stable panel (1.04927× the history selector's time). [Per-width and per-regime estimates](history_switch-summary.tsv)

A ten-method comparison reran the first two seeds from the stable panel (576 products) using ten counterbalanced orders per stream. The selector averaged **937.430 µs**, followed by general TIFA at **984.548 µs**, one extra ECM curve followed by TIFA at **1,001.380 µs**, stock TIFA at **1,054.950 µs**, sieve-first at **1,265.853 µs**, and TIFA's long-ECM setting at **1,372.140 µs**. Mainline and embedded msiqs took **1,533.874** and **1,534.237 µs**, PARI took **2,822.656 µs**, and FLINT took **3,169.797 µs**. On balanced streams alone sieve-first led at 1,228.188 µs, against 1,301.857 µs for the selector. On mixed streams the selector and general TIFA called the same method and averaged 573.003 and 573.013 µs. Every one of the 57,600 solves returned both certified prime factors directly. This comparison uses previously measured products with new calls and additional competitors. [Ten-way ranking](history_switch-peers-summary.tsv) · [Returned factors and times](history_switch-peers-calls.tsv.gz) · [Protocol](history_switch-peers-freeze.json) · [Benchmarked library versions](hybrid_shape.md)

A separate evaluation sampled 2,592 fresh products from sources with independent 75% or 90% balanced probabilities and a clustered 75% source. Its unchanged 16-answer policy did not reproduce the 5% speed ratio on those sources. [Stress tests, fixed-arm controls and transition counts](history_stress.md)

## Cost model and calibration

Let G be the mean time saved by sieve-first on balanced products and L the largest observed mean time it loses on any of the three small-factor classes at a given width. If these class-conditional means hold on the target distribution, the expected saving from switching is at least bG − (1−b)L, where b is the balanced share. This follows by averaging the class differences with their probabilities. The sufficient break-even share is L/(L+G). The finite calibration sample supplies estimates for G and L. It cannot guarantee this bound for a new population with different class costs. The break-even concerns the two complete TIFA policies on these four classes. [Earlier paired calibration sample](sieve_switch-shape-summary.tsv) · [Using features to select algorithms, Rice](https://docs.lib.purdue.edu/cstech/99/)

| Product bits | Balanced saving G, µs | Largest small-factor loss L, µs | Break-even share | Balanced outcomes required among last 16 |
|---:|---:|---:|---:|---:|
| 96 | 55.414 | 230.489 | 80.62% | 13 |
| 112 | 126.787 | 752.070 | 85.57% | 14 |
| 128 | 290.323 | 2,526.738 | 89.69% | 15 |

We chose a 16-answer window before measuring the new inputs. The fresh state represents 16 nonbalanced answers. After each verified result it shifts one outcome into a 16-bit mask and increments or decrements a running count. There is one 32-bit register per supported width, for **12 bytes** of persistent predictive state. Unsupported widths use the general policy. The decision has constant per-call cost and requires no per-input trial factor search. Correctness and any native recovery follow the existing complete factoring service. The exhaustive Rust test checks both updates and all routing boundaries on every possible mask. The driver independently checked each answer and every route against the previous outputs in its stream. [Pinned calibration and protocol](history_switch-freeze.json) · [Source, flags and verification](history_switch_build.py)

For a fixed, known distribution of independent queries, suppose each arm's expected cost on the next input is independent of previous outputs. For any past-only decision rule with sieve selection probability u, its expected cost on that query is u times the fixed sieve mean plus (1−u) times the fixed general mean. This convex combination cannot improve on the better of those two fixed choices for that source. In the stable experiment the source identity was hidden and differed across streams. Learning it can improve on a single choice for the combined workload.

## What the clocks include

Four independent seeds per width generated 48 products per stream at 96, 112 and 128 bits. Each of the two stable source classes and each of the change-point streams had its own fresh numbers. In the latter, two seeds started balanced and two started mixed. PARI proved the prime labels. The generation check excluded overlap with the repository's previous hexadecimal manifests. Six permutations of the three arms balanced run order. Each arm received the same sequence and started fresh for each stream. The serial clock includes selection, factoring, exact FLINT verification of both factors, multiplication, sorting and updating the history. It excludes process startup and text I/O. Timings use per-input medians over six rotations and means across inputs. The 95% intervals resample whole streams within width and regime to keep within-stream dependencies intact. Four streams per cell limit precision about other sources. All **31,104 resident calls** returned the certified pair with zero external fallbacks. [All 1,728 certified inputs](history_switch-inputs.tsv) · [Per-call timings, routes and returned factors](history_switch-calls.tsv.gz)

In the batch experiment one worker processed the same 24 stable streams serially. With six workers, at most six independent streams ran concurrently. Each stream started its own instance of the same solver. Parent wall time includes process launch, data transport, collecting the outputs and worker exit. Each native solve includes exact prime and product verification. The parent checked labels and all routes after timing. Eight balanced rounds covered both arm and worker count. With one worker, the selector processed 921.32 products/s versus 885.13 for general TIFA (1.04089×). With six it processed 4,049.93 versus 3,897.45 (1.03913×, interval 1.03663–1.06136). Its own six-worker / one-worker ratio was **4.396×**. The batch intervals resample timing rounds on this fixed set. Each of 36,864 batch outputs matched the certified pair and route without fallback. This measures throughput across independent integers. [Matched wall times](history_switch-batch.tsv) · [Batch summaries](history_switch-batch-summary.tsv)

In a separate memory run, each process factored all 48 products in one stable stream. The medians of 24 whole-process peak resident sizes per arm were **6.094 MiB** for the selector, **5.555 MiB** for general TIFA and **4.516 MiB** for sieve-first. These figures include native libraries, process pages and scratch memory. The extra 12 bytes of history are only the persistent predictor state. [Per-process peak memory](history_switch-rss.tsv) · [RSS and factor verification](history_switch_memory.py)

## Reproduction

Use the scalar native build from the width experiment, the trained TIFA grid used in the shape experiments, and the same single-threaded libraries for each arm. The 96-bit runs used the archived grid and the two other widths used packaged defaults. Build a fresh directory for each run. The CLI accepts one positive hexadecimal semiprime per line. Use one process per independent source stream. The output contains the integer, chosen method, sorted factors, fallback flag and elapsed nanoseconds. [Native dependencies](sieve_switch.md) · [Generation, freeze and measurements](history_switch_study.py) · [Analysis](history_switch_summary.py)

~~~sh
python3 -B history_switch_build.py "$wide_build" "$sieve_switch_build" "$build"
for stage in freeze serial batch; do
  python3 -B history_switch_study.py "$stage" "$build" "$grid" "$libpari" "$results" || exit
done
python3 -B history_switch_summary.py "$results"
python3 -B history_switch_memory.py "$build" "$grid" "$results"
for stage in freeze measure; do
  python3 -B history_switch_peers.py "$stage" "$build" "$grid" "$shape_build" \
    "$four_way_build" "$results/history_switch-inputs.tsv" "$peers" || exit
done
TIFA_TUNING_DIR="$build/empty" "$build/runner" "$build" hybrid "$build/arms.cfg" < semiprimes.hex
~~~
