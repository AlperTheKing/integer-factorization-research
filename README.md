# Integer factorization research

This project tests ways to recover all the prime factors of an integer. The target is a reproducible 10–20× speedup over a competitive implementation on a stated class of inputs. The complete-factorization experiments have yet to establish that speedup.

## Study design

The experiments cover uniformly sampled integers, products of three primes, and balanced semiprimes formed from two primes of similar size. For the 72–104-bit semiprime benchmarks, each method receives the same integer and runs on one CPU thread. The timer includes input-specific setup, retries and any fallback needed to return both factors. The harness checks the factors against independently certified primes. Separate tests count how many sieve positions are needed to recover a factor and report memory use. [Experiment protocols](factorization/PROTOCOL.md)

The timings below come from the original scalar C experiments. New candidates use Rust. The Rust comparison starts with one thread, then measures both the latency to factor one number in parallel and the throughput of a batch of independent numbers.

## Findings

- **Reusing the same modular roots.** On 132 balanced semiprimes, the fastest multiple-polynomial quadratic sieve (MPQS) variant that shared roots across several denominators took 248.88 µs per complete factorization. Using the ordinary denominator with the same relation collector took 241.85 µs. On a separate 66-input panel, the shared-root search split 15 numbers within its position budget. The ordinary sieve split 25 with the same per-input budgets. [Measurements and verification](factorization/homogeneous104/README.md)
- **Choosing a sieve multiplier.** On the same 66-input diagnostic panel, the minimum work across allocations to four candidate multipliers was always attained by one multiplier alone. Perfect advance knowledge of that choice would have reduced the pooled number of sieve positions by a factor of 1.066. [Work counts and scope](factorization/multimult104/README.md)
- **Choosing a method for smaller integers.** On uniformly mixed 40–56-bit inputs, testing products of small primes early took 1.626–1.645 µs per factorization across three seeds. The best fixed comparison method took 1.069–1.116 times as long. On products of three primes at the same widths, the Edwards elliptic-curve method led. [Single-input measurements](factorization/word56/README.md)

The full results include the input generators, measured times and commands to reproduce each comparison. [Research results](factorization/README.md)

## License

The original project code and its documentation are available under the [MIT License](LICENSE). Upstream code used by the build scripts and benchmarks retains its respective licenses.
