# Earliest square dependency with a full linear box available at the start

**No square dependency on any of the 80 full SIQS streams could use a linear row from this box.** We supplied all 21,846 primitive linear candidates per input before the first SIQS row, then allowed arbitrary positive-square dependencies between both families. The original unrestricted SIQS stream first yielded factors after a total of 129,062 offered candidates. Adding the linear box gave exactly the same first candidate and batch on every input. The experiment assigns zero collection and processing cost to the linear box. It compares stopping positions on the fixed native stream. [Per-input gcds and counts](mixed-prefix.tsv) · [Original native-stream oracle](../tifa104/cofactor.md)

| Bits | Inputs | Native rows offered | Linear rows surviving the exact exclusion | Sum of first factor positions, SIQS alone | Sum after adding linear rows |
|---|---:|---:|---:|---:|---:|
| 72–104 | 40 | 27,406 | 92 | 22,853 | 22,853 |
| 112–128 | 40 | 113,178 | 0 | 106,209 | 106,209 |
| All | 80 | 140,584 | 92 | 129,062 | 129,062 |

For each input let \(A\) be all signed native row vectors and \(L\) the retained signed linear vectors. On all 80 inputs we measured

\[
\operatorname{rank}(A\cup L)-\operatorname{rank}(A)=|L|.
\]

The sums of the individual ranks were 137,867 for the native streams and 137,959 for the unions. The difference of 92 is the sum of all retained linear row counts. We checked the equality *separately for every input*. Thus the linear rows are independent modulo the native span. A square dependency using any nonempty subset of them would express that subset's sum in the native span, contradicting this equality. The same statement holds for any selection or reordering of these native rows, including the restricted native smoothness policy. The 16 duplicate native rows omitted in elimination have identical vectors and do not change the span. Two independent pivot orders, opposite row orders and opposite block insertion orders gave the same native, linear and union dimensions. [Full rank and nullity increments per input](mixed-prefix.tsv)

The linear family uses \(1\le v\le4\), \(0<|d|\le4096\) and \(\gcd(v,d)=1\). For \(u=Nv+d\), the relation has root \(|d|\) and signed right-hand side \(du\), since \(d^2\equiv du\pmod N\). There is no smoothness cutoff on either side. Before considering native rows, 90 linear rows survived the private-prime exclusion across all inputs. Allowing *all* prime divisors in every native right-hand side could retain two additional linear rows, one each on a 72-bit and an 80-bit input. In the larger group no linear row could participate in any dependency. [Linear family and determinant bound](determinant_protocol.md) · [Shared candidate generator](mixed_box.py)

A prime \(p>2\cdot4\cdot4096\) dividing two linear numerators must divide \(v_2d_1-v_1d_2\), whose absolute value is at most that bound. The determinant can be zero only for identical primitive slopes with positive denominators. Such a prime also exceeds every \(|d|\). Thus an odd-exponent prime above the bound which occurs in no native right-hand side forces its linear row coefficient to zero in every combined square dependency. The sieve strips all primes through the bound and all larger primes seen in the entire native trace. The remaining cofactor must be a square. Once that holds, its exact square-root contribution is preserved by retaining the original integer right-hand side in the witness. Supplying primes that appear only later in the native stream is sound because the elimination still tests their actual parity columns at every prefix. The prime oracle recursively factors the square parts of external residuals to include even-only occurrences in the union.

We pinned the 7 MiB trace to the SHA-256 published in the original SIQS study, checked every polynomial identity and independently reconstructed the earlier unrestricted first factor and batch on all 80 cases. Sixteen repeated native absolute roots had identical right-hand sides and could be skipped as trivial duplicates. Their original offered indices remain part of every reported stopping position. The replay reconstructs the *integer* product of a dependent subset, verifies it is a positive square, checks the two roots modulo \(N\) and computes both complementary gcds. Multiplying dependencies multiplies their CRT signs up to a common sign. Consequently a kernel basis suffices to determine whether any dependency at that prefix splits a squarefree semiprime. All 160 returned factors matched the known prime labels, which were loaded for verification after replay. [Replay and positive control](mixed_prefix.py) · [Original stopping positions](../tifa104/cofactor-prefix.tsv)

A toy confirms the method can detect a gain from combining sources. For \(N=77\), the native rows are \(43^2-23N=78\) and \(130^2-23N=123^2\). Native row two splits \(N\) by \(\gcd(130-123,77)=7\). The extra linear row \((v,d)=(1,1)\) supplies root 1 with right-hand side 78. Pairing it with native row one gives \(\gcd(43-78,77)=7\), moving the split from the second row to the first. The script checks both stopping positions. In this fixture the full native rank and union rank are both one, so the one added row creates one dependency involving the linear source.

Reproduce with the original trace and independently built FLINT prime verifier, followed by a fresh output filename. The raw trace hash is `5aa58ffba49a54d8535440177a518fc1da70f2f6dc37a93d28ab78501f655654`.

~~~sh
python3 -B mixed_prefix.py "$TRACE/trace.txt" "$TRACE/prime-oracle" "$OUT/mixed-prefix.tsv"
~~~
