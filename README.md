# Integer factorization research

This project tests ways to recover all the prime factors of an integer. The target is a reproducible 10–20× speedup over a competitive implementation on a stated class of inputs. The complete-factorization experiments have yet to establish that speedup.

## Study design

The experiments cover uniformly sampled integers, products of three primes, and balanced semiprimes formed from two primes of similar size. For the 72–104-bit semiprime benchmarks, each method receives the same integer and runs on one CPU thread. The timer includes input-specific setup, retries and any fallback needed to return both factors. The harness checks the factors against independently certified primes. Separate tests count how many sieve positions are needed to recover a factor and report memory use. [Experiment protocols](factorization/PROTOCOL.md)

The standalone MPQS uses Rust's standard library. A second implementation integrates scalar Rust kernels into TIFA's C library and shares its GMP arithmetic with the stock control. The kernel benchmarks use a generic Rust CPU target, disable loop and SLP vectorization, and start with one thread. Parallel experiments either distribute sieve polynomials for one integer or assign independent integers to workers.

## Findings

The expanded TIFA-based library reads polynomial roots directly and uses a precomputed per-prime hit count on larger factor bases. On a new 80-input comparison against stock TIFA, it won on all 80 balanced semiprimes. The official tuned control and expanded library averaged 231.594 and 213.100 µs at five widths between 72 and 104 bits. The built-in control and expanded library averaged 1,738.581 and 1,599.754 µs at five widths between 112 and 128 bits. In a separate 40-input wider batch, six independent workers reduced wall time from 19.737 ms for stock TIFA to 18.282 ms. [Final scalar benchmark](factorization/tifa104/joint_holdout.md) · [Six-worker benchmark](factorization/tifa104/wide_batch.md) · [Build the library and CLI](factorization/tifa104/fast_library.md)

A four-way comparison on the same 80 inputs included two independent implementations of SIQS. The expanded TIFA package had the lowest mean time at each of the ten widths. At 72–104 and 112–128 bits its speed ratios were respectively 1.099× and 1.089× against stock TIFA, 1.627× and 1.246× against embedded GMP SIQS, and 1.775× and 1.645× against TinySIQS128. Embedded GMP SIQS won on one individual 124-bit input. All 2,560 timed calls returned both certified factors. [Four-way results, settings and memory](factorization/tifa104/msiqs.md)

Two attempts to obtain relations sooner also explain limits of the current approach. With the SIQS multiplier and leading coefficient fixed, the polynomial shift preserves the complete-period small-prime divisibility distribution. Choosing a shift from its finite-interval score yielded 416 fully smooth survivors across 111 pairs, against 433 for the original ordering. A separate smooth-pair lattice search factored eight of 24 small controls but found zero fully smooth relations on the 80-input SIQS panel, including when a known divisor of each difference was enforced. [Polynomial analysis](factorization/tifa104/poly_bias.md) · [Lattice experiment and complete-service timings](factorization/sunit104/README.md)

The complete relation collector accounts for about 67% of narrow-input time and 82% of wider-input time in that library. On 16 inputs at 80 and 120 bits, we checked every sieve score in the first quarter of the ordinary half-interval sequence. Even after lowering the cutoff by eight score points, the 34,065 admitted rows had full parity rank on each input. No nonempty subset formed a positive integer square. Two independent arithmetic representations gave the same ranks. [Phase costs](factorization/tifa104/phase_budget.md) · [Exact dependencies and scope](factorization/tifa104/cofactor.md) · [Complete factoring benchmarks of the changed thresholds](factorization/tifa104/cofactor_gate.md)

Three scalar Rust changes to TIFA 0.5.1 reduced the time to recover both factors of 72–104-bit balanced semiprimes. With the official machine-tuned table applied to both builds, 132 new inputs averaged 253.057 µs for stock and 234.324 µs for the modified build under the default policy. With the balanced-input hint, the two times were 214.046 and 194.584 µs. Six fresh workers divided the 132 inputs among them and finished 1.033× and 1.028× faster under the respective policies. A separate holdout using built-in parameters gave single-thread gains of 1.076× and 1.111×. [Modifications and reproduction](factorization/tifa104/README.md) · [Tuned comparison](factorization/tifa104/tune.md) · [Built-in comparison](factorization/tifa104/tail_holdout.md)

