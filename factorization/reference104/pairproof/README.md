# A4 v2 as the primality check in integer factorization

Both Rust drivers use A4 v2 in prime-expected mode when invoked without a verifier argument. They load the measured release at commit c2f7a3f. The small driver finds a proper divisor, checks exact divisibility, and applies the selected policy to both factors. The wide driver takes an integer in hexadecimal and looks for a divisor in a table of proven primes through 2,047. Its optimized version reuses the table's proof and applies A4 to the exact quotient. A wide positive result with a probable-prime quotient is a probable factorization. [Published A4 implementation and theorem](https://github.com/AlperTheKing/fast-primality/tree/c2f7a3f89502dad6950535a50326cb00618bf7d9/speedup/anchor4/v2) · [Bridge to the released source](a4_bridge.c) · [Small driver](solver-notes.md) · [Wide driver](reuse.md)

Each time A4 examines a fixed composite, the stated false-accept probability is at most $2^{-128}$ with fresh uniform coins. The measured path uses system randomness. The adapter sets the release's prime-expected flag and puts its diagnostic string pointer in thread-local storage so two workers can call the decision concurrently. The arithmetic and decision logic come directly from the three pinned source files. For the wide optimized path the small divisor comes from an exhaustive sieve of Eratosthenes, so precisely one cofactor needs a primality verdict. In the short race more than one branch may submit a candidate. A caller asking for an exact result can select the A4-plus-proof policy. [Source and build pins](a4-build.json) · [Exact and probabilistic output contracts](solver-notes.md)

## Measured complete factorization on the wide products

