# Extending the 28-bit multiplier search to all prime degrees through 127

Let $n=s b^k$, where $2\le s<2^{28}$, $b\ge 2$ and $k\ge 2$. The input to the search is just $n$. If $k$ has a prime divisor at most 127, the extended direct search is guaranteed to return a proper divisor. It covers every degree from 2 through 128, and arbitrarily large multiples of any of those prime degrees. On this search's unit path it certifies the exact power of the quotient by integer root extraction.

The original full schedule covers 108 of the 127 degrees from 2 through 128. Of the remaining 19, eighteen are prime and one is 4. Append a wheel for each missing prime. Within the tail, choose the next prime minimizing its worst-case number of candidate visits divided by its number of newly covered degrees through 128. Ties use fewer visits and then the smaller prime. The cost comes solely from the cardinality of its finite power image and its wheel modulus. The resulting order is 79, 41, 37, 67, 23, 59, 31, 29, 13, 127, 11, 19, 109, 17, 7, 2, 5 and 3. The degree-2 wheel covers 4. The prefix costs up to 31,444 candidate visits and the tail up to 767,428 more, for a total of **798,872** before secondary modular filters. Larger wheel indices can be inexpensive when the chosen moduli have small power images. This order minimizes a local cost per added degree under equal weights on integer degrees through 128. It gives no time-optimality guarantee. [Finite schedule and visit bounds](complete_plan.json)

## Guarantee

Pick a prime $p\le127$ dividing $k$. A degree-$p$ wheel is present because the prefix or tail contains each prime through 127. Write $n=s(b^{k/p})^p$. For any unit wheel modulus $M$, let $H$ be the image of the $p$-power map on its unit group. Inversion preserves $H$, so $s\bmod M\in nH$. The wheel enumerates every such residue up to the bound, including $s$. Each auxiliary unit-group filter accepts $s$ by the same argument. The checks $s\mid n$ and $n/s=(b^{k/p})^p$ then succeed. If a prime coordinate of a wheel or filter divides $n$, that prime is already a proper divisor since $n$ is composite. An earlier wheel can likewise return a different proper divisor. This guarantees *a proper split*. If $s$ is prime and all prime divisors of $b$ exceed the bound, the only bounded proper divisor is $s$, so return of $s$ itself is guaranteed. [Underlying exact search](broad_image.md)

The count is the sum of $|H|\lceil(2^{28}-1)/M\rceil$ over scheduled wheels. It bounds scalar candidate positions, including positions discarded by filters. Modular reductions, exact divisions, root extractions, table storage and setup have separate costs. GMP integer operations depend on the input bit length. On inputs with an uncovered exponent such as 131, or without this bounded multiplier structure, the longer search can miss after scanning its entire budget. For example, with $s$ prime near the upper bound and $b$ prime above it, the representation with $k=131$ has no valid bounded quotient-power candidate for these degrees. Downstream bounded Brent and the general factorization driver retain their original roles.

## Implementation and verification

Mode 0 of `libcomplete_sequence` runs the pinned full prefix and, on a miss, the new tail. Mode 1 also runs the pinned original Brent when both miss. A normal call stops at the first successful factor. The optional replay entry point records which stages actually ran. The algorithm receives no exponent, multiplier, family or oracle result. The tail library compiles the exact original scalar search source against the new tables. Library and table hashes, logical array storage and the number of packed reductions are recorded at build time. [Dispatcher](complete_sequence.rs) · [Builder](complete_build.py)

The independent oracle checks the complete tail images by local group arithmetic and compares the compiled decisions on boundary fixtures against their provable splits and misses. It exercises every degree from 2 to 128 at the largest prime multiplier below the bound, exponents above 128, a multiplier above the bound, ordinary inputs, nonunit coordinates, composite multipliers and aliasing. It compares the final fallback with a separate call to the original Brent binary. Exact factorization time on this input family requires a separate comparison with general and small-factor methods. [Independent checker](complete_check.py)

~~~sh
python3 -B complete_build.py --plan-only
python3 -B complete_build.py
python3 -B complete_check.py
~~~
