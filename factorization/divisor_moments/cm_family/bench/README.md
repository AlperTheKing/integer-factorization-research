# Several marked elliptic curves before Edwards micro-ECM

On the existing 144 balanced 48-, 56-, and 60-bit semiprimes, one, four and twelve sampled curves of invariant $j=0$ directly split **4, 8 and 18** inputs. A general short-Weierstrass family with the same starting coordinates split **4, 14 and 33**. In every width and pass the direct scalar YAFU Edwards service had the lowest mean extraction time. The solver received the input integer alone. All 4,032 complete results reconstructed the input, passed two A4 checks and matched the separate prime labels. [Frozen protocol](protocol.md) · [Raw timing rows](timings.tsv.gz) · [Full report, stage counts and pass ratios](summary.txt)

| Bits | Budget | CM / general direct hits | CM extraction / inclusive µs | General extraction / inclusive µs | Edwards extraction / inclusive µs |
|---:|---:|---:|---:|---:|---:|
| 48 | 1 | 2 / 4 | 8.09 / 54.87 | 7.72 / 55.22 | 4.94 / 51.68 |
| 48 | 4 | 5 / 13 | 17.07 / 64.45 | 14.84 / 62.17 | 4.94 / 51.68 |
| 48 | 12 | 14 / 29 | 37.37 / 84.82 | 28.55 / 75.47 | 4.94 / 51.68 |
| 56 | 1 | 0 / 0 | 15.39 / 63.48 | 15.33 / 62.65 | 12.09 / 60.19 |
| 56 | 4 | 1 / 1 | 24.31 / 72.35 | 24.56 / 72.62 | 12.09 / 60.19 |
| 56 | 12 | 2 / 3 | 50.24 / 98.12 | 49.96 / 98.03 | 12.09 / 60.19 |
| 60 | 1 | 2 / 0 | 18.97 / 66.06 | 19.44 / 66.02 | 16.05 / 62.92 |
| 60 | 4 | 2 / 0 | 28.34 / 75.63 | 28.82 / 75.47 | 16.05 / 62.92 |
| 60 | 12 | 2 / 1 | 55.34 / 102.35 | 55.68 / 102.56 | 16.05 / 62.92 |

Each width has 48 inputs. Times are arithmetic means of per-input medians over four interleaved passes. The extraction time includes curve and point construction, gcds, and any fallback. The inclusive time adds reconstruction and both A4 calls. The host used the same scalar Rust toolchain, native libraries and Edwards objects as the preceding study. Core affinity, frequency and exclusive machine access were uncontrolled. Reusing a public panel permits paired comparisons with earlier work. The timing protocol preceded the new run. [Widely used Edwards ECM construction](https://eecm.cr.yp.to/eecm-20100616.pdf) · [Machine and linked builds](../../octahedral/wide/README.md)

## Coverage and selection

In the equal-weight mix, the 12-curve CM front end with fallback averaged 47.65 µs to extract the factors, the general front end 44.73 µs, and direct Edwards 11.02 µs. The inclusive times were 95.10, 92.02 and 58.27 µs respectively. Sixteen of the 18 CM hits came from the final comparisons and two from exceptional arithmetic while building the tables. Of the 33 general hits, 30 came from comparisons, two during stage one, and one during table construction.

The twelve samples in each family are prefixes of fixed streams. Ten inputs split only by the CM prefix, eight by both and 25 only by the general prefix. The remaining 101 required the fallback in both cases. A post-hoc check evaluated all 13 ways to allocate a total of 12 curves between these two prefixes. All twelve general curves gave the largest hit count (33) and the largest idealized extraction speed ratio (1.1513×). All twelve CM curves gave 1.0853×. Even with all 24 available, the union covered 43 inputs for a ceiling of 1.2280× across the full panel. The calculation gives every known hit free extraction and pays the observed direct Edwards median only on missed inputs. This bounds choices from the measured prefix lists. Other curve families, new samples or shared work change the bound. [Calculation and width-specific results](summarize.py) · [Summary](summary.txt)

## Curve distribution and arithmetic

For each sample draw $x,y$ using a fixed pseudorandom stream with range rejection. At $j=0$ set $A=0$. For the general arm draw $A$ as a third value. Both use $B=y^2-x^3-Ax$, giving a marked affine point on $y^2=x^3+Ax+B$. This samples coefficient values with weight proportional to the number of affine points of the associated curve for fixed $A$. A proper discriminant gcd returns a factor. A sample singular modulo the entire modulus is redrawn. The general arm allows all values of $A$. The choice of a broader family and the ordinary coordinate rule both differ from the CM arm. This comparison measures the combined methods.

Stage one multiplies by $\operatorname{lcm}(1,\ldots,47)$. Stage two uses 20 giant indices $30k$ and four baby indices $1,7,11,13$. The CM family compares cubed abscissas and the general family compares ordinary abscissas. The Jacobian formulas include $AZ^4$ in the doubling slope when $A$ varies. An independent affine verifier compared 5,500 CM and 5,575 general group or scalar values, including each prime-power step, and checked the curve equations and discriminant classifications on the sampled small fields. [Rust arithmetic and sampler](curves.rs) · [Independent checks](check.rs) · [Timing harness](bench.rs)

Use the flags, A4/FLINT/GMP library directories and YAFU objects from the [wide build](../../octahedral/wide/README.md) to compile bench.rs from this directory. The following commands check the resulting binary and recreate the summary from the archived measurements.

~~~sh
/tmp/asal-cm-family-bench check
/tmp/asal-cm-family-bench bench ../../octahedral/wide/inputs.tsv > /tmp/cm-family-new.tsv
python3 summarize.py
~~~
