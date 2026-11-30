# Fixed 192-bit single-worker route

The Rust provider takes a GMP modulus and a total thread cap. At exactly 192 bits with cap one, it evaluates the original signed logarithmic multiplier selector. A positive prediction selects the ordinary serial msiqs provider. A negative prediction selects the complete balanced TIFA m3 provider. At 132–191 bits, and at every width with cap two, it goes straight to balanced TIFA m3 with the specified cap. The rule was fixed using the earlier panel before generating the fresh route comparison. [Rust implementation](route.rs) · [Prospective protocol](route_protocol.md) · [Provider build](route_build.py)

| Modulus and cap | Sign work | Provider |
|---|---|---|
| 192 bits, one worker, positive score | Native signed selector | msiqs, API 1 |
| 192 bits, one worker, negative score | Native signed selector | Balanced m3, cap 1 |
| 132–191 bits, one worker | None | Balanced m3, cap 1 |
| 132–192 bits, two workers | None | Balanced m3, cap 2 |

The scorer is a release-only, separate 316,880-byte library compiled from the widened m3 source. It receives the same GMP modulus directly. It uses TIFA's factory settings at 192 bits, evaluates both native Knuth–Schroeppel scores with the frozen geometric threshold and returns the signed multiplier. On the 22 original 192-bit inputs its exact signed multiplier agreed with all stored values, including 12 positive and 10 negative outcomes. Keeping the independent m3 and msiqs release binaries byte-identical means a negative 192-bit one-worker request evaluates the choice once in the route and again if m3 enters SIQS. That work is included in request timing. [Original inputs](inputs.tsv) · [Multiplier rule](../dyadic_family/signed_native_pick.h)

Dependencies are loaded when the outer runner opens the route provider. The outer Rust library is 441,888 bytes on disk. Some native routines from the active TIFA provider also reside in the selector image. File sizes describe the build artifacts; resident memory is measured by the external benchmark. Provider objects receive the GMP integer and the selected thread cap. The common outer runner checks the exact product and performs A4 verification of both factors before stopping its timers. A zero selector result or a failed provider propagates to the common runner. [Full-width verification](runner.md)

~~~sh
python3 -B route_build.py --check
export PAIRPROOF_REFERENCES=/private/tmp/qs-widersign-route
/private/tmp/qs-widersign-runner/runner retained1 < moduli.hex
/private/tmp/qs-widersign-runner/runner retained2 < moduli.hex
~~~

The build defaults to the measured balanced m3 under `/private/tmp/qs-widersign/balanced/m3`, msiqs under `/private/tmp/parallel-ref-01`, and the release score library next to the generated route provider. `WIDE_ROUTE_M3`, `WIDE_ROUTE_MSIQS` and `WIDE_ROUTE_SELECTOR` can each override the corresponding library path. The provider ABI is `int parallel_factor(mpz_srcptr,mpz_ptr,mpz_ptr,unsigned)`; a score override exports `int wide_route_sign(mpz_srcptr)`. The validation fixture records the exact modulus, cap and call order, forces each sign and error return, and runs 132-bit and 192-bit products through the release providers and common A4 verification. [Build hashes](route-build.json) · [Interception results](route-check.json)
