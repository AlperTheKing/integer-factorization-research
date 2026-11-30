# Combining two workers' quotient certificates

The caller and a persistent helper scan disjoint sets of odd primes on the same immutable input X. Worker i returns its exponent vector and three summaries of the product Dᵢ of the powers it found: a lower log score Sᵢ, an inverse Jᵢ modulo 2⁶⁴, and a dyadic enclosure [Lᵢ2ˢⁱ,Uᵢ2ˢⁱ]. Neither worker computes a separate cofactor. The first 83 odd primes go to the caller and the other 84 to its helper. A normalized input that fits one word runs directly on the caller.

The two sets are disjoint, so D=D₁D₂ divides X and the full small-prime exponents are their concatenation, with the initial 2-adic exponent from the caller. Set S=S₁+S₂ and J=J₁J₂ modulo 2⁶⁴. Form lower and upper mantissas L₁L₂ and U₁U₂ at shift s₁+s₂. Normalize them by the same floor/ceiling rules as a serial update. Both products fit 128 bits since each input upper bound is at most 2⁶³. Positivity and outward rounding give a valid enclosure for D. The global score first tests whether the low word recovers X/D completely. On a miss, the merged enclosure tests whether the low word and the certified high word together determine X/D. A final miss builds D from the exact exponents and makes one exact division. The previous two-worker procedure computes X/D₁ and X/D₂ independently, then uses two more exact divisions to form their common remainder after both sets of powers are removed. [Underlying certificate proofs](theory.md) · [Merged enclosure](merge_interval.rs) · [Parallel implementation](merge_native.rs)

On the preceding 320 formal inputs the actual two-worker release took the low-word branch 260 times, the high/low branch 40 times, and the full-division branch 20 times. The early branch proportions measure the work avoided in quotient construction. Scanning the valuations, creating the worker, communicating the summaries, and validating the complete output still incur costs. [Observed branch counts and release identities](merge_check.json)

The separate validation program checked the new release and original interval release against an independent exponent vector and residual in 9,512 calls each, including aliasing of the input and residual, limb boundaries, powers, large rough remainders, invalid API arguments and simultaneous independent solver instances. A one-worker call to the new provider loads and invokes the original pinned dynamic library; the two-worker implementation creates its context on the first two-worker call. Cold comparisons must include that first call. The initialization of the read-only factor tables is shared within a two-worker solver instance, and each worker owns its mutable scratch. [Differential tests](merge_check.py) · [Source attachment and compiler command](merge_build.json)

Build and check this provider on the comparison host after building the original library.

```sh
python3 -B merge_build.py
python3 -B merge_check.py
```
