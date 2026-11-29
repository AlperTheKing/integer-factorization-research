# Smooth Subsum Search on 72–104-bit integers

Two cohorts of 288 fresh synthetic integers each were timed on one arm64 thread. Each cohort contains 96 uniformly sampled integers, 96 balanced three-prime products and 96 balanced two-prime products. Every method takes just the integer and returns all prime factors with multiplicities. On the balanced two-prime products, direct Kleinjung MPQS had the lowest mean time in both cohorts. An exploratory expansion exposed a size limit on the first cohort. Even with complete knowledge of all candidate factorizations, the expanded search could extract a divisor on 32 of the 96 products and on none of the 45 above 88 bits. [Protocol](../PROTOCOL.md) · [Exact counts](../results/subsum104-roots-evidence.tsv)

## Published method and implementation

Hittmeir uses subsets of factor-base primes to find arguments where a quadratic polynomial is divisible by several of them. His reported 5–7× advantage for 45–100 decimal digits was measured against a Python SIQS implementation. We ran his unmodified Python code separately on nine qualifying 30–31-decimal-digit products from the first cohort. All nine returned the certified factorization. Mean wall time was 73.422 ms per input. The compiled direct MPQS service on those same nine inputs averaged 0.545 ms. This comparison includes differences in language, implementation, and setup. The matched native comparisons below test the underlying approach on smaller inputs. [Hittmeir, Smooth Subsum Search](https://arxiv.org/abs/2301.10529) · [Pinned author code](https://github.com/sbaresearch/smoothsubsumsearch/tree/8dbaf6d39ab88a40380965d25ec2c363d7f27358) · [Nine paired observations](../results/subsum104-author-reference.tsv) · [Author program output](../results/subsum104-author-output.json.gz)

Write s = ceil(√N) and f(x) = (s+x)²−N. Our C adaptation uses 2 and the first 72 odd primes with usable roots. Each draw selects four distinct primes from the first 16 odd members. The author code uses size-dependent bases and draws with replacement before deduplication. Our original-representative variant retains the cumulative sign changes and the full or reduced step sizes, with 16 progressions per draw. The other three variants center the progression first, consider every matching representative in the centered interval, or inspect all 513 positions in that interval with an exact valuation sieve. The first three require matches at three distinct outer primes. The valuation sieve removes all base-prime powers of f(c+mt)/m and restores the factors of m in the relation. [Native generation](search.c) · [Valuation sieve](valuation.c)

All four variants share a collector with 74 parity columns for the 73 base primes and the sign. It admits a fully smooth value or one residual below 128 times the largest base prime. Equal large primes are paired using a reusable first occurrence. A dependency gives two possible gcds modulo N. On a miss the service finishes with direct MPQS. On a split it completely factors the children. All SSS services and the direct control use the same small-prime removal. No SSS variant recorded a capacity drop in the primary profiling run. [Collector](relations.c) · [Complete service](service.c) · [Per-input profile](../results/subsum104-profile.tsv)

## Complete factorization timings

The table gives mean wall time in µs per integer. Each cell averages the six-measurement median for each input. The two entries are the original and fresh-seed replication. Each measurement includes input-dependent setup and fallback. Each process warmed all methods before taking rotated measurements. Cold primary setup for the reusable SSS lookup and collector was 56 µs. They add 341,266 and 398,256 bytes respectively. The tree used for shared small-prime removal takes 48,793 bytes. The direct control can run without the SSS allocations. Wall and thread CPU samples, setup times and hashes are in the raw tables. [Primary timings](../results/subsum104-single.tsv) · [Replication timings](../results/subsum104-replication.tsv)

| Method | Balanced two-prime | All three populations, equally weighted |
|---|---:|---:|
| Direct Kleinjung MPQS | 250.740 / 270.021 | 181.967 / 201.428 |
| Width-based ECM/MPQS policy | 319.019 / 351.062 | 163.383 / 173.305 |
| SSS, original representatives, 1 draw | 266.112 / 288.441 | 199.687 / 221.135 |
| SSS, centered representatives, 1 draw | 263.675 / 286.435 | 198.270 / 219.508 |
| SSS, exact valuation, 8 draws | 851.686 / 869.596 | 661.980 / 691.270 |

Edwards ECM followed by MPQS led on three-prime products in both runs. The width-based ECM/MPQS policy led on uniform inputs and on the equally weighted mixture. FLINT, PARI, the upstream YAFU size rule and the remaining SSS schedules are included in both 14-method comparisons. The machine was shared, so differences of a few percent should be interpreted cautiously. [All primary comparisons](../results/subsum104-summary.txt) · [All replication comparisons](../results/subsum104-replication-summary.txt)

## What can these particular relations produce?

For the same first 96 balanced products we examined every CRT root for each divisor m of one fixed four-prime product M. With the centered root representative c, we used x = c+mt for every integer |t| ≤ 256. Using M and its four three-prime divisors gives 48 progressions. Using all 16 divisors gives 81, since the number of roots at an odd squarefree m is 2 raised to the number of its prime factors. The latter search visited 3,989,088 candidates in all, with 3,636,639 distinct absolute values |s+x| after deduplication within each input. The production implementation with 81 progressions averaged 631.385 µs per complete two-prime input, against 249.953 µs for the direct control in the same run. [Generation](all_roots.c) · [Twelve-method timings](../results/subsum104-roots-summary.txt) · [Production splits](../results/subsum104-roots-probe.tsv)

| Product width | Inputs | Production split before fallback | A divisor exists among all square dependencies |
|---|---:|---:|---:|
| 72–80 bits | 25 | 7 | 25 |
| 81–88 bits | 26 | 0 | 7 |
| 89–104 bits | 45 | 0 | 0 |

To compute the last column, the offline verifier completely factors each signed candidate (s+x)²−N. It checks signed exponent parity across **all** its prime factors. For N=pq with distinct odd primes, every unit dependency yields rational square-root ratios equal to ±1 in each prime field. It extracts a divisor exactly when those two signs differ. Under addition of dependency vectors, repeated rows change the ratio by at most a common sign, since (s+x)² ≡ f(x) modulo N. Thus the sign difference is a character on the binary kernel and checking a basis decides existence. Nonunits are checked separately. Another implementation tests the sign character using each field’s cyclic 2-power subgroup. Both checks agreed, and a separate exhaustive test checked the sign criterion on 35,584 subsets of 140 small signed relation sets. Only the offline checks receive the certified input factors. [Signed rank and gcds](unrestricted.py) · [Independent field test](unrestricted_oracle.py) · [Exhaustive test](../results/subsum104-character-test.txt) · [Per-input certificates](../results/subsum104-unrestricted-roots.tsv)

The number of distinct candidates also has a direct arithmetic check. Put h = gcd(f(x), M). The 81-progression family contains x exactly when |x| ≤ 256h+(h−1)/2. Indeed every admissible step divides h, the centered interval grows with the step, and h itself is included. For the 48 progressions, h must also contain at least three primes. Inclusion–exclusion counts the integers in each exact-gcd class. Pairing x with −2s−x removes duplicates with the same |s+x|. This calculation matched enumeration on every input in both families. [Counting program](envelope_count.py) · [Counts](../results/subsum104-envelope-count.tsv)

Granting free complete answers on the 32 productive inputs and charging the measured direct time on each of the other 64 yields 220.407 µs per input. That gives an upper speed ratio of 1.134× under those assumptions for these specific 81 progressions and this corpus. A separate diagnostic allowed up to 64 draws along each of the original four paths. Their observed splits covered 52 of 96 inputs in total. Granting those 52 answers for free gave 1.351× in that separate model. For one draw of the original complete strip, even unrestricted factorization of the 761,164 distinct candidate values yielded zero dependencies. Pooling original-eight, centered-eight and complete-one yielded productive dependencies on three inputs and an actual split on one. [81-progression cost model](../results/subsum104-roots-evidence.tsv) · [64-draw profile](../results/subsum104-profile-summary.txt) · [Single streams](../results/subsum104-unrestricted.tsv) · [Pooled streams](../results/subsum104-unrestricted-unions.tsv)

## Reproduction

Run in this directory with Python 3.10+ for analysis, 64-bit FLINT, GMP, MPFR, PARI/GP and the unmodified YAFU revision checked by the shared build script. Export FLINT_PREFIX, GMP_PREFIX, MPFR_PREFIX, PARI_PREFIX and YAFU_SRC. The original Python implementation has a separate pinned environment listed in its results. The offline audit fully factors millions of candidates and is excluded from every service timing. [YAFU build and pin](../batch104/build_ecm.sh) · [Native cross-check results](../results/subsum104-native-checks.txt)

```sh
out=/tmp/asal-sss-repro
for v in bench roots profile roots-probe unrestricted; do sh build.sh "$v" "$out"; done
"$out/bench" > "$out/main.tsv"
"$out/bench" --seed 104393 --seed 104399 --seed 104417 > "$out/replication.tsv"
"$out/roots" > "$out/roots.tsv"
for f in main replication roots; do python3 -B ../portfolio104/analyze.py "$out/$f.tsv"; done
python3 -B profile.py run "$out/main.tsv" "$out/profile" "$out/profile.tsv" --gp "$PARI_PREFIX/bin/gp"
python3 -B profile.py summarize "$out/main.tsv" "$out/profile.tsv"
awk -F '\t' '$2=="two-prime" && $8=="0" {print $4}' "$out/main.tsv" | "$out/roots-probe" > "$out/roots-probe.tsv"
python3 -B unrestricted.py "$out/main.tsv" "$out/unrestricted" --gp "$PARI_PREFIX/bin/gp" > "$out/unrestricted.tsv"
python3 -B unrestricted.py "$out/main.tsv" "$out/unrestricted" --gp "$PARI_PREFIX/bin/gp" --unions > "$out/unions.tsv"
python3 -B unrestricted.py "$out/main.tsv" "$out/unrestricted" --gp "$PARI_PREFIX/bin/gp" --expanded > "$out/expanded.tsv"
python3 -B envelope_count.py "$out/expanded.tsv"
python3 -B roots_evidence.py "$out/roots.tsv" "$out/roots-probe.tsv" "$out/expanded.tsv" "$out/unions.tsv"
python3 -B check_unrestricted.py
```

For the original Hittmeir program, run `author_reference.py UPSTREAM_CHECKOUT OUTPUT_TSV TRANSCRIPT_JSON_GZ` with the pinned packages in a separate interpreter. It selects the same nine inputs from the archived corpus, captures upstream output and checks every returned factorization against certified labels. [Runner and package versions](author_reference.py)
