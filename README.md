# Integer factorization research

This project tests ways to recover all the prime factors of an integer. The target is a reproducible 10–20× speedup over a competitive implementation on a stated class of inputs. The complete-factorization experiments have yet to establish that speedup.

## Study design

The experiments cover uniformly sampled integers, products of three primes, and balanced semiprimes formed from two primes of similar size. For the 72–104-bit semiprime benchmarks, each method receives the same integer and runs on one CPU thread. The timer includes input-specific setup, retries and any fallback needed to return both factors. The harness checks the factors against independently certified primes. Separate tests count how many sieve positions are needed to recover a factor and report memory use. [Experiment protocols](factorization/PROTOCOL.md)

The current implementation uses Rust's standard library. The benchmark uses a generic CPU target, disables compiler loop and SLP vectorization, and starts with one thread. The two parallel benchmarks use the same inputs. One distributes the sieve polynomials for a single integer among workers. The other assigns a different integer to each available worker. The earlier scalar C measurements provide an established external reference.

## Findings

Three scalar Rust changes to TIFA 0.5.1 shortened time per factorization on a separate, frozen panel of 132 balanced 72–104-bit semiprimes. At identical settings, the mean of per-input medians fell from 253.848 to 235.974 µs with the default policy and from 220.498 to 198.517 µs with the existing balanced-input policy. Six workers completed the same batch in 10.170 ms versus 11.381 ms for stock TIFA. [Modifications and reproduction](factorization/tifa104/README.md) · [Independent paired measurements](factorization/tifa104/tail_holdout.md)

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