On a fixed panel of 132 balanced 72–104-bit semiprimes, TIFA 0.5.1 completed a factorization in 252.238 µs on average, compared with 316.217 µs for classical MPQS and 335.095 µs for TinySIQS128 on one thread. In a separate direct comparison, the project’s complete Rust MPQS took 1,717.330 µs against 242.640 µs for TIFA. At six workers TIFA processed the complete batch 3.84× faster than the Rust implementation. An experimental class-polynomial shortcut sped up one intermediate calculation by 4.94× on small inputs. Its current form scan alone took 677.658 µs on the larger panel. [Complete reference measurements](factorization/hasse104/tifa.md) · [Class-value experiment and limitations](factorization/hasse104/scalar_bench.md)

Two quadratic polynomials chosen from the same field can expose both factors through an integer gcd. On 22 of 24 examined semiprimes we proved that a suitable pair exists within a specified polynomial family, using the known prime factors to certify existence. On all 24 inputs and 132 additional balanced semiprimes, such a pair requires at least one leading coefficient with 219,140 decimal digits or more. This explains why the explicit small-coefficient search missed even the certified examples. [Integral witnesses and search limits](factorization/doublequad104/README.md)

On a fresh panel of 132 balanced 72–104-bit semiprimes, classical MPQS averaged 319.146 µs per complete factorization and TinySIQS128 averaged 335.376 µs. In the 96–104-bit subgroup, TinySIQS128 averaged 608.519 µs and classical MPQS 624.421 µs. These rankings replicated those on an earlier 132-input panel. The benchmarks used one software thread, disabled both compiler vectorizers in both factoring kernels, and retained the system's installed arithmetic libraries. All 3,168 timed calls across the two panels returned the certified factors. Choosing Tiny from 96 bits upward projects a 1.36% reduction in mean time on the fresh panel. This projection uses the two executables' separate measurements. [Direct comparison](factorization/reference104/tiny.md) · [Literature and mathematical results](factorization/theory.md)

After fixing the Rust implementation, we tested it on 132 newly generated balanced semiprimes of 72–104 bits on an Apple M5 Max. Every call returned the certified pair of prime factors. [Rust experiment](factorization/rust104/README.md) · [Replication measurements](factorization/rust104/replication_summary.tsv)

| Task | One worker | Measured parallel result |
|---|---:|---:|
| Factor one integer with Rust MPQS | 1.678 ms | 0.897 ms with 6 workers (1.87×) |
| Factor a batch of 132 integers with Rust MPQS | 221.18 ms | 21.82 ms with 18 workers (10.14×) |

In the separate scalar benchmark, Rust MPQS averaged 1.696 ms per number and the established C MPQS averaged 0.290 ms on the same inputs. The C implementation was 5.86× faster. Adding the residue-selected elliptic-curve test before Rust MPQS raised its time to 1.722 ms. The tenfold result in the table describes batch throughput relative to the same Rust algorithm on one worker. [Matched scalar times](factorization/rust104/replication_paired.tsv)

We also ran both implementations through the same process-based batch driver. At 18 workers, the established C sieve returned 29,945 factorizations per second and Rust returned 5,821. Each method processed the same inputs in the same partitions and verified every factor pair. [Matched worker comparison](factorization/rust104/worker_control.md)

### Earlier experiments

- **Reusing the same modular roots.** On 132 balanced semiprimes, the fastest multiple-polynomial quadratic sieve (MPQS) variant that shared roots across several denominators took 248.88 µs per complete factorization. Using the ordinary denominator with the same relation collector took 241.85 µs. On a separate 66-input panel, the shared-root search split 15 numbers within its position budget. The ordinary sieve split 25 with the same per-input budgets. [Measurements and verification](factorization/homogeneous104/README.md)
- **Choosing a sieve multiplier.** On the same 66-input diagnostic panel, the minimum work across allocations to four candidate multipliers was always attained by one multiplier alone. Perfect advance knowledge of that choice would have reduced the pooled number of sieve positions by a factor of 1.066. [Work counts and scope](factorization/multimult104/README.md)
- **Choosing a method for smaller integers.** On uniformly mixed 40–56-bit inputs, testing products of small primes early took 1.626–1.645 µs per factorization across three seeds. The best fixed comparison method took 1.069–1.116 times as long. On products of three primes at the same widths, the Edwards elliptic-curve method led. [Single-input measurements](factorization/word56/README.md)

The full results include the input generators, measured times and commands to reproduce each comparison. [Research results](factorization/README.md)

## License

The original project code and its documentation are available under the [MIT License](LICENSE). Upstream code used by the build scripts and benchmarks retains its respective licenses.
