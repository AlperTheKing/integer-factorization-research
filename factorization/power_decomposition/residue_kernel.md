# Recovering a small divisor from power residues

The projection stage takes a positive integer and proposes a proper divisor between 2 and 1,048,575 inclusive. The search cap on the guessed exponent $k$ is 128. Its source of candidates is the equality $n=s b^k$, but the divisibility check makes it safe to run on every positive integer. It returns a candidate only after verifying $1<s<n$ and $s\mid n$ exactly. The stage declares a miss if it exhausts its finite schedule. [Implementation](residue.rs) · [End-to-end protocol](residue_protocol.md)

Suppose $t\in\{1,2\}$, $\lambda(M)\mid kt$, and $\gcd(b,M)=1$. By the definition of Carmichael's exponent, $b^{kt}\equiv1\pmod M$ and hence $n^t\equiv s^t\pmod M$. If $s^t<M$, the least nonnegative residue equals $s^t$ as an ordinary integer. For $t=1$ the stage tests this residue, and for $t=2$ it verifies an exact integer square and tests its root. These implications also hold whenever the particular base satisfies $b^{kt}\equiv1\pmod M$. The exact divisibility check admits incidental successes for other inputs.

For each $d=kt$ the builder uses the largest powers of odd primes $p$ with $p-1\mid d$ and exponent $1+v_p(d)$. The largest permissible power of two is 2 for odd $d$ and $2^{2+v_2(d)}$ for even $d$. These choices follow from $\lambda(p^a)=(p-1)p^{a-1}$ for odd primes and $\lambda(2^a)=2^{a-2}$ for $a\ge3$. The builder multiplies the selected prime powers in descending order and skips a multiplication when the product would exceed a native 64-bit word. The exponent of the resulting modulus still divides $d$, since it is the least common multiple of the exponents of the prime-power components.

After combining identical $(M,t)$ pairs the direct schedule has 48 rules and at most 22 distinct full-input word reductions. The combined linear/square schedule has 140 rules and at most 44 such reductions. A projected residue modulo a smaller divisor is obtained from the cached residue modulo a larger word. Rules are ordered by maximum multiplier reach and then by decreasing modulus. Candidates repeatedly obtained from different rules are checked through a small per-call cache. Replacement collisions may cause a repeated divisibility check. Both the cache and the computed word remainders belong to the current input. Selection uses public integer bounds only.

The direct and combined plan allocations occupy 1,456 and 3,920 bytes respectively on the comparison host. These counts include their native structure and backing vector capacities. The 2,560-byte pair of per-call stack caches and the dynamic library itself are separate. The third mode adds the bounded-image search after a miss of the first two projections. Every image candidate goes through the same proper-divisor check. [Frozen plan and binary sizes](residue_build.json)

## ABI and independent checks

Call `pp_hidden_init_mode(mode)` once for each mode used in a resident process to account for its table setup. `pp_hidden_bytes_mode(mode)` reports its logical plan storage. The normal entry point is `int pp_hidden(mpz_ptr out, mpz_srcptr n, unsigned mode)` with two initialized GMP integers. Modes 0, 1 and 2 select the direct, direct-plus-square and combined image searches. A hit writes the divisor and returns 1. The output remains untouched on a miss (return 0) or on invalid input (return -1). Input and output may alias. The compiled Rust uses generic scalar instructions and the common GMP library.

```sh
python3 -B residue_build.py
python3 -B residue_check.py
```

The checker recomputes the moduli independently from prime-power periods and validates the exact returned values of the first two modes against Python integer arithmetic. Its cases include all positive integers through 8,192, seeded longer inputs, and every exponent from 2 to 128 on seven small primes times a power of $2^{31}-1$. In the last family the tested small prime is the only divisor in the allowed output interval. The checker verifies the original integer divisibility of every positive result from all three modes. [Executable oracle](residue_check.py) · [Verification receipt](residue_check.json)