All four columns in the table use the small-divisor proof and verify the remaining cofactor. Times are means of per-input medians on a single CPU thread in milliseconds. All four methods received the same numbers within a row. OpenSSL supplies its stock 64-round test through 2,048 bits and a stronger 128-round test at 4,096 and 8,192. The GMP column always uses 64 independently sampled bases. A4 and SQFT3 target a worst-case false acceptance of at most $2^{-128}$. [Individual timings and statuses](reuse-calls.tsv.gz) · [Paired intervals](reuse-ratios.tsv) · [Seysen, Proposition 20](https://eprint.iacr.org/2005/462.pdf) · [OpenSSL primality testing](https://docs.openssl.org/3.5/man3/BN_generate_prime/)

| Cofactor bits | Products | A4 | SQFT3 | OpenSSL | GMP MR64 |
|---:|---:|---:|---:|---:|---:|
| 512 | 16 | 0.247 | 0.834 | 1.203 | 1.881 |
| 1024 | 16 | 1.066 | 3.768 | 7.226 | 10.145 |
| 2048 | 16 | 5.789 | 24.744 | 50.548 | 72.273 |
| 4096 | 8 | 43.431 | 174.416 | 759.183 | 491.837 |
| 8192 | 6 | 315.360 | 1,304.057 | 5,971.014 | 3,200.318 |

At 2,048 bits the speed ratios for A4 were 4.275× over SQFT3 (paired 95% interval 3.851–4.718), 8.732× over OpenSSL (7.894–9.640), and 12.485× over GMP MR64 (11.285–13.794). Across the five widths the lowest mean among the four measured policies was A4. The separate run that checked the small prime again also favored A4 at all five widths. Across that run's 16 inputs per width the median of the 15 per-block peak resident sizes was 3.48 MiB for A4, 3.12 MiB for SQFT3 and 2.95 MiB for MR64 on A4's Montgomery arithmetic. [Original three-policy comparison](wide-probable-summary.tsv) · [Peak RSS](wide-probable-rss.tsv)

The earlier paper's 80 large primes and five warmups were matched to their indexed chains by SHA-256. Each chain was independently checked again with PARI before reporting these numbers. A small separate exact run on two of the 2,048-bit products averaged 3,232 ms with A4 followed by the full FLINT proof and 3,227 ms with FLINT proof alone. The reported 5.789 ms A4 time above accepts a probable prime. The exact sample is too small to rank proof engines. [Independent certificate checks](wide-label-checks.tsv) · [Exact run](wide-exact-summary.tsv)

## Small cofactor policy and the cost of finding the split

The short driver supports the same A4 decision on each proposed factor. The guarded version first uses FLINT's conclusive small-number path below the published Sorenson–Webster bound, then uses A4 with its usual target. The control arms use precisely the same small-number shortcut before switching to SQFT3, Miller–Rabin, OpenSSL or the TIFA proof engine. Of 768 prime factors in the 384 new products, raw A4 reported 96 as proven prime and 672 as probable prime. All 384 products themselves were rejected in the separate classifier audit. The two prime factors of every measured product were independently proved. [Finite-range result](https://arxiv.org/abs/1509.00864) · [Guarded driver and compiler flags](guarded.md) · [Audit of actual A4 statuses](check-a4-result.json)

| Complete operation and population | A4 with guard, µs | SQFT3 with same guard, µs | SQFT3 / A4, paired 95% interval |
|---|---:|---:|---:|
| Validate a supplied split, fresh 384 | 16.261 | 25.031 | 1.539× (1.475–1.601) |
| Find and validate the split, single-thread general TIFA, fresh 384 | 513.557 | 521.379 | 1.015× (1.012–1.019) |
| Find and validate the split, two-thread width policy, fresh 384 | 357.762 | 366.843 | 1.025× (1.022–1.029) |
| Validate a supplied split, independent earlier 288 | 16.211 | 26.058 | 1.607× (1.536–1.684) |
| Find and validate the split, two-thread width policy, earlier 288 | 386.670 | 394.443 | 1.020× (1.017–1.024) |

The mean validation advantage over SQFT3 persists in both groups. For complete requests, finding the factor accounts for most of the elapsed time. In the first 384-input single-thread general run, median block peak RSS was 5.90 MiB for raw A4, 6.17 MiB for the A4 guard and 7.66 MiB for the guarded TIFA proof. The new standalone order proof for small cofactors, and exact FLINT and PARI controls that use the libraries' native guarantees without repeating the proof, are also provided. Among the matched exact validators in the initial 384-input single-thread general run, guarded TIFA proof averaged 543.5 µs, the experimental exact order checker 553.7 µs and FLINT validation 572.0 µs. A4 followed by a new exact proof averaged 615.1 µs. [Guarded means](guarded-summary.tsv) · [Paired ratios](guarded-ratios.tsv) · [Short RSS](rss.tsv) · [Order proof and exclusion test](proof.md) · [Native exact results](direct-summary.tsv)

For independent inputs at larger widths, the optimized wide A4 runner processed 77.33 complete products/s in one process and 186.84/s in four scalar processes on this machine, a ratio of 2.42×. Each batch contained the same 32 products, eight per cofactor width at 512, 1,024, 2,048 and 4,096 bits. Six rotated repetitions included process launch, the complete batch, output checks and clean exit. This measures throughput across different inputs. [Six paired batch repetitions](parallel.tsv) · [Batch runner](parallel.py)

## Reading and reproducing the results

The small experiment has 384 distinct synthetic products from two new seeds, 12 strata and a separate set of 12 warmups. The 80 complete search or replay configurations run in four rotations on each input. The warm inputs never enter the averages. All engines receive the modulus, with the explicit exception of the diagnostic replay that times only product and prime checks. The scheduler charges input-specific setup and waits for both threads to retire. Each paired ratio divides the sum of the reference latencies by the sum of the candidate latencies on the same inputs. Stratified bootstrap intervals resample entire inputs. A second experiment runs the direct exact public FLINT and PARI factoring interfaces with their native proof guarantees, then verifies the product. [Study design](protocol.md) · [Small observations](calls.tsv.gz) · [All classes](summary.tsv) · [Confidence intervals](ratios.tsv) · [Native exact controls](direct.md)

The wide sets are newly formed products of certified integers from the A4 paper and small primes. The comparators extract the same divisor from the modulus without a hint. The first run times both factor decisions. The optimized run reuses the small divisor's proof in every arm. Prime-test latency dominates on this input class. It takes additional work to find a factor on inputs with two large primes. The wide data cannot establish a speedup for that search. Verified hexadecimal factors and their per-call proof statuses are in the raw files. [Wide inputs](wide-inputs.tsv) · [Complete factor checks](wide-probable-calls.tsv.gz) · [Small-prime proof reused](reuse-calls.tsv.gz) · [Other arithmetic implementations](reuse.md)

The machine was an Apple M5 Max. The Rust and experiment C wrappers use scalar builds with compiler vectorization disabled. GMP, FLINT, PARI and OpenSSL use the pinned library builds. OpenSSL can use its native architecture-specific arithmetic. The benchmark rotates one timing workload at a time on a shared host without exclusive CPU reservation. The short timing workload was restarted after discovering that the operating system's process CPU counter can advance zero ticks during one fast replay. Those calls remain in the data with zero reported CPU and positive wall time. The change from the initial preflight to the final script replaced only the CPU lower bound in the timing assertion. The already completed wide probabilistic run used the original common script; its block runner was identical. [Initial small preflight](initial-freeze.json) · [Final short manifest](freeze.json) · [First wide manifest](wide-probable-freeze.json)

To embed the measured release, start from a checkout of the source revision linked above and an installed GMP. The native adapters described below use the same libraries and arithmetic as the respective controls. Run the commands from this directory. Each build directory is separate.

~~~sh
python3 -B a4_build.py "$PRIMALITY_CHECKOUT" "$GMP" "$A4_BUILD"
export A4PAIR_LIB="$A4_BUILD/liba4pair.dylib"
export PAIRPROOF_LIB="$PROOF/libpairproof.dylib"
export PAIRPROOF_REFERENCES="$REFERENCE"
export STOCKPROOF_LIB="$STOCK_PROOF/libstockproof.dylib"
~~~

After following the [small build](solver-notes.md) and [wide build](reuse.md), invoke a driver without a verifier argument for A4. To use the faster small-number policy, build the [guarded runner](guarded.md) and run it with no verifier argument. The small example factors decimal 91. In the wide executable each input is a hexadecimal integer on its own line. The last two columns give the prime statuses, with 1 for proven and 2 for probable. A proper split with a composite residual has residual status 0. An input outside the supported wide shape has no returned pair. For a requested proof, pass `a4_exact` to the corresponding runner.

~~~sh
printf 'retained1 5b\n' | "$SOLVER/runner"
printf '5b\n' | "$REUSE/runner"
~~~

The [panel generator](panel.py), [short benchmark](study.py), [wide benchmark](wide_study.py), [optimized comparison](reuse_study.py), [exact-output comparison](direct_study.py), [batch measurement](parallel.py), [equal-guard comparison](guarded_study.py), [guarded summarizer](guarded_summary.py) and [summarizer](analyze.py) accept `--help`. Fix inputs and binary hashes with each runner's `freeze` action before measuring. The same-process primality audit distinguishes actual A4 statuses from independent ground truth. [Correctness audit](check.md)
