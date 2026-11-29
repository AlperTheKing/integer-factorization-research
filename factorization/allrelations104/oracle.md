# Two-large-prime dependencies across complete sieve intervals

On 66 public balanced semiprimes from 72 through 104 bits, allowing two primes below $2^{20}$ in each residual gave a nontrivial factor on an earlier polynomial on every input. On two separately evaluated seeds the summed polynomial counts dropped from 1,375 to 795 and from 1,346 to 806. Finding those first dependencies involved about three times as many admitted rows. These counts describe an exact offline search on an unchanged classical MPQS trajectory. A live factorizer must pay to locate, decompose and match its additional relations. [Primary per-input factors and stops](../results/allrelations104-oracle.tsv) · [Second public seed](../results/allrelations104-oracle-replication.tsv)

| 33 inputs per seed | Entire interval positions visited by the oracle | First productive polynomial, one / two primes | Positions through first factor, one / two | Rows admitted through first factor, one / two |
|---|---:|---:|---:|---:|
| 105211, IDs 0–32 | 8,301,056 | 1,375 / 795 | 5,109,618 / 2,936,146 | 47,102 / 143,793 |
| 105223, IDs 0–32 | 8,275,712 | 1,346 / 806 | 5,149,254 / 3,059,321 | 48,331 / 146,351 |

The first seed contains 339,420 rows with two distinct large primes and 45 with a repeated large prime. No such row appeared among its 16,641 original native-selected positions. On the second seed there are 338,087 distinct-prime pairs and 59 repeated-prime rows. Five second-seed residuals below the previous opaque bound were themselves products of two primes. Treating each as an opaque label reproduces the historical productive polynomial on every input of both seeds. [Previous opaque-label replay](../results/adic104-oracle.tsv) · [Native geometry and selection checks](trace.md)

## Policies and chronology

For each physical index $i$ the collector computes the signed quadratic $Q(i-\mathrm{disp})$ with signed 128-bit arithmetic. It enumerates roots of the quadratic modulo every listed base prime, divides out the full valuation on each progression, and visits every residual. A residual too large to be a product of two allowed primes can be discarded by its magnitude. Exact word factorization classifies the remainder, with each accepted prime independently checked against an Eratosthenes table below $2^{20}$. The two prime bounds are individual and strict. The product bound is $(2^{20}-1)^2$. Historical R and K records, where supplied, are consistency checks on the recomputed geometry. [All-position collector](oracle.c)

- `one` accepts smooth values and a single prime; `two` also accepts two primes, including equal primes.
- `opaque` admits a smooth value or any raw residual above the ordinary factor-base maximum and below $2^{20}$, and pairs only identical nonunit labels.
- `anchor4` and `anchor16` admit all true single-prime and full relations, plus two-prime edges with at least one of the first four or sixteen split primes above the largest listed base, multiplier or A-pool prime. The anchors do not divide $kN$.
- `retained_anchor4` and `retained_anchor16` admit the actual native-retained rows plus every anchored singleton or pair, including squares. The replay checks that each native-retained row on the primary panel was full or had one prime left. `native_two` applies the two-prime rule only to actual native-selected indices. These three policies require the primary native sidecar.

| Primary policy | First productive polynomial, summed | Positions through factor | Rows admitted through factor |
|---|---:|---:|---:|
| Actual native-selected indices, up to two primes | 2,077 | 7,627,818 | 15,174 |
| Native retained plus anchor4 | 2,004 | 7,374,076 | 16,652 |
| Native retained plus anchor16 | 1,843 | 6,814,210 | 21,146 |
| All singles plus anchor4 | 1,354 | 5,027,707 | 47,781 |
| All singles plus anchor16 | 1,277 | 4,778,776 | 48,909 |
| All smooth/single-prime positions | 1,375 | 5,109,618 | 47,102 |
| All smooth/single/two-prime positions | 795 | 2,936,146 | 143,793 |

