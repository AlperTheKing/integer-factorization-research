# Exact relation census for the classical small MPQS

The native scalar implementation evaluated 70,551 candidate positions on the fixed panel of 132 balanced semiprimes at 72–104 bits. Of these candidates, 14,328 were smooth and 56,215 had an eligible residual. Its hash tables and decomposition rules retained 68,642 relations. Independently factoring all 34,006,528 polynomial values over their actual factor bases found 14,732 smooth relations and 319,111 eligible residuals. Thus the native score already selected 97.26% of the smooth positions. The extra pool consists mainly of partial relations. [Panel](../results/adic104-bench-inputs.tsv) · [Per-input counts](../results/adic104-oracle.tsv)

Each equal-budget policy below chooses exactly as many positions per polynomial as the classical kernel evaluated. Higher scores win, with ties resolved in increasing sieve index. The table counts complete polynomials through the first dependency that yielded a verified nontrivial divisor on each input, summed over all 132 inputs. The last two columns give the baseline polynomial count divided by each method's count on each of the two 66-input panels. [Counts by policy and seed](../results/adic104-oracle-summary.tsv)

| Offline selection | Smooth positions over full trace | Polynomials to first divisor | Seed 105211 | Seed 105223 |
|---|---:|---:|---:|---:|
| Classical survivors | 14,328 | 8,258 | 1.000 | 1.000 |
| Native capped odd lifts through 31 and dyadic through 1024 | 14,642 | 7,346 | 1.122 | 1.126 |
| All odd powers and exact dyadic valuation | 14,725 | 7,088 | 1.164 | 1.166 |
| Rank by the exact remaining cofactor | 14,730 | 6,841 | 1.200 | 1.215 |
| Admit every eligible position, removing the quota | 14,732 | 5,490 | 1.513 | 1.496 |

Of the 404 smooth positions that the native scorer missed, the capped odd-plus-dyadic ranking recovered 329 while displacing 15 previously selected smooth positions. With all powers, the corresponding counts were 398 recovered and one displaced. Even exact cofactor order left two smooth positions outside the per-polynomial quotas.

The capped native correction brought forward the verified factor on 129 inputs, tied on two and delayed it on one. Ranking by exact cofactor requires performing the divisions whose expense the sieve aims to avoid. The exhaustive row admitted 333,843 positions, versus 70,551 native candidates across the same complete traces. Its polynomial index isolates the opportunity in this polynomial order and one-cofactor relation family. Each ranking here operates offline. [Native wall and CPU measurements](../results/adic104-bench-summary.tsv)

## Integer checks and stopping condition

The observer records the scalar kernel's original sieve bytes before evaluation, the actual survivor indices afterward, and every accepted candidate with its native residual. For each polynomial, the independent enumerator computes `C = (B² − kN)/A` exactly and checks the native low word. It enumerates every root of `Ax² + 2Bx + C` modulo each base prime, then repeatedly divides the absolute polynomial values on those progressions. This treats the multiplier primes, the entire A pool, the ordinary base and the factor 2 independently of native root data. The eligibility rule is residual 1 or a residual strictly between the native maximum base prime and 1,048,576. The pinned code treats each such residual as one label, even if it is composite. Every one of the 68,642 retained residuals agreed. [Enumerator](oracle.c) · [Native hooks](oracle_build.py)

For each eligible row, the replay reconstructs the signed integer `y² − kN = A Q(x)`, with `y = |Ax + B|`. It pairs identical residual labels, eliminates signed parity vectors and tracks their provenance. For every dependent row before stopping, it multiplies the original signed relations, verifies an integer square and a square congruence, then tests the gcd. The same-residual pairs against its first occurrence span the space of even subsets of that label. For units modulo a product of two distinct odd primes, differing local square-root signs give a homomorphism on the space of dependencies. Testing a basis detects its first nonzero value. [Exact reconstruction](oracle_replay.py)

The separate checker keeps a distinct column for each residual and inserts repeated left sides as ordinary rows. It computes the difference between the two CRT square-root signs from certified prime labels and tests the augmented rank. These labels are used only for retrospective verification. It reproduced all 132 stopping indices while retaining all 7,121 duplicate left sides. All 333,843 left sides were units, and each input used one native attempt, one multiplier and one factor base. Direct trial division at 71,864 predetermined positions, eight per polynomial, agreed with the exact enumerator. [Independent verifier](oracle_check.py) · [Per-input certificate](../results/adic104-oracle-check.tsv)

A fixed-input stopping index applies to this multiplier, factor base, ordered polynomial sequence and opaque residual rule. Pairing distinct residuals through their prime factorizations, extending the cofactor bound, changing the polynomial schedule or exploiting another relation mechanism can change that index.

## Reproduce

Run from the repository root using the clean pinned YAFU checkout and a GMP installation with headers. Both native variants build as single-thread scalar code. The large replay stream is regenerated locally. Its SHA-256 on the frozen panel is `55edfc3371cbcffb4f9fb7e5ad09d5123585e522c90364966587cb081516d39f`.

```sh
python3 factorization/adic104/oracle_build.py "$YAFU_SRC" "$ORACLE_BUILD" "$GMP_PREFIX"
"$ORACLE_BUILD/oracle" < factorization/results/adic104-bench-inputs.tsv > "$ORACLE_BUILD/relations.txt"
python3 factorization/adic104/oracle_replay.py "$ORACLE_BUILD/relations.txt" "$ORACLE_BUILD/ledger.tsv"
python3 factorization/adic104/oracle_report.py "$ORACLE_BUILD/ledger.tsv" "$ORACLE_BUILD/summary.tsv"
python3 factorization/adic104/oracle_check.py "$ORACLE_BUILD/relations.txt" \
  factorization/results/adic104-bench-inputs.tsv factorization/results/adic104-bench-raw.tsv \
  "$ORACLE_BUILD/ledger.tsv" "$ORACLE_BUILD/certificate.tsv"
```
