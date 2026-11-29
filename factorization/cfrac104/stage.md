# Bounded continued-fraction splits

For an odd integer N below 2¹⁰⁴, expand √(kN) and take the successive convergents Aᵢ/Bᵢ. With i starting at zero and Qᵢ₊₁ the next complete-quotient denominator, the signed norm Aᵢ² − kNBᵢ² equals (−1)ⁱ⁺¹Qᵢ₊₁. Each norm therefore gives a relation modulo N with known square root Aᵢ mod N. This is the classical continued-fraction factoring method studied by Morrison and Brillhart. [Original paper](https://doi.org/10.1090/S0025-5718-1975-0371800-5) · [Scalar implementation](stage.c)

The native recurrence keeps N and the modular numerators in 128-bit unsigned integers. The complete-quotient denominators fit in 64 bits throughout the stated range. The multiplier score favors small k and positive nonzero quadratic residues of kN at odd primes through 31. Its full integer weights and the tie rule are fixed in the source. The best single multiplier uses the entire step budget. The two-multiplier schedules alternate convergents from the two best multipliers. Isolated collection gives each stream independent large-cofactor and parity tables. Shared collection uses the same tables for both, since both streams supply congruences modulo the same N. Their total budget counts both streams' convergents. [Registered policies](protocol.md)

We divide each magnitude by all primes up to the bound B and keep a residual up to B². A nonunit residual in that range must be prime. A second occurrence of a residual L combines with its first occurrence to put L into the square root, and the first occurrence remains available. Rows retain square roots on both sides of the relation, a 64-bit mask for prime-exponent parities and sign, and bits marking the streams participating in their construction. Eliminating a pivot removes equal prime parities in pairs and moves the corresponding prime to the square root. For a zero parity vector the implementation checks the congruence of squares and tries both gcds. A mixed-ancestry counter can include a stream whose exponents cancel during elimination. The independent replay recovers explicit source subsets for factor-producing dependencies. [Independent mathematical replay](oracle.py)

## Checks and memory

Across odd and even inputs from 1 through 2,048, the three modes returned 5,186 proper divisors in 6,144 attempts. A GMP implementation using unbounded convergent numerators and denominators confirmed the signed norm, modular numerator and complete-quotient recurrence at 49,056 steps. A further 43,232 checks covered the two-limb Montgomery product and division by small primes with precomputed modular inverses. AddressSanitizer and UndefinedBehaviorSanitizer passed the same checks and the full input memory replay. [Verification source](stage_check.c) · [Results](../results/cfrac104-stage-check.txt)

The per-input state is rebuilt on every call and its heap allocations are freed at return. In the 132-input, 8,192-step experiment, peak table allocations had maxima of 49,152, 40,960 and 49,152 bytes for single, isolated and shared collection. The corresponding mean peaks were 14,041, 11,962 and 12,738 bytes. These counts include the old and new hash arrays at each resize. The core automatic objects occupy a further 944 bytes for the arithmetic context, 6,176 for two collectors and 160 for two continued fractions on the measured ABI, plus stats and compiler temporaries. The fixed 54-entry trial division table is shared by all inputs. [Heap census per policy](../results/cfrac104-stage-memory.tsv)

Run from this directory with GMP installed. The timed scalar stage itself uses only the C runtime and math library.

```sh
cc -std=c11 -O2 -Wall -Wextra -Werror -I"$GMP_PREFIX/include" stage_check.c -L"$GMP_PREFIX/lib" -lgmp -lm -o /tmp/cfrac-stage-check
/tmp/cfrac-stage-check
/tmp/cfrac-stage-check ../results/cfrac104-inputs.tsv

cc -std=c11 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -I"$GMP_PREFIX/include" stage_check.c -L"$GMP_PREFIX/lib" -lgmp -lm -o /tmp/cfrac-stage-sanitized
/tmp/cfrac-stage-sanitized
/tmp/cfrac-stage-sanitized ../results/cfrac104-inputs.tsv
```
