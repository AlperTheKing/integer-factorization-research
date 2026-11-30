# Rust signed quarter-moment multiplier selection

The portable Rust component chooses the signed multiplier for every SIQS initialization on the specified 132–192-bit domain. The existing C engine supplies its factor-base size and refinement divisor, and exports the complete positive modulus as up to six base-2³² words. Rust generates the squarefree multiplier list, ranks both signs with the fixed quarter-moment weights, applies the native shallow/refined or three-stage finalist policy, and returns the selected signed integer to the production factorization call. The signed polynomial geometry, sieve, matrix, thread schedule and common A4 verification continue to run through the same entry points used by the C quarter-moment control. [Rust ranking](rust_score.rs) · [Native integration and checks](rust_build.py)

For every candidate, the score is its sign-specific baseline plus the fixed contributions of the first requested number of eligible odd primes in increasing order. An odd prime dividing the multiplier gets the ramified contribution. Otherwise its quadratic character must match the signed character of the modulus for the split contribution to apply. Each candidate stores the number of accepted primes and the index of its next unexamined prime. When a finalist needs greater depth, Rust continues this ordered sum. When a later stage requests a smaller depth it restarts from the baseline, preserving the native stage's definition. For equal scores the earlier original candidate index wins. The secondary cascade retains tied or nearby finalists down to the frozen 0.05 gap.

The first 512 odd primes have an immutable build-time table of exact quadratic-residue bits for multiplier magnitudes below 512. The build uses Euler's criterion for every bit; after that prefix the scorer computes the same characters using binary Jacobi and continues generating primes. A per-request cache contains the full modulus's character and both weights for each reached prime. Neither cache changes the candidate pool or local score. Positive multiplier maxima of 255 and 511, the even-candidate boundary at 145 bits and the wider pool boundary at 167 bits are taken from the pinned mainline policy. [C quarter policy and build](native_build.py) · [Independent mathematical reference](theory_select.py)

~~~sh
python3 -B rust_build.py build
python3 -B rust_build.py check
export PAIRPROOF_REFERENCES=/private/tmp/qs-mainline-rust/quarter
/private/tmp/qs-widersign-runner/runner retained1 < moduli.hex
/private/tmp/qs-widersign-runner/runner retained2 < moduli.hex
~~~

The mount consists of the native `retained.dylib` and its `librust_quarter.dylib` dependency in the same directory. Its two external solver interfaces, `parallel_factor` and `native_choice`, are the same as the C control. The Rust compile uses the generic CPU target and disables loop and SLP vectorization. The macOS build uses the existing pinned GMP, compiler and msiqs references. An audit mount reuses the byte-identical C solver with a diagnostic Rust library that logs the actual selected multiplier at factorization time.

On the 801 distinct generated moduli, Rust and C agreed on the signed multiplier, factor-base size and refinement divisor in every case, including all 84 negative choices. They also agreed on 54 extra odd integers spanning 132, 144, 145, 146, 166, 167, 168, 191 and 192 bits. The audit ran two distinct 144-bit semiprimes, one for each predicted sign, through both thread caps. The four complete calls each logged the actual Rust scorer, returned the exact stored factors and passed A4 for both. [Build and release hashes](rust-build.json) · [Selection and dispatch checks](rust-check.json)
