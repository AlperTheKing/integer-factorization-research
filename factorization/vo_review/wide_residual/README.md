# How much can exterior relations save at 200 bits?

On eight archived balanced semiprimes, the first useful square required **158,481 polynomials in total** with stock VO208. Even assuming complete free factorization of every candidate selected by its sieve, the earliest useful square required **143,036**. This gives an exact **9.75% ceiling on reducing the polynomial count** by improving the treatment of those candidates alone, with the same polynomial sequence and signed-square criterion. The ceiling concerns the sum over these eight fixed inputs. It allows different dependencies for each input. [Frozen design](protocol.md) · [Captured candidates](trace/README.md) · [Per-input ranks and witnesses](prefix_results)

## Earliest productive prefix

For each of the 1,023,908 selected positions the archived signed integer is v = X² − kN. We recovered every prime exponent, including those from the leading coefficient. Treat the sign as its own parity column. All rows have gcd(X,N) = 1. Each policy below asks at what point the available rows first yield two square roots with a proper gcd. Counts include the polynomial containing that first position. Dependency dimensions are summed at the stock endpoint. [Candidate reconstruction and digests](decompose/README.md) · [Exact prefix calculation](prefix.py)

| Relations admitted | Rows | Independent dependencies at the end | Polynomials to first split, summed | Stock count / policy count |
|---|---:|---:|---:|---:|
| Actually stored by VO208 | 154,083 | 12 | 158,481 | 1.0000 |
| Fully stripped residual ≤ stock bound L | 158,631 | 1,023 | 155,306 | 1.0204 |
| Fully stripped residual ≤ 4L | 231,401 | 2,191 | 151,991 | 1.0427 |
| Match equal residuals of any size | 1,023,908 | 2,812 | 150,389 | 1.0538 |
| Complete prime parities of every residual | 1,023,908 | 6,207 | 143,036 | 1.1080 |
| Stock rows plus previous-family roots | 154,107 | 30 | 158,373 | 1.0007 |

The two bounded policies and the equality policy treat each distinct residual greater than one as a single column. Complete parity splits it into prime columns and removes even powers. The last row adds a separate family-start search to the stock policy. It tested 1,400,237 distinct polynomial positions, recovering 24 extra relations. Three had entered the native candidate list and 21 had missed it. They moved the first useful square earlier on six of the eight inputs, saving 108 polynomials combined. The stock calculation matched the native stopping polynomial on every input. [Anchor rule, coverage and costs](anchors/README.md) · [Comparison on smaller streams](../../tifa104/cofactor.md)

### Why the first prefix is exact

Make a binary row for each admitted relation. A zero sum gives an even number of negative norms, and an even total exponent for every represented column. Even multiplicity of an opaque residual guarantees its integer product is square as well. For such a subset S, put U(S) = ∏X and V(S) = √(∏v), using the positive integer root. Both are units modulo the odd square-free semiprime N. Their ratio is a square root of one modulo N. Its class modulo the simultaneous choice of sign is nontrivial exactly when gcd(U−V,N) is proper.

For kernel subsets S and T, passing to the symmetric difference removes the squared common terms. Each overlapping row contributes X²/|v| ≡ sign(v) mod N. This is a simultaneous sign at both prime factors, so the ratio class is multiplicative on the binary kernel. Incremental elimination produces a basis for every prefix kernel. If all generated basis vectors so far have trivial class, every dependency in that prefix has trivial class. The first basis vector with a proper gcd therefore identifies the earliest possible split under that policy. Removing a row that is the unique incidence of an exterior column preserves all prefix kernels: any prefix dependency extends by zeros to a dependency of the full trace, and the singleton forces that row's coefficient to zero. Repeat this deduction after every deletion.

All 48 first-split certificates were also checked by multiplying the original signed norms, taking the integer square root of the full product and computing both gcds independently of the factorization and elimination tables. Each gives the two labelled primes. This certificate check works directly on the files in the repository. For recomputing minimality, first regenerate the approximately 49 MiB of complete decompositions with the supplied Rust/FLINT replay. [Independent certificate check](verify.py) · [Decomposition generator](decompose/run.py)

```sh
python3 -B verify.py
(cd decompose && python3 -B run.py 0 1 2 3 4 5 6 7)
python3 -B prefix.py 0 1 2 3 4 5 6 7
```

Matching multiple exterior primes is a published extension of the quadratic sieve. The result here measures the benefit available on a specific observed stream, including a bound for unlimited exterior decomposition. It leaves open changes to the sieve, the polynomial family, and arithmetic cost per polynomial. [Lenstra and Manasse, *Factoring with two large primes*](https://infoscience.epfl.ch/server/api/core/bitstreams/490ebcc2-36fb-4a5a-80fa-6a8e6f0831fe/content)

## Complete one-worker comparison

Three interleaved repetitions per method per input include exact recovery of both factors and two A4 v2 checks. The table gives the arithmetic mean of the eight per-input medians in milliseconds. The first eight inputs are archived and the other eight were drawn independently before timing. Each input has two 100-bit prime factors. A seventeenth product warmed the processes. All 192 timed results matched the prime labels on the first attempt. Across-engine timings use each pinned native build's compiler settings. These are resident, single-worker measurements on one machine. [Per-call times, source versions and protocol](native/README.md) · [Paired intervals](native/summary.tsv)

| Published implementation and setting | Archive, ms | Fresh, ms | Peak resident memory, MiB |
|---|---:|---:|---:|
| VO208 stock | 293.313 | 308.568 | 22.73 |
| VO208 with single-residual bound 4L | **291.515** | **304.047** | 23.78 |
| VO208 double-prime switch, exponent 1.5 | 497.235 | 508.583 | 23.19 |
| Serial msiqs | 307.530 | 315.935 | 11.02 |

Raising the bound reduced polynomial visits from 168,278 to 155,728 on the fresh eight and increased candidate visits from 1,032,959 to 1,349,837. For its 1.49% ratio advantage over stock the paired 95% bootstrap interval was 1.0064–1.0222. msiqs beat stock VO on three of these eight inputs. For their mean ratio the paired interval included one. The earlier independent 200-bit holdout favored msiqs by both mean and median. The ranking changes with the inputs and aggregation. [Native work counts](native/work.tsv.gz) · [Historical holdout audit](../audit/README.md)

The preregistered double-prime switch at exponent 1.5 produced zero double-prime relations. Its native cutoff is L^1.5, and for these archive parameters it is below pmax², the smallest possible threshold for two primes both above the base. The looser sieve visited 5,207,216 candidates across the archived eight. This timing measures a threshold change and supplies no performance estimate for retaining actual two-prime rows. [Source-matched controls](native/README.md)

A six-input follow-up with the full product cutoff L² admitted **139,664 genuine two-prime rows**. It visited 57,402 polynomials against 109,206 for stock. With counters enabled, one complete call per input averaged **1,207 ms versus 269 ms**. The two-prime variant therefore found adequate relations earlier but spent appreciably longer collecting and processing them in this diagnostic. This was an exploratory follow-up on reused inputs. [Paired diagnostic calls and settings](native/README.md)
