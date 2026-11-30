# Scalar dispatch modes

Every mode receives one positive GMP integer. A hit returns a proper divisor and a miss leaves the output unchanged. A mode also accepts the same initialized GMP object for input and output. Small-product modes construct the squarefree product of all primes through 65,535 once during process initialization. It uses **11,760 significant GMP limb bytes** on the recorded host. This figure excludes allocator capacity, loader code, scratch integers and the shared providers. The bare complete-search mode skips that product. The raw-gcd then wide-Brent mode skips loading the complete-search provider when run in a fresh process. The setup and resident-memory clocks of the complete factoring driver include the selected mode's initialization.

| Main mode | Complete driver selection | Order |
|---:|---|---|
| 0 | `res1` on `libdispatch` | Collect small primes with multiplicity one. On a miss run the complete modular schedule, use the saved proper small gcd if available, then use wide Brent. |
| 1 | `res2` on `libdispatch` | Run the complete modular schedule followed by wide Brent. |
| 2 | `resimage` on `libdispatch` | Return a proper small gcd, otherwise try the complete schedule then wide Brent. |
| 3 | `res1` on `libdispatch_raw` | Return a proper small gcd, otherwise use wide Brent. |
| 4 | `res1` on `libdispatch_residual` | Use mode 0's singleton first. For a proper small gcd consisting entirely of repeated primes, strip its maximal power. Return a bounded residual directly or try the modular schedule on the residual with an exact-root certificate. Preserve the small gcd if certification fails. |

The main DSO accepts all five modes through its native ABI. Each companion DSO accepts mode zero via the original driver's selector. All modes share the same Rust source. The builder verifies the SHA-256 of the existing complete scheduler, full and tail wheel libraries, wide Brent, loader source and native arithmetic dependencies. The complete scheduler invokes its direct mode with no internal Brent fallback. The last stage is the original wide library in mode zero, using FLINT's two-attempt 8,192 budget. A separate replay function records the ordered branch decisions. [Source](dispatch.rs) · [Build identity and compiler flags](build.json) · [End-to-end smoke test](driver_check.json)

Build from this directory after preparing the previous study's pinned libraries. The `GMP_LIB` environment variable selects the location of the matching GMP library.

~~~sh
python3 -B build.py
python3 -B driver_check.py
~~~