Within each input, polynomial ordinals start at 1. Each interval is visited in increasing physical index starting at 0. Each accepted row contributes $y=A(i-\mathrm{disp})+B$ and $v=y^2-kN=AQ$. Large-prime labels form the vertices of a union-by-size forest, with a unit endpoint for single primes and a loop for squares. Each closing edge gives a fundamental cycle. Gaussian elimination on signed base parity projects those cycles onto actual square dependencies. The program takes the exact integer square root of the positive product of their signed $v$ values, multiplies their $y$ values modulo $N$, verifies the congruence and computes both gcd signs as needed. All 429 primary and replication factor pairs match the independent public labels. For a product of distinct odd primes and unit left sides, the two CRT signs of a dependency differ by a binary character. A prefix has a productive dependency exactly when that character is nonzero on at least one dependency basis vector. [Graph and square recovery](oracle_replay.py) · [Field-character construction](../subsum104/unrestricted_oracle.py)

A direct Python check divides each selected $|Q|$ by every base prime, then classifies the residual by exhaustive trial division within the same mathematical bound. It exercised 14,080 positions on the primary and 13,317 on the second seed, including first-factor positions and three complete first polynomials on each seed. Every reconstructed pair or absence agreed. The separate PARI check covers rare repeated primes as well. [Direct-division verifier](oracle_check.py) · [Primary checks](../results/allrelations104-oracle-check.tsv) · [Second-seed checks](../results/allrelations104-oracle-replication-check.tsv) · [Independent PARI results](trace.md)

## Reproduction

Run from the repository root. The input generator supplies two distinct known prime factors for retrospective checking. Only $N$, the polynomial schedule, and the factor base enter the graph search. The independently generated native geometry adds the optional native-selected policies. The second seed uses the same two-prime bound and search as the first. Both seeds are public. The expanded streams have SHA-256 digests `939ef1a4d1e831a76214b47be32dc336558d3e0529852bb42bc0a617e524f4ac` and `357b42663b56f218250eeaa7a548ca93d15e75dc3d9646292fa6fed8fb56d382`, respectively.

```sh
src=factorization/allrelations104
data=factorization/results
sh "$src/trace_run.sh" "$YAFU_SRC" "$TRACE_DIR" "$GMP_PREFIX"
cc -std=gnu17 -O3 -Wall -Wextra -Werror -I"$FLINT_PREFIX/include" -I"$GMP_PREFIX/include" -I"$MPFR_PREFIX/include" \
   "$src/oracle.c" -L"$FLINT_PREFIX/lib" -lflint -o "$TRACE_DIR/expand"
"$TRACE_DIR/expand" < "$TRACE_DIR/legacy.txt" > "$TRACE_DIR/expanded.txt"
python3 -B "$src/oracle_replay.py" "$TRACE_DIR/expanded.txt" "$TRACE_DIR/primary.tsv" \
   --native "$TRACE_DIR/trace_geometry.tsv" "$TRACE_DIR/legacy.txt"
python3 -B "$src/oracle_check.py" "$TRACE_DIR/expanded.txt" "$TRACE_DIR/primary.tsv" \
   "$data/adic104-bench-inputs.tsv" "$TRACE_DIR/primary-check.tsv"
awk 'NR==1 || ($1==105223 && $2<33)' "$data/adic104-bench-inputs.tsv" > "$TRACE_DIR/replication-inputs.tsv"
"$TRACE_DIR/adic/oracle" < "$TRACE_DIR/replication-inputs.tsv" > "$TRACE_DIR/replication-geometry.txt"
"$TRACE_DIR/expand" < "$TRACE_DIR/replication-geometry.txt" > "$TRACE_DIR/expanded-replication.txt"
python3 -B "$src/oracle_replay.py" "$TRACE_DIR/expanded-replication.txt" "$TRACE_DIR/replication.tsv"
python3 -B "$src/oracle_check.py" "$TRACE_DIR/expanded-replication.txt" "$TRACE_DIR/replication.tsv" \
   "$data/adic104-bench-inputs.tsv" "$TRACE_DIR/replication-check.tsv"
cmp "$TRACE_DIR/primary.tsv" "$data/allrelations104-oracle.tsv"
cmp "$TRACE_DIR/replication.tsv" "$data/allrelations104-oracle-replication.tsv"
```

