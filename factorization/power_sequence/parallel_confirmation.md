# Parallel confirmation of the extended degree schedule

This follow-up reuses the 36 G and 36 H integers, four warm and 32 formal inputs in each panel. The cap-one results on these panels were available when this design was fixed. Each arm has the same complete factoring driver, Brent rotation seed, and A4 v2 check for every distinct output prime. Compare the extended sequence with its earlier full-wheel/Brent version and the 8,192-step Brent control. Run three randomized rotations per panel. Measurements start after both the earlier F queue run and the G/H FLINT subset analyses finish.

For latency, reuse the resident single-request driver with FLINT thread caps of one and two. Each call factors one integer. The thread cap permits FLINT to use its pool; it does not parallelize the Rust probe or guarantee the second thread executes work. For each integer take the median of the three formal wall times, then average equally over the 32 integers. Report ratios between methods at each cap and within each method across caps. A paired stratified percentile bootstrap resamples the same eight input IDs within each of four multiplier widths, 10,000 times.

For queue throughput, use the established ready barrier and stripe the same shuffled 32 formal inputs over one, two or four separate cap-one processes. Every worker receives a warm-up before the formal timer starts. Timing includes writing formal inputs, returning complete vectors and process teardown. Each worker receives a different shard of integers. Record cumulative formal CPU, formal A4 calls, and the sum of individual peak RSS values as an upper bound for simultaneous memory. All comparisons pair whole batches by rotation. Report the geometric mean of three throughput observations and of paired ratios. Model-based 95% intervals on the log scale use Student's t with two degrees of freedom. With only three rotations these intervals are sensitive to outliers and do not measure uncertainty over a new set of inputs. Save the individual rotations.

The saved manifest covers the exact inputs, both measurement loops, the driver, A4, dynamically selected providers, the non-system shared library dependency closure, the static PARI archive linked in the driver, and the operating system build. Use the existing host builds. To reproduce the measured study, run the following commands here in order after the preceding studies finish.

~~~sh
python3 -B parallel_confirmation.py freeze
python3 -B parallel_confirmation.py run
python3 -B parallel_confirmation.py analyze
~~~
