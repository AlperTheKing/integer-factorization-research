# Paired dense valuation threshold

The offset-zero SIQS experiment initializes a byte for each integer $x$ using the bounded valuations of $F(x)=4ax^2+4bx+c$. The 2-adic part has period 64 and the 3-adic part has period 9. This implementation reuses the resulting 576-byte period across both halves of one polynomial. It runs as a separate balanced single-thread service. [Direct implementation](valuation.rs) · [Paired implementation](valuation_fast.rs)

The residue of $F(x)$ modulo 256 follows a second-order recurrence. Start at $c$, add $4(a+b)$ to reach the next residue, and increase that difference by $8a$ at every step. The nine residues modulo 9 come from direct evaluation. Summing the small tables with weights 9 and 64 gives the same rounded center as the direct calculation. At levels 9 through 126, each score byte loses at most 5 from the first table and 3 from the second. Subtraction in a scalar 64-bit word therefore acts independently in its eight byte lanes. Outside that interval the code clamps each byte individually.

The negative half starts at $x=-1$, so its first period is the positive period in reverse byte order. Each eligible context retains a threshold key and this reversed period in 580 trailing bytes. A polynomial switch invalidates the key. A change in threshold precludes a cache hit until a fresh period has been computed. Each half copies one period and doubles the filled prefix until the destination is full.

An optional read-only scan skips three reset stores when the active half was initialized with the dense period. Each resumed scan begins at the native saved cursor. The scanner leaves the sieve marked dirty so that either possible next fill initializes it before use. The builder generates this scanner from the same Rust survivor traversal. The option is enabled by adding `--read-only-scan` and choosing a fresh output directory.

## Development comparison

Each row is a separate eight-pass single-worker paired comparison on the same 132 certified balanced products from 72 to 104 bits. The reported times are means of per-input median wall times. The intervals are input bootstrap intervals for the reference time divided by the candidate time.

| Reference | Candidate | Reference µs | Candidate µs | Ratio (95% interval) | Candidate wins |
|---|---|---:|---:|---:|---:|
| Direct valuation | Paired dense | 245.647 | 217.414 | 1.12986 (1.10899–1.15001) | 126/132 |
| Merged Rust/TIFA | Paired dense | 202.330 | 205.033 | 0.98681 (0.97489–1.00055) | 45/132 |
| Merged Rust/TIFA | Paired dense, read-only scan | 212.516 | 211.722 | 1.00375 (0.99100–1.01891) | 58/132 |

The paired constructor reduced the direct prototype's cost. The comparison with the established merged binary spans parity even with read-only scanning. [Direct pair](valuation_fast-direct-dev-cases.tsv) · [Merged pair](valuation_fast-merged-dev-cases.tsv) · [Read-only pair](valuation_fast-readonly-merged-dev-cases.tsv)

The direct and optimized services each produced 132 certified factorizations with zero fallbacks. They filled 8,964 halves covering 112,431,870 active positions, and collected 114,963 candidates in 667 groups. The live check compared all 95,412,870 physical score bytes in eligible halves. These comprised 48,131,790 bytes in 3,908 positive halves and 47,281,080 bytes in 3,839 negative halves. Every eligible negative half reused the paired period. Both scan configurations reproduced these counts.

## Confirmatory tuned comparison

The existing merged service took **192.026 µs** on fresh inputs against **195.523 µs** for the dense valuation candidate with read-only scanning. The primary paired ratio was **0.98212** with a 95% interval of **0.97631–0.98799**. The candidate finished first on 42 of 132 inputs. Tuned stock took 207.886 µs, giving a secondary ratio of 1.06323 (1.05314–1.07347) with 115 candidate wins. The established merged binary remains the faster choice on this distribution. [Preregistered comparisons and hashes](valuation_fast-holdout-freeze.json) · [Results](valuation_fast-holdout-summary.tsv) · [Full observations](valuation_fast-holdout-cases.tsv.gz)

The three arms used the balanced-input setting and read the same official grid table. An untimed file-open audit observed each actual binary loading that table, and the native parameter probe matched the archived values at all 33 widths. The timed processes ran without the audit library. The executable and table hashes were frozen before generating the panel from seeds 110419 and 110421. All six processing orders appeared once. All 2,376 timed factorizations matched the prime labels with zero fallbacks. PARI 2.19.1 certified both factors of each input. An initial attempt to load an unrelocated PARI binary stopped before producing an input file or running timings. The rerun used the relocated library and a byte-identical freeze. [Certified inputs](valuation_fast-holdout-inputs.tsv) · [Verification and per-process records](valuation_fast-holdout-runs.tsv) · [Official tuning study](tune.md)

## Verification and reproduction

Build the direct offset-zero service with [valuation_build.py](valuation_build.py) before running the commands below. The paired builder verifies the hashes of the two generated reference C translation units. The same host paths used for the development run are shown.

```sh
cd factorization/tifa104
python3 valuation_fast_build.py /private/tmp/asal-hasse104-tifa-build1 \
  /private/tmp/tifa104-tail-v1 /private/tmp/tifa104-scan-service \
  /private/tmp/tifa104-fill-v1 /private/tmp/tifa104-val-zero \
  /private/tmp/tifa104-valuation-fast-v1 /opt/homebrew/opt/gmp \
  /private/tmp/asal-flint-dev/prefix /opt/homebrew/opt/mpfr
/private/tmp/tifa104-valuation-fast-v1/check < ../reference104/replication-inputs.tsv
```

The build runs the original signed-polynomial test and a deterministic 6,000-case comparison of the prepared, cached and directly constructed periods. The comparison includes clamped thresholds and truncation immediately before, on and after a period boundary. The diagnostic executable also invokes the original constructor before ordinary sieving on each eligible half and aborts on the first mismatched byte, including the otherwise unread final padding within the requested width.

The [replay command](valuation_fast_replay.py) regenerates the sample from its frozen seeds, compares all six input fields, and checks every other input manifest for overlap. Its measurement mode also verifies the executable hashes, grid, parameter probe and actual table reads against the original freeze. The frozen measurement implementation runs all six processing orders. The PARI path is retained by the common command interface. The original holdout used PARI to certify the factors, and replay verifies those archived labels against the regenerated inputs. [Original holdout harness](valuation_fast_holdout.py) · [Measurement and bootstrap functions](tune_study.py) · [Untimed file-open audit](valuation_fast_table.c)

```sh
python3 -B valuation_fast_replay.py check
python3 -B valuation_fast_replay.py measure \
  /private/tmp/tifa104-balanced-service/service \
  /private/tmp/tifa104-tail-merged-v1/service-balanced \
  /private/tmp/tifa104-valuation-fast-noreset/service \
  /private/tmp/tifa104-tune-study/trained/grid/siqs.tuning \
  /private/tmp/tifa104-tune-study/probe \
  /private/tmp/asal-cm-build/pari/lib/libpari.dylib \
  /private/tmp/valuation-replay
```
