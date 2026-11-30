# Cancel a scalar Edwards search between curves

The candidate runs two workers on the same input. One invokes YAFU's scalar twisted-Edwards ECM in its automatic mode. The other invokes retained TIFA's balanced sieve. A proper divisor claims the result only after exact division. The existing outer Rust runner waits for both workers and calls A4 v2 on each returned factor. The width-switched variant uses this race through 112 bits and the existing two-worker general TIFA service above that width. The controls use the original executable. [Original Rust runner](../cofactor_strategy/engine.rs) · [Build of the alternative](race_build.py)

The modified C translation unit is generated from the scalar portion of YAFU commit `aa04cda61605377f0bc1ea12c167d45aa9ebe0d0`. It preserves the two-limb arithmetic, stage-one chains, stage-two tables, initial table curves, GKL curve sequence, and per-input seed used by the `smalledw` comparator. On an input of 72–128 bits, the upstream auto schedule tries one curve at $B_1=70$, one at 125, then up to 42 at 205, each at $B_2=25B_1$. On each iteration the new callback checks the atomic winner before constructing that curve. A cancellation code passes through the early attempts immediately and becomes an empty result at the native boundary. Separate Rust arms identify wins by the new worker as `edwards_ec`. [Original YAFU implementation](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/gmp-ecm/tinyecm_edw.c#L478-L554) · [Input, seed and cancellation bridge](race_bridge.c)

Once a stop becomes visible to the Edwards worker, the first ensuing check exits the native search. A stop observed just before curve construction runs zero more curves. A stop arriving just after the check can leave at most that one curve in progress, plus bounded per-call setup and cleanup. The losing worker's CPU retirement includes the unfinished curve; the driver waits for it before producing output. The bound counts Edwards curves. OS thread scheduling affects elapsed time, and the competing sieve has its own cancellation granularity.

On 48 historical semiprimes at 96, 112 and 128 bits the uncancelled adapter matched the unmodified scalar Edwards routine's exact first positive divisor on 37 cases and its miss on 11. Using the prime $2^{127}-1$ as an always-miss fixture, the test synchronized an external thread at six cancellation points, including after 43 fully processed curves. The last boundary terminated before starting curve 44. The uncancelled miss path performs one outer poll plus 44 curve polls. Twenty-four complete races matched the certified products and issued exactly 48 real A4 calls. These checks do not measure solver speed. [Regression tests](race_check.py) · [Recorded audit](race-check.json) · [Build hashes](race-build.json)

```sh
python3 -B race_build.py "$YAFU_REF_BUILD" "$GEOMETRY_BUILD" "$RACE_BUILD"
python3 -B race_check.py "$YAFU_REF_BUILD/libref.dylib" "$RACE_BUILD" "$A4PAIR_LIB"
"$RACE_BUILD/runner" race < hex-inputs.txt
"$RACE_BUILD/runner" switch < hex-inputs.txt
```
