# Bounded rational splitting on observed SIQS cofactors

The bounded Rust search found 5,469 of 26,639 nonsquare double-large-prime residuals before native ECM. Its benefit decreased with the size of the source modulus. At 144 bits the modified resolver took 70.5% of the baseline time on the two recorded streams. At 192 bits it took 99.65%. The native splitter accounted for 1.42% to 3.18% of full SIQS time on the three profiled inputs. [Paired measurements](replay-times.tsv) · [Instrumented SIQS results](replay-profile.tsv)

## Which inputs reached the splitter

For each of the two fixed seeds, the first balanced modulus at 144, 156, 168, 180 and 192 bits supplied one complete native 2LP trace. These ten previously generated moduli yielded 654,267 evaluated residuals. Of these, 416,775 were outside the native splitter interval from P² through R. Within that interval, FLINT's word-sized primality function classified all 210,850 policy-rejected residuals as prime. The other 26,642 were composites with two independently certified endpoints satisfying the native limits. All of those were included in original evaluation order, including three squares. The source search recovered the two known factors of each modulus with A4 v2 status 2 on both. [Per-stream selection](replay-selection.tsv) · [Replay arguments and labels](replay-inputs.tsv.gz) · [Archive hashes](replay-input-pins.json)

Both release sources were compiled with the same scalar options and a common replay entry. Given just a recorded residual, P, L, R and the source bit width, it invoked `siqs_resolve_cofactor_outcome`. This includes the native primality check, square prefix, proper-factor validation, tinyecm64 and serial SIQS fallback. The Rust candidate inserts the bounded rational search ahead of tinyecm64. Both replay calls also check the gcd of each reported first factor with the residual. The timed loop includes conversion to GMP and writing the two endpoints. Reading traces, allocating the output array and comparing every returned pair with independently recorded labels happen outside the timed interval. The baseline resolved three squares directly and all other residuals with ECM. The candidate used ECM on 21,170 residuals. Neither required the recursive SIQS fallback. [Exact entry point](replay_native.h) · [Builds and flags](replay-build.json)

## Single-worker resolver measurements

Each stream and method received a short warm-up, then seven consecutive paired rotations in one process. The order of the methods alternated within each stream, and the starting stream rotated. Each table entry pools the median elapsed times of the two streams at its width and divides by their total residual count. The ratios therefore describe this trace distribution. [Per-stream medians and work counts](replay-summary.tsv)

| Source modulus bits | Residuals | Rust hits among nonsquares | Native ns / residual | Rust-first ns / residual | Rust-first / native |
|---:|---:|---:|---:|---:|---:|
| 144 | 454 | 215 (47.4%) | 1,049 | 740 | 0.7054 |
| 156 | 2,193 | 701 (32.0%) | 1,211 | 1,039 | 0.8580 |
| 168 | 3,903 | 1,010 (25.9%) | 1,360 | 1,230 | 0.9044 |
| 180 | 6,920 | 1,396 (20.2%) | 1,476 | 1,402 | 0.9498 |
| 192 | 13,172 | 2,147 (16.3%) | 1,573 | 1,568 | 0.9965 |

The combined ratio across all residuals is 0.9591. Larger source moduli contributed more residuals. Each width contains only two source moduli.

## Where resolver acceleration can affect factorization time

A separate one-worker run enabled the upstream SIQS timing counters on the first seed's 144-, 168- and 192-bit fixtures with the baseline 2LP policy. The native splitter counter covers post-primality cofactor splitting and validation. Its shared primality prefix has its own counter. Holding all other costs fixed, eliminating the entire measured splitter cost would multiply the instrumented solver's speed by at most 1/(1−s), where s is the observed wall fraction. The A4 endpoint checks ran after the native timer and both matched the original labels. [Raw profile](replay-profile.txt.gz)

| Bits | Solver time | Splitter time | Splitter share | Fixed-work upper bound |
|---:|---:|---:|---:|---:|
| 144 | 23.376 ms | 0.331 ms | 1.42% | 1.0144× |
| 168 | 81.044 ms | 2.578 ms | 3.18% | 1.0329× |
| 192 | 362.440 ms | 9.323 ms | 2.57% | 1.0264× |

The counter values are from single instrumented requests; their timing overhead affects this estimate. Overall speed comparisons use the separate complete-factorization panel.

To reproduce the measurements after building the native solver and the bounded Rust splitter, run the following commands in this directory. The archived replay inputs suffice for the test and timed steps. The optional `prepare` command reconstructs them from the detailed capture.

```sh
python3 -B replay_build.py
python3 -B replay.py prepare /private/tmp/qs-twolp-capture/final20/capture_rows.tsv.gz
python3 -B replay.py test
python3 -B replay.py time
python3 -B replay.py profile
```
