# Independent test of two factorization choices

Two early searches and two terminal sieves run inside the same complete solver. The original TIFA p−1 test comes first. One early policy then uses TIFA's native curves. The other uses deterministic Suyama curves in GMP-ECM at the matched native levels and counts. For a remaining terminal cofactor, the solver either stays in the paired TIFA sieve or switches to msiqs (with its existing q9 variant only if that residual has 198–206 bits). The implementation attempts that switch at each terminal call and can fall back to the paired sieve on the same cofactor. The reported PARI fallback counter covers unresolved factorization work sent to PARI. [Actual dispatch](cross.h) · [Complete validation and a forced terminal fallback](cross_check.json)

We froze two independent populations of previously unused integers before obtaining labels. AA/AB contain 64 original inputs across 176, 192, 208 and 224 bits. AC/AD contain 32 across 160, 200, 232 and 240 bits. Among these 96 draws, 45 are even and none is prime. The previous 2,308 integers were excluded. PARI proved 342 distinct expected primes and the products were independently checked against every original input. The four combinations plus direct stock TIFA and direct Rust Yamaquasi each return a complete multiplicity vector with A4 checks. [Population commitments](cross_population.json) · [Certified input labels](cross_inputs.tsv.gz) · [Prespecified comparisons](cross_protocol.md)

Request time runs from original-input submission to receipt of the reply after a warm-up on 3. Each per-input value is the median of four interleaved, order-balanced observations. Arithmetic means over the distinct inputs capture the tail cost of factoring a random integer drawn from that population. Each paired interval resamples the same integers at the original panel and bit width. [Method and binary hashes](cross_pins.json) · [Analysis code](cross_analysis.py)

## Whole-input results

All 2,304 requests finished within the limit, with 11,904 A4 calls and zero PARI fallbacks. For the two sample-leading configurations, the timed final A4 calls accounted for 0.423% of summed external request time on AA/AB (1,312 checks in four repeats) and 0.075% on AC/AD (672 checks). The first pair of columns shows mean request latency. The last two show the largest observed process RSS. [Summary including startup and CPU](cross_summary.tsv) · [Audit receipt](cross_audit.json)

| Complete service | AA/AB ms | AC/AD ms | AA/AB MiB | AC/AD MiB |
|---|---:|---:|---:|---:|
| Stock TIFA | 29.99 | 190.12 | 29.5 | 132.8 |
| TIFA early search, paired TIFA sieve | 27.93 | 188.10 | 29.8 | 133.2 |
| TIFA early search, msiqs terminal | 29.34 | 154.34 | 14.7 | 25.4 |
| GMP-ECM early search, paired TIFA sieve | 39.79 | 240.06 | 30.3 | 134.2 |
| GMP-ECM early search, msiqs terminal | 41.01 | 202.87 | 15.2 | 26.5 |
| Complete Rust Yamaquasi Auto | 137.27 | 813.38 | 37.2 | 43.6 |

On AA/AB the original early search with paired TIFA sieve led all six by mean latency. Stock TIFA took 1.074 times as long (paired 95% interval 1.045–1.104). The paired solver finished earlier on 57 of 64 inputs. On AC/AD the original early search with msiqs led by mean latency. Stock TIFA took 1.232 times as long (1.065–1.292), although msiqs finished earlier on only 17 of the 32 inputs. Omitting any single input preserved both comparisons to stock TIFA, with ratio ranges of 1.066–1.090 and 1.143–1.242, respectively. These sample winners answer separate questions about the tested populations. [All matched ratios and input sensitivity](cross_ratios.tsv)

Combining GMP-ECM with msiqs gave 41.01 and 202.87 ms. Holding the msiqs terminal fixed, the original early search took 0.715 times the joint solver's time on AA/AB (0.649–0.764) and 0.761 times its time on AC/AD (0.494–0.866). Holding the GMP-ECM early search fixed, paired-TIFA time divided by msiqs time was 0.970 (0.924–1.012) and 1.183 (1.073–1.239). Holding neither fixed, original-early paired-TIFA time divided by joint time was 0.681 (0.601–0.747) and 0.927 (0.517–1.078). With milliseconds as the additive scale, changing both components gave an interaction of −0.19 ms (−0.44 to +0.02) and −3.42 ms (−11.17 to +0.89). Both interaction intervals include zero. These results provide no basis for adopting the combined policy as a universal default. The complete implementation includes native TIFA, GMP-ECM and existing sieve code in addition to Rust changes. The earlier comparisons to independent Msieve, FLINT and PARI used different inputs. [Interaction results](cross_interaction.tsv) · [Earlier comparisons and their populations](../siqs_selection/README.md)

## How much room is there in routing alone?

A post-measurement calculation granted a hypothetical dispatcher knowledge of the four complete median timings for each input and charged zero for choosing among them. On AA/AB its mean fell from the best fixed 27.926 ms to 26.276 ms, a ceiling of **1.063×** over that fixed method. On AC/AD the change was 154.339 to 147.394 ms, **1.047×**. With the original early search fixed and only the terminal solver selectable, the corresponding ceilings were 1.033× and 1.006×. These are arithmetic bounds on selecting among these measured complete paths on these particular inputs. A new factoring step or a policy that switches during a solve can produce different paths. A real dispatcher must also pay for the information it uses. [Calculation](cross_ceiling.py) · [Per-population ceilings](cross_ceiling.tsv)

## Independent-input throughput

A second test put the first four draws of each AA/AB width in fixed queues (32 integers). For every configuration we measured four one-process and four two-process waves. Each resident process ran a one-worker solver. The timer included startup and coordinator validation of the replies. All 32 waves and 1,024 outputs passed, with 5,216 A4 checks and zero PARI fallbacks. Binary and schedule hashes were verified before and after all waves. The last column is the observed maximum of summed per-process peak RSS in the two-worker configuration. [Throughput and four-block ranges](cross_batch_summary.tsv) · [Raw waves](cross_batch_waves.tsv) · [Verification after timing](cross_batch_after.json)

| Complete service | One process, inputs/s | Two processes, inputs/s | Paired speedup | Two-process MiB |
|---|---:|---:|---:|---:|
| TIFA early search, paired TIFA sieve | 38.91 | 58.21 | 1.50× | 53.25 |
| TIFA early search, msiqs terminal | 37.31 | 58.56 | 1.57× | 30.39 |
| GMP-ECM early search, paired TIFA sieve | 27.52 | 42.23 | 1.53× | 54.42 |
| GMP-ECM early search, msiqs terminal | 26.55 | 42.18 | 1.58× | 31.36 |

The two TIFA-early alternatives delivered similar median throughput with two processes, with lower peak memory for the msiqs terminal. Scaling here measures multiple independent input integers across processes. These observations cannot determine how quickly a parallel solver factors one integer.
