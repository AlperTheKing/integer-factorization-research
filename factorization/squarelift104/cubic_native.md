# Direct cubic congruences on balanced semiprimes

A direct cubic collector found **8 fully smooth relations** among 4,325,376 integer values on 132 fixed 72–104-bit semiprimes. The degree-two control found **626** with the same multipliers, interval lengths and smoothness bound, a 78.25-fold difference in row count. Each collector's rows were linearly independent within their respective inputs. Neither supplied a dependency on the panel. The cubic prepass followed by the combined TIFA 0.5.2 fallback required 935.57 µs per input versus 174.33 µs for the same TIFA call alone. [Prospective protocol](cubic_protocol.md) · [Per-case arithmetic](cubic_cases.tsv) · [Individual timings](cubic_timing.tsv.gz)

## Collection and extraction

For degree d, look for unit relations tᵈ ≡ v modulo N by sieving v=tᵈ−kN near its real zero. For each of eight multipliers, the Rust implementation strips every power of every prime through 1021 at the polynomial's exact modular roots. It admits either sign of v and includes a sign column in the degree-two matrix. It retains the first instance of each identical rational tᵈ/v. The collector takes only N. The control uses the same fields, code, interval schedule and primes wherever the two degrees permit. Dixon described the congruence-of-squares factoring method. Pollard's use of cubic number fields produces square congruences using algebraic arithmetic. This experiment directly seeks cube congruences over the rational integers. [Dixon](https://pages.cs.wisc.edu/~cs812-1/dixon.pdf) · [Pollard, “Factoring with cubic integers”](https://www.cs.umd.edu/~gasarch/TOPICS/factoring/1993_Book_TheDevelopmentOfTheNumberField.pdf) · [Rust implementation](cubic_native.rs)

A nullspace vector over F₃ with representative weights 0, 1, 2 gives X=∏tᵢʷⁱ and a signed integer Y with Y³=∏vᵢʷⁱ. The program calculates Y modulo N from the full valuations divided by three, and checks X³≡Y³. The gcd of X−Y with N gives a proper split whenever X/Y is 1 at just one prime divisor. For example, N=143 gives 2³−143=−135 and 7³−143=200. The product is −27,000=(−30)³, and gcd(14−(−30),143)=11. Each row individually has a noncube right side. The Rust test exercises the collector and the signed extraction on this input.

For N=pq with distinct primes, the unit cube roots of unity form a group of dimension at most two over F₃. Replacing weight representatives by multiples of three leaves the root X/Y unchanged modulo N, since each tᵢ³/vᵢ equals 1 there. Thus the basis roots generate the entire image. If no single basis root splits N, omit roots that are 1 on both primes. Keep the first root nontrivial on both primes and compare every other such root to it and to its inverse using cross-multiplied gcds. Two that differ in their relative orientations produce a split. Otherwise the image is contained in a single one-dimensional subspace having no proper split. When p and q both equal 2 modulo 3, the image is trivial. The last condition applies to 33 of the 132 inputs, using the published prime labels retrospectively. [Input manifest](../tifa104/root_product-inputs.tsv)

## Exact single-row obstruction at every integer offset

Suppose t³−s³=kN>0 for integers t,s and k>0. Set g=t−s>0. The difference-of-cubes identity gives

    4kN = g (g² + 3(t+s)²),      g³ ≤ 4kN.

If the least prime divisor p of N satisfies p³>4kN, then 1≤g<p and gcd(g,N)=1, so the ordinary single-row extraction is trivial. Since g divides kN, it must then divide k. For balanced N=pq with q/p≤4, the sufficient condition N>1024k² follows from p≥√N/2. This holds for every integer t, including far outside the sieved interval, and does not assume s is positive or the row is smooth. For a unit row, if either prime equals 2 modulo 3 the cube map at that prime is injective, forcing it to divide g. Such a single-row cube cannot exist under the gap bound.

In this regime all integer solutions can be enumerated from the positive divisors g of k. For each, check that (4kN/g−g²)/3 is an integer square z². If g and z have the same parity, set t=(g±z)/2 and s=(±z−g)/2 using the same sign. Substitution verifies every reconstructed pair. In all 1,056 (N,k) cases the least prime verified the gap bound. Testing all 1,980 possible divisor gaps gave **zero** integer solutions, including nonunits and either sign of t. This part is an exact exhaustion across offsets. The finite collection experiment concerns multirow opportunities within the stated sieve budget. [Per-input certificates](cubic_single.tsv) · [Enumerator](cubic_study.py)

## Why the relation counts diverged

At a common offset h from α=(kN)¹ᐟᵈ, the quadratic norm is 2αh+h² and the cubic norm is 3α²h+3αh²+h³. At similar nonzero offsets the leading sizes grow as (kN)¹ᐟ² and (kN)²ᐟ³. Exact divisibility also depends on the multiplier and on local polynomial roots. The eight cubic smooth values occurred in eight different inputs, precluding any two-row combination. The quadratic control found a mean of 4.74 smooth values per input, spread unevenly across widths. Its rank also equalled its row count in every input.

| Bit widths | Inputs | Quadratic smooth rows | Cubic smooth rows |
|---|---:|---:|---:|
| 72–79 | 32 | 431 | 7 |
| 80–87 | 32 | 134 | 0 |
| 88–95 | 32 | 49 | 1 |
| 96–104 | 36 | 12 | 0 |

## Single-worker fallback comparison

Both arms returned the two certified prime factors on every one of their 1,056 calls without FLINT recovery. Both used the same linked combined 0.5.2 archive, the balanced-input hint and the established trained grid. The direct arm had a lower median on each of the 132 inputs. The means of per-input wall medians give a **5.37× slowdown** for this complete cubic prepass. Process start and construction of the cubic root tables were outside the input timers. The warmed root arrays store one unsigned 16-bit index per possible residue plus p+1 offsets for each prime p through 1021. Scores, row collection and modular linear algebra are scalar Rust. TIFA and its common native arithmetic dependencies are shared. These measurements describe this particular prepass, one machine, and the fixed synthetic panel. [Native TIFA build](../tifa104/root_product_study.md) · [Execution harness](cubic_study.py)

From this directory, set stock, package and the three library prefixes to the release 0.5.2 CMake build, the combined root-product/weighted archive directory, and the corresponding GMP, FLINT and MPFR installations. Choose a fresh output directory. The two complete timed paths are selected in the same linked executable. The checked archive SHA-256 was `b8a4d5f525b2ed5aaaaf38cc2f5a2f0349f34558d52c78e84048cf53d1e58d1c`, and the paired service was `2f85a1fb823d6e0a0e92c19a86917cbc56ce182e799cc8646f7962674ad390ec`.

~~~sh
python3 -B cubic_study.py build "$stock" "$package" "$gmp" "$flint" "$mpfr" "$out"
python3 -B cubic_study.py count "$out"
python3 -B cubic_study.py single
python3 -B cubic_study.py time "$out"
rustc --edition=2021 -O -C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp \
  --test cubic_native.rs -o "$out/tests"
"$out/tests" --test-threads=1
~~~
