# Learned roots of residual cofactors in MPQS

Freeze two unused seeds, 105251 and 105263, before timing. Use bench_inputs.py to produce 66 balanced products per seed, two per width 72–104 bits, and PARI to certify both labels. Apply the same complete output checks, common classical warmup before each method, one warmup, six timed repeats, rotating order, and untimed counter collection as in bench_protocol.md. Each input starts with an empty cofactor cache even on a native retry. No cross-input tables depend on the factors. Compare independent classical and stock MPQS, patched but disabled classical MPQS, and the following preregistered patches on the identical classical kernel.

* With 16 cached residuals, promote offsets on either learned root class whose native scores are at most four log-base-two weights below threshold.
* With 64 cached residuals, use the same four-weight criterion. As a control, cyclically shift both root classes by floor(q/2). Report the actual numbers of candidate offsets and usable matching partials in each arm.
* With 64 cached residuals, test all learned-root offsets regardless of their native scores.
* Test a uniform four-weight relaxation at every offset as a control.

Retain the smallest eligible distinct residuals observed by the ordinary native hash table. For q not coprime to a polynomial's leading coefficient A, skip it. Native score bytes already having their high bit set are preserved. Record any native survivors lost to the existing per-polynomial capacity and verify every final pair. Compare average per-input median wall times, raw counts, both seeds and width strata. Make no extrapolation to other bit lengths or architectures.

## Independent-context replication and wider credits

After the first panel showed that 1,608 of 1,646 promotions with 64 cached roots closed a pair, freeze two new seeds 105277 and 105289, again 132 cases. Keep the original panel intact. Rotate separate conditioning contexts for classical and disabled kernels; time counter-free binaries, and retain the counted build for validation. Append the cache to the patched context to preserve field offsets. Compare classical, disabled, the original variable-division 16/4 policy, and a reciprocal-arithmetic implementation at (cache capacity, extra bits) = (16,4), (8,8), (16,8), (32,8), (64,8), (16,12), (64,12). Compare against an identically implemented cyclic-shift control at (32,8). Both 16/4 policies must have identical work counts on every input. These results are independent of the first two seeds. Use the same factor verification and aggregation.
