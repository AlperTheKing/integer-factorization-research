# Counting the work in the two direct broad searches

The diagnostic builds a separate Rust library from the pinned broad-search source and its exact generated tables. It mechanically inserts counters at the original evaluation sites. It compares the direct library and its instrumented twin on every eligible formal and warm input from both wide panels. The returned divisor must then agree with all six corresponding resident results across caps and rotations. Outputs include an explicit bypass for any integer that the full solver does not submit to the probe. The original timings use the original library. [Frozen scalar search](broad_image.rs) · [Table construction](broad_image_build.py) · [Replay and source hash checks](broad_trace.py)

Each entered rule increments the rule counter. A residue request includes a cache hit or small-word operation; the large-integer reduction counter increases only when GMP computes a new remainder for a previously unused packed source word. A coset class is one visited image element. A candidate is one integer visited in that class, including candidates eliminated immediately. The survivor counter counts candidates greater than one that pass every auxiliary filter. The divisibility counter counts actual GMP divisibility tests, including checks on a possible prime from a wheel or filter modulus. A root call occurs only after a coset candidate passes divisibility and the program forms the exact quotient. A prime from a nonunit residue can split the number directly. The endpoint distinguishes a wheel prime, a filter prime, a certified coset candidate, an exhausted search and an outer-solver bypass. Independent factor multiplicities certify the extracted quotient on every coset success.

The per-family summary averages counts across all formal integers in that cell and records the largest observation for each counter. A bypass contributes zero to these means. Each per-input row identifies the panel, family, returned divisor and degree of a successful rule. These are work counts; timings and confidence intervals come from the uninstrumented complete solvers.

~~~sh
python3 -B broad_trace.py
~~~
