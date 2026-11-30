# One shifted copy of quadratic-sieve scores

Let \(P[j]\) be the contribution of a single active odd prime \(p\) on the positive side of one stock TIFA polynomial on slots \(0\le j<W\). Let \(R=\{a,b\}\) be its multiset of roots modulo \(p\), allowing \(a=b\). The negative side uses physical slot \(j\) for \(x=-1-j\), so its root multiset is \(-1-R\).

* **Forward copy.** The contribution \(P[j+t]\) has the required pattern throughout a full period if and only if \(t=1+a+b\bmod p\). Equality of root multisets gives \(a+b-2t=-2-a-b\bmod p\); two is invertible. For sufficiency, substituting that shift exchanges the two roots.
* **Reversed copy.** For \(P[W-1-j+t]\) the required condition is \(t=-W\bmod p\). Equality of sums gives \(2(W+t)=0\bmod p\). This condition maps each root to itself under the two reflections.

If \(L\) negative slots have been consumed, the forward overlap consists of the integer slots in \([\max(0,-t),\,\min(L,W-t))\). The reverse overlap is \([\max(0,t),\,\min(L,W+t))\). Each root on the negative side contributes once at each of its positions in the appropriate interval. Two coincident roots contribute two updates per hit. The counter maximizes the sum for each direction and chooses the larger value separately for every polynomial, granting an oracle choice of shift and direction. [Scalar counter](shift.rs)

Stock first scans the positive side, then enters the negative side of the same polynomial. The diagnostic records each actually scanned negative prefix and the last filled extent. It excludes the polynomial if the positive side alone was used. It uses the original factor-base cutoffs, the polynomial’s current roots, the individual factors of \(a\) that the stock scatter skips, and both bucket and direct roots. The independent fixture paints actual periodic arrays and checks both congruences, including repeated roots. It also computes finite overlap by explicit enumeration and compares every predicted histogram bin with the Rust implementation. [Source hooks](shift_hook.h) · [Experiment and independent oracle](shift_study.py)

## Results on two unconditional panels

| Panel | Entered negative halves | Consumed negative updates | Best forward | Best reverse | Best of both per polynomial |
|---|---:|---:|---:|---:|---:|
| K | 29,532 | 937,752,456 | 1.2768% | 1.0969% | 1.2997% |
| L | 12,081 | 274,905,397 | 2.8239% | 2.4073% | 2.8431% |
| Pooled | 41,613 | 1,212,657,853 | 1.6275% | 1.3940% | 1.6496% |

An oracle choosing the best of the 258 copies for each polynomial covered 20,003,696 consumed updates. Including the whole portion that stock had already filled, including the remaining tail on 15 partially scanned negative halves, gives 20,008,159 of 1,212,836,485 updates (1.6497%). Fourteen polynomials finished without entering the negative side. The measurement includes 6,183 multi-chunk negative halves. All 64 whole-number factorizations matched their labels with 352 A4 calls and zero PARI completions. The independent checks covered 13,188 full-period equality decisions and 61,920 finite-overlap histogram bins. [Per-polynomial counts](shift_polynomials.tsv.gz) · [Panel and request audit](shift_counts.json) · [Independent fixture](shift_oracle.json)

The counts measure potential root updates covered by a *single* contiguous shifted copy, prime by prime. A complete positive byte contains contributions of unmatched primes as well. Separating or correcting those contributions, copying bytes, processing both edges, and choosing the shift carry additional costs. Wall time requires a timed implementation. Compositions of multiple copies, cases where contributions cancel, and changes to polynomial families require separate analyses.
