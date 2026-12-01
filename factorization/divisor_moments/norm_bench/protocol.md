# Prespecified independent-bit comparison

Generate 64 distinct products in each of the exact bit lengths 20, 24,
28, 32 and 36. Draw each factor independently and uniformly from the
list of primes of half the requested bit length, reject equal factors,
products of the wrong bit length, and products outside 1 mod 3. Reject
a repeated product. Use SplitMix64 from seed 0x9fc7751133ef20b1 and
rejection sampling for uniform bounded draws. The prime list comes
from an ordinary sieve. Keep the split/split and inert/inert populations
at their natural sampled frequencies. Freeze the manifest before timing.

Both functions receive only the product N. The Rust arm scans the
nonnegative coordinate y in increasing order through floor(sqrt(N/3))
and answers one at the first exact square N-3y², otherwise zero.
Use a universal quadratic-residue wheel modulo 2240 = 64·5·7 and a
second quadratic-residue test modulo 143 = 11·13 before the integer
square root. Generate the wheel once without seeing any input, record
its elapsed setup and storage, and give the resident factorization
library its normal reusable setup. Report resident time and panel
amortization separately. The other arm calls FLINT n_factor with
proved factors requested, then computes the actual divisor sum modulo
3 from the factor powers. Both arms return the same residue only.

Certify the manifest primes by integer trial division and validate every
result against the manifest formula outside the timers. On warm-up
exercise both outcomes with separate tiny inputs. In one single-thread
process make eight shuffled passes through all 320 products. Alternate
which arm goes first for each input across passes. Clock elapsed time
from entry through returning the residue, using black boxes at the
entry and exit. Keep timing and writing separate. Report the mean of
per-input medians, all pass ratios, and the bit-length and representation
subgroups. Cap the process at 120 seconds. Use stable Rust without
loop or SLP vectorization and the installed FLINT word library. No
concurrent timing experiments. A future experiment using a different
representation algorithm would need its own comparison.
