# Native signed SIQS relation streams

For each of 16 ordinary semiprimes we recorded two real searches. One always chose the best positive Knuth–Schroeppel multiplier and the other always chose the best negative multiplier, both with the same balanced hint and the signed geometry in native SIQS. The inputs were IDs 0 through 7 of the unconditional balanced group, independently at 80 and 96 bits, in the first signed panel. The native search received only the modulus. It stopped naturally and returned the independently labeled prime pair in all 32 streams. [Input manifest](../dyadic_family/signed_inputs.tsv) · [Native provider builder](providers.py) · [Capture script](mixed_native_capture.py)

| Bits | Sign | Native relation rows | Physical half intervals | Positions per half |
|---:|:---|---:|---:|---:|
| 80 | positive | 1,080 | 322 | 6,000 |
| 80 | negative | 1,080 | 492 | 6,000 |
| 96 | positive | 1,552 | 1,038 | 6,150 |
| 96 | negative | 1,552 | 1,303 | 6,150 |

The fill hook records each completed paint after the sieve's resume checks. A native candidate batch can consume more than one fill, or resume scanning a half already painted. A row is available at the end of the first native batch that admitted it. The two cost coordinates count actual paints and positions through that batch. Each fill spanned one complete half on this panel. Its record includes the signed multiplier, side, polynomial identifiers and coefficients satisfying `b² − ac = kN`. The `q2` column indicates whether the polynomial is evaluated at `2x`. These are work coordinates for replay. [Half-interval records](mixed_native_fills.tsv.gz) · [Terminal counts](mixed_native_streams.tsv)

The row hook uses TIFA's stored `u`, reduced polynomial value and the indexed coefficient `a` after its batch smoothness, large-prime combination and configured duplicate suppression. It emits `value = a × reduced_value` and reduces `u` modulo `N`. The capture verifies `u² ≡ value (mod N)` and completely factors each signed value over primes bounded by the native factor base. The `factors` column lists actual primes and exponents, including `-1:1` for a negative value. Columns from opposite streams can therefore be aligned by rational prime. Every stream contains 135 or 194 rows because native collection reached its matrix target. The differential includes normalized paired partials. Individual unmatched partials are outside this archive. [Accepted native relations](mixed_native_rows.tsv.gz)

To reproduce the capture after building the native providers and the earlier 72–128-bit runner, execute:

~~~sh
python3 -B mixed_native_capture.py
~~~

The capture uses separate instrumented libraries under `/private/tmp/qs-widemix-capture`. Their release-provider inputs and the retained object archive are the ones used in the wider-provider build. Observing each accepted row and fill changes elapsed running time. No timing measurements are published from these binaries.
