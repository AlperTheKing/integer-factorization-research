# Prespecified quartic control

Use all 993 even integers from 64 through 2048, with positive inputs
`N = t⁴ − 10t² + 1`. Each arm returns all prime powers in ascending
prime order. The ordinary modulo-24 wheel tests all eight coprime
residues. The family wheel recovers t = floor(sqrt(floor(sqrt(N)))) + 1
from N, verifies its parity and polynomial value, and then tests 1
and 23. Other inputs take the ordinary wheel. Both wheels remove 2 and 3,
call the same FLINT word primality predicate on entry and after each
successfully extracted prime, then use ascending trial division.
The third arm is the standard FLINT word factorizer, n_factor.

Time all three in one single-threaded process, after an out-of-panel
warm-up. Sort FLINT's factors before recording extraction latency.
Record a second inclusive latency extending the extraction clock
through common positive A4 v2 verdicts and exact input reconstruction.
After each timed call compare ordered prime powers to an independently
certified reference generated before timing. Certify all distinct
reference primes once with ordinary exact trial division by a shared
Eratosthenes prime list, and also call A4. Record both A4 verdicts and
prime powers. Reference preparation, logging and disk writes are
outside both timers.

Six passes visit all inputs in deterministic pseudorandom order.
The six possible method orders occur once per input over these
passes. Summaries use sums of the six-run per-input medians and show
all six pass-level ratios. Fixed t ranges are 64–254, 256–510,
512–1022, and 1024–2048. Also split primes and composites. Report
raw timings and actual factorization results. Interpret only the
specified family, sizes, and implementations. Compilation uses
generic scalar Rust with vectorization disabled. Use the installed
standard optimized scalar native word library. Cap the executable
at 120 seconds elapsed, and do not enlarge the input family based
on observed times.
