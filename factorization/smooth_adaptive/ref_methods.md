# Exact bounded-factor references

The reference entry returns all 168 valuations at primes through 997 and an exact remaining cofactor for each positive integer. It writes the same 32-bit exponent representation as the Rust candidates. The precomputation depends only on the public bound. Jobs own their GMP output, a per-context workspace and its working buffers. The reference source uses the preceding study's kernels with their original table parameters. [Earlier measurements and winning methods](../README.md#multiprecision-inputs-with-a-declared-smoothness-bound) · [Source adaptation and compile command](ref_build.py) · [Pinned source and library hashes](ref_build.json)

| ID | Method | Operation |
|---:|---|---|
| 0 | GMP word blocks | One remainder per packed word of distinct primes, followed by removal of detected prime powers |
| 1 | GMP cube blocks | Packed prime cubes detect valuations zero through two, with full removal on saturation |
| 2 | Square blocks | Limb-weighted scaled residues for packed squares and for larger selected prime powers |
| 3 | Support-carry | Packed powers of active primes, recovering divisibility and the updated quotient from the division carry |
| 4 | FLINT trial | Trial product tree over the first 168 primes |
| 5 | General FLINT | Full factorization, with an optional callback to return every distinct prime and its multiplicity |
| 6 | GMP support tree | Extract minimum valuation layers using the current prime support and a product tree |
| 7 | Plain GMP | Divisibility and complete removal of each detected prime |
| 8 | FLINT trial range | Trial division starting at prime index 0 over 168 primes |
| 9 | Support-remainder | Same active support as method 3, using GMP remainders and exact division |
| 10 | Split square blocks | Same calculation as method 2 at one worker, split into two disjoint sets of square blocks at two |
| 11 | Split support-carry | Same calculation as method 3 at one worker, split into two disjoint sets of odd primes at two |

For the split implementations, each worker processes the original integer in its own workspace. Only the first worker removes powers of two. If the factors removed by the workers are *a* and *b*, their prime supports are disjoint. Hence gcd(*N*/*a*, *N*/*b*) = *N*/(*ab*). This gcd and combining the exponent arrays are part of each extraction. A resident helper is created during context initialization and joined on destruction. The calling thread is one of the two workers. The other reference methods execute their numerical kernels on one thread under either cap. The host's FLINT default was one thread. The archived support-tree workspace is protected by a mutex for concurrent use by independent clients. [Reference implementation](ref_native.c)

The FLINT build is 3.7.0-dev at revision `7ba1360cd9a71a7a3e226c267dd713ab30e1d410`. Both trial APIs are called with a **count of primes**, 168. The 168th prime is 997. When the trial product tree leaves a composite cofactor it returns it as the last entry with exponent one. The trial-range API omits a missed cofactor, so its adapter reconstructs the extracted product and divides the input by it exactly. FLINT may fully factor small machine integers even for a bounded call. In that case the adapter rebuilds the portion above the bound. General FLINT can deliver its complete factorization directly to the end-to-end driver, which runs the common A4 checks. [FLINT factoring API](https://flintlib.org/doc/fmpz_factor/index.html) · [Trial source at the tested revision](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/fmpz_factor/factor_trial.c) · [Trial range source](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/fmpz_factor/factor_trial_range.c)

Each of the twelve extractors was checked at both worker caps against independent Python integer division on 208 fixtures, including 1, the bound, repeated primes, composite residuals, sparse and broad smooth parts, and an exponent of 65,536. There were 4,992 comparisons plus 192 concurrent comparisons in separate contexts. The full-factor callback was checked on four factorizations, including 1 and a two-prime residual, and on visitor-initiated termination. [Executable checks](ref_check.py) · [Coverage](ref_check.json)

On the comparison host, run `python3 -B ref_build.py` followed by `python3 -B ref_check.py`. The builder accepts explicit GMP and FLINT installation prefixes. All compiler, dependency and output hashes in the receipt refer to that host.
