# Full factoring on 104 unseen uniform integers

The fixed crossover solver improved on stock TIFA on both populations. On the primary 64 integers at 192–204 bits, stock time divided by crossover time was **1.056×** (paired 95% interval 1.032–1.094). On 40 integers at 160, 176, 208 and 224 bits, it was **1.024×** (1.012–1.082). The primary comparison with full upstream msiqs gave 1.025× (0.987–1.091), and the comparison with the fixed embedded solver gave 1.020× (0.981–1.085). These intervals leave the overall speed ranking open. All 2,912 requests matched their independent PARI labels and reconstructed the inputs, with 14,840 A4 checks, zero timeouts, zero failures and zero final PARI fallbacks. [Frozen protocol](challenge_protocol.md) · [Paired intervals and win counts](challenge_ratios.tsv) · [Verification](challenge_audit.json)

| Complete solver with common TIFA prepasses | Q/R mean request, ms | S/T mean request, ms | Q/R within 16 MiB | S/T within 16 MiB |
|---|---:|---:|---:|---:|
| Stock TIFA | 26.344 | 42.610 | 58/64 | 37/40 |
| Fixed crossover (513) | 24.940 | 41.595 | 58/64 | 37/40 |
| Fixed embedded (0) | 25.428 | 40.421 | 64/64 | 38/40 |
| Embedded below 144 bits (exploratory) | 24.985 | 41.753 | 58/64 | 37/40 |
| Embedded from 176 bits (resource-sensitive) | 24.993 | 39.682 | 64/64 | 38/40 |
| Full upstream msiqs | 25.576 | 40.532 | 64/64 | 38/40 |
| Full msiqs with q9 at 198–206 bits | 25.599 | 38.220 | 64/64 | 38/40 |

Times are means of the four-run external median for each integer. An input meets the memory threshold only when all four reported process peaks were within it. The 176-bit rule was faster than fixed embedded on both populations, by factors of 1.017 (1.006–1.040) and 1.019 (1.002–1.081). Its observed maximum was 14.95 MiB on Q/R and 16.28 MiB on S/T. Fixed crossover peaked at 31.88 and 48.69 MiB. The rule's 16 MiB training result therefore transfers to Q/R and misses two S/T inputs. [Per-panel timing, CPU and memory](challenge_summary.tsv) · [Per-input summaries](challenge_medians.tsv) · [O/P fit](selection_results.md)

The independent untimed replay recorded the actual terminal operands. On Q/R, 26 of 64 requests reached SIQS and none qualified for q9. On S/T, 16 of 40 reached SIQS and two qualified. The median for `t-208-4` (204-bit operand) changed from 568.20 to 521.14 ms. For `t-224-1` (203-bit operand) it changed from 578.08 to 532.40 ms. The S/T population ratio for upstream/q9 was 1.060 (0.998–1.077). These two requests account for 92.74 ms saved across the 40 per-input medians. The build uses the previously frozen q9 source and Rust dependencies. Comparing the compiler's two dependency lists gives 17 identical same-name project sources and one differing parallel-pool include, `psiqs_inc.c`, plus the provider-specific main sources `siqs.c` and `root_main.c`. The arm comparison measures the full historical variant, including these differences. [Route and factorization replay](challenge_routes.tsv) · [Per-source SHA-256 identities](challenge_provider_sources.tsv) · [Provider build and thread semantics](mainline.md)