## Removing the large-prime restriction entirely

The first unrestricted square dependency occurred after 648 summed polynomials on the first seed and 651 on the second. The corresponding two-prime counts were 795 and 806. An unrestricted dependency was productive by the fourth polynomial on 0 of the 66 inputs, by the eighth on 16 and by the sixteenth on 29. It appeared at an earlier physical position than the bounded witness on all 66 inputs, including 59 with a strictly earlier polynomial. These results concern integer-square dependencies among the fixed consecutive native polynomials, interval lengths and visit order. A different polynomial schedule, relation family or order of acquisition can change the threshold. [First-seed factors and explicit witnesses](../results/allrelations104-unrestricted.tsv) · [Second-seed factors and explicit witnesses](../results/allrelations104-unrestricted-replication.tsv)

| 33 inputs per seed | Completely factored positions through known bounded witness | Positions until earliest unrestricted split | Unrestricted first polynomial, min / median / max | Productive by 4 / 8 / 16 polys |
|---|---:|---:|---:|---:|
| 105211 | 2,936,146 | 2,366,353 | 5 / 17 / 43 | 0 / 7 / 15 |
| 105223 | 3,059,321 | 2,446,142 | 6 / 20 / 41 | 0 / 9 / 14 |

For every included index, the native collector factored the entire residual, proved every prime and verified exact reconstruction. There is one U record per physical position, including smooth values and positions missed by the stock sieve. The expansion ends at the known productive two-prime lattice index, inclusive, since the unrestricted space contains that witness. Positions later in each native trajectory were outside the unrestricted experiment. [Prefix selection](unrestricted_prefix.py) · [Complete residual factorization](unrestricted.c)

A prime occurring to odd multiplicity in exactly one remaining row rules that row out of every dependency of the entire supplied prefix. Iterating this deletion is safe for all shorter prefixes as well. Peeling only nonbase columns reduced 5,995,467 rows to a total of 90,180 across the two panels. The solver then processed those rows in the original physical order, maintaining the full signed prime-parity matrix and the source positions for each basis vector. It reconstructed an exact positive square at every independent dependency until a gcd split the modulus. Each ledger records the complete supporting set of positions for the first split. All 66 recovered factor pairs match the public manifest. All left sides were also checked for a direct gcd before potential peeling. Using the known synthetic prime factors independently, a CRT sign-character calculation tested the prefix immediately before the claimed stop and the prefix including it. All 66 first positions agreed. [Peeling, ordered elimination and factor extraction](oracle_unrestricted.py) · [Independent CRT rank verifier](unrestricted_verify.py) · [First-seed certificates](../results/allrelations104-unrestricted-crt.tsv) · [Second-seed certificates](../results/allrelations104-unrestricted-rep-crt.tsv)

Starting with the bounded reproduction above, these commands generate complete residuals and solve the first seed. Substituting the replication geometry and bounded ledger repeats the same calculation on the second seed.

```sh
cc -std=gnu17 -O3 -I"$FLINT_PREFIX/include" -I"$GMP_PREFIX/include" -I"$MPFR_PREFIX/include" \
   "$src/unrestricted.c" -L"$FLINT_PREFIX/lib" -lflint -o "$TRACE_DIR/unrestricted"
python3 -B "$src/unrestricted_prefix.py" "$TRACE_DIR/legacy.txt" "$TRACE_DIR/primary.tsv" \
   > "$TRACE_DIR/unrestricted-primary-in.txt"
"$TRACE_DIR/unrestricted" < "$TRACE_DIR/unrestricted-primary-in.txt" > "$TRACE_DIR/unrestricted-primary.txt"
python3 -B "$src/oracle_unrestricted.py" "$TRACE_DIR/unrestricted-primary.txt" "$TRACE_DIR/primary.tsv" \
   "$data/adic104-bench-inputs.tsv" "$TRACE_DIR/unrestricted-primary.tsv"
cmp "$TRACE_DIR/unrestricted-primary.tsv" "$data/allrelations104-unrestricted.tsv"
```
