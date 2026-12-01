# A fixed CM curve before scalar Edwards ECM

On 144 balanced semiprimes, comparing cubes of x-coordinates split six inputs on the first curve, compared with four using ordinary x-coordinates at the same indices. Ordinary x-coordinates at cubed indices split eight inputs, including all six. YAFU's Edwards method split all 144 inputs on its own and finished faster at every width. Each arm returned the correct factors in all four timed passes. [Fixed protocol](protocol.md) · [Raw timings](timings.tsv.gz) · [Summary, overlaps and pass ratios](summary.txt)

| Bits | First-curve hits per 48, cube x / plain x / cube index | Extraction µs, cube x / plain x / cube index / Edwards | Inclusive µs, same order |
|---|---:|---:|---:|
| 48 | 4 / 2 / 5 | 7.96 / 8.24 / 8.98 / 5.07 | 57.44 / 58.57 / 59.17 / 54.95 |
| 56 | 1 / 1 / 2 | 15.60 / 15.36 / 16.77 / 12.47 | 66.38 / 66.77 / 67.68 / 63.25 |
| 60 | 1 / 1 / 1 | 19.84 / 19.76 / 20.89 / 16.35 | 69.01 / 68.99 / 70.24 / 65.62 |

Each time is the arithmetic mean of the per-input medians. Extraction includes any Edwards and FLINT fallback. Inclusive times add A4 checks on both factors and exact reconstruction. FLINT was reached zero times. The comparison used one calling thread, generic Rust Montgomery arithmetic, disabled loop and SLP vectorization, and the same native Edwards, FLINT and A4 builds as the [wide benchmark](../../octahedral/wide/README.md). CPU affinity and exclusive host use were uncontrolled.

## What the two extra hits measured

The same 48-bit input gave all three first-curve arms a factor from exceptional group arithmetic during table construction. All other first-curve hits came from coordinate comparisons. The extra two cube-x hits occurred on the 48-bit panel. Independent affine evaluation found exactly one witness among the 80 pairs at each identified prime. At $r=16{,}218{,}331$ the indices were $(60,11)$ and the x-coordinate ratio was $14{,}943{,}730$. At $r=15{,}707{,}569$ the indices were $(150,13)$ and the ratio was $12{,}184{,}509$. Both ratios are nontrivial cube roots of unity modulo the respective prime. [Inputs, evaluated coordinates and witnesses](witnesses.tsv)

The following post-hoc ceiling isolates how much perfect selection alone could improve this fixed cube-x screen. Give its six observed hits free extraction, skip the screen for free on the other 138 inputs, and pay their matched Edwards extraction times. The sum of Edwards per-input medians for all 144 inputs was 1,626,832 ns. The sum on the 138 misses was 1,574,582 ns. The resulting extraction throughput ceiling is **1.0332×**. The respective width-specific ceilings are 1.1104×, 1.0318× and 1.0124×. This bound uses the observed hit set and the measured Edwards costs. Changing the curve, coverage, or fallback changes the calculation. [Reproducible calculation](summarize.rs)

## Arithmetic and checks

For $Q=[\mathrm{lcm}(1,\dots,47)](3,5)$ on $y^2=x^3-2$, the linear table uses $[30k]Q$ for $1\le k\le20$ and $[j]Q$ for $j=1,7,11,13$. The cube-index arm forms $R=[30^3]Q$ and builds $[k^3]R$ by successive additions. At $k=1$ the current point and the first three forward differences are $R,7R,12R,6R$. The last difference is constant. The point at infinity has projective x-coordinate $[1:0]$. Cross differences equal to zero modulo the whole input are skipped. [Curve and stage-two code](curve.rs)

The Jacobian routines record every nonzero tangent y-coordinate or secant x-difference used as a denominator. A globally zero secant x-difference uses doubling or infinity according to the y-difference. A nonzero y-difference on that branch is recorded as well. Until the first recorded nonunit, each field component follows its ordinary group law. If a later operation sees incompatible field branches, the first nonunit remains in the batch. When the batch gcd equals the modulus, scanning its nonzero terms recovers a proper divisor. Thus the implementation can postpone gcds while preserving factors from exceptional operations.

The checked reference used affine field arithmetic and independent binary multiplication. It compared 5,088 points in the giant and baby tables and both choices of x-coordinate. It also exercised 225 composite additions across independently chosen CRT components and explicit tangent, opposite-point, infinity and full-product cases. [Checker](check.rs) · [Validation output](verification.txt)

## Reproduction

Build [bench.rs](bench.rs) in this directory using the flags and four native library/object directory variables in the [wide build instructions](../../octahedral/wide/README.md). The four-arm harness imports the exact scalar Montgomery arithmetic, Edwards fallback and A4 checker from that source. Use the following commands for verification, timing and reconstruction of the archived report.

~~~sh
rustc --edition=2021 -D warnings -C opt-level=3 -C target-cpu=generic \
  -C no-vectorize-loops -C no-vectorize-slp bench.rs \
  -L "native=$FLINT_LIB" -L "native=$A4_LIB" -L "native=$GMP_LIB" -l gmp \
  -C "link-arg=-Wl,-rpath,$A4_LIB" -C "link-arg=$YAFU_OBJ/microecm_edw.o" \
  -C "link-arg=$YAFU_OBJ/micropm1.o" -o /tmp/cm-first-curve
/tmp/cm-first-curve check
/tmp/cm-first-curve witnesses
/tmp/cm-first-curve bench ../../octahedral/wide/inputs.tsv > /tmp/cm-first-curve.tsv
rustc --edition=2021 -O -D warnings summarize.rs -o /tmp/cm-first-summary
gzip -dc timings.tsv.gz | /tmp/cm-first-summary ../../octahedral/wide/labels.tsv
~~~
