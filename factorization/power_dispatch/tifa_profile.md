# Where stock TIFA spends time on 64 ordinary integers

TIFA's self-initializing quadratic sieve (SIQS) ran on 29 of the 64 uniformly sampled 192–204-bit inputs. It consumed 77.55% of total complete-request time across the two panels. The remaining 35 inputs completed without entering SIQS. Montgomery ECM curve schedules took 15.04% of total time and their one-time schedule initialization took 6.38%. Each request started in a fresh single-thread process after a warm-up on 3, so this initialization was charged again whenever required. A long-lived service can amortize that part. [K stage budget](tifa_k_profile_budget.tsv) · [L stage budget](tifa_l_profile_budget.tsv)

| Measured share of complete native request time | Panel K | Panel L | Pooled |
|---|---:|---:|---:|
| SIQS | 81.04% | 67.02% | 77.55% |
| Montgomery ECM curve schedule | 13.87% | 18.57% | 15.04% |
| Schedule initialization | 4.39% | 12.39% | 6.38% |
| Montgomery p−1 prepass | 0.15% | 0.41% | 0.22% |
| Trial division | 0.04% | 0.14% | 0.07% |
| Dispatcher perfect-power predicates and root extraction | 0.01% | 0.03% | 0.02% |
| Final A4 checks | 0.37% | 1.04% | 0.54% |

The SIQS input counts were 15/32 on K and 14/32 on L. Among the inputs that entered SIQS it consumed 85.01% and 75.07% of request time, respectively. The budgets also account for dispatch, word-sized factoring, top-level primality checks, prepass control flow and service overhead. SQUFOF and the separate GMP p−1, p+1 and ECM branches had zero calls. Clocks around a native call include work inside that call. For example, trial division includes its internal primality checks, and the curve schedule includes acquiring its individual curve plans. Recursive dispatch suspends its enclosing stage so that its work is counted once. SIQS covers the whole native SIQS call, with separate accounting for recursive dispatch. Its arithmetic kernels are a subset of that time. [Instrumented source boundaries](tifa_profile_build.py) · [Exclusive clock](tifa_profile.h)

| Conditional whole-request speedup if other costs and executed routes stay fixed | Panel K | Panel L | Pooled |
|---|---:|---:|---:|
| Halve the entire SIQS call | 1.681× | 1.504× | 1.633× |
| Eliminate the entire SIQS call's time | 5.274× | 3.032× | 4.455× |

These projections use the observed fraction (f) and the identity (1/(1-f+f/r)) for an (r)-fold change to that stage alone. The ratio for a single arithmetic kernel requires its own measured share. Changes to algorithm selection or changes to which cofactors survive the prepass require a new measurement. [Calibration and projections](tifa_profile_audit.json)

The diagnostic rebuilt only the dispatcher and prepass scheduling translation units against the stock scalar TIFA 0.5.2 archive. Matched stock and instrumented requests ran in randomly ordered pairs over three rotations on the same 64 integers. We retained the stage vector of the middle complete time on each input and summed those vectors. Whole native request means were 26.874 ms stock and 26.836 ms instrumented on K, and 8.876 ms stock and 8.879 ms instrumented on L. The paired stratified 95% bootstrap intervals for instrumented / stock were [0.9967, 1.0002] and [0.9954, 1.0037]. The native clock includes A4 and reconstruction, and excludes process launch and IPC. The 384 factor vectors matched the independent labels with 2,112 final A4 checks and zero PARI fallbacks. Per-stage call counts agreed on all three observations of every input. [Build receipt](tifa_profile_build.json) · [Frozen design](tifa_profile_design.json) · [K raw stage observations](tifa_k_profile_calls.tsv.gz) · [L raw stage observations](tifa_l_profile_calls.tsv.gz)
