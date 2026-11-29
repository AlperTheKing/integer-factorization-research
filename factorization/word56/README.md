# Complete factorization of 40-, 48- and 56-bit integers

The primary population is uniform over integers of the indicated bit length. Each method receives the integer alone and returns every distinct prime factor and its exponent. The second population consists of products of three independently sampled primes, conditioned on the target width. The component widths are 14/13/13, 16/16/16 and 19/19/18 bits. These are synthetic, single-word workloads. The timed task includes factoring the entire residual.

## Testing a split obtained from multiplicative orders

The two general baselines are FLINT 3.7.0-dev `n_factor` and PARI 2.19.1 `factoru`. A shared single-threaded front end strips factors through 149 and checks primality and perfect squares. It then tries one of two FLINT primitives, bounded Brent or SQUFOF. On a missed split it calls the general FLINT factorizer. Three additional methods apply Pollard's p−1 test with or without recovery, or Williams' Lucas test, before the same Brent finish. Every method pays for output construction. [Shared front end](front.c) · [Native library wrappers](ref.c) · [PARI library manual](https://pari.math.u-bordeaux.fr/dochtml/html-stable/usersch5.html) · [FLINT algorithms](https://flintlib.org/doc/algorithms/number-theory/factoring-word.html)

The scalar test raises 2 to E = lcm(1,...,B) for B = 7, 19 and 47. It checks gcd(2ᴱ − 1,n) at each bound. The Lucas test uses the trace z + z⁻¹ = 3. For a prime factor p > 149 the discriminant 5 is nonzero modulo p. In the split case the order of z divides p−1. In the nonsplit case Frobenius exchanges z and z⁻¹, so the order divides p+1. The implementation uses word Montgomery arithmetic in each method. These tests and their group-order principles have established predecessors. [Pollard](https://doi.org/10.1017/S0305004100049252) · [Montgomery on Pollard and Williams methods](https://doi.org/10.1090/S0025-5718-1987-0866113-7)

The recovery variant applies only when the scalar gcd equals n. It starts again from 2 and tests E divided by a power of one prime at a time. For squarefree n whose local orders all divide E, a proper gcd exists in these tests if and only if two local orders differ. Indeed, for a prime power ℓʲ dividing E, a prime p divides 2^(E/ℓʲ) − 1 exactly when the ℓ-adic valuation of its local order is at most vℓ(E)−j. Differing orders can therefore be separated at a threshold. This is an application of Fermat–Euclid witnesses studied by Źrałek. [Źrałek, §4](https://arxiv.org/pdf/0707.4102#page=4) · [Order-test implementation](ladder.c)

For example, 43,739 = 191 × 229. The orders of 2 are 95 and 76. At B = 7 the gcd is one, but the stage value 2⁴²⁰ has order 19 at both primes. Merely raising that stage value to further powers yields gcd one or 43,739. At B = 19 the scalar gcd equals 43,739. Returning to the original base and using E/8 = 29,099,070 gives gcd 191. A separate Python oracle checked 6,012 calls on 2,004 constructed and random inputs. It uses integer modular powers, exact gcds and an independent companion-matrix implementation for the Lucas trace. [Independent oracle](check_ladder.py)

| Population | Bits | FLINT µs | PARI µs | Direct Brent µs | p−1 with recovery µs |
|---|---:|---:|---:|---:|---:|
| Uniform | 40 | 0.762–0.788 | 1.298–1.382 | 0.775–0.811 | 0.967–0.982 |
| Uniform | 48 | 2.132–2.381 | 4.278–4.730 | 1.532–1.812 | 1.934–2.008 |
| Uniform | 56 | 5.005–5.485 | 12.310–12.511 | 4.086–4.488 | 4.430–4.560 |
| Three primes | 40 | 0.638–0.656 | 1.178–1.286 | 1.983–2.093 | 2.524–2.588 |
| Three primes | 48 | 3.035–3.193 | 6.133–6.470 | 4.088–4.250 | 4.472–4.795 |
| Three primes | 56 | 7.573–7.721 | 9.386–9.912 | 7.767–8.043 | 8.666–8.984 |

Each range spans three run medians. Each seed uses 2,048 inputs per cell and seven rotations after warm-up. On uniform inputs the ratio of native FLINT time to direct Brent time was 1.29–1.42× at 48 bits and 1.17–1.34× at 56 bits, calculated within seed. Both approaches use FLINT primitives. General FLINT was fastest in all three-prime cells. At 40 bits the difference between FLINT and direct Brent on uniform inputs was under 3%. The host had other workloads. [Raw timings](../results/word56-full.tsv)

An untimed build counted 53,159 scalar stage attempts over both populations. The gcd equalled the residual 934 times. Recovery found a proper divisor on 932 of these. Brent calls dropped by 3.72% for uniform inputs and 1.69% for three-prime products compared with the same stage without recovery. The scalar stage still cost more end to end than starting Brent directly on the uniform 48- and 56-bit panels. Counts are per recursive split, so an input can contribute several attempts. Every input hash in this count matches the corresponding timing panel. [Event counts](../results/word56-profile.tsv)

## Fixed-width replication with prime interval and YAFU comparators

For a residual known to be composite and free of primes below 151, precompute the product P of the 993 primes from 151 through 8191. A single reduction P mod n and gcd with n isolates the product of the distinct primes in this interval that divide n. If the gcd equals n, test the individual primes to obtain a proper split. Its scalar control checks the same primes one at a time using word inverses. With either implementation, a miss proves every factor is at least 8209. Its descendants inherit this bound. Below 8209² a residual larger than one must be prime, and a known composite below 8209³ must have exactly two prime factors with multiplicity. We measured each interval method both with and without passing this information to its children. The general product/gcd idea is established in small-factor sieving. [Interval implementation](band.c) · [Bernstein on small factors](https://cr-yp-to.viacache.net/papers/sf-20020923-retypeset20220327.pdf)

The replication adds two specialized external comparators. Both are upstream scalar YAFU kernels compiled unmodified for arm64, with its arbitrary-input setting, the shared trial/primality front and Brent on a miss. The newer Edwards implementation includes an upstream p−1 prepass above 54 residual bits. Both upstream versions used their default parameter schedules. We recorded this thirteenth method in the protocol before running the fresh seeds. [YAFU micro-ECM](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/gmp-ecm/microecm.c) · [YAFU Edwards](https://github.com/bbuhrow/yafu/blob/aa04cda61605377f0bc1ea12c167d45aa9ebe0d0/factor/gmp-ecm/microecm_edw.c) · [Adapters](ecm_ref.c)

| Population | Bits | Native FLINT µs | Product + inherited bound µs | Scalar scan + inherited bound µs | YAFU Edwards + Brent µs |
|---|---:|---:|---:|---:|---:|
| Uniform | 40 | 0.730–0.791 | 0.574–0.649 | 0.579–0.653 | 1.587–1.738 |
| Uniform | 48 | 2.265–2.474 | 1.451–1.626 | 1.489–1.661 | 2.081–2.199 |
| Uniform | 56 | 4.789–5.333 | 3.919–4.109 | 3.974–4.301 | 3.007–3.010 |
| Three primes | 40 | 0.589–0.641 | 0.614–0.635 | 0.745–0.771 | 3.467–3.546 |
| Three primes | 48 | 3.133–3.219 | 4.145–4.391 | 4.159–4.429 | 3.125–3.169 |
| Three primes | 56 | 7.299–7.574 | 7.977–8.102 | 8.028–8.336 | 4.017–4.023 |

On the fresh uniform 40- and 48-bit panels, a product-interval variant placed first on every seed. The scalar interval control was generally close. At 56 bits our certified product implementation took 1.30–1.37 times as long as the upstream Edwards kernel on uniform inputs and 1.98–2.02 times as long on three-prime products. Both used the same small-prime front end. The 40-bit three-prime panel also aligns with the chosen cutoff because both 13-bit primes lie in the interval, while the 14-bit prime is above it. All 13 methods passed on all 36,864 inputs. The extra shared interval tables took 31 µs to initialize and occupy 19,330 bytes including allocated GMP capacity. The general libraries and YAFU also use their own internal data. [All 234 timing rows](../results/word56-holdout.tsv) · [Corresponding split counts](../results/word56-holdout-profile.tsv)

## A single decision rule on mixed widths

A new panel draws the bit length uniformly from the 17 integers 40 through 56 for each input. It includes widths absent from the tuning runs. The methods receive only the integer. Three policies use the same size threshold of 2^52. One switches from the product method to Edwards ECM using the original input size. Another chooses at each live residual. The third tries the product interval first and sends a miss to Edwards ECM if the residual is at least 2^52, then uses Brent on an ECM miss. All three propagate the proven lower bound when the certified interval path succeeds in excluding all its primes. ECM starts from a hash of its residual so that the same subproblem gets the same upstream curve sequence across all policies. The threshold and policies were frozen before the new seeds.

| Method | Uniform mixed widths, µs/input | Three-prime mixed widths, µs/input |
|---|---:|---:|
| Native FLINT | 2.494–2.566 | 3.684–3.772 |
| YAFU Edwards with shared front and Brent fallback | 2.214–2.273 | **3.370–3.420** |
| Choose on original input | 1.680–1.705 | 3.538–3.582 |
| Choose on live residual | 1.624–1.724 | 3.787–3.834 |
| Product first, then choose on a miss | 1.626–1.645 | 3.772–3.811 |

On uniform inputs native FLINT took 1.53–1.56 times as long as the product-first routing rule. Against the fastest of the 13 fixed methods on the same uniform seed the ratio fell to 1.069–1.116. Among all 16 methods this rule placed first on two uniform seeds. On the third the residual-size rule led by 0.15%. On each uniform panel the gap between product-first and the fastest other routing policy stayed below 4%, within the uncertainty of a host running other work. On three-prime inputs Edwards was fastest on every seed. Product-first took 11.4–12.7% longer. These results support modest gains on the uniform width mixture and leave the general 10–20× target open. All 16 methods passed on every one of the 49,152 mixed inputs. All 96 input hashes and medians were independently checked against the profile and raw samples. [All timed passes and width histograms](../results/word56-mix.tsv) · [Matched profile](../results/word56-mix-profile.tsv)

## Verification and costs

The reference factorization is a proposal from FLINT. A separate 12-base deterministic Miller–Rabin implementation checks every proposed prime in this size range, and exact divisions check multiplicities and final cofactor one. Each candidate output must match that verified factorization as an unordered set. This also checks FLINT itself. The first run verified 36,864 inputs with all seven methods. The shared front's fixed trial tables occupy 578 bytes. Library-wide caches are additional. The combined library initialization took 6.919 ms in this run, and trial-table initialization took about 1 µs. PARI was initialized with an 8 MiB stack capacity and prime-table limit 500,000. Setup and validation are outside the timed loop. [Harness](bench.c) · [Sorenson–Webster primality bound](https://doi.org/10.1090/mcom/3134)

## Reproduction

Build the four translation units below against 64-bit FLINT, GMP, MPFR headers and libpari. The library and include paths depend on the local installations. Run from this directory.

```sh
cc -std=c11 -O3 bench.c front.c ladder.c ref.c \
  $(pkg-config --cflags --libs flint gmp) -lpari -o /tmp/full-word
/tmp/full-word --count 2048 --seed 560101 --seed 560123 --seed 560149
cc -std=c11 -O3 -DWORD56_PROFILE bench.c front.c ladder.c ref.c \
  $(pkg-config --cflags --libs flint gmp) -lpari -o /tmp/full-word-profile
/tmp/full-word-profile --count 2048 --seed 560101 --seed 560123 --seed 560149
python3 check_ladder.py
```

For the replication, check out YAFU at aa04cda61605377f0bc1ea12c167d45aa9ebe0d0. Set YAFU_SRC to that checkout and set GMP_INCLUDE to the directory containing gmp.h. On systems where libpari is outside the compiler's default paths, add its include and library directories. Use the upstream objects built by the helper in a separate directory.

```sh
sh build_ecm.sh "$YAFU_SRC" /tmp/word56-yafu-objects "$GMP_INCLUDE"
cc -std=c11 -O3 -DWORD56_BAND -DWORD56_EDW \
  -I"$YAFU_SRC/factor/gmp-ecm" bench.c front.c ladder.c ref.c band.c ecm_ref.c \
  /tmp/word56-yafu-objects/*.o $(pkg-config --cflags --libs flint gmp) -lpari -o /tmp/full-word-band
/tmp/full-word-band --count 2048 --seed 560171 --seed 560183 --seed 560207
```

For the mixed-width experiment add `-DWORD56_MIX` to the same compile command, including the ECM adapter, then run the new binary with `--count 8192 --seed 560231 --seed 560257 --seed 560281`. Adding `-DWORD56_PROFILE` produces the corresponding untimed counters.
