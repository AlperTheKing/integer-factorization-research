# Signed multipliers in a complete scalar SIQS search

The native solver keeps the original positive modulus $N$ in its linear algebra and gcd calculations. It uses the signed radicand $D=kN$ in its factor-base construction, quadratic polynomials and sieve roots. For $A>0$ and $B^2-AC=D$, the polynomial $F(x)=Ax^2+2Bx+C$ satisfies $(Ax+B)^2-AF(x)=D$. If $D<0$, then $F(x)>0$ for every integer $x$. A dependency with a square product still gives $X^2\equiv Y^2\pmod N$ and an opportunity to split $N$ by a gcd. The native odd-coordinate shortcut substitutes $x=2t$ in the same identity. The Rust driver verifies the recovered product and applies the project's A4 v2 at its 128-bit target separately to both factors. [Complete Rust driver](../cofactor_strategy/engine.rs) · [A4 entry point](../pairproof/a4_bridge.c)

The smooth leading coefficient, its Gray-code shifts and the dependency solver come from the self-initializing quadratic sieve. Factoring using negative discriminants also has earlier class-group constructions. Here the empirical question concerns the sign choice inside the ordinary square-congruence sieve. [Alford and Pomerance, *Implementing the self initializing quadratic sieve*](https://math.dartmouth.edu/~carlp/implementing.pdf) · [Lenstra and Pomerance, *A rigorous time bound for factoring integers*](https://www.cs.umd.edu/~gasarch/TOPICS/factoring/rigorous.pdf) · [Native multiplier implementation](https://github.com/milanje/tifa/blob/v0.5.2/lib/utils/src/funcs.c)

Let $W$ be the physical half-width, $h$ the coordinate stride, and $r=hAW/\sqrt{|D|}$. Ignoring the displacement of the polynomial center, the continuous mean log norm has sign-dependent term

$$
J_\sigma(r)=\int_0^1\log\left|r t^2-\sigma/r\right|\,dt,\qquad \sigma=\operatorname{sgn}(D).
$$

The target scales used here are 1.543 for $D>0$ and 2.331 for $D<0$. The optimized continuous model charges the negative sign 1.12565524633589 extra natural-log units. Each sign's native Knuth–Schroeppel score estimates the small-prime log gain, with a size penalty of half the natural logarithm of the multiplier magnitude. The adaptive rule selects a negative multiplier only when its expected gain exceeds this continuous penalty. It uses only $N$ and native public settings. The model omits finite-interval offsets, relation dependencies, and the distribution of partially smooth cofactors. [Frozen choices and scope](signed_native_protocol.md) · [Implementation](signed_native_pick.h)

| Mode | Signed multiplier and target |
|---|---|
| m0 | Unmodified retained SIQS, native positive multiplier and target |
| m1 | Native positive multiplier and 1.543 target |
| m2 | Native negative-magnitude winner from the score on $-N$, with a 2.331 target |
| m3 | Better of the native winners after charging the geometric sign penalty, with the corresponding target |

The experimental scale and sign apply at 72 through 128 bits. The general dispatch retains its original presieve and occasional early completions. The always-balanced dispatch sends the same balanced hint for every input, including asymmetric products. In TIFA 0.5.2 this removes the ECM/prestage budget in the tested range. Trial division, the input checks, and the native SIQS retry policy remain part of that complete path. The same four compiled objects are used byte-for-byte between the general and always-balanced providers for a given mode. The m0 release build independently compares all four recompiled objects with the retained archive. [Build](signed_native_build.py) · [Matched hint build](signed_native_balanced.py) · [TIFA dispatch](https://github.com/milanje/tifa/blob/v0.5.2/lib/algo/src/tifa_factor.c)

## Traces and square congruences

The untimed training audit covered all four modes, both hints and one or two workers, on the first training item in each of twelve width-and-shape cells. All 192 complete calls returned their certified pair. The general dispatch visited native SIQS in 80 of 96 calls. The always-balanced dispatch visited it in all 96. Checked against the signed discriminant were 18,339 polynomial initializations or Gray-code updates and 11,796,322 physical odd-prime root checks. The code additionally checks the native modular square root at every odd factor-base prime. The physical-root count excludes primes dividing the leading coefficient. [Training records](signed_native_audit.tsv) · [Native assertions](signed_native_check.h)

For the fresh confirmation set, the adaptive arm passed all 576 calls. The set contains 96 unconditional inputs and 48 inputs chosen by the public score. All 48 selected inputs visited the native negative sieve under either hint and worker count. On the unconditional panel the same was true for all 13 negative choices. The general dispatch bypassed SIQS on one of the remaining 83 products and the always-balanced dispatch entered SIQS on all 83. We checked 60,801 polynomials and 42,669,256 odd-prime roots in these confirmation calls. Every actual signed multiplier matched the input-only first-attempt prediction. Two-worker scheduling can change the number of polynomials processed before a factor is returned. [Confirmation records](signed_native_confirmation_audit.tsv) · [Diagnostic driver](signed_native_audit.py) · [Input-only interface](signed_native_lookup.h)

The first negative-selected case at each fresh width also ran an instrumented native linear dependency and gcd path. Its actual square roots $X,Y$, the selected dependency and its number of rows, the signed multiplier and both factors are recorded in hex where indicated. An independent integer check replayed $X^2\equiv Y^2\pmod N$ and $1<\gcd(X-Y,N)<N$ for all four. [Four gcd witnesses](signed_native_witness.tsv) · [Witness capture and replay](signed_native_witness.py)

~~~sh
python3 -B signed_native_build.py "$TIFA_STOCK" "$TIFA_EXPANDED" "$TIFA_RETAINED" "$REFERENCES" /tmp/signed-general
python3 -B signed_native_build.py "$TIFA_STOCK" "$TIFA_EXPANDED" "$TIFA_RETAINED" "$REFERENCES" /tmp/signed-qa --qa
python3 -B signed_native_balanced.py /tmp/signed-general "$REFERENCES" /tmp/signed-balanced
python3 -B signed_native_balanced.py /tmp/signed-qa "$REFERENCES" /tmp/signed-balanced-qa --qa
python3 -B signed_native_audit.py inputs.tsv "$RUNNER" /tmp/signed-qa /tmp/signed-balanced-qa "$A4PAIR_LIB" "$TUNING_GRID_DIR" "$EMPTY_GRID_DIR" /tmp/train-audit.tsv
python3 -B signed_native_audit.py signed_inputs.tsv "$RUNNER" /tmp/signed-qa /tmp/signed-balanced-qa "$A4PAIR_LIB" "$TUNING_GRID_DIR" "$EMPTY_GRID_DIR" /tmp/confirmation-audit.tsv --confirmation
python3 -B signed_native_witness.py "$TIFA_STOCK" "$REFERENCES" /tmp/signed-qa "$RUNNER" signed_inputs.tsv "$A4PAIR_LIB" "$TUNING_GRID_DIR" "$EMPTY_GRID_DIR" /tmp/signed-witness /tmp/witness.tsv
~~~

The numerical radii are coefficient targets, and the native algorithm chooses a nearby odd smooth integer. For physical elapsed time use the timed release binaries. Only the diagnostic object exports the input-only C function `int signed_native_choice(const char *hex)`. Configure the same native tuning directory as the driver and supply an odd positive modulus as hexadecimal text. On the pinned grids the function predicts the multiplier of the first SIQS attempt. The general dispatcher can find a factor before polynomial initialization, and native retries can change the factor-base size.
