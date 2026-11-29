# Scalar interval search on the modular hyperbola

For odd N below 2¹⁰⁴, a positive multiplier k≤65,535 and a budget T, the four kernels inspect the same half-open interval [A,A+T), where A=⌈√(4kN)⌉. A successful square a²−4kN=b² gives (a−b)(a+b)=4kN. The kernels test both gcds with N and return the first proper divisor. A proper gcd(k,N) gives an immediate split for every positive budget. In particular the search also works when the multiplier shares a factor with N. Multiplier-based Fermat search goes back to Lawrence and Lehman. Hart analyzed short searches across multipliers. Hittmeir studied the hyperbolic residue sets as a sieve. [Hart](https://doi.org/10.1017/S1446788712000146) · [Hittmeir](https://arxiv.org/abs/2205.10074) · [Kernel](stage.c)

Set D=4kN. Every admissible a must make a²−D a quadratic residue, including zero, modulo every small modulus. For an odd prime p not dividing D, there are p−1 ordered solutions (a,b) modulo p, as a−b runs through the nonzero residues and a+b=D/(a−b). There are 1+(D/p) solutions with b=0. Consequently there are exactly (p+(D/p))/2 distinct admissible a modulo p. For p dividing D every a is admissible. In particular if D≡2 modulo 3, a≡0 modulo 3 is forced.

| Method | How it visits interval positions |
|---|---|
| Scalar | Enumerate one necessary congruence class a≡r (mod s) from the 2-adic and forced-modulo-3 conditions. Test each such a with square-residue filters. |
| Wheel | Look up the next admissible a modulo 960=64·3·5. Each of the 240 classes of D modulo 960 has one byte of jump per starting residue. The largest stored offset is 131, giving a maximum gap of 132 between successive admissible residues. |
| Direct masks | Intersect a 64-bit word for the modulo-256 condition with words for the odd primes 3 through 37. Each set bit names an a in the next 64 consecutive integers. |
| Compressed masks | Use the same local conditions on a progression a=r+st. A word now represents 64 consecutive t values and can span up to 1,536 raw integers. |

The compression table depends only on kN modulo 192. Enumerate the possible a modulo 768 satisfying the modulo-256 condition and the forced modulo-3 condition, when applicable. If a₀ is any of them, then s=gcd(768,{a−a₀}) and r=a₀ mod s. All surviving a lie in this class. The exact s values are 1,2,3,4,6,8,12,24. For an odd prime p coprime to s, multiplying a²−D by the square s⁻² lets the mask use a unit-step table for the normalized starting point a/s and normalized parameter D/s². If p=3 divides s, its complete condition has already been enforced. A rotated 256-bit ring handles powers of 2 without modular inversion. The two mask kernels therefore enumerate precisely the same modular survivors in the same order.

After traversal, all methods apply square-residue filters modulo 256, 63 and 65, then check the integer square and proper gcd. The initial square root uses an approximate double followed by exact 128-bit corrections. Within an interval a<√D+2³²+1, hence √(a²−D)<2⁴⁸ throughout the stated domain. Binary64 square root followed by nearest-integer conversion recovers every exact square root in this range; multiplication in 128 bits verifies it. The implementation uses scalar C11, an IEEE binary64 square root and compiler support for 128-bit integers. Shared tables occupy 279,176 bytes on the measured build. Searches use local scalars and at most eleven phase records. No N-dependent data persist between searches. [Interface and counters](stage.h)

An independent integer-square-root implementation tests every raw a on small inputs and wide fixtures. The 52,418 cases include 22,250 square-derived splits, 8,812 direct gcds and 21,356 exhausted searches. In 1,523 cases we repeat with the first success just excluded and just included. Separate checks cover every wheel entry, mask phase and dyadic stride condition. The same 209,672 method decisions passed a second build with address and undefined-behavior sanitizers. [Checker](stage_check.c) · [Raw counts](../results/hyper104-stage-check.tsv)

```sh
cc -std=c11 -O3 -Wall -Wextra -Werror stage_check.c -lm -o /tmp/hyper104-check
/tmp/hyper104-check
cc -std=c11 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined stage_check.c -lm -o /tmp/hyper104-sanitized
/tmp/hyper104-sanitized
```
