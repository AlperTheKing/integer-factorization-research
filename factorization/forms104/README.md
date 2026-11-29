# Factoring 72–104-bit products with binary quadratic forms

Combining four forms found a proper factor on 30 of 192 balanced semiprimes. Using the same first-stage exponent and trying each generator separately found three. The extra coverage was expensive. The four-form search followed by the quadratic sieve took 2,872 µs per complete factorization on one arm64 thread. Its matched sieve control took 243 µs. Both cohorts contained 96 synthetic products of two independently certified primes. The stronger searches reused these inputs after the initial experiment. [Certified inputs](../results/forms104-service-inputs.tsv) · [Complete four-form timings](cubebench.md)

| Search before classical-scored Kleinjung MPQS | Inputs split before fallback | Mean complete time, µs | Matched control, µs |
|---|---:|---:|---:|
| One generator, B=32, six squarings, k=1 | 0/192 | 248.704 | 239.153 |
| One generator per discriminant, B=512, residual order up to 65,536 | 28/192 | 957.017 | 239.100 |
| Four generators per discriminant, B=512, signed coefficients up to 8 | 30/192 | 2,872.148 | 242.851 |

Each row has its own paired control. Setup, attempts, complete fallback and factor output enter the timings. The last two rows try k=1,3,5,7 until the first split. They split 24 inputs in common, six only with the signed search and four only with the single-generator continuation. Even granting a free complete factorization on all 34 inputs and keeping the measured sieve time on each miss gives 223.159 µs against 242.851 µs, or 1.0882×. This ceiling applies to these success sets, inputs and fallback costs. The initial 17-method comparison covered 576 distinct integers across balanced, three-prime and uniform inputs. All 58,752 timed outputs passed full factor verification. [Matched cheap-stage measurement](bench.md) · [Single-generator continuation](strongbench.md) · [Per-input witnesses and combined ceiling](../results/forms104-cube-witnesses.tsv)

## How a relation reveals a divisor

For odd N, use the discriminant D=−kN when kN≡3 mod 4 and D=−4kN otherwise, after checking gcd(k,N). Work in the class group of primitive positive definite binary quadratic forms. An order-two class has a reduced representative (a,b,c) with b=0, a=b or a=c. The identities |D|=4ac, |D|=a(4c−a) and |D|=(2a−b)(2a+b), respectively, supply candidates for a proper gcd with N. Class-group factoring by this principle goes back to Schnorr and Lenstra. Lenstra and Pomerance later distinguished the relation-lattice approach from random class groups and examined assumptions in their analysis. [Schnorr–Lenstra, 1984](https://pub.math.leidenuniv.nl/~lenstrahw/PUBLICATIONS/1984c/artc.pdf) · [Lenstra–Pomerance, §§10 and 12](https://www.cs.umd.edu/~gasarch/TOPICS/factoring/rigorous.pdf) · [Stage arithmetic and tests](stage.md)

Choose the first four odd split-prime forms gᵢ. Let M be the odd part of lcm(1,…,B), Hᵢ=gᵢᴹ, and Uᵢ=Hᵢ raised to 2⁶⁴. For signed coefficients in [−8,8], hash the 289 left products U₀ᵃU₁ᵇ and look up the 289 inverse right products U₂⁻ᶜU₃⁻ᵈ. Equal reduced forms at the same discriminant give a relation. All duplicate keys are retained. Reconstruct the corresponding product of the Hᵢ and square until reaching the identity or an involution exposing a proper divisor. The per-attempt arrays hold 289 chain entries, 512 bucket heads and two tables of 68 forms. No input-specific tables carry over to another integer. [Search implementation](cube.c) · [Native arithmetic and memory representation](wordform.md)

For example, N=7,142,087,457,666,153,755,569, k=1 and B=32 give split primes 5,13,17,31. With signs as in the native implementation, the coefficient vector (4,−3,3,6) gives a word of exact order 6,300. Raising it to M leaves order four. Its square exposes 56,966,932,369, and the complementary prime is 125,372,512,801. At B=32 the single-generator attempts failed on every input, even with the residual-order limit extended to 1,024. [Witness certificates](../results/forms104-cube-witnesses.tsv) · [Individual order results](../results/forms104-order-summary.tsv)

## Independent checks

PARI supplied a candidate class-number multiple. For each of 3,072 generators we checked its exact order m by verifying gᵐ=1 and g^(m/ℓ)≠1 for every certified prime ℓ dividing m. These checks suffice independently of how the candidate multiple was obtained. To enumerate the generated subgroup's involutions, project each generator to its 2-primary part. In a dependence among their top involutions, replace a smallest-order participating generator by its product with suitable powers of the others. This preserves the subgroup and reduces that generator's order. Once the tops are independent, their products give the entire subgroup of elements of order dividing two. On 743 of 768 discriminants it contains an element exposing a proper divisor. On 54 of those discriminants no individual generator's top involution exposes one. Computing exact orders was an offline diagnostic. [Order and descent checks](order.gp) · [Per-discriminant certificates](../results/forms104-orders.tsv)

A separate PARI enumeration used the certified orders to project onto odd and 2-primary components and count the successful signed relations. It agreed with the native search on all 2,304 combinations of input, multiplier and smoothness bound. At B=32,128,512 the signed box split respectively 1, 11 and 30 distinct inputs, versus 0, 0 and 3 for single generators at the same first-stage bound. We also reconstructed each native witness with its original sign conventions. A separate small-input test exhausted 320,000 coefficient tuples. [Exact signed enumeration](../results/forms104-cube-oracle.tsv) · [Witness verification](cube_evidence.py) · [Small exhaustive test](../results/forms104-cube-check.txt)

## Reproduce the order and witness audits

Run from this directory with the library prefixes and loader paths used for the [complete benchmark](bench.md). These commands regenerate the mathematical evidence independently of timing runs. The mixture cost calculation uses the archived per-input timings.

```sh
out=/tmp/asal-forms-audit
mkdir -p "$out"
python3 -B order_audit.py ../results/forms104-service-inputs.tsv --gp "$PARI_PREFIX/bin/gp" > "$out/orders.tsv"
python3 -B order_summary.py "$out/orders.tsv" ../results/forms104-service-inputs.tsv ../results/forms104-service.tsv ../results/forms104-service-repeat.tsv ../results/forms104-service-probe.tsv > "$out/order-summary.tsv"
python3 -B cube_oracle.py "$out/orders.tsv" --gp "$PARI_PREFIX/bin/gp" > "$out/cube-oracle.tsv"
cc -std=gnu11 -O3 -I"$FLINT_PREFIX/include" -I"$GMP_PREFIX/include" -I"$MPFR_PREFIX/include" witness_seeds.c stage.c wordform.c -L"$FLINT_PREFIX/lib" -L"$GMP_PREFIX/lib" -lflint -lgmp -lm -o "$out/witness-seeds"
python3 -B cube_evidence.py "$out/orders.tsv" "$out/cube-oracle.tsv" ../results/forms104-cube-probe.tsv ../results/forms104-strongbench.tsv ../results/forms104-cube-bench.tsv "$out/witness-seeds" --gp "$PARI_PREFIX/bin/gp" > "$out/cube-witnesses.tsv"
```
