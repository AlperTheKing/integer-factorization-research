# Cost of finding a dependency on an identical relation stream

Supplying the productive dependency in advance reduced the mean of the five per-input median times from **551.52 ms to 543.64 ms** relative to deferred BIDS. The measured difference was 7.88 ms, or 1.43% of deferred elapsed time. Eager BIDS took 565.87 ms. All three used a single worker and reached the same original full relation on each input. This measures the cost removable by this particular shortcut, with the same collection and stopping position. [Fixed experiment](oracle_protocol.md) · [Elapsed, CPU, backend and A4 observations](oracle_summary.tsv)

| Bits | Original rows collected | Productive support size | Earlier trivial dependencies | Eager, ms | Deferred, ms | Supplied support, ms | Deferred / supplied |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 198 | 4,520 | 2,025 | 1 | 336.88 | 330.03 | 327.00 | 1.0093 |
| 202 | 5,280 | 2,330 | 1 | 446.45 | 440.76 | 432.74 | 1.0185 |
| 204 | 5,682 | 2,593 | 0 | 466.13 | 458.55 | 450.20 | 1.0186 |
| 206 | 6,119 | 2,774 | 2 | 596.27 | 581.53 | 573.67 | 1.0137 |
| 212 | 7,641 | 3,503 | 1 | 983.62 | 946.71 | 934.58 | 1.0130 |
| Mean over five | | | | 565.87 | 551.52 | 543.64 | **1.0145** |

The diagnostic knows the modulus, original row IDs and their final arrival index. It retains the ordinary positive multiplier, polynomial order, BIDS budget, collection and full relation storage. It skips incremental parity elimination and the earlier trivial dependency tests. At the prescribed row it rebuilds both sides of the square from the observed GMP numerators and original base exponents. Native parity, gcd and partition checks must yield a proper divisor. The complete driver then checks the exact product of two distinct factors and calls real A4 v2 twice at the 2⁻¹²⁸ target. The support table contains no factor or precomputed square root. The mount rejects unlisted inputs and worker counts other than one. [Oracle adapter](oracle_native.h) · [Table construction](oracle_build.py)

In separate QA builds, the eager, deferred and supplied-support runs wrote their complete sequential full relation tapes. The 29,242 original rows contain 832,242 factor-base row/exponent entries. All 7,658,454 bytes matched across methods, including every GMP numerator, original ID and ordered factor vector. Each native classification before the final dependency was trivial. The productive dependency was nontrivial in each build, with exactly the prescribed terminal ID and support size. The peak process memory in the uninstrumented runs was 22.61 MiB for eager BIDS, 22.67 MiB for deferred BIDS and 15.53 MiB for the supplied support. The latter retains the allocation calls while leaving much of the elimination workspace untouched. [Stream hashes and classifications](oracle_check.json) · [Block receipts](oracle_blocks.tsv)

All 45 timed calls returned the two PARI-proved factors with 90 successful A4 status-2 decisions. A preflight assertion initially compared integer output counts to a string and stopped after one preliminary block. After correcting that check, the program froze new pins and restarted all three rotations; the preliminary block is excluded. The five fixed QA fixtures each represent a different width. A method that changes polynomial order, finds an earlier productive dependency, or accelerates relation collection can achieve a different ratio. [Raw 45 requests](oracle_calls.tsv) · [Release and input hashes](oracle_pins.json)

To reproduce, run `python3 oracle_build.py`, `python3 oracle_check.py`, then `python3 oracle_measure.py` in this directory after preparing the original early-square releases and archived dependency supports. The checker compares the three full tapes byte-for-byte, independently parses their row framing, verifies the final factorizations and checks failure on unsupported inputs. [Validation program](oracle_check.py)
