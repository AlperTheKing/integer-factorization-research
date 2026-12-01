# Resident memory on the 130-bit fixtures

Full VO with default compiler options added 7.875–7.891 MiB to the process high-water mark across two runs. General-policy TIFA added 1.781–1.906 MiB and serial msiqs added 0.766–0.828 MiB. Loading VO and creating its reusable contexts accounted for 5.516 MiB of the increase in each run. The panel contained 60 distinct semiprimes and followed the same input order in every process. [Fixed products and factor labels](../inputs.tsv)

| Method | Peak growth over A4-warmed baseline, MiB | Whole process peak, MiB |
|---|---:|---:|
| Full VO scalar | 7.906–7.953 | 39.063–39.063 |
| Full VO default | 7.875–7.891 | 38.891–39.000 |
| Serial msiqs | 0.766–0.828 | 32.078–32.109 |
| General-policy TIFA | 1.781–1.906 | 33.047–33.078 |
| FLINT | 3.578–3.688 | 34.906–34.922 |
| Reconstruction and A4 control | 0.078–0.266 | 31.438–31.563 |

Each run used a fresh Python process on macOS arm64. Every process imported the same harness, read all fixtures, loaded A4 and warmed it on both labels from a separate 65 × 65-bit fixture. The driver then recorded its own peak resident set size in bytes using Darwin `getrusage(RUSAGE_SELF)`. Further observations followed solver loading/context creation, one full call on the separate warm-up, the 60 full calls and context destruction. The parent collected the final process peak using `wait4`. The five solvers used their existing single-worker APIs. Order of launching those processes was reversed in the second run. All 600 measured solver outputs matched the known pairs and passed both A4 checks. The control supplied a labelled divisor directly and used the same representation conversion, exact reconstruction and A4 calls.

Peak growth is the high-water mark after the panel minus the same process's high-water mark before loading its solver. It includes new resident code, touched data pages, allocator effects and the harness. Memory reused below the previous high-water mark can escape this measure. Peak RSS depends on process composition, OS, compiler and allocator. It does not determine how much memory a solver would require in a standalone native program or under a hard allocation limit. [Raw byte counts for all 12 processes](peak.tsv) · [Collection code](rss.py)

To reproduce, use the existing benchmark libraries and manifest. The driver checks all six library and manifest digests against the original timing study before launching workers. From this directory run the following command on Darwin.

```sh
python3 -B rss.py --vo-scalar "$BUILD/vo_full_scalar.dylib" --vo-default "$BUILD/vo_full_default.dylib" --msiqs "$BUILD/msiqs.dylib" --tifa "$BUILD/tifa.dylib" --flint "$BUILD/flint_pair.dylib" --a4 "$A4_LIB" --output peak.tsv
```
