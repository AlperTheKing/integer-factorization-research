# Selecting interval polynomials from convergents

At k=1, with a budget of 64 intervals of 513 positions per input, selecting convergent bases split 12 of 132 balanced semiprimes. Scanning the same number of positions around the ordinary square root gave zero early factors. Actual complete factorization took 768.704 µs per input for the selected method, 505.733 µs for the contiguous method and 258.384 µs for direct classical-scored MPQS. The selected method split five inputs on the first seed and seven on the second. All were 72–78 bits. [Protocol](norm-protocol.md) · [Results by width and seed](../results/cfrac104-norm-summary.tsv)

For two consecutive convergents x/y and u/v of √N, set A=x²−Ny², B=xu−Nyv and C=u²−Nv². Their determinant is ±1, so B²−AC=N. For every integer t, the signed norm F(t)=At²+2Bt+C has known modular square root tx+u mod N. Its value at the real vertex is −N/A. On a symmetric interval of radius R about that vertex the largest absolute value is minimized in the continuous model at |A|=√(2N)/R. The algorithm examines disjoint blocks of R successive convergents, choosing the closest leading coefficient by |R·|A|−⌊√(2N)⌋|. It rounds the vertex to the nearest integer and sieves each t in the resulting interval.

The timed kernel uses only the signed complete-quotient coefficients and modular numerators. For a split odd prime p not dividing A, mark the two roots (−B±√N)/A mod p. If p divides A, solve the linear congruence. Test both parity classes at p=2. Remove every power of each marked prime and emit smooth values and values with a residual below 128 times the last factor-base prime. All families use the same 73-prime base, residue-root cache and square-relation collector. Their shared collector and modulus-independent root cache occupy 398,256 and 341,266 bytes on this build. The interval arrays occupy up to 24,624 bytes plus small tables and call frames. The direct sieve can run without these allocations. All input-dependent setup and successful or unsuccessful searches enter elapsed time. [Selection and sieving](norm_panel.c) · [Square-relation collector](../subsum104/relations.c) · [Shared allocation measurements](../subsum104/README.md)

At the largest budget the contiguous and selected searches respectively produced 232 and 1,106 smooth rows and 58 and 1,128 matched partials. The selected search used fewer total positions because it stopped on a proper factor on 12 inputs. There were no table-capacity drops. All five policies capped at 16 intervals had zero successes. Even free answers on the 12 successful inputs yield only 1.0266× with the measured direct control on misses. [Input-level timings and counters](../results/cfrac104-norm-bench.tsv)

The direct checker formed ordinary integer numerators and denominators, recomputed signed norms, trial-divided each norm, and reconstructed actual square dependencies. On 67 runs it matched all 1,829 accepted rows, their order, their cofactor and every stopping decision. A separate unrestricted-factorization audit enumerated all positions on nine width-stratified inputs. At 32,832 positions per input the selected intervals furnished 1,440 independent square dependencies and four factors, while the contiguous intervals had no dependencies. [Direct checker results](../results/cfrac104-norm-check.txt) · [Unrestricted audit](norm_envelope.md)

## Reproduction

Run here with the benchmark library paths and exported prefixes from the [main comparison](bench.md). Raw counters in the common driver occupy the following columns for this build. The field `k0` holds the number of polynomials and `k1` the largest base prime. The fields `cross_pairs` and `cross_dependencies` hold duplicate-source and capacity-drop counts.

```sh
out=/tmp/asal-norm-repro
mkdir -p "$out"
sh norm_build.sh bench "$FORMS_BUILD" "$out/bench"
sh norm_build.sh trace "$FORMS_BUILD" "$out/trace"
"$out/bench" < ../results/cfrac104-inputs.tsv > "$out/bench.tsv"
python3 -B norm_report.py ../results/cfrac104-inputs.tsv "$out/bench.tsv"
python3 -B norm_verify.py "$out/trace" ../results/cfrac104-inputs.tsv
```
