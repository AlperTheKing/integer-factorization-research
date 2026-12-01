# Predicting which projected discriminants survive the residue filters

On two fresh panels of 256 balanced 40-bit products, scoring the actual acceptance density of the mod-64 and mod-315 filters reduced individual square tests by **27% and 30%**. It also increased the raw candidate count and the mean number of class plans visited. Including both A4 checks, time per input was **1.722 / 1.751 µs** against **1.709 / 1.744 µs** for the original width score and **1.414 / 1.395 µs** for trained Hart with the common fallback. Both projected searches recovered all 512 pairs directly. The density computation accurately predicts the complete-period work, but the selection policy gave no full-service advantage. [Fixed protocol](protocol.md) · [Paired intervals](paired.tsv) · [Means and work counts](summary.tsv)

## Exact density using public data

Keep the ordinary projection with $m=630$. Write $N=pq$, choose a unit class $j$ and let $\lambda=j^2/N\pmod m$. For $A>0$ and signed $C\equiv A\lambda\pmod m$, all sums $AP+CN/P$ in class $P\equiv j$ lie in one progression $S=S_0+m^2t$. The square test uses $D(t)=(S^2-4ACN)/m^2=d_0+2S_0t+m^2t^2$. The existing kernel intersects two candidate masks, retaining squares modulo 64 and 315. Its exact survival probability on a whole period of length $64\cdot315$ is the product of four local probabilities. [Original kernel](../bench/extension.rs)

For the binary count put $S=2s$. The parity of $s$ is $(A+CN)/2$ modulo 2, since $S_0\equiv j(A+CN)\pmod4$, $j$ is odd and $A+CN$ is even. The progression sweeps every residue of this parity modulo 64 equally often. As $D=(s^2-ACN)/315^2$, count those with $s^2-ACN$ square modulo 64. This only requires $N\bmod8$. Two odd units with the same residue modulo 8 differ by the square of an odd unit modulo 64. Multiplying $s$ by this unit preserves its parity and the square predicate. For odd $A,C$ the acceptance probability is $1/4$ at $ACN\equiv1,5\pmod8$ and $1/2$ at $ACN\equiv3,7\pmod8$. These are finite mod-64 mask probabilities. [Coefficient scorer and exact local counts](weighted.rs)

At each prime power dividing 315 the polynomial is affine in $t$, and $S_0\equiv2Aj\pmod{315}$. For $\ell=5,7$, if $\ell\nmid A$ the probability is $(\ell+1)/(2\ell)$. Otherwise the output modulo $\ell$ is a constant square, so the probability is one. It is a square because the formal lift $P=j$, with unit denominator, corresponds to an $\ell$-adic progression index and gives $((Aj-CN/j)/m)^2$. At 9 the cases give the following probabilities.

| Condition | Probability of a square mod 9 |
|---|---:|
| $3\nmid A$ | $4/9$ |
| $9\mid A$ | $1$ |
| $3\parallel A$ and $(A/3)\lambda\equiv C/3\pmod m$ | $1/3$ |
| Other $3\parallel A$ | $1$ |

Indeed if $3\parallel A$ the progression covers all three lifts of a fixed square residue modulo 3. The fixed residue is zero exactly when $m$ divides $(A/3)j^2-(C/3)N$, by evaluating the formal lift above. In this case only 0 among $0,3,6$ is square modulo 9. Otherwise all three lifts $1,4,7$ are squares. Chinese remaindering gives the product of the four counts. Independent enumeration of 8,192 generated class and coefficient configurations matched all local predictions. For 64 configurations the verifier also enumerated every one of the 20,160 positions in the combined period.

For each coefficient pair, the new score multiplies its predicted continuous span by $1/16+\rho$, where $\rho$ is the product above. The fixed $1/16$ charges for traversing masked positions. The two searches share the same candidate box, bin midpoints, class ordering, exact endpoint bounds, lookup masks, scalar Rust execution path and early-exit checks. The new policy keeps four tables indexed by the public odd residue of $N\bmod8$. The binary audit checked an additional 512 held-out products against direct unfiltered execution, agreeing on the first factor, raw candidates and classes. [Implementation](weighted.rs) · [Paired benchmark driver](bench.rs)

## Time and setup

| Policy | Classes visited | Raw candidates | Integer square tests | Extraction µs | Complete µs | Setup ms, median | Resident table payload, bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Width | 28.52 / 27.93 | 125.89 / 139.82 | 17.95 / 20.57 | 0.555 / 0.595 | 1.709 / 1.744 | 19.22 | 3,741,200 |
| Width with exact filter density | 31.21 / 29.46 | 159.25 / 177.94 | 13.10 / 14.37 | 0.569 / 0.592 | 1.722 / 1.751 | 55.70 | 14,964,800 |
| Trained Hart plus Edwards fallback | — | 108.82 / 108.02 | 108.82 / 108.02 | 0.281 / 0.262 | 1.414 / 1.395 | 0.051 | 65,656 |
| Direct Edwards | — | — | — | 1.758 / 1.725 | 2.892 / 2.858 | — | — |

Width divided by density for total time was 0.992 (95% paired input-bootstrap interval 0.979–1.005) and 0.996 (0.982–1.010). Each table entry is the mean of per-input medians over four independently rotated arm positions. All 8,192 timed decisions matched the factor labels. The table payloads include capacity and resident class metadata; construction temporaries, allocator overhead and native library storage are separate. The four density branches each hold a copy of the reusable masks to leave the measured kernel unchanged. All times are for one host and the specified small input distribution. [Cold setup runs](setup.tsv) · [Native dependencies and build settings](../bench/README.md)

From this directory build and verify with the native benchmark dependencies installed:

```sh
sh build.sh
/tmp/projected-density-bench check
/tmp/projected-density-bench setup
/tmp/projected-density-bench measure primary.tsv
python3 summarize.py | diff - summary.tsv
```
