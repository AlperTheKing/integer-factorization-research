# Smaller factor bases with matched full and scaled sieve intervals

The fixed policies reduce the ordinary integer factor-base count F to floor(F/d). The original signed quarter-moment selector still sees F, keeping the signed multiplier fixed across the arms. Each full-interval arm retains the original half interval M. Each scaled arm uses the largest multiple of the native alignment 256 at or below M/d, subject to the original policy band's minimum of 4,096. The LP multiplier K and polynomial prime count q stay fixed. The small factor-base sizes and legal half intervals for the three study widths follow. [Exact policy transform](interval-native-policy.h)

| Bits | Full F | Half / third / quarter count | Original M | Half / third / quarter scaled M |
|---:|---:|---:|---:|---:|
| 144 | 851 | 425 / 283 / 212 | 12,032 | 5,888 / 4,096 / 4,096 |
| 168 | 1,926 | 963 / 642 / 481 | 14,080 | 6,912 / 4,608 / 4,096 |
| 192 | 3,610 | 1,805 / 1,203 / 902 | 20,992 | 10,496 / 6,912 / 5,120 |

The six mounts are `third_full`, `quarter_full`, `third_scaled`, `quarter_scaled`, `half_scaled`, and `one_third_scaled`. The first five use the existing two-large-prime policy. The last uses one large prime at the same factor-base size and interval as `third_scaled`. The native half-interval floor binds for the two smallest 144-bit configurations and the 168-bit quarter. This means the FB/M ratio can change despite proportional scaling and alignment.

After multiplier selection and before the solver builds the factor base or any sieve workspace, the setup updates the factor-base count, relation target, LP mode and M. The native solver then constructs its factor base, interval-dependent sieve plan, polynomial targets, prime roots, logarithmic weights and byte-score certificates from the resolved values. Worker contexts copy those master parameters. The two endpoints of an accepted 2LP residual each have their own native bound L=floor(KP), and the residual limit is L times the actual terminal factor-base prime P.

The signed parent code computes its polynomial target using the floor of the scaled square root of |kN| divided by dM, with d here denoting the native parity factor of 1 or 2. The coarse and exact byte-score envelopes use the actual M. The independent checker recomputed both the target and the outward-rounded norm upper bound in integer arithmetic, including the division by four for the odd product when the parity factor is two. Both native norm routines agreed with the independent values in every one of 180 setup calls. All 30 fresh inputs selected positive multipliers and 26 had parity factor two. The separate end-to-end smoke checks included previous labeled inputs with negative multipliers at each of the three widths. Seven requests covered all six arms, yielding seven exact prime pairs and 14 A4 v2 status-2 results. [Setup ledger](interval-native-parameters.tsv) · [Earlier input smoke checks](interval-native-check.json) · [Independent formulas](interval-native-check.py)

Production DSOs are located at `/private/tmp/qs-twolp-interval/<arm>/retained.dylib` and each calls the same pinned scalar core. The companion core's setup-only entry also returns the exact GMP target and upper bound. [Build instructions and code](interval_build.py) · [Pinned binaries and flags](interval-native-build.json)

To rebuild and verify from this directory after preparing the related Rust signed quarter solver and the reduced-base experiment, run the following commands.

```sh
python3 -B interval_build.py
python3 -B interval-native-check.py panel
python3 -B interval-native-check.py smoke
```
