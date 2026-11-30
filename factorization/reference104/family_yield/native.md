# Varying the number of prime factors of the SIQS leading coefficient

These providers factor generated balanced 198–206-bit semiprimes. The leading coefficient A is a product of q distinct odd primes from the SIQS factor base. The native choice is q=9. The fixed arms use 6, 7, 8 or 10. Their respective Gray-code orbits have 32, 64, 128 or 512 polynomials per completed family. The q9 release is a byte-for-byte copy of the previous deferred-provenance solver. Every arm uses the same library for the Rust expansion of relation dependencies and the same A4 v2 implementation to check the two returned factors. [Release provenance](native-build.json) · [Generation script](family_build.py)

The parameter substitution happens before generating a family, allocating the q−1 root-correction arrays, certifying the sieve-score bounds and starting the workers. The guard covers the 198–206-bit part of the upstream q9 band. The unchanged chooser targets T=⌊√(2kN)/(dM)⌋, with the same positive multiplier k, polynomial divisor d, factor base, half-interval M, and large-prime bound for each fixed input. The native staged adaptive random search selects q−1 distinct eligible primes near T^(1/q) and fits the final prime from the eligible factor base. Its hard coefficient envelope is T/2 ≤ A ≤ 2T for every tested q. The family history records accepted tuples. The scalar kernel and the caller-plus-one-worker scheduler use the native construction and Gray-code updates at the new q. [Chooser source](https://github.com/danaj/msiqs/blob/9aae19efead320e4848464997c29c5fea3baaef4/siqs_choose_inc.c) · [Diagnostic assertions](native_family.h)

For each selected tuple, ordinary distinct prime factorization determines A uniquely. Each odd prime has two distinct square roots of kN. CRT gives 2^q simultaneous sign assignments before identifying B with −B. The resulting 2^(q−1) classes permit a unique representative min(B mod A, −B mod A). The audit checked that every visited index and canonical root class was unique within that family and independently verified B² ≡ kN (mod A). It verified the full integer identity B²−kN=dAC and evaluated both sieve roots at every chosen prime and at 17 evenly spaced factor-base indices on every executed polynomial. For d=2 it also verified parity and the required divisibility of C by four. [Arithmetic capture](native_family.h) · [Independent integer checks](native_check.py)

On three independently generated, PARI-proved 198-, 202- and 206-bit fixtures, all 30 release calls and 30 diagnostic calls returned the exact two factors, with A4 status 2 for both. The five arms at the two worker counts executed 684,799 polynomials in 8,076 families in the diagnostic runs. No chooser miss, duplicate A within a job, repeated canonical root within a family or geometry-integrity violation occurred. The widest relative deviation from the original target was 3.078%, at q10. The upstream search is bounded. Its recovery-band table ends at 64 bits; an exhausted search at this width can fail to split the input. The GMP interface and common verifier expose such failures. [Exact family tuples](native-families.json.gz) · [Per-job counters and factor pairs](native-check.tsv) · [Fixtures](../early_square/native-fixtures.tsv)

| q | Families sieved | Polynomials | Accepted distinct raws | LP-free rows | LP-free rows / million positions |
|---:|---:|---:|---:|---:|---:|
| 6 | 2,065 | 66,013 | 66,215 | 15,919 | 3.81 |
| 7 | 1,026 | 65,539 | 65,530 | 15,923 | 3.84 |
| 8 | 525 | 67,068 | 66,096 | 15,930 | 3.76 |
| 9 | 270 | 68,653 | 65,582 | 15,919 | 3.67 |
| 10 | 145 | 73,398 | 65,821 | 15,943 | 3.44 |

The table pools counts from those three single-worker diagnostic solves. Each executed polynomial contributes 2M positions. Raw counts include the distinct smooth and single-large-prime relations that reached the collector. LP-free rows include smooth inputs and combinations with matching large primes. Smaller q increases the number of independent A selections and root initializations. At two workers, executed positions include speculative polynomials completed around the first successful split; the collector's accepted rows reflect its stopping point. The independent timing panel determines whether saved sieve positions compensate for additional family setup. [Both worker budgets](native-check.tsv)

On the comparison host, run the following commands from this directory. The strict worker-budget GMP ABI and common runner match the earlier complete-factorization study.

```sh
python3 -B family_build.py
python3 -B native_check.py
```

The mounts live at `/private/tmp/qs-family-yield/q6` through `q10`. Set `PAIRPROOF_REFERENCES` to the chosen directory before running the common driver with `retained1` or `retained2`. The optional `--chooser` and `--object` arguments build a separate experimental chooser with the same kernel and diagnostic interface. Each `native_probe CAP A4_DYLIB` takes hex moduli on stdin and reports acquired factors, individual family and polynomial records, and per-job work counters.
