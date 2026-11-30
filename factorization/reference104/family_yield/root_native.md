# Resident scalar root tables in the native SIQS family builder

The experimental provider replaces the ordinary-prime portion of the first polynomial's root and Gray-correction initialization. The portable Rust kernel calculates the same tables from the selected factor-base indices and the folded CRT coefficients γ already produced by SIQS. C captures the actual parity adjustment δ when constructing the initial B. It calculates C using GMP before handing the family to Rust. The native routines still supply the root at 2, the linear root at every selected odd prime, and the singular-prime Gray corrections. The unchanged deferred solver handles relation collection, elimination and factor recovery. [Derivation](root_math.md) · [Portable Rust kernel](root_table.rs) · [Integration](root_native.h)

Each polynomial generator owns its state. Its first eligible family materializes a contiguous array of modular square roots from the native factor-base records. Rust copies both immutable input arrays into its owned state, and the C temporary is freed. A coordinator that only assigns work allocates no Rust state. In a two-worker run the two generators maintain separate bounded caches. Native polynomial cleanup destroys each state after the worker finishes. A skipped scope, failed state creation or unsuccessful fill uses the original GMP initializer. Every fallback recomputes all ordinary outputs and calls both native special-prime routines. [Build-time source attachment](root_build.py)

The primary capacity is 64 inverse columns per generator. At 6,293 factor-base primes these hold at most 1,611,008 bytes per generator; there are additional arrays for moduli, offsets, selected-index lookups and accumulators. The build command also supports a separate 16-column configuration. Release builds expose just the ordinary solver ABI. The independent diagnostic executable uses a second complete table during each family initialization. It compares both root vectors and every Gray-correction vector against the pinned GMP code. The unused correction for prime 2 is canonicalized to zero on both sides. The native Gray update starts with the first odd prime. The diagnostic-only fault mode discards the first successful fill per generator, poisons the output, then takes the native fallback. [Paired checks and cache replay](root_check.py)

The following commands use the previously built fixed-q providers, Rust kernel and A4 driver on the comparison host.

```sh
python3 -B root_build.py
python3 -B root_check.py
```

At the default capacity the four GMP providers are mounted at `/private/tmp/qs-family-roots/q6` through `q9`. The shared library dependencies resolve relative to each provider. An optional 16-column build uses `python3 -B root_build.py --columns 16` and the directory `/private/tmp/qs-family-roots/c16`.

## Native differential results

Both builds passed 26 release and 30 diagnostic factorization requests each. All 112 requests returned the complete expected pair and A4 status 2 on each factor. Three historical fixtures exercise 198, 202 and 206 bits with d=2. The native multiplier chose d=1 on 6 of 48 products in the separate historical pool. The first such product is 202 bits and both worker budgets ran it through the q7 release and the full differential diagnostic. Serial runs on the three fixed-q fixtures reproduced the original sequence of A values and exact polynomial, candidate, smooth, single-large-prime and LP-free row counts. [64-column results](root_check.tsv) · [16-column results](root_check-c16.tsv)

| Cache columns | Initialized families | Full tables compared | Compared 32-bit words | Forced native fallbacks | Unexpected fallbacks |
|---:|---:|---:|---:|---:|---:|
| 64 | 9,677 | 9,671 | 405,551,172 | 6 | 0 |
| 16 | 9,676 | 9,670 | 405,518,433 | 6 | 0 |

Every compared word agreed, including native special-prime cells after their update. The totals include the canonicalized padding word at prime 2 in each correction vector. The slightly different family count comes from concurrent stop scheduling. An independent LRU replay matched every observed per-family hit and miss count. On the ordinary three-fixture d=2 checks, pooled across both worker counts, 64 columns gave q6/q7/q8/q9 hit rates of 46.7%, 44.8%, 45.2% and 42.1%. At 16 columns the corresponding rates were 9.8%, 10.1%, 10.9% and 8.5%. [64-column family ledger](root_check_families.tsv.gz) · [16-column family ledger](root_check_families-c16.tsv.gz)
