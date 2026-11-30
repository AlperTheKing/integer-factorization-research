# When TIFA first has enough information to split a semiprime

On two 132-input panels, the first factor-producing positive-square relation was available after the expanded TIFA library had filled **89.95%** and **89.58%** of its sieve positions. These figures give an oracle the decisive candidate index for free and let it stop immediately, even in the middle of a Bernstein batch. With the original batch boundaries, the corresponding costs were **97.08%** and **96.58%**. A stopping rule alone on this fixed stream can improve the count of filled positions by at most **1.112×** and **1.116×** on the two panels. These counts do not translate directly to elapsed time. [Development trace summary](dependency_budget-expanded.tsv) · [Separate panel](dependency_budget-holdout.tsv)

| Implementation and panel | Inputs reaching SIQS | Marked bytes through decisive candidate | All marked bytes | Bytes needed | Bytes needed at original batch boundary | Candidates needed / all |
|---|---:|---:|---:|---:|---:|---:|
| Stock general default, development | 126 / 132 | 102,002,280 | 121,111,080 | 84.22% | 92.43% | 106,368 / 127,676 |
| Expanded balanced, development | 132 / 132 | 103,491,600 | 115,050,360 | 89.95% | 97.08% | 108,891 / 122,112 |
| Expanded balanced, separate panel | 132 / 132 | 94,134,090 | 105,088,800 | 89.58% | 96.58% | 104,893 / 118,228 |

Each semiprime has 72–104 bits. The expanded library needed 20,020 of 21,924 accepted rows on development and 20,050 of 21,916 on the separate panel. The first nonzero dependency split 71/132 and 72/132 inputs, respectively. The arithmetic keeps every emitted row across retries, giving the oracle access to rows the implementation subsequently discards. The six stock inputs completed before SIQS contribute zero positions and candidates. Every recorded complete factorization returned both certified primes with no fallback. [Stock diagnostic](dependency_budget-stock.tsv) · [Development inputs](../reference104/replication-inputs.tsv) · [Separate input manifest](tail-holdout2-inputs.tsv)

## Why a prefix certificate covers all its dependencies

For each accepted row, the observer recovers the signed smooth integer \(v_i\) by multiplying its stored reduced value by its polynomial coefficient \(a_i\), and reads the corresponding \(u_i\). It verifies \(u_i^2\equiv v_i\pmod N\) and \(\gcd(u_i v_i,N)=1\) for every row. Trial division over the actual factor base gives one bit for the sign and one parity bit per prime. A subset with all bits even has positive square product. With \(X=\prod u_i\) and \(Y=\sqrt{\prod v_i}>0\), it yields the CRT root \(X/Y\pmod N\). For \(N=pq\) with distinct odd primes this gives a proper factor exactly when its signs at \(p\) and \(q\) differ.

The mixed-sign bit is linear on the parity nullspace. Combining two dependencies by symmetric difference cancels their common rows. For their intersection, the ratio of the product of signed \(v_i\) to its absolute value is a single global sign. This can reverse both CRT signs together and preserves the mixed-sign bit. Consequently, if every basis dependency seen through row \(i\) is trivial, every dependency on those \(i\) rows is trivial. The first basis vector with a proper gcd certifies the earliest possible positive-square split. The observer repeated the independent elimination with highest and lowest pivots, tracked provenance masks, and checked exact integer square roots, congruences and both complementary gcds. Both pivot orders identified the same first row, candidate, sieve fill and nullity for every input. [Diagnostic and verification](dependency_budget.py)

A singleton prime column forces its unique row coefficient to zero. Deleting that row and column preserves the earlier dependency space. A column that is always even gives a zero parity equation and likewise creates no dependency upon removal. One cheap additional test uses the Jacobi characters of \(-1\) and the factor-base primes modulo \(N\). Since \((v_i/N)=(u_i^2/N)=1\), the columns with character \(-1\) sum to zero over \(\mathbb F_2\). If such columns exist, one may drop any one of them without changing any prefix nullspace on this base. The diagnostic checked the identity on every row. At least one nonzero Jacobi relation existed on 107/132 expanded development inputs and 98/132 separate inputs. The first native matrix had a median of 10 singleton columns on both panels. These reductions simplify the linear algebra. They cannot advance the first factor-producing prefix.

## From a witness row to its sieve work

The diagnostic captured the row order within both ordinary-smooth and matched-large-prime acceptances in the upstream Bernstein routine. It mapped each accepted \((u_i,v_i)\) to the survivor index that completed it, and to the incrementally filled sieve chunk producing that survivor. A matched-large-prime row becomes available when its second survivor arrives. It counted newly marked buffers only, including a whole chunk even when the scanner resumes or stops partway through that buffer. Candidate counts are survivors retained for smoothness testing in the native order. The score-byte counts include all preceding fill work and the decisive fill. The separate batch counts include the rest of the decisive batch. The raw tables additionally report all work completed *before* that batch. These bounds concern a fixed collector and ordering. A different source of congruences or a different order requires its own measurement.

A second observer inspected the matrix just before native elimination. Every native parity row matched the independent signed-integer factorization. On the stock panel the first-matrix sizes and first-nullity thresholds agreed with the previous rank audit on all 126 cases. Five earlier fixed checkpoint choices missed a full-panel speedup. This diagnostic determines when the available dependencies actually give a factor without measuring any checkpoint runtime. [Previous rank audit](rank.md) · [Checkpoint experiments](checkpoint-summary.tsv)

To reproduce the observations and verification from the study directory, use a fresh output directory and a fresh TSV path per run. Omit the expanded-library option for the original stock default. The diagnostic writes the full input, fill, survivor, acceptance and pre-elimination event log in each build directory. It ignores the service timers.

~~~sh
python3 -B dependency_budget.py "$TIFA_BUILD" "$OUT/stock" "$GMP" "$FLINT" "$MPFR" \
  ../reference104/replication-inputs.tsv "$OUT/stock.tsv"
python3 -B dependency_budget.py "$TIFA_BUILD" "$OUT/expanded" "$GMP" "$FLINT" "$MPFR" \
  ../reference104/replication-inputs.tsv "$OUT/expanded.tsv" --expanded "$EXPANDED_BUILD"
python3 -B dependency_budget.py "$TIFA_BUILD" "$OUT/separate" "$GMP" "$FLINT" "$MPFR" \
  tail-holdout2-inputs.tsv "$OUT/separate.tsv" --expanded "$EXPANDED_BUILD"
~~~
