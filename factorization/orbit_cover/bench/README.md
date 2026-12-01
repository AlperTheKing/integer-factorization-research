# Direct square search in paired residue classes

On two fresh 40-bit panels a scalar Rust search recovered both factors on every input using one representative from each pair of residue classes. With modulus 630 it took **1.662 and 1.807 µs** including two A4 checks. The 512-entry learned Hart control took **1.396 and 1.433 µs**, allowing the same checked Edwards/FLINT fallback for its misses. The guaranteed classifier also finished behind the learned control at 32 bits. These experiments use inputs constructed from two distinct primes of known equal width. Each of the four panels has 64 inputs per width. All 12,288 timed pairs matched their labels across four passes. [Initial protocol](protocol.md) · [Even-modulus protocol](extension.md) · [All means](summary.tsv)

## Factor extraction with an involution and a congruence

Write N = P Q. If j is a unit modulo m, the factors belong to the paired classes j and N/j modulo m. Choose A>0 and a signed C with C N ≡ A j² mod m. The sum S = A P + C Q lies in a fixed progression mod m² throughout the class P ≡ j mod m. Indeed if P' ≡ P mod m its change in A P + CN/P is (P'−P)(APP'−CN)/(PP'), divisible by m² in the ring of residues. Compute this progression's origin from a lifted inverse of j and N, without the factors.

For each unordered pair of classes use the smaller numerical representative. Its unknown factor may be the larger one, so search the full allowed range of a factor. In a fixed-point class searching the smaller factor suffices. For the matched all-class arm each residue only covers the smaller-factor range. The public width gives the integer endpoints. Bounds on S follow from both endpoints and the possible stationary minimum at P = √(CN/A) when C>0. Minima and maxima for the true product use integer bounds. Public size-bin midpoints are used only to pick A,C. Both orientations can give another valid split before their nominal class is reached.

For every candidate S the integer (S²−4ACN)/m² has to be square, since m divides A P−C Q. With ordinary spacing and the first admissible S₀ this integer is d₀+2S₀t+m²t², where S = S₀+m²t. It is affine modulo every divisor of m. Two 64-position masks discard candidates inconsistent with quadratic residues mod 64 or mod 315. The program checks a reconstructed integer square exactly, then extracts a proper gcd using S±m√d. Tiny validation inputs can share a factor with A or C, which the square-hit extraction also checks. The candidate tables and order use public data only. [Original Rust search](progression.rs) · [Projected lattice and prior art](../../ratio_cover/projection.md)

## Primary comparison

The following are the two panel means of the per-input median timings. Total times include extraction, reconstruction and the two A4 calls. All four projected searches split all 256 inputs with their own candidate progressions.

| 40-bit arm | Mean classes | Mean raw candidates | Mean square tests | Total µs |
|---|---:|---:|---:|---:|
| Ordered, unfiltered | 58.20 / 57.95 | 253.45 / 339.63 | 253.45 / 339.63 | 2.889 / 3.006 |
| Paired, unfiltered | 33.50 / 29.88 | 405.16 / 470.94 | 405.16 / 470.94 | 2.643 / 2.579 |
| Ordered, masked | 58.20 / 57.95 | 253.45 / 339.63 | 25.48 / 34.48 | 2.658 / 2.756 |
| Paired, masked | 33.50 / 29.88 | 405.16 / 470.94 | 37.28 / 39.92 | 2.271 / 2.199 |
| Trained Hart, complete | — | 95.75 / 87.45 | 95.75 / 87.45 | 1.527 / 1.441 |
| Direct Edwards, complete | — | — | — | 2.958 / 3.044 |
| FLINT word factorization | — | — | — | 8.218 / 8.915 |

At 32 bits the paired masked search took 1.955 / 2.010 µs, against 1.252 / 1.212 µs for trained Hart. The primary solver spent median 9.85 ms building its 994,560-byte reusable tables. The control initialized 98,544 bytes in median 0.085 ms, independently of the earlier offline cost of training its fixed menus. These are live allocation payloads and object sizes, excluding allocator overhead, temporary buffers and native libraries. Each reported warm per-input cost excludes the shared setup. [Setup measurements](setup.tsv) · [Training corpus and controls](../../ratio_cover/oracle/prime-training.md)

