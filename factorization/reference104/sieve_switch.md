# A measured switch from quadratic-sieve-first TIFA to mainline msiqs

On a fresh 64-input confirmation panel of balanced 128–192-bit semiprimes, the width-only selector completed a factorization in **60.723 ms** per input. Always using mainline msiqs took **61.088 ms**. The ratio was **1.0060×** (paired 95% interval 1.0042–1.0078). On the 24 inputs below the switch, the two times were **7.383 and 8.354 ms**, a **1.132×** ratio (1.092–1.168). On the 40 inputs above it, both paths call exactly the same msiqs function; their measured ratio was **1.00001×** (0.99940–1.00068). [Resident-process timings](sieve_switch-repeat-summary.tsv) · [Second independent panel](sieve_switch-repeat-inputs.tsv) · [Every returned factor](sieve_switch-repeat-calls.tsv.gz)

The input to the service is the positive integer alone. Below **156 bits** the selector uses the retained TIFA library with its fixed quadratic-sieve-first policy. This is implemented with TIFA's `BALANCED` option on *every* input routed to that arm. It skips TIFA's speculative elliptic-curve prepass. At 156 bits and above it calls serial mainline msiqs. Both engines use their untrained packaged sieve parameters. The bit cutoff minimizes mean slowdown across training widths among the prespecified single-switch rules. It is an empirical decision for this input distribution. TIFA and msiqs both implement variants of the quadratic sieve. [Training points and threshold](sieve_switch-fit.tsv) · [Exact routing table](sieve_switch-route.cfg) · [Previous general-hint experiment](hybrid_range.md)

## Initial holdout and independent replication

Training used 48 previously generated products at eight widths. Eight products per width on the initial holdout gave 64 different inputs. Here each engine ran in its own process, and all returned factors passed exact primality and product checks. Both selection and fallback were inside the clock. The retained library with its general, elliptic-curve-first policy was included as a fixed control. [Frozen inputs and binaries](sieve_switch-freeze.json) · [All per-input calls](sieve_switch-holdout.tsv.gz) · [Initial summary](sieve_switch-summary.tsv)

| Bits | Retained general, ms | Retained sieve-first, ms | Mainline msiqs, ms | Selected service, ms |
|---:|---:|---:|---:|---:|
| 128 | 2.827 | 2.559 | 3.096 | 2.551 |
| 144 | 8.071 | 6.662 | 7.882 | 6.679 |
| 152 | 15.471 | 14.069 | 14.616 | 14.064 |
| 160 | 25.823 | 22.469 | 23.593 | 23.434 |
| 168 | 50.222 | 42.401 | 41.575 | 41.586 |
| 176 | 75.545 | 67.810 | 70.906 | 70.457 |
| 184 | 144.347 | 124.264 | 119.583 | 119.027 |
| 192 | 302.913 | 255.562 | 237.949 | 236.215 |
| Equal counts over widths | 78.152 | 66.975 | 64.900 | 64.252 |

In the initial process-separated measurements even the two msiqs paths showed small differences despite selecting the same implementation. The replication used eight more products per width from new seeds, preserving the frozen policy. A single process kept both libraries resident, executed the two policies consecutively on each input, and counterbalanced their order twice each. This accounts for the tighter identical-engine control above. Both panels are disjoint from training. The 512 confirmation calls and 1,024 initial holdout calls returned both certified factors with zero external fallbacks. Intervals resample inputs within widths. At 160 and 176 bits the direct sieve-first arm was faster on the first panel than the selected msiqs arm; this cutoff does not establish a monotone ranking at every width. [Replication protocol](sieve_switch-repeat-freeze.json) · [Implementation](sieve_switch_repeat.py)

A subsequent four-way measurement on the same confirmation inputs included embedded msiqs. It took 60.970 ms per input against 60.868 ms for the selector, leaving their overall ranking unresolved (paired speed ratio 1.00168, 95% interval 0.99979–1.00361). Embedded msiqs had the lowest observed six-worker batch time and the selector processed 4.719 times as many inputs per second with six workers as with one. [Four-way comparison, parallel batch and memory](sieve_dispatch.md)

## Applying the same choice to products with smaller factors

A separate check applied both fixed TIFA policies to the same 96 mixed-shape products with the generating labels hidden. At 112 bits, sieve-first used **852.325 µs** against **979.112 µs** for general TIFA on balanced products. On products of the same width with a 20-bit prime, sieve-first used **881.143 µs** against **129.073 µs** for general TIFA. On 128-bit inputs with a 20-bit prime, the times were **2,776.133 µs** and **249.395 µs**. Each cell contains eight products. These figures explain why the balanced-population policy and the general-purpose candidate are reported separately. [Twelve measured classes](sieve_switch-shape-summary.tsv) · [Paired raw times](sieve_switch-shape-calls.tsv.gz) · [Shape protocol](sieve_switch_shape.py)

## Reproduction

Use the four-engine native build described in the width-switch study on an Apple Silicon host, and keep its absolute source/archive paths valid. The switch builder reuses its pinned compilers, native archives, shared Rust routing object and mainline library. Use fresh directories. The archive provides all training, confirmation and mixed-shape labels separately from the inputs seen by the solvers. [Build the dependencies](hybrid_range.md) · [First experiment](sieve_switch.py)

~~~sh
for stage in build freeze train choose new measure summary; do
  python3 -B sieve_switch.py "$stage" "$wide_build" "$build" hybrid_range-inputs.tsv "$pari" "$results" || exit
done
for stage in freeze measure summary; do
  python3 -B sieve_switch_repeat.py "$stage" "$wide_build" "$build" "$results" "$pari" "$repeat" || exit
done
python3 -B sieve_switch_shape.py "$build" hybrid_shape-inputs.tsv "$grid" "$results"
~~~

The measured service accepts a line of hexadecimal input and returns the two sorted prime factors, selected engine, fallback flag and elapsed nanoseconds. This benchmark entry point checks products of two distinct primes. To reproduce the result for the first generated input, the following command passes only its integer field to the solver.

~~~sh
awk -F '\t' 'NR==2 { print $4 }' "$results/sieve_switch-inputs.tsv" |
  TIFA_TUNING_DIR="$build/empty" "$build/runner" "$build" hybrid "$results/sieve_switch-route.cfg"
~~~
