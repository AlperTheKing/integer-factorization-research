# Fixed-band SIQS on balanced 72–104-bit inputs

Sieving the middle half of each positive and negative interval reduced marked positions by **16.05%** on 132 balanced development inputs. The cropped factorizer still averaged **217.747 µs** versus **204.685 µs** for the merged full-width factorizer, an increase of **6.38%**. It filled 67.45% more polynomial halves. The fixed-band variant remains experimental. [Paired timing rows](crop-dev-cases.tsv) · [All 16 process runs](crop-dev-runs.tsv) · [Per-input work counts](crop-dev-counts.tsv)

| Bits | Inputs | Merged full width, µs | Cropped, µs | Full / cropped | Paired 95% interval | Cropped wins |
|---|---:|---:|---:|---:|---:|---:|
| 72–104 | 132 | 204.685 | 217.747 | 0.94001 | 0.92405–0.95555 | 44 |
| 96–104 | 36 | 398.543 | 431.885 | 0.92280 | 0.89691–0.94851 | 6 |
| 100–104 | 20 | 467.572 | 496.200 | 0.94231 | 0.91304–0.97300 | 4 |

Both services used the same `BALANCED` hint, input order, generic scalar build settings and full factor-validation contract. All 2,112 timed factorizations in eight paired rounds returned both certified primes without the FLINT backup. Timing rows use the previous harness's engine names `stock` for the **merged** full-width control and `candidate` for cropped. The paired interval describes sensitivity to resampling this development panel. [Merged baseline](tail_holdout.md) · [Timing protocol](bench_protocol.md)

| Work on all 132 inputs, one diagnostic pass | Full width | Cropped |
|---|---:|---:|
| Half intervals filled | 9,171 | 15,357 |
| Positions marked | 115,050,360 | 96,581,535 |
| Positions scanned | 114,205,574 | 96,166,146 |
| Score survivors emitted | 122,112 | 103,160 |

## Crop and coordinates

The single window fixed before timing was \([\lceil3H/8\rceil,\lceil7H/8\rceil)\) on both sides of each polynomial, where \(H\) is the original half-width. The base primes, coefficients, original choice of \(a\), threshold, logarithm scores and relation acceptance rules retain their merged values. Each new modulus still has its own trajectory through these polynomials because more half intervals may be needed to collect enough relations. The preceding geometry study found a higher density of fully smooth survivors near the positive and negative real roots. [Position-dependent census](geometry.md)

For local band index \(j\), the absolute sieve index is \(i=\lceil3H/8\rceil+j\). A prime with original root \(r\) uses shifted root \((r-\lceil3H/8\rceil)\bmod p\). The existing Rust fill consequently makes the same modular score updates at absolute index \(i\). Its spare byte lies just past the local interval and the crop restores its previous value. The native positive and negative collectors receive their original coordinates \(i\) and \(-1-i\). The scanner keeps its exact next position if the candidate batch fills midway. At the upper window endpoint it marks the half complete for TIFA's existing polynomial and side state machine. This preserves a clean full-width buffer for the next fill. [Offset and fill code](crop.rs) · [Source adapter and reference checks](crop_build.py)

The crop applies on the first SIQS attempt at 72–104 bits for one-chunk, non-bucket sieves of width at least eight and at most 256 base primes. Each context fixes its mode on creation. Subsequent SIQS attempts use the merged full-width implementation. A failed cropped search therefore retains a full-width recovery path and the complete service retains its ordinary backup. The synthetic inputs all split during the initial path. In an additional forced-retry check, the first four and last four rows of the panel each went through both paths, totaling 1,301 cropped fills and 320 full-width fills. All eight produced the expected prime pair.

## Verification and reproduction

The diagnostic recomputed the ordinary full-width score buffer for each cropped fill, then compared every one of the 96,581,535 cropped bytes with the corresponding absolute position. At each scan, a separate byte-by-byte enumeration checked the emitted signed coordinates, their score bytes and the resume position. This covered 103,160 survivors and 459 mid-chunk resumes. Diagnostic time is excluded from the performance table. [Per-input verifier](crop_counts.py) · [Certified manifest](../reference104/replication-inputs.tsv)

Run from the project root with distinct, unused build directories. Use the merged balanced control from the second-holdout build. The ordinary cropped executable reproduced the timed SHA-256 digest `92d8f33290b1621ea9e5c1e107c178d621108981f9081b952e15729ceeaeeb35` after adding the conditional diagnostics.

```sh
PANEL=factorization/reference104/replication-inputs.tsv
python3 -B factorization/tifa104/crop_build.py "$TIFA_BUILD" "$CROP" "$GMP" "$FLINT" "$MPFR"
python3 -B factorization/tifa104/bench.py time "$MERGED_BALANCED" "$CROP/service" "$PANEL" /tmp/crop-dev
python3 -B factorization/tifa104/bench.py summarize /tmp/crop-dev-cases.tsv
python3 -B factorization/tifa104/crop_build.py "$TIFA_BUILD" "$FULL_CHECK" "$GMP" "$FLINT" "$MPFR" --count stock
python3 -B factorization/tifa104/crop_build.py "$TIFA_BUILD" "$CROP_CHECK" "$GMP" "$FLINT" "$MPFR" --count crop
python3 -B factorization/tifa104/crop_counts.py "$FULL_CHECK/service" "$CROP_CHECK/service" "$PANEL" > /tmp/crop-counts.tsv
```
