# How much time do the two final A4 v2 checks take?

The two final A4 v2 calls together averaged 72.97 µs over the 120 generated semiprimes. This corresponds to 0.082% of the complete quarter-moment factorization wall time with one worker and 0.147% with two. For the 60 unconditionally sampled balanced semiprimes, the corresponding figures were 72.48 µs, 0.082% and 0.147%. [Width and group results](a4_cost_summary.tsv)

| Input bits | Cases | Both A4 checks, µs | Share of one-worker wall time | Share of two-worker wall time |
|---:|---:|---:|---:|---:|
| 144 | 40 | 69.03 | 0.806% | 1.257% |
| 168 | 40 | 70.99 | 0.170% | 0.284% |
| 192 | 40 | 78.88 | 0.037% | 0.066% |

The resident Rust worker called the same GMP-backed A4 function used by the full factorization runner. Every one of the 1,080 two-factor measurements returned the probable-prime status on both factors. PARI separately proved the primality of all 240 measured factor labels and 12 warmup factor labels. The numerator and denominator were measured in separate runs with the same inputs, so the reported percentage estimates the contribution of checking. The experiment compares verification time with factorization time for the signed quarter-moment service. [Protocol](a4_cost_protocol.md) · [Raw calls](a4_cost_calls.tsv.gz) · [Audit and pins](a4_cost_check.json)
