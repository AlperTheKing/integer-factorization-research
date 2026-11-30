# Complete factorization after a bounded divisor probe

All probe methods first compute the maximal exponent using the same Rust stage as `hrust`. A positive integer of at least 192 bits with maximal exponent one is eligible for a divisor search. An ineligible input follows the existing hybrid policy. On a miss, PARI factors the original input. The `hrust` and full PARI controls retain their original factoring and verification policies. [Frozen experiment](residue_protocol.md) · [Changes to the hybrid driver](residue_driver.patch)

If a probe supplies a proper divisor, the driver first checks 1 < d < n and exact divisibility. GMP computes the largest m with dᵐ dividing n and the remaining integer r. The driver factors d and, when r > 1, r with the preceding hybrid method. It scales d’s factor exponents by m, combines equal prime factors across the two outputs, then calls A4 exactly once for each distinct reported prime and verifies their full product. This also handles composite d sharing primes with r. Primality checking and equality of the complete product have the same meaning in every arm. [Split arithmetic and native comparators](residue_driver_search.h) · [Common A4 and complete backends](native.md)

The three residue search arms call modes 0, 1 and 2 of the same Rust library. Initialization occurs separately for the selected mode inside the setup clock. The two bounded native controls each search for any prime divisor up to 1,048,575. The GMP arm builds products of 64 consecutive primes as tree leaves. It checks successively larger disjoint blocks by gcd, descends an intersecting block, then identifies a prime divisor within the final leaf. Coprimality with a block product excludes every prime in the block. The FLINT arm checks 2 and then uses its native limb-level first-divisor scan over the remaining prime indices. This is the exported kernel employed by FLINT’s bounded trial-factor interface. Both precompute their prime list at setup; the GMP arm also builds its product tree. [FLINT first-divisor scan](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/mpn_extras/factor_trial.c) · [FLINT trial-range routine](https://github.com/flintlib/flint/blob/7ba1360cd9a71a7a3e226c267dd713ab30e1d410/src/fmpz_factor/factor_trial_range.c)

The executable takes the same four command-line arguments as the original driver. For a residue method, set `RESIDUE_LIB` to the compiled library. Its method names are `res1`, `res2`, `resimage`, `trial`, `flinttrial`, `hrust` and `parifull`. Run `python3 -B residue_driver_build.py` to build the new executable in a separate directory. [Build and pins](residue_driver_build.json)

Each row retains the nine original fields, then adds the attempt flag, verified hexadecimal divisor (0 on a skip or miss), search nanoseconds, and number of subproblem factorization calls. The search interval includes validation of a returned divisor. The factoring interval on a hit includes removal of its full multiplicity, complete solution of the resulting subproblems including their power stages, and combining the output. The measured whole request also includes all A4 decisions and exact product reconstruction. Process setup and peak RSS include the method’s resident resources.

~~~sh
RESIDUE_LIB=/private/tmp/power-decomposition/libpp_hidden.dylib \
  /private/tmp/factor-power-residue/driver res2 1 \
  /private/tmp/power-decomposition/libpp_rust.dylib \
  /private/tmp/pairproof-a4-01/liba4pair.dylib
~~~
