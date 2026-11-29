# Two fixed CM elliptic curves for complete 72–104-bit factorization

Two separately seeded experiments used 1,152 integers each. Both curves produced independently verified additional factors on selected inputs. On the random holdouts the best measured fixed service processed the equal-weight mix in 192.70 and 191.59 µs/input. The fastest CM services took 312.00 and 296.21 µs on the respective corpora. For balanced two-prime products on the second corpus, direct Kleinjung MPQS took 273.71 µs. Its class-specific 10× target on that measurement is 27.37 µs. [Frozen protocol](../PROTOCOL.md) · [First timings](../results/cm104-summary.txt) · [Second timings](../results/cm104-isogeny-summary.txt)

## Matched comparisons

Every synthetic population contains 384 independently generated integers per experiment. One population draws uniform integers of a randomly selected width from 72 through 104. The other two use products of two or three balanced primes, conditioned on the chosen product width. Factor widths in the two-prime population range from 36 through 52 bits. Timed services receive only the integer and output its complete prime factorization with multiplicities. Each method has one warm-up and six interleaved calls per input. Times below are means of the per-input median wall times. Thread CPU samples and the full individual samples are archived. [Benchmark](../portfolio104/bench.c) · [Service dispatch](../portfolio104/service.c)

The specialized paths perform the same primorial reduction through 65521. A new curve is attempted on the first composite residual above 64 bits. On a split, each remaining part is completely factored. On a miss, the existing YAFU size policy with Kleinjung MPQS finishes the residual. Thus initial hits, which are often only partial answers, have a different meaning from completed-factorization times. The eight controls in the second experiment include direct MPQS after the common front end, the class-independent width-prefix policy, and the native FLINT and PARI routines. The first experiment instead used its method 2 slot for a single upstream Edwards table curve. [Pinned YAFU dispatch](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/autofactor.c#L2852-L2872) · [Controls and build versions](../batch104/README.md)

| First experiment, with size-policy completion | Initial splits, x₀=2 / 3 | Pooled time, µs/input, x₀=2 / 3 |
|---|---:|---:|
| Ordinary coordinates, j=1728 | 59 / 60 | 312.00 / 314.07 |
| Squared coordinates, j=1728 | 64 / 66 | 312.66 / 316.79 |
| One upstream Edwards curve | 138 | 309.67 |
| Size policy alone | — | 301.09 |

The curves reached 949 composite residuals. Squaring added 5 and 6 initial successes relative to the matched ordinary searches. The upstream curve is a practical control with its own parameters, B1=70 and nominal B2=1750. [Initial split audit](../results/cm104-hits.txt) · [Full raw timings](../results/cm104-single.tsv)

| Second experiment | Uniform | Three balanced primes | Two balanced primes | Equal thirds |
|---|---:|---:|---:|---:|
| Direct Kleinjung MPQS | 92.43 | 305.57 | **273.71** | 223.90 |
| Edwards default then MPQS | 79.89 | **133.46** | 836.62 | 349.99 |
| Width-selected curve prefix then MPQS | **60.65** | 170.00 | 344.12 | **191.59** |
| Size policy then MPQS | 73.56 | 136.28 | 653.43 | 287.76 |
| j=1728 folded, x₀=3 | 77.99 | 148.21 | 662.43 | 296.21 |
| j=1728 square indices, x₀=3 | 81.43 | 156.48 | 673.16 | 303.69 |
| j=8000 ordinary, x₀=2 | 78.43 | 147.95 | 665.01 | 297.13 |
| j=8000 mapped, x₀=2 | 79.66 | 149.92 | 665.67 | 298.42 |
| j=8000 wide ordinary, x₀=2 | 80.62 | 153.38 | 670.31 | 301.43 |

The second experiment reached 940 candidate residuals. With 200 ordinary pairs, the j=8000 curve split 57 or 60 inputs depending on the starting point. Adding 200 mapped pairs gave 59 or 62. Spending the same 400 pair comparisons on a wider ordinary scan gave 81 or 82. Some mapped hits were genuinely unavailable to either ordinary path. Relative to the wide scan the mapped paths gained 1 and 2 inputs, respectively, and lost 23 and 22. Among the 384 balanced two-prime inputs, the union of all ten initial CM searches covered two. [All 18 methods and both clocks](../results/cm104-isogeny-summary.txt) · [Paired gains and losses](../results/cm104-isogeny-hits.txt) · [Raw samples](../results/cm104-isogeny.tsv)

Fresh-process repeats on the same inputs gave 184.32 and 191.25 µs for the best pooled fixed policies. The fastest CM path on the second repeat took 295.61 µs. Direct MPQS again led for balanced semiprimes at 274.21 µs. The first corpus showed larger absolute variation between processes. The repeats have identical panel hashes and add no new inputs. [First repeat](../results/cm104-repeat-summary.txt) · [Second repeat](../results/cm104-isogeny-repeat-summary.txt) · [First raw repeat](../results/cm104-single-repeat.tsv) · [Second raw repeat](../results/cm104-isogeny-repeat.tsv)

## Mathematics and independent checks

Take Q=[M]P with M=lcm(1,…,64), P=(x₀,1), x₀ in {2,3}. For u=30k, k=2,…,51, compare [u]Q with [v]Q, v in {1,7,11,13}. Addition, doubling and the rational x-maps are evaluated modulo the input with scalar two-limb Montgomery arithmetic. A noninvertible denominator can expose a proper divisor. Products are tested in short blocks and saturated gcds can be replayed. This uses classical stage-two ECM and polynomial continuation techniques. [Montgomery](https://doi.org/10.1090/S0025-5718-1987-0866113-7) · [Brent, Kruppa and Zimmermann, §§8.2–8.2.4](https://maths-people.anu.edu.au/~brent/pd/rpb264.pdf)

For B=x₀³+x₀, the first curve is B y²=x³+x. Over the algebraic closure at a good odd prime the automorphism ι(x,y)=(−x,iy), i²=−1, satisfies ι²=[−1]. Matching squared abscissas adds x([u]Q)=−x([v]Q). For such a pair [u]Q=±ι[v]Q and [u²+v²]Q=O. Ordinary pairs give [u²−v²]Q=O. Thus either kind of finite pair implies equality of the **projective** abscissas of [u²]Q and [v²]Q. A same-curve implementation of ordinary Brent–Suyama degree two is therefore a particularly relevant comparator. It uses adjacent-point ordinate recovery and constant second differences for the giant sequence. This is a geometric implication at a prime. Across a composite, global zeros, different gcds in a block and exceptional denominators can change which proper divisor a program returns. [Scalar kernel](cm.c) · [Square-index control](square_index.c)

For B=x₀³+8x₀²+8x₀, the second curve is B y²=x³+8x²+8x. Quotienting by the subgroup generated by (0,0) gives coefficients −16 and 32; untwisting gives the x-map ψ(x)=−(x²+8x+8)/(2x). The map extends to the projective line at its poles. For h²=−2 the quotient followed by untwisting sends y to (1−8/x²)y/h³. The pullback of dx/y is h times dx/y. Direct substitution gives ψₓ(ψₓ(x))=(x²−8)²/[4x(x²+8x+8)], the doubling formula on the x-line. Thus the square of the endomorphism is either [2] or [−2]. Its differential has multiplier h²=−2, which selects [−2] in good odd characteristic. A finite mapped hit then has [u]Q=±ψ[v]Q, so [u²+2v²]Q=O. This also implies projective abscissa equality for [u²]Q and [2v²]Q. The converse fails, including at p=277, u=840, v=11 on both starting points. An ordinary square-index continuation with this weight is a mathematical comparator here. Its runtime has not been measured on the second curve. [Vélu's isogeny formulas](https://aghitza.github.io/publications/translation-velu.pdf) · [Independent map and counterexample](check_minus2.py)

Gemini 4 Neon xhigh independently reviewed this implication. It obtained the annihilator by applying the conjugate endomorphism u±vψ to (u∓vψ)Q=O, and observed that extra prime hits can saturate a composite gcd. The review covered this implication and its gcd interpretation. The measurements below were made locally.

Across the 2,303 distinct certified prime divisors of the reached residuals on the second holdout, the independent affine calculation examined 459,595 and 459,395 eligible finite pairs for the two starting points. It found 53 and 55 mapped pairs. Every one satisfied the weighted square-index implication. The weighted test additionally matched 141 and 157 pairs with finite squared endpoints. These are counts of prime-level pairs, with each distinct prime weighted once. [Census](../results/cm104-norm-census.tsv) · [Reproduction](norm_census.py)

The native j=1728 and j=8000 paths passed 1,826 and 2,745 independent test calls. For selected split inputs, the reference uses full affine group arithmetic over each prime and combines the events to predict the stage and divisor. There were 166 constructed ψ-only successes against both ordinary controls, including both seeds at each width 65–104. Exceptional inputs and powers also have tests. The square-index checker made 764 native calls and compared 3,186 affine coordinates, including 62 folded-pair inclusions. Independently, PARI proved primality of all 2,833 and 2,831 distinct factors in the two random corpora. [Native verification output](../results/cm104-native-verification.txt) · [First curve checks](check_cm.py) · [Second curve checks](check_minus2.py) · [Square-index checks](check_square.py) · [Corpus audit](analyze_hits.py)

## Conditional limits and costs

As a diagnostic, grant free **complete** factorization for any input where a registered CM front end returned a proper divisor. Charge the actual size-policy time on each miss. The pooled times improve by only 1.009× and 1.029×, respectively. On the second holdout an even more favorable calculation gives free solves on all 148 such inputs and charges the cheapest per-input median of all 18 complete methods on every miss. This gives 127.98 µs/input against 191.59 for the fastest fixed method, or 1.497×. For balanced semiprimes it gives 262.79 µs against 273.71, or 1.042×. The calculations describe these particular paths, parameters, costs and finite corpora. They leave the speed of untested algorithms open. [First diagnostic](../results/cm104-hits.txt) · [Second diagnostic](../results/cm104-isogeny-hits.txt)

Both experiments used one thread on the same arm64 host. Shared cold process setup, including unused contexts for some policies, took 6.76 and 6.69 ms. The common primorial tree initially owned 48,793 bytes. A separate allocator measurement for the warmed Kleinjung contexts gave about 2.43 MB. The CM methods have no persistent input-dependent precomputation. Curve setup, point tables and GMP denominator inversions all occur within the measured per-input calls. For this compiler, individual entry-frame sizes were 4,112 bytes (j=1728), 5,600 bytes (j=8000) and 4,640 bytes (square indices). The largest nested CM helper frame used 3,504 bytes. These frame sizes exclude library calls and do not measure peak process memory. [Arithmetic and dimensions](cm_internal.h) · [Shared allocations and build settings](../batch104/README.md)

## Where direct MPQS spends time on balanced two-prime inputs

We instrumented the pinned **scalar** Kleinjung kernels in a separate build, after the main comparisons. One direct call on each of the same 384 balanced semiprimes returned exactly the two independently certified factors. The timers divide time in one warm call into disjoint phases and retain the cost of the instrumentation. These measurements diagnose work inside the sieve. The direct service timings in the earlier table come from the uninstrumented binary.

| Width | Inputs | Sieving | Processing surviving candidates into relations | Gaussian elimination |
|---|---:|---:|---:|---:|
| 72–96 bits | 299 | 37.52% | 36.15% | 2.78% |
| 97–104 bits | 85 | 42.01% | 37.13% | 2.30% |

The scalar sieve processed 31,580 polynomials and 218,408 survivors. One input required a retry. Summed across the 384 calls, sieving used 39.50% and relation processing used 36.58% of instrumented elapsed time. If both became free and all other measured times stayed fixed, the gain in this diagnostic would be 4.18×. A way to use fewer polynomials or change the factor base can also affect other phases, so this calculation places no general bound on different sieves. [Per-input counters and phase timings](../results/cm104-kmpqs-phases.tsv) · [Instrumentation](kmpqs_profile.py)

We also reconstructed the exact parity columns of every full relation and every paired partial after each polynomial, preserving repeated prime indices. Across all 384 calls the offline nullity agreed with the native matrix solver at its stopping point. The first dependency arrived after a summed 28,787 of 31,580 polynomials (91.16%) and 198,486 of 218,408 survivors (90.88%). Three independent dependencies required 29,432 polynomials and 203,044 survivors. Some dependencies give only trivial gcds. Even if the first one always finished the factorization, retaining setup, scaling measured per-input collection phases by their fraction of polynomials and survivors, and granting free rank checks and recovery gives a **modeled** 1.167×. Work counts are exact for this stream; the model assumes proportional time per polynomial or survivor within an input. [Per-input rank, retries and work](../results/cm104-kmpqs-dependencies.tsv) · [Exact GF(2) replay](kmpqs_dependency.py)

A separate published way to change relation collection is Hittmeir’s Smooth Subsum Search, which generates candidates with several prescribed divisors. The paper reports about 10× at 30–40 decimal digits against Python SIQS implementations. Our 72–104-bit inputs have 22–32 decimal digits and the timing reference here uses scalar C. A native, matched-cost comparison would be needed to apply the published claim to this workload. [Hittmeir, paper and benchmark scope](https://arxiv.org/abs/2301.10529) · [Authors’ implementation](https://github.com/sbaresearch/smoothsubsumsearch)

## Reproduction

Use the build prefixes and pinned scalar YAFU checkout from the [preceding study](../batch104/README.md). Run the following in `factorization/portfolio104` with the PARI and GMP shared libraries on the loader path. For the repeat, run the two timing binaries again in separate processes with their default seeds.

```sh
out=/tmp/asal-cm104-repro
for variant in cm cm-probe isogeny isogeny-probe; do sh build.sh "$variant" "$out"; done
for variant in cm isogeny; do
  "$out/$variant" > "$out/$variant.tsv"
  awk -F '\t' '$8 ~ /^0$/ {print $4}' "$out/$variant.tsv" | "$out/$variant-probe" > "$out/$variant-probe.tsv"
  python3 -B analyze.py "$out/$variant.tsv"
  python3 -B ../cm104/analyze_hits.py "$out/$variant.tsv" "$out/$variant-probe.tsv" --gp "$PARI_PREFIX/bin/gp"
done
python3 -B ../cm104/norm_census.py "$out/isogeny-probe.tsv"
python3 -B ../cm104/kmpqs_profile.py build "$YAFU_SRC" "$out/qs-profile-build" "$GMP_PREFIX"
python3 -B ../cm104/kmpqs_profile.py run "$out/qs-profile-build" "$out/qs-phases.tsv"
python3 -B ../cm104/kmpqs_dependency.py build "$YAFU_SRC" "$out/qs-rank-build" "$GMP_PREFIX"
python3 -B ../cm104/kmpqs_dependency.py run "$out/qs-rank-build" "$out/qs-rank.tsv"
for unit in cm square_index; do
  cc -std=gnu11 -O3 -I"$YAFU_SRC/arith/limb" -I"$GMP_PREFIX/include" -c "../cm104/$unit.c" -o "$out/$unit.o"
done
for check in check_cm check_minus2; do
  python3 -B "../cm104/$check.py" "$out/cm.o" "$out/ecm/limb2.o" --gmp-lib-dir "$GMP_PREFIX/lib"
done
python3 -B ../cm104/check_square.py "$out/square_index.o" "$out/ecm/limb2.o" --limb-include "$YAFU_SRC/arith/limb" --gmp-include "$GMP_PREFIX/include" --gmp-lib-dir "$GMP_PREFIX/lib"
```
