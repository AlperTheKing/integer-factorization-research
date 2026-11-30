# One-chunk scalar SIQS sieve

On the 132 development inputs, the complete TIFA service averaged **249.118 µs** per factorization with its stock sieve and **243.365 µs** with the Rust fill kernel, a **1.02364×** development speedup (paired interval 1.01794–1.02929). The candidate had a lower median on 100 of 132 inputs. Both services returned both certified primes in all eight rounds, with zero fallbacks. The experiment used one thread and disabled the compiler's loop and SLP vectorizers. These results cover the fill-only change on the development panel. [Raw cases](fill-dev-cases.tsv) · [Process runs and executable digests](fill-dev-runs.tsv) · [Paired protocol](bench_protocol.md)

| Bits | Inputs | Stock, µs | Rust fill, µs | Stock / Rust fill | Paired interval |
|---|---:|---:|---:|---:|---:|
| 72–104 | 132 | 249.118 | 243.365 | 1.02364 | 1.01794–1.02929 |
| 96–104 | 36 | 474.243 | 464.714 | 1.02051 | 1.01076–1.03010 |
| 100–104 | 20 | 541.380 | 526.558 | 1.02815 | 1.01911–1.03725 |

## Why the candidates agree

The replacement applies when the entire half interval occupies one chunk, there are no sieve buckets and the factor base contains at most 256 primes. The C adapter leaves all other fills with the original implementation. A table after `siqs_sieve_t` holds one 32-bit count per prime, up to 1,024 bytes. The native allocation includes this tail for small bases. Eligible contexts populate it once from the half-width and factor base, which stay fixed for that context. The first included prime and the primes dividing polynomial coefficient `a` may change with each polynomial. The Rust inner loop reads their current values each time. [Rust kernel](fill.rs) · [Pinned adapter and build](fill_build.py)

For a prime \(p\), let \(w\) be the half-width, \(m=\lfloor w/p\rfloor\), and \(0\le r<p\) its initial root. Every \(r+jp\) with \(0\le j<m\) lies inside the sieve. The position \(r+mp\) contributes if it is less than \(w\), and all later positions exceed the last valid index. The kernel handles the first \(m\) contributions in groups of four and a two- or one-hit tail. It maps an out-of-range final hit to the first allocated slack byte. Upstream `alloc_byte_array` initializes the whole allocation, including the slack; the scanner reads only bytes below \(w\). The two roots each subtract the byte weight modulo 256, including when they coincide.

The C sieve stores both starting polynomial roots and temporary roots relative to the next chunk. `fill_sieve` returns before refilling a partially scanned chunk. When the single positive chunk finishes, `update_sieve_params` calls `reset_poly_sols` and constructs both negative roots directly from the polynomial as \(p-1-r\). When the single negative chunk finishes, `switch_polynomial` updates the polynomial and copies its roots into the temporary arrays. `scan_sieve_positive` and `scan_sieve_negative` inspect score bytes and positions. Thus the next fill never consumes a previous chunk's terminal root in this one-chunk path. Skipping those stores preserves the next state needed for scanning and filling. See `lib/utils/src/siqs_sieve.c` and `lib/utils/src/array.c` in the pinned release. [TIFA source and archive hash](../hasse104/tifa.md)

## Verification and reproduction

The isolated kernel tests compare every valid byte with both the actual upstream `sieve_primes` function and an independent arithmetic-progression loop. They cover all 57,572 ordered root-pair and width combinations for the smallest nine primes and widths 1–37, overlapping roots, arbitrary initial scores, excluded prime runs, 250 randomized cases and a 256-prime 65,536-byte case. A separate diagnostic build replayed the unmodified C kernel with copied roots during the development factorizations. It reproduced all **121,111,080 score bytes in 9,630 chunks**. [Tests](fill_tests.rs) · [Certified moduli and labels](../reference104/replication-inputs.tsv)

From the project root, set `STOCK` to a completed pinned scalar TIFA build and use previously unused output directories. `FILL` includes a normal service and the isolated tests. `CHECK` includes the live comparison instrumentation.

```sh
PANEL=factorization/reference104/replication-inputs.tsv
python3 -B factorization/tifa104/fill_build.py "$STOCK" "$FILL" "$GMP" "$FLINT" "$MPFR" --test
python3 -B factorization/tifa104/fill_build.py "$STOCK" "$CHECK" "$GMP" "$FLINT" "$MPFR" --check-live "$PANEL"
python3 -B factorization/tifa104/bench.py time "$STOCK/tifa-service" "$FILL/service" "$PANEL" /tmp/tifa-fill-dev
python3 -B factorization/tifa104/bench.py summarize /tmp/tifa-fill-dev-cases.tsv
```
