# Where stock SIQS spends time inside complete factorization

Filling the sieve accounted for **52.51% of complete request time** on 64 uniformly drawn 192–204-bit integers. This was 68.04% of time inside the self-initializing quadratic sieve (SIQS). The stock dispatcher invoked SIQS on 29 integers. All 29 SIQS operands were proper cofactors of the original inputs, ranging from 89 to 194 bits with a median of 142 bits. The other 35 requests contribute their full service time to the denominator. [Per-input routes and operand widths](case_routes.tsv) · [Exclusive stage times](internal_budget.tsv)

| Stage | Whole request, K | Whole request, L | Whole request, pooled | Within SIQS, pooled |
|---|---:|---:|---:|---:|
| Sieve fill | 56.23% | 41.25% | 52.51% | 68.04% |
| Sieve scan | 6.87% | 5.56% | 6.54% | 8.48% |
| Candidate values and optional rejection | 5.98% | 4.78% | 5.68% | 7.36% |
| Batch smoothness and relation retention | 5.34% | 6.99% | 5.75% | 7.45% |
| Matrix construction and decomposition | 2.04% | 2.45% | 2.14% | 2.78% |
| Dependency search and decomposition sorting | 2.12% | 1.55% | 1.98% | 2.56% |
| Factor extraction and local cleanup | 0.95% | 1.41% | 1.06% | 1.38% |
| Setup and teardown | 1.13% | 2.43% | 1.45% | 1.88% |
| Other SIQS bookkeeping | 0.05% | 0.06% | 0.05% | 0.07% |
| **Total SIQS** | **80.70%** | **66.48%** | **77.17%** | **100%** |

Sixty-four inputs, including all bypasses, reproduce the previous dispatcher profile's SIQS share of 77.55% to within 0.39 percentage points. Relation collection, including fill, scan, candidate handling, retention and its loop overhead, accounted for 70.53% of complete request time. Halving all time in the observed fill stage while holding other work and algorithm choices fixed would give **1.356×** whole-request speedup. Eliminating that stage's time would give **2.106×**. Halving all collection time would give **1.545×**. These fixed-work projections use the measured share and $1/(1-f+f/r)$ for an $r$-fold stage speedup. [Conditional projections](internal_budget.tsv) · [Prior independent dispatcher profile](../power_dispatch/tifa_profile.md)

## Routes and source boundaries

K sent 15 of 32 inputs to SIQS, with operand widths of 119–194 bits. L sent 14 of 32, with operand widths of 89–167 bits. Each such input made one SIQS call and one collection/solve pass, with a dense dependency search in all 29 passes. The large-prime route ran on 28 passes and the optional candidate precheck was active on 17. The sparse block-Lanczos branch, extra Bernstein decomposition step, SIQS restart and SIQS callback for recursive factoring each had zero observed calls. Among the 35 bypasses, the prior dispatcher trace reached the Montgomery curve schedule on 22, reached Montgomery p−1 without curves on seven, and recorded only trial division among its tracked routes on six. Route visits describe executed code and do not isolate the successful operation inside each native call. [Route tags](case_routes.tsv) · [Audited counts](internal_audit.json)

The isolated build overrides one translation unit, stock TIFA 0.5.2's `lib/algo/src/siqs.c`. At each coarse boundary it charges elapsed monotonic ticks to the current stage and switches stage. Sieve fill covers `fill_sieve`, which can resume a partially consumed chunk, update sieving parameters, switch polynomials and fill a new chunk. Scan covers `scan_sieve`. Candidate handling spans value evaluation and the optional rejection pass. Smoothness includes the native Bernstein batch and retention logic. A separate scope pauses SIQS charging during its recursive dispatcher callback and so permits a nested SIQS invocation to contribute its own exclusive time. There are no per-prime, per-byte or per-candidate clocks. Individual raw rows retain every SIQS operand in hexadecimal. [Clock and event definitions](stages.h) · [Source transformations and upstream hashes](build.py) · [Build manifest](build.json)

## Calibration and reproduction

Each input ran five times in each arm, in paired stock/instrumented order counterbalanced across rotations. Each request used one thread in a fresh process warmed on 3. The production driver, archive and A4 verifier match the previous complete benchmark. The native request clock includes A4 and product verification and excludes process setup and IPC. Stage vectors are selected by the median diagnostic native time of each input before pooling. The 95% paired bootstrap intervals stratify by panel and input width. The quoted intervals describe the diagnostic-to-stock timing ratio. [Frozen plan](design.json) · [Methods](measure.py)

| Panel | Stock mean | Instrumented mean | Instrumented / stock, 95% interval |
|---|---:|---:|---:|
| K | 26.346 ms | 26.437 ms | 1.00346 [0.99488, 1.00685] |
| L | 8.756 ms | 8.734 ms | 0.99747 [0.99324, 1.00080] |
| Pooled | 17.551 ms | 17.585 ms | 1.00196 [0.99564, 1.00536] |

All 640 output vectors matched independent labels. The common verifier performed 3,520 final A4 checks. The factorizer needed zero PARI fallbacks. All five diagnostic runs on each input agreed on phase event counts, branch tags and exact SIQS operands. [Calibration](calibration.tsv) · [K raw measurements](k_internal_calls.tsv.gz) · [L raw measurements](l_internal_calls.tsv.gz)

On the study host, the build uses the scalar archive and common driver paths recorded in the preceding [stock TIFA build receipt](../power_dispatch/tifa_build.json). From this directory, the following commands reproduce the binary, pin the input and method hashes, and run the paired experiment.

```sh
python3 -B build.py
python3 -B measure.py design
python3 -B measure.py run
```

`python3 -B measure.py analyze` recalculates the stage table, calibration and route audit from the two saved measurement files with the pinned dependencies present.
