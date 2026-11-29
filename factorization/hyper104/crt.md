# A periodic implementation of the hyperbolic sieve

The search seeks an integer a in [L, L+T), where L = ⌈2√N⌉, for which a² − 4N = b². It checks the integer factors (a−b)/2 and (a+b)/2. For a product of distinct odd primes just one sum gives a proper split, namely a = p+q. Hittmeir described the modular sieve and a two-list Chinese remainder theorem (CRT) algorithm. Our implementations vary how the congruence conditions are stored and the order in which the sum candidates are visited. His paper also describes a stronger discrete-logarithm search for semiprimes. [Hittmeir, Algorithms 4.3 and 6.1 and the end of §6](https://arxiv.org/pdf/2205.10074) · [Semiprime comparator](bsgs.c)

For a unit u modulo m, let Tₘ(u) be the set of residues x + u/x as x ranges over all units modulo m. For any unit c, Tₘ(c²u) = c Tₘ(u), since multiplication by c permutes the units. CRT combines the local unit square classes at coprime prime powers. We store one trace list per combined square class, together with the unit scales needed to recover every other list. We handle shared small prime factors before consulting these tables. Both factors of N are units at the remaining moduli, so every proper factor sum survives the filters. [Implementation](crt.c)

Write a = L+z+Wj, where 0 ≤ z < W is the first offset in an admissible left residue class modulo W. For the coprime right modulus V, the residue W⁻¹(L+z)+j must belong to W⁻¹Tᵥ(N) modulo V. In the short search W = 64·9·5 and V = 7·11·13. For more than 65,536 positions W = 256·9·5·7 and V = 11·13·17·19. Radix sorting or marking a bit per right residue allows each left progression to seek the matching range, including intervals that wrap past zero.

| Mode | Admissible left residues | Right-hand test |
|---|---|---|
| 0 | Build by local CRT | Build by local CRT, radix sort, range search |
| 1 | Build by local CRT | Build by local CRT, two-level bitmap |
| 2 | Scale square-class template | Scale template, radix sort, range search |
| 3 | Scale square-class template | Scale template, two-level bitmap |
| 4 | Scale square-class template | Intersect two precomputed periodic masks |
| 5 | As in mode 4 | Intersect a third periodic mask modulo 23·29 |

For the long window, mode 4 splits V into 11·13 and 17·19. For each modulus v and unit residue n it stores the periodic bit sequence for which Wh belongs to the trace set modulo v. The phase starts at W⁻¹(L+z). Each pair of word slices tests 64 consecutive quotient indices. Mode 5 adds the same necessary condition for a third coprime modulus. This can reduce integer square tests while preserving a genuine split. Across modes 0–4 the complete modular survivor set agrees. Within each common left progression the positions are examined in increasing order. Different templates can change how soon a successful offset is visited. [Native sieve](crt.c) · [Interface and counters](crt.h)

The original five methods share 346,036 bytes of immutable tables. The third mask costs another 138,808 bytes. The complete benchmarks charge per-integer setup and publish one-time table initialization separately. The independent checker exercised 37,335 original method decisions, including explicit wraparound witnesses, and directly counted all survivors in 2,378 exhausted small searches. A separate test verified 821,744 periodic word slices for the new modulus. Both checkers also ran with address and undefined-behavior sanitizers. [Original checker](crt_check.c) · [Original ledger](../results/hyper104-crt-check.tsv) · [Third-mask checker](ext_check.c) · [Third-mask ledger](../results/hyper104-ext-check.tsv)
