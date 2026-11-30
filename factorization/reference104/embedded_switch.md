# A fresh test of the 156-bit switch against embedded msiqs

On 64 new balanced semiprimes, the Rust width selector took **61.676 ms** per complete factorization on average, compared with **61.992 ms** for always using embedded msiqs. The speed ratio was **1.00513×**, with a paired 95% bootstrap interval of **1.00221–1.00772×**. This is a **0.51% reduction in mean elapsed time** for the equal-count mixture. The absolute saving was 0.316 ms per input. [Measured calls and verified factors](embedded_switch-calls.tsv.gz) · [Interval estimates and individual widths](embedded_switch-summary.tsv)

| Products | Count | Fixed embedded, ms | Rust selector, ms | Embedded / selector (paired 95% interval) | Faster with selector |
|---|---:|---:|---:|---:|---:|
| 128, 144 and 152 bits | 24 | 8.343 | 7.485 | 1.11469× (1.04631–1.17542) | 22/24 |
| 160, 168, 176, 184 and 192 bits | 40 | 94.182 | 94.191 | 0.99990× (0.99932–1.00053) | 13/40 |
| All eight widths | 64 | 61.992 | 61.676 | 1.00513× (1.00221–1.00772) | 35/64 |

At 128 and 144 bits, unconditional SIQS-first TIFA beat embedded msiqs on all 16 sampled products. At 152 bits the speed ratio was 1.061× with an interval of 0.955–1.166×. The five larger widths all used the same embedded library in both arms. They account for most of the total elapsed time and their aggregate interval includes parity. The result is specific to balanced products, the sampled widths and this scalar software and host. It measures resident single-thread latency. [Per-width data](embedded_switch-summary.tsv) · [Prior experiments across factor sizes](hybrid_shape.md)

With six independent worker processes, the selector processed 77.07 products per second, and fixed embedded msiqs processed 78.02. Their throughput ratio was 0.988 (95% interval 0.962–1.021). The selector scaled 4.84× over its own single-process throughput on the same 32 products. [Parallel procedure, verified factors and memory](embedded_switch_batch.md)

## Independent confirmation

The earlier four-way experiment suggested keeping the fixed 156-bit switch and choosing embedded msiqs as its high-width engine. Its original route had used mainline msiqs in that range. We froze the one replacement hypothesis, cutoff, two new generator seeds, software hashes, within-input ordering, primary statistic and the low/high controls before running the fresh panel. The actual Rust route calls SIQS-first TIFA below 156 bits and embedded msiqs at or above it. Its only feature is the bit length of the product. [Prior four-way benchmark](sieve_dispatch.md) · [Frozen protocol](embedded_switch-freeze.json) · [Router configuration](embedded_switch-route.cfg)

The 64 distinct products have two independently PARI-proven primes of equal bit length. The generator checked the products against earlier archived hexadecimal input manifests. One resident process received four adjacent pairs of factorization calls per product in shuffled input order. Each product saw both orders twice. Within each width four products started in each order per round. Two products from the previous panel warmed both paths before measurement. All **512 timed calls** returned the exact prime pair and used the expected engine, with **zero fallbacks**. The per-input timer includes Rust selection when applicable, native factorization, exact FLINT factor primality checks, reconstruction and sorting. Process startup and text transport occur outside it. The per-input statistic is the median of four timings. The interval resamples paired inputs within each width 4,000 times. [Certified inputs](embedded_switch-inputs.tsv) · [Measurement code](embedded_switch.py) · [Resident build procedure](sieve_dispatch.py)

To reproduce, build the shared resident service from the preceding four-way experiment and use the same PARI library for label certification. Pass a fresh result directory to the first command. The script verifies the three shared libraries and the resident executable against the archived digests. [Prior build instructions](sieve_dispatch.md)

~~~sh
for step in freeze measure summary; do
  python3 -B embedded_switch.py "$step" "$resident_build" "$libpari" "$results" || exit
done
~~~

The ordinary command-line runner accepts an unlabelled integer in hexadecimal on each line. With the four-way build from the preceding study the following passes only the first archived input to the selected solver.

~~~sh
awk -F '\t' 'NR==2 { print $4 }' embedded_switch-inputs.tsv |
  TIFA_TUNING_DIR="$resident_build/empty" "$resident_build/runner" "$resident_build" hybrid embedded_switch-route.cfg
~~~

For a new local build with different executable hashes, run the four-way freeze stage to create its matching manifest. Use a separate working copy of the benchmark sources and place that build's generated `sieve_dispatch-freeze.json` next to `embedded_switch.py` before running the three confirmation stages. This records and verifies the local build throughout the new run. The checked-in manifests identify the binaries used for the published times.
