# Input-only dispatch on two disjoint mixtures

Freeze seeds 3,401,917 (I) and 3,402,143 (J). Per panel draw two scored inputs and one warm-up in each of four cells of each of eight families. Each family gets equal weight in the aggregate, and each cell gets equal weight within its family. These weights describe the experiment. The distribution of integers in applications is an independent question. The native process receives just the input integer. Factors, family, multiplier, base and degree are withheld. The labels record independently certified primes and their multiplicities. Primary quantities are complete verified latency per number and its paired ratio under identical resource caps. Report each panel and the family breakdown separately.

| Family | Distribution within the four cells |
|---|---|
| large-base | A 21-, 23-, 25- or 27-bit prime multiplies a power of the product of independent 31- and 33-bit primes. |
| above28 | Same construction using a prime multiplier of 29, 31, 33 or 35 bits. All three primes exceed the 28-bit search range. |
| uniform | Uniform on the entire fixed-width interval of 192, 196, 200 or 204 bits, including even integers and primes. |
| squarefree | Product of an 89-bit prime and distinct primes from 2 through 997. A random order of small primes determines the first product reaching respectively 256, 512, 768 or 1,024 bits. |
| mixed-small | Two distinct primes of 10, 12, 13 or 14 bits form the squarefree multiplier. The base contains a third distinct prime of that same width and a 31-, 32-, 32- or 33-bit prime. |
| inverse-small | A prime multiplier of 21, 23, 25 or 27 bits accompanies a base with a 10-, 12-, 13- or 14-bit prime and a 31-, 32-, 32- or 33-bit prime. The small prime in the base occurs repeatedly. |
| composite-multiplier | Two distinct primes of 10, 12, 13 or 14 bits form the multiplier and the base is the product of 31- and 33-bit primes. |
| rough-uniform | Uniform on integers of 188, 191, 192 or 196 bits conditional on coprimality to the product of primes through 97. Retain the first uniform draw satisfying this condition. The first two cells bypass the driver's 192-bit gate; the other two are eligible subject to the common perfect-power check. |

In the five planted families, each degree is uniform on the integers from 5 through 96, and the multiplier and base are coprime. The legacy generator supplies the unconditioned uniform, squarefree, large-base, above28 and composite-multiplier families. No size or timing inferred from a factorization may change a sample. Redraw solely for the stated distribution, duplicate primes within a planted construction, or exact integer collisions with earlier panels. Exclude all 1,668 earlier power-study inputs through G/H, and all previously accepted numbers in these panels.

For an independent-input parallel check select the first formal draw in each cell (32 inputs per panel) and keep the warm population fixed. This subset retains unsieved ordinary numbers, conditioned ordinary numbers on both sides of the native gate, and multipliers outside the range. Three rotations on identical shuffled input streams allow per-input median latency and fixed-batch throughput to be reported separately. A4 v2 must check every distinct prime returned, and the driver must reconstruct the original integer exactly.

The population manifest records the input rules and the source and archive hashes before drawing. The output receipt pins the two compressed files and records numbers of proved labels, per-family gates and overlaps. Regenerate or audit using the commands below. The audit tests the family predicates and rational integer arithmetic directly on the saved files.

~~~sh
python3 -B inputs.py generate
python3 -B inputs.py check
~~~
