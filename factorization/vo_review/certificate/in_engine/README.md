# Cost of the sufficient rejection certificate inside VO208

The straightforward Rust reference kept exactly the same relations as retaining every candidate at the residual-log gate on all 16 inputs. End-to-end, it took **2.45 ms more per 130-bit input** and **34.53 ms more per 160-bit input** than the original gate. Each figure is the mean of eight per-input medians, with six complete serial calls per input and implementation. [Timing summary](summary.tsv) · [Raw calls](calls.tsv)

| Input bits | Stock (ms) | Retain at this gate (ms) | Certificate (ms) | Certificate / stock | Per-input certificate / stock range |
|---|---:|---:|---:|---:|---:|
| 130 | 2.787 | 3.269 | 5.238 | 1.880× | 1.67–2.01× |
| 160 | 21.988 | 28.237 | 56.518 | 2.570× | 2.19–3.13× |

## What the gate checks

After a legacy rejection, the certificate tests the post-strip integer $Q$ directly modulo factor-base primes. If a remaining small prime or an unsieved prime of $A$ divides $Q$, or if a scored $p^2$ divides $Q$, the candidate continues. The prime-of-$A$ flags are the engine’s own table populated from the factors selected to construct each $A$. On other rows the reference computes the exact distinct-hit score $S$ using the factor base's integer weights. It does not rely on the approximate sieve byte to upper-bound that score.

Once per factor-base initialization, a 255-entry 0–1 knapsack computes $B(S)$, the largest product of distinct factor-base primes with total weight at most $S$. It uses the actual primes for the product and includes every prime from the sieve start, a superset of the scored hits. When no exception applies, the contribution removed by full division is squarefree and at most $B(S)$. Consequently $B(S)<\lceil Q/L_2\rceil$ certifies that the remaining cofactor exceeds the engine’s size limit. An out-of-table score or saturated product causes deferral. The table occupies 4,080 bytes per context. Its construction, exact modular checks, and both factor primality checks are included in complete time. [Rust gate](gate.rs) · [Source-pinned build adapter](build.py)

| Input bits | Candidates reaching the decision loop | Legacy rejects encountered on certificate path | Certified oversized | Deferred small or $A$ | Deferred square | Deferred weak bound |
|---|---:|---:|---:|---:|---:|---:|
| 130 | 46,572 | 22,576 | 21,917 | 354 | 302 | 3 |
| 160 | 193,872 | 116,630 | 112,608 | 3,397 | 625 | 0 |

There were zero out-of-table or saturated deferrals. Categories are mutually exclusive by first matching check. The standalone audit build fully divided $Q$ by the entire factor base at each certified rejection and independently verified that its cofactor exceeded $L_2$ in **134,525 of 134,525 checks**. Candidate counts on the stock path can differ because its relation stream changes when it stops collecting. [Per-input diagnostics](work.tsv)

For each input, the audit serialized every stored relation's $X$, sign, large-prime fields, and small-prime exponents. It sorted the factor entries within a relation, kept relation order intact and compared the streams byte for byte. The number of survivors affects when VO208 switches to resieving, which can reorder equivalent factors within the same relation. Every certificate stream equaled its retain-at-this-gate counterpart. This checks the one modified filter on the selected inputs. Other filters in the engine still run.

## Reproduction

The panel uses the eight existing [frozen inputs](../../measure/gate_inputs.tsv) at each width. Only $N$ enters the worker. All three single-worker builds use identical scalar C compiler flags, with loop and SLP vectorization disabled in both C and Rust. Each input visits all six permutations of the three arms once, shuffled across inputs on each pass. Timed uninstrumented builds are warmed separately. The timer includes factor extraction, reconstruction and two A4 calls. Label comparisons, initialization of the reusable context, relation logging and the independent full-division audit run outside the timer. The measurements use Apple arm64, macOS 27.2.1, Apple clang 21.0.0, and rustc 1.100.1. This is one machine and one finite workload. The result measures the direct divisibility reference and leaves the cost of a lifted-square marking implementation open.

Run from this directory with the pinned engine source directory and the same built A4 bridge. The script builds transient C adapters and the Rust archive in a temporary directory and checks the input, engine, header, and A4 hashes before use. [Benchmark driver](run_panel.py)

```sh
python3 run_panel.py /path/to/neon-factor/src /path/to/liba4pair.dylib
```

Pass `--audit-only` to repeat the exact cofactor and relation checks without replacing the timing log.
