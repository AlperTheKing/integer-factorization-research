# Raw smooth and large-cofactor admissions

The earlier archive contains relations ready for native elimination. This companion capture records individual relations before native large-cofactor lookup, pairing and absolute-numerator duplicate rejection. The same 16 inputs and two fixed sign profiles produced the same 3,155 half fills, terminal positions and 5,264 completed native relations at the same batch boundaries. [Raw admissions](mixed_partial_rows.tsv.gz) · [Completed native rows](mixed_native_rows.tsv.gz) · [Capture and replay](mixed_partial_capture.py)

| Bits | Sign | Smooth inputs | Insertions | Successful pairings | Duplicate rejections |
|---:|:---|---:|---:|---:|---:|
| 80 | positive | 1,080 | 0 | 0 | 0 |
| 80 | negative | 1,080 | 0 | 0 | 0 |
| 96 | positive | 1,183 | 5,465 | 369 | 0 |
| 96 | negative | 1,109 | 7,068 | 443 | 3 |

The tuned grid disables large-cofactor collection at 80 bits and enables it at 96. The 80-bit rows are the raw full relations. The 96-bit extractor records every smooth input and every nonsmooth residual that the native code admitted to its lookup table before natural termination. The upstream filter permits a positive residual at most 15,000,000 and treats equality of the entire residual as its matching key. Of 13,348 admitted residual occurrences, 26 had composite integer values. None shared a nontrivial divisor with its input modulus.

Each raw row records the exact signed numerator `raw_u`, the coefficient `a`, the native reduced polynomial value `red` and the identity `raw_u² − kN = value = a × red`. The residual `L` divides `red`. The archive includes the complete signed prime decomposition of `value/L`, of `L`, and of their product. `half` and `positions` count completed physical paints through the batch that made the row available. A successful native pairing with a prior row is reconstructed using `u = raw_u × prior_u × L⁻¹ mod N` and `v = value × prior_value / L²`. The `partner_seq` column identifies the actual earlier table entry, with numbering local to an input and sign stream.

An offline check expands all 17,800 factorizations, verifies every raw integer identity and rebuilds all 5,264 ordered native completed rows, including their release coordinates. It takes only the archives as input:

~~~sh
python3 -B mixed_partial_capture.py --check-only
~~~

For a fresh native capture, first run the provider build and `mixed_native_capture.py` as described in the [native capture notes](mixed_native_capture.md), then run `python3 -B mixed_partial_capture.py`. The instrumented libraries are written to `/private/tmp/qs-widemix-capture/partials`.
