# Recovering the sign of an equality in the existing Edwards wheel

The native table already covers every target prime with a signed endpoint exactly equal to that prime. The normal scalar code checks both signs together. A second comparison on a whole-modulus equality can recover which sign occurred without adding any scalar multiples to the ordinary path. At the native level 47 this distinguishes all 178 target prime orders, including 48 pairs that would otherwise have identical unsigned comparison profiles. [Eight-level enumeration](native.tsv) · [Verifier](native_orient.rs)

| B₁ | B₂ | Target primes | Unsigned profiles including empty | Oriented profiles including empty | Target–target pairs separated | Target–nontarget pairs separated |
|---:|---:|---:|---:|---:|---:|---:|
| 20 | 500 | 87 | 67 | 88 | 21 | 29 |
| 27 | 675 | 113 | 82 | 114 | 32 | 34 |
| 47 | 1,175 | 178 | 131 | 179 | 48 | 57 |
| 70 | 1,400 | 203 | 149 | 204 | 55 | 72 |
| 85 | 1,700 | 243 | 179 | 244 | 65 | 88 |
| 125 | 3,125 | 415 | 315 | 416 | 101 | 171 |
| 165 | 3,300 | 425 | 323 | 426 | 103 | 183 |
| 205 | 4,100 | 519 | 399 | 520 | 121 | 239 |

Profile counts in the center columns concern target primes plus the genuinely empty signature. The last column counts individual orders h≥2 outside the target interval or composite within it which had the same complete unsigned profile as a target. Other nonempty nontarget signatures are excluded from the profile counts. Each of the listed ambiguous pairs was distinguished by any jointly positive native column in this finite audit. All h beyond the largest native sum have the empty profile; h=1 is stage-one infinity. The enumeration bounds include incidental endpoints beyond B₂.

For a good reduction with Q of order h≥2, equality of the abscissas at A and b means h divides the difference D=A−b or the sum S=A+b. On such a positive column the shifted query at (A+1,b+1) is positive exactly when h divides D. Indeed the new endpoints are D and S+2. If h divides both S and S+2 it divides 2 and therefore also divides D, which has the same parity as S. For a covered odd prime q, an endpoint exactly equal to q gives a signed observation unique to order q among h≥2: a difference hit at |D|=q forces h=q; a sum-only hit at S=q likewise forces h=q. When S=q, q cannot divide the nonzero |D|<q. Every target appears exactly as an endpoint in each of the eight tables. On all eight levels we independently checked that no *single* endpoint is divisible by two distinct target primes. Therefore any jointly positive column for two different target orders has opposite signs and one shifted query suffices.

The native scalar accumulator already branches when the next modular product is zero. Its previous accumulator is nonzero. A proper gcd of that accumulator with N recovers a factor as usual. If the accumulator is a unit, the current term itself vanishes modulo N. Only in this case is the shifted comparison relevant. It can be recomputed by two x-only Montgomery ladders and one cross difference; projective pairs must represent valid local points. For a two-prime modulus, distinguishing local bits produce a proper gcd. The actual native code otherwise ends that curve's stage-two loop on the saturated product. The guarded skip control continues past a whole-modulus zero after checking that the stage-one point is globally finite in the tested representation. Neither alternative changes the nonsaturated sequence of table indices. [Pinned native loop](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/gmp-ecm/microecm_edw.c#L800-L861)

For a constructed case where skipping cannot distinguish the two factors on this curve, take Q of orders 127 and 173 over fields 107 and 149. In the complete level-47 table the only hit on either field is (150,23), shared by both. The shifted cross difference is 5,671 modulo 15,943 and its gcd is 107. The witness uses two explicitly checked good short-Weierstrass reductions and the native index list. [Constructed witness](native_example.txt)

## Frequency in complete native dispatch

A temporary native source probe replayed the 144 primary and 144 confirmation inputs using the previous deterministic per-input seed, native parameter choices, curve sequence and p−1 prepass. A separately compiled pristine native library supplied the baseline per input. Three modes preserved the native stopping rule, enabled the orientation branch, or skipped a globally vanishing term. All modes returned the same divisor on every input; each prime pair passed A4 and the independent reference labels. The probe introduces counters and therefore supplies activity counts only. [Reproduction and native source hash](native_probe.py) · [Ladder fragment](probe_fragment.c) · [288-input trace](probe.tsv.gz) · [Local field replay](probe_check.py)

* The pristine-equivalent dispatch made 1,127 stage-two calls and 233,894 comparisons. A product saturated 22 times. Twenty already had a proper factor in the previous accumulator. One had a globally infinite stage-one point; it retained native stopping behavior. Exactly one of 288 inputs presented a valid opposite-sign tie that the orientation recovered.
* On N=154,722,365,141,219, level 70 compared (150,49). Independent affine arithmetic gave exact local orders 101 over the field of 15,425,791 and 199 over the field of 10,030,109. The shifted test exposed the first factor. Native dispatch used four stage-two calls and 428 comparisons. Orientation used two calls and 144 ordinary comparisons in addition to the shifted work.
* Simply skipping that whole-modulus zero also found a factor on the same curve in two calls and 263 comparisons. Later native columns (1110,1) and (1350,43) already distinguish the two orders, so the measured witness does not establish an otherwise inaccessible split. Orientation saved 119 ordinary comparisons over this stronger control on one input. The cost of the shifted ladders matters to any elapsed-time comparison. [Reproducible counts](probe_summary.txt)

~~~sh
rustc --edition=2021 -O -C overflow-checks=yes -D warnings native_orient.rs -o /tmp/asal-native-oriented
/tmp/asal-native-oriented /path/to/yafu/factor/gmp-ecm/edw_tiny_v2.h
python3 native_probe.py /path/to/yafu > /tmp/edwards-probe.tsv
python3 probe_check.py
~~~

## One and two independent workers

Three clean release binaries evaluated the original stopping rule, skip-only continuation, and orientation with continuation. The clean orientation build recovers the giant index from earlier separators only on the saturation branch and charges the shifted ladders and validity checks to that call. The ordinary candidate path uses the same point table and comparison loop. Every request reconstructs the original integer and performs two A4 checks. On a shared arm64 host we ran nine interleaved blocks, with two persistent single-threaded processes splitting the panel for the two-worker case. The 186,624 timed completions represent repeated requests on the same 288 distinct inputs. [Frozen release protocol](timing_protocol.md) · [Build](release_build.py) · [Rust worker](worker.rs) · [Timing driver](throughput.py)

| Workers | Pristine inputs/s | Skip-only inputs/s | Oriented inputs/s | Median paired oriented / pristine throughput | Range over nine blocks |
|---:|---:|---:|---:|---:|---:|
| 1 | 15,939 | 15,783 | 15,825 | 0.9962× | 0.9887–1.0170× |
| 2 | 29,349 | 29,256 | 29,386 | 1.0009× | 0.9920–1.0138× |

The scalar changes produced no consistent overall throughput advantage on these data. The pooled, paired one-to-two-worker throughput ratios were 1.859× pristine, 1.864× skip-only and 1.861× oriented. This is scaling across independent inputs. There was no thread pinning, frequency lock, or exclusive host use. The columns of absolute throughput use medians of elapsed times; the comparative column uses the median of the paired ratios. [All 108 batch timings](release_timings.tsv) · [Computed summary and ranges](release_summary.txt) · [Verifier](throughput_check.py)

~~~sh
python3 release_build.py /path/to/yafu /tmp/asal-release
python3 throughput.py /tmp/asal-release
python3 throughput_check.py
~~~
