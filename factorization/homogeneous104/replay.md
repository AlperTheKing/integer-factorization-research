# Reusing a quadratic-sieve polynomial at several denominators

On 66 public balanced semiprimes of 72–104 bits, retaining the first four native MPQS polynomials and scanning sixteen denominators produced 15 verified splits when every primitive value was completely factored. Continuing the ordinary denominator-one trajectory for the same physical-position budget produced 25 splits, including all 15 earlier on their respective inputs. The additional denominators therefore provided genuine square dependencies on this panel, while the original trajectory reached those factors sooner. With a single original polynomial, even complete cofactor factorizations through denominator 16 yielded zero splits. These are position counts for the specified visit order. [First public seed and witnesses](../results/homogeneous104-replay.tsv) · [Second public seed and witnesses](../results/homogeneous104-replay-replication.tsv)

| First four native polynomials | Primitive relations admitted | Joint-denominator splits | Per-denominator splits | Continuing ordinary trajectory at equal physical budgets |
|---|---:|---:|---:|---:|
| Denominators 1–4, unrestricted | 1,476,829 | 5/66 | 0/66 | 19/66 |
| Denominators 1–8, unrestricted | 1,846,817 | 9/66 | 0/66 | 20/66 |
| Denominators 1–16, smooth | 1,112 | 0/66 | 0/66 | 0/66 |
| Denominators 1–16, up to one large prime | 26,955 | 1/66 | 0/66 | 15/66 |
| Denominators 1–16, up to two large primes | 137,990 | 12/66 | 0/66 | 22/66 |
| Denominators 1–16, unrestricted | 2,209,153 | 15/66 | 0/66 | 25/66 |

Every reported joint-denominator witness in these treatments used at least two different denominators. Across all tested finite prefixes and admissions, none of the homogeneous witnesses reached its split earlier than the equally permissive denominator-one control on the same modulus. In the unrestricted four-polynomial/sixteen-denominator treatment the highest individual ordinary-to-homogeneous position ratio among solved inputs was 0.780. The first and second seeds supplied seven and eight productive inputs in that treatment. [Per-seed and per-policy accounting](../results/homogeneous104-replay-summary.tsv)

## Arithmetic and work accounting

For each of the first one or four original native polynomials, visit denominators $v=1,\ldots,V$ in order with $V\in\{1,4,8,16\}$. Denominator one uses the complete original interval. Larger denominators visit two strips near the real roots with the negative-root strip first. Every slot of their union counts, even when $\gcd(u,v)>1$ prevents offering a relation. Slots within a strip are visited in increasing $u$. For every primitive slot form $Y=Au+Bv$ and $Q=Au^2+2Buv+Cv^2$. Retain the signed relation $AQ=Y^2-kNv^2$. A large-prime atom must be strictly below $2^{20}$ under the bounded policies; the two-prime policy admits a repeated prime with multiplicity two. The unrestricted policy admits all prime multiplicities and sizes. [Geometry definitions](geometry.py) · [Complete primitive cofactor collector](collector.c)

The largest treatment allocated 3,123,880 slots across the two panels. Exactly 2,209,153 were primitive. The other 914,727 were charged and skipped. No two primitive positions in the same input had identical $|Y|/v$ after reducing the fraction, including across the four polynomials. The ledger records both allocated and primitive work through each first productive slot, together with all source coordinates in `polynomial:denominator:u:slot` form. Native controls with a known early split were evaluated against that index. For the smooth-only control we replayed all smooth rows until the first split or established a complete nonsplitting horizon at least as long as the requested homogeneous budget. [Chronological replay](replay.py) · [Earlier one/two-prime and unrestricted baseline](../allrelations104/oracle.md)

The solver peels primes occurring to odd multiplicity in only one remaining candidate of the full data set. Deleting these rows is safe for all shorter schedules and stricter admissions. Numeric prime columns and the sign column define the parity matrix. Each zero row in incremental elimination yields explicit source positions. Their signed product must be a positive integer square, and its exact square root must match the product of left sides after squaring modulo $N$. A gcd gives the actual split. An independent calculation used the certified prime fields, one pass of singleton filtering, and the CRT sign character to verify the first position or exhausted horizon. It matched all 4,224 records across the two matrix treatments and all horizons. [Independent verifier](replay_crt.py) · [Primary certificates](../results/homogeneous104-replay-crt.tsv) · [Replication certificates](../results/homogeneous104-replay-crt-replication.tsv)

After generating the homogeneous streams and the public bounded and unrestricted baseline ledgers, run from the repository root. Substitute seed 105223 and the corresponding second-seed files for replication.

```sh
s=factorization/homogeneous104
d=factorization/results
python3 -B "$s/replay.py" "$HOM_DIR/105211.txt" "$OLD_DIR/expanded.txt" \
    "$d/allrelations104-oracle.tsv" "$d/allrelations104-unrestricted.tsv" \
    "$d/adic104-bench-inputs.tsv" "$HOM_DIR/ledger.tsv"
python3 -B "$s/replay_crt.py" "$HOM_DIR/105211.txt" "$d/adic104-bench-inputs.tsv" \
    "$HOM_DIR/ledger.tsv" "$HOM_DIR/crt.tsv"
python3 -B "$s/replay_summary.py" "$HOM_DIR/ledger.tsv" "$HOM_DIR/replication-ledger.tsv"
```

## Independent check when visiting smaller norms first

For all 66 inputs, a second replay ordered the four-polynomial/sixteen-denominator pool by $(|Q|,\mathrm{poly},v,u)$. We independently constructed the signed quadratic from $A,B,C$, ordered the CRT-character rows by this key, and compared every allocated physical slot with the first productive key to obtain its exact rank. This direct counting also charges nonprimitive slots. The first productive key and its rank matched on all 15 positive inputs and the verifier found no productive CRT character anywhere in the other 51 pools. The 15 ordered positions sum to 460,787, compared with 302,006 ordinary denominator-one positions on the same inputs. The ordinary trajectory was earlier on each. [Ordered-square witnesses](../results/homogeneous104-norm-order.tsv) · [Independent CRT and physical enumeration](replay_norm_crt.py) · [All 66 checks](../results/homogeneous104-replay-norm-crt.tsv)