## Testing an extra binary residue condition

For even m and j odd, choose coefficients in the finer determinant-2m lattice C N ≡ A j(j+m) mod 2m. If P = j+mt, the change from Aj+CN/j to AP+CN/P equals mt[Aj²−CN+Ajmt]/(jP). The numerator is a multiple of 2m² by the congruence and t(t−1) being even; the denominator is odd and a unit mod m. Thus a single residue modulo 2m² suffices for the entire class. Twice every coefficient pair from the ordinary construction meets the refined constraint. The discriminant still divides by m². With spacing b m² its quotient is d₀+2bS₀t+b²m²t², where b is 1 or 2. Both controls use the identical mod-64 and mod-315 tests applied to the divided integer.

The implementation precomputes class plans for each public residue and size bin and reuses reciprocal values to compute endpoint quotients exactly. The m=315 cached arm matched the original m=315 paired arm's factor, number of classes, candidates and individual square tests on all 960 independent small cases from 20 through 40 bits. For each case the m=630 ordinary and parity implementations also matched their own unfiltered direct enumerations in first factor, index and class count. [Cached Rust kernel](extension.rs) · [Comparison driver](extended_study.rs)

| Fresh 40-bit arm | Mean raw candidates | Mean square tests | Extraction µs | Total µs | Setup ms, median | Live table bytes |
|---|---:|---:|---:|---:|---:|---:|
| m=315, ordinary | 378.05 / 476.84 | 33.72 / 44.11 | 0.556 / 0.717 | 1.732 / 1.939 | 13.15 | 3,620,240 |
| m=630, ordinary | 115.08 / 140.95 | 19.03 / 20.69 | 0.483 / 0.589 | 1.662 / 1.807 | 20.06 | 3,741,200 |
| m=630, extra parity | 76.56 / 99.50 | 22.25 / 27.13 | 0.516 / 0.611 | 1.692 / 1.830 | 59.12 | 6,655,760 |
| Trained Hart, complete | 94.42 / 89.59 | 94.42 / 89.59 | 0.248 / 0.218 | 1.396 / 1.433 | 0.085 | 98,544 |
| Direct Edwards, complete | — | — | 1.712 / 1.877 | 2.861 / 3.094 | — | — |

On these data the added parity rule shortened the raw scan but sent more candidates through to integer square root after modular filtering. The exact width proof by itself supplies no wall-time improvement. [Setup, columns in the first three table rows' order: nanoseconds then bytes](extra_setup.tsv)

## Independent-input throughput and reproduction

For the 128 fresh 40-bit inputs in the extension panels, median elapsed time over nine rotated passes with one and two persistent worker processes respectively was 0.287 / 0.145 ms for ordinary m=630, 0.261 / 0.139 ms with the extra parity, 0.193 / 0.109 ms for trained Hart, and 0.421 / 0.222 ms for Edwards. The measurements include request transport, A4 verification, and receipt of a factor-pair checksum. Workers have separate address spaces and tables. The strongest reference also completed the two-worker batch faster. [All batch wall times](workers.tsv) · [Worker driver](workers.py)

Run in this directory on the documented 64-bit macOS host. All new extraction kernels used generic scalar Rust with both autovectorizers disabled. A4, FLINT and Edwards use the same compiled implementations as the preceding studies. Build-time dependency locations may be configured through the environment. [Native build dependencies and versions](../../divisor_moments/octahedral/wide/README.md)

```sh
sh build.sh
/tmp/paired-progression-bench check
/tmp/paired-progression-bench extra_check
/tmp/paired-progression-bench setup
/tmp/paired-progression-bench extra_setup
/tmp/paired-progression-bench measure primary.tsv
/tmp/paired-progression-bench extra_measure extra_one.tsv
python3 summarize.py | diff - summary.tsv
python3 workers.py /tmp/paired-progression-bench
```
