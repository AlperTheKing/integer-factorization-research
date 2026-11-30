# Substituting a verified divisor after a Brent hit

The two post-Brent adapters use identical Rust dispatch code with a different default refinement provider. Mode 0 first searches with the original modular image. On an image miss it tries the original Brent probe, then attempts refinement of a Brent divisor. Mode 1 starts directly with Brent and initializes only Brent and the refinement provider. Each attempt has the same original seeded Brent parameters and the full driver verifies all delivered prime factors with A4. [Dispatch](refined.rs) · [Original probe contracts](sequence.md)

A successful refinement proposes a new divisor $c$ and certifies that $n/c$ is a perfect power. The adapter keeps the initial Brent divisor in the output and gives the refiner a fresh GMP temporary. It swaps in a successful proposal after checking that it is proper, different and divides the original integer. A miss or malformed proposal leaves the initial divisor available. The measured search clock includes the temporary, validation and any substitution. The subsequent full factoring pipeline still removes every copy of the selected divisor and factors both pieces. A raw adapter call permits an in-place output by maintaining a separate temporary for the original input. [Valuation provider and build](valuation.rs) · [Stock-comparator build and provider hash](refined_stock_build.json)

`SEQUENCE_REFINE_LIB` can override the compiled default. In the timed runs the valuation default is `libvaluation`; the comparison default is `libresidual_brent`. The build reuses the POSIX library loader and GMP layout from the frozen core adapter while its separate binary stays unchanged. The per-mode initialization charges the relevant libraries and their plans to setup. The process must start with the chosen seed before its first initialization. [Valuation adapter receipt](refined_build.json) · [Builder](refined_build.py)

The untimed entry point `pp_refined_replay(out, n, mode, status, original_brent)` returns the same verdict and divisor as `pp_hidden`. The three status integers record the image, Brent and refinement return codes in that fixed order. An uncalled step has status −2. The separate output records the original Brent divisor on a Brent hit and zero otherwise. Diagnostic writes are removed at compile time from the measured entry point.

Both adapters were checked against separate calls to the underlying libraries on 56 inputs in both modes. Checks covered a double miss, a hit from the first search, refinement success, retention of the original on a miss, aliasing and invalid input. Each substituted divisor was checked independently with GMP's perfect-power predicate on its exact quotient. For the 2,847-bit input $(2^{26}-5)(65537(2^{31}-1))^{60}$, both valuation modes first received 65,537 from Brent and then returned 67,108,859. The remaining quotient is exactly $(65537(2^{31}-1))^{60}$. [Valuation results](refined_check.json) · [Stock-comparator results](refined_stock_check.json) · [Independent test](refined_check.py)

~~~sh
python3 -B refined_build.py
python3 -B refined_build.py --stock
python3 -B refined_check.py
python3 -B refined_check.py --stock
~~~
