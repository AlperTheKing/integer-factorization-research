# Combining square relations from multiple multipliers

On 66 public balanced semiprimes of 72–104 bits, alternating two multipliers and merging their relations used 24,450,142 sieve positions to reach the first verified factor. Keeping the top-ranked multiplier throughout used 15,196,710. Alternating four used 34,453,916. The two-rank schedule reached its factor earlier than the top rank on one input; the four-rank schedule did so on zero. This compares physical positions on these particular classical MPQS trajectories. Each extra multiplier also requires its own setup in a running program. [Primary comparison](../results/multimult104-replay-summary.tsv) · [Second public seed](../results/multimult104-replay-summary-replication.tsv)

| Native-retained rows, both seeds | Merged solves | Separate solves at identical budgets | Earlier with merging than with separate matrices | Earlier than top rank alone | Merged positions / top-rank positions |
|---|---:|---:|---:|---:|---:|
| Alternate ranks 1 and 2 | 66/66 | 63/66 | 64/66 | 1/66 | 24,450,142 / 15,196,710 |
| Cycle ranks 1, 2, 3, 4 | 66/66 | 65/66 | 66/66 | 0/66 | 34,453,916 / 15,196,710 |

The comparison with separate matrices establishes that sharing numerical prime columns creates genuine productive cross-family dependencies. The comparison with continuing the top rank establishes how much lattice work these schedules actually save. On the first seed, four polynomials of rank 2 followed by rank 1 reached a factor earlier than the unmodified top rank on zero inputs. The second seed gave the same result. Putting sixteen polynomials of each of ranks 2, 3 and 4 before rank 1 reached a factor first on two of 66. All tested schedules, first physical indices, censorship horizons, recovered factors and complete witness positions are recorded. [Native primary witnesses](../results/multimult104-replay.tsv) · [Native replication witnesses](../results/multimult104-replay-replication.tsv)

## Complete factorization of all positions in the early polynomials

The unrestricted experiment covers all 3,787,776 positions of the first four polynomials in each rank. Each residual was completely factored with certified prime factors. Four ranks provide at most sixteen polynomials per input. No single rank produced an integer-square split in its own first four polynomials. Combining all four ranks yielded one on 14 inputs, seven per seed. On all 14 the top-ranked family, continued for the same number of **physical positions**, yielded its own factor earlier. A total of 31 inputs had a top-rank split at or before the four-rank position budget. Interval lengths vary across families, so these matched budgets need not equal sixteen top-rank polynomials. [Primary unrestricted witnesses](../results/multimult104-replay-u4.tsv) · [Second-seed unrestricted witnesses](../results/multimult104-replay-u4-replication.tsv)

| Four polynomials available per rank | Merged hits | Separate hits | Top rank alone at the same physical-position budget | Earlier mixed hit than top rank |
|---|---:|---:|---:|---:|
| Alternate ranks 1 and 2 | 2/66 | 0/66 | 14/66 | 0/66 |
| Cycle all four ranks | 14/66 | 0/66 | 31/66 | 0/66 |

## Replay and checks

The native traces contain up to 128 polynomials per rank in its first attempt. The single-rank control that visits only those records found a mathematical dependency on 63/66 rank-one inputs. The historical native-retained records continue beyond that cap and give the top-rank comparison for all 66. Overlapping geometry and retained rows match the current experiment. Each policy advances one whole polynomial at a time; within each polynomial rows are offered in physical-index order. The ledger gives both the exact first index and the cost of finishing that polynomial. The round-robin schedules continue with the remaining streams if a rank ends. If a requested rank were unavailable, the policy would be marked unavailable. All four ranks were present on this panel. [Trace provenance, limits and rank scores](trace.md) · [Matched-budget accounting](replay_summary.py)

On each retained or unrestricted row we form $y=A(i-\mathrm{disp})+B$ and the signed integer $v=y^2-kN$. The same numerical prime occupies the same parity column in every family and the sign occupies its own column. A prime in one family's residual may lie in another family's factor base. Every retained cofactor is fully factored before insertion. For the unrestricted prefix, a preliminary singleton-prime deletion considers only primes outside the union of **all** participating factor bases. A row eliminated this way cannot belong to a square anywhere in these complete prefixes. The matrices retain source indices, reconstruct a positive integer square, check the congruence, and take a gcd with $N$. The given prime factors are used only to check the returned pair and for the separate sign verifier. [Chronological GCD replay](replay.py)

An independent verifier calculated the binary CRT sign character on the same signed prime relations and tested its rank, using a single pass of safe singleton pruning. Its first productive index or exhausted horizon agreed with the source-provenance gcd solver in all 1,452 native and 1,188 unrestricted schedule/matrix results. Single-family schedules have identical merged and separate outcomes by construction. [CRT checker](replay_crt.py) · [Primary native checks](../results/multimult104-replay-crt.tsv) · [Second native checks](../results/multimult104-replay-crt-replication.tsv) · [Primary unrestricted checks](../results/multimult104-replay-u4-crt.tsv) · [Second unrestricted checks](../results/multimult104-replay-u4-crt-replication.tsv)

Run from the repository root after regenerating the traces. Replace the seed, output stem and historical inputs with their replication counterparts for the second panel. The historical rank-one trace here must contain just the 33 corresponding products.

```sh
s=factorization/multimult104
d=factorization/results
python3 -B "$s/replay.py" "$TRACE_DIR" 105211 "$d/adic104-bench-inputs.tsv" "$TRACE_DIR/native.tsv"
python3 -B "$s/replay.py" "$TRACE_DIR" 105211 "$d/adic104-bench-inputs.tsv" "$TRACE_DIR/all.tsv" --unrestricted-four
python3 -B "$s/replay_crt.py" "$TRACE_DIR" 105211 "$d/adic104-bench-inputs.tsv" "$TRACE_DIR/native.tsv" "$TRACE_DIR/crt.tsv"
python3 -B "$s/replay_crt.py" "$TRACE_DIR" 105211 "$d/adic104-bench-inputs.tsv" "$TRACE_DIR/all.tsv" "$TRACE_DIR/all-crt.tsv" --unrestricted-four
python3 -B "$s/replay_summary.py" "$TRACE_DIR/native.tsv" "$OLD_PRIMARY" "$d/adic104-bench-inputs.tsv" \
    "$TRACE_DIR/all.tsv" "$d/allrelations104-unrestricted.tsv" "$TRACE_DIR/summary.tsv"
```
