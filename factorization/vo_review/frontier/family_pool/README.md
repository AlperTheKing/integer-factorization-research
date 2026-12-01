# Which partial relations must cross worker boundaries?

We divided each of eight archived balanced 130-bit VO208 runs among workers, assigning complete polynomial families in round-robin order. In **all eight**, every one of four workers contributed rows to **every** productive dependency at the first successful joint step. With the original stored rows, even the cheapest such dependency required **49–77 pairs of partial relations from different workers**, depending on the input. Sending only relations that were already fully matched within one worker never yielded a split before any of the eight original captures ended. [Per-input counts and witnesses](cuts.tsv)

The assignment asks how much sharing within one input matters. Parallel SIQS with a collection of independent polynomial relations and a common linear-algebra step is established. Earlier experiments in this repository also compared pooling different multipliers or opposite signs. This study keeps the same multiplier and uses the archived VO families to count exactly which cross-worker matches matter at the first productive step. [Breitenbacher et al., §3D](https://www.iiisci.org/journal/pdv/sci/pdfs/SA559BN16.pdf#page=4) · [Earlier comparison of multiplier streams](../../../multimult104/parallel_prefix.md) · [Opposite-sign streams](../../../reference104/wider_sign/mixed.md)

## Work on the eight traces

A step releases one polynomial per active worker. Empty queues contribute no work. Each worker processes its families and the polynomials within each family in their recorded order. The global result is tested at the end of a step. The two row policies use the relations actually stored by VO, or every coordinate previously proved eligible by exhaustive division. [Construction and scope of the source traces](../README.md)

| Rows | Workers | Sum of first productive steps | Total polynomials at these steps | Fewest cross-worker pairs per input | Inputs completed using only local exterior pairs, within capture |
|---|---:|---:|---:|---:|---:|
| Stored | 1 | 4,494 | 4,494 | 0 | 8/8 |
| Stored | 2 | 2,305 | 4,487 | 31–54 | 0/8 |
| Stored | 4 | 1,200 | 4,485 | 49–77 | 0/8 |
| All eligible | 1 | 3,445 | 3,445 | 0 | 8/8 |
| All eligible | 2 | 1,728 | 3,456 | 33–58 | 8/8 |
| All eligible | 4 | 861 | 3,444 | 66–81 | 0/8 |

When both workers used all eligible rows but matched exterior primes only locally, the eight first productive steps summed to **2,111**, against **1,728** when matching globally. Separate workers that never shared even their factor-base rows did not produce a split within any of the two- or four-worker captures. All captures stop at the original serial solver's endpoint. Later polynomials could change these outcomes. A step has no fixed wall-clock duration. The work sums show why dividing elapsed steps by the worker count does not establish a faster mathematical algorithm.

## Exact crossing cost and certificate

An exterior prime is the single prime outside the factor base on a partial relation. In any dependency, each exterior prime $L$ occurs an even number of times globally. Let $m_L$ count the workers where the chosen rows use $L$ an odd number of times. Pairing within workers first leaves one row at each of those $m_L$ workers. A cross-worker pair can clear two, and any two can be paired. Hence the minimum count for this dependency in the pair-matching model is exactly $\sum_L m_L/2$. The number of labels, messages and bytes is a separate quantity. Summaries or routing every row of the same label to a single owner change the physical communication cost.

For another view, suppose $s_L$ workers have seen $L$ in any row. Cancellation globally imposes one parity equation for $L$. Local matching imposes $s_L$ separate equations. These equations have disjoint row coordinates across labels, so the dimension difference in the space **after exterior cancellation, before base-prime constraints** is $\sum_L(s_L-1)$. It is recorded as `available_bridge_rank`. It does not count productive square dependencies.

For each prefix, elimination pivots on the sign and ordinary prime parity columns and carries one further CRT bit from the known prime labels. A zero-parity combination with CRT bit one is productive. At the first successful step there were at most six independent zero-parity dependencies in any matrix. The tag-one subsets form an affine space with half as many elements as the kernel. We enumerated the entire affine space, minimized the pair count, and independently multiplied the chosen rows to reconstruct a congruence of squares. Both gcds returned the known prime pair for every saved witness. The ordinary kernels, the tag bit and the exhaustion of the affine space establish minimality for these specific prefixes. Each `witness_hex` is a bit set over the chronological eligible rows of its input before any filtering, starting at bit zero. [Elimination and verifier](cuts.py)

## What happens if only some exterior labels are shared?

Independently allow each exterior prime to be paired across workers with probability $h$. For every other label, keep all within-worker pairings. Continue sharing all resulting factor-base rows. Each productive dependency has a set of exterior labels that it uses oddly at some worker. It survives precisely when **all** labels in that set are allowed. At the original first productive step the probability of retaining at least one such dependency is the probability of a union of overlapping events.

| Label sharing probability | Two workers, stored | Four workers, stored | Two workers, all eligible | Four workers, all eligible |
|---|---:|---:|---:|---:|
| 87.5% | 1.225% | 0.0883% | 1.042% | 0.0338% |
| 93.75% | 12.217% | 3.578% | 14.774% | 3.691% |
| 98.4375% | 59.436% | 44.516% | 68.002% | 50.148% |

These are means of the exact per-input probabilities with equal weights on the eight archived integers. For example, a four-worker run that shares 7/8 of the labels almost always misses the **original first** productive step. Later steps can admit many other dependencies. The [hash-mask replay](thinning/README.md) measures those delays and records failures to finish before capture end separately.

With four workers, sharing half the exterior labels completed **0 of 256** fixed input/mask cases on the stored rows before capture end. Giving the same cases every eligible row completed **256 of 256**, a median **16.5 additional steps** after full sharing (maximum 36). Sharing 7/8 with all eligible rows reduced that median to **three** steps (maximum nine). These are 32 label masks on each of eight integers. The captures stop as soon as the original solver succeeds, and the larger eligible set has more opportunities for a later dependency. Constructing it also incurred the costs documented in the earlier [exhaustive experiment](../README.md).

Two independent calculations handle the overlap. One propagates the set of surviving witnesses as each distinct label-sharing condition is accepted or rejected. The other uses inclusion–exclusion on unions of required label sets and collects terms of the same degree. They agree exactly at all seven checked rational probabilities for each input, policy and worker count. The polynomial coefficients allow evaluation at any other $h$. The reliability calculation uses established inclusion–exclusion for sufficient sets. [Exact probabilities](reliability.tsv) · [Polynomial coefficients](polynomial.tsv) · [Both algorithms](reliability.py) · [Marichal, *Structure Functions and Minimal Path Sets*](https://doi.org/10.1109/TR.2015.2513017)

## Time and memory

A separate single-input Rust benchmark timed ordinary parity rank on the same matrices. On stored rows, keeping one representative per exterior label reduced one-worker rank time from **95.979 to 74.661 µs**. On all eligible rows the corresponding values were **234.562 and 183.469 µs**. Running the rank calculation on two or four real workers, including the cost of merging, took longer at these sizes. These timings cover the rank step alone, with prepacked matrices already in memory. [Rank benchmark with fresh and resident workers, preparation and RSS](rank_runtime/README.md)

For a whole-factorization comparison, the stock Rust Yamaquasi SIQS engine took **11.161, 7.510 and 5.663 ms** at one, two and four sieve workers respectively. Full scalar VO208 took **2.675 ms with one worker** on the same eight inputs. Each call included exact reconstruction and both A4 checks. The separate worker audit observed the requested number of participating sieve workers. Yamaquasi paid its normal per-call pool creation and VO retained its contexts. This compares the supported APIs on one machine and supplies no four-worker measurement of VO208 itself. [Whole-solver measurements and all 128 calls](whole_solver/README.md)

From this directory, run `python3 -B cuts.py --check-masks > cuts.tsv` to regenerate the certificates, exact probabilities and polynomial coefficients from the two checked-in coefficient and relation archives. This also checks the earliest-step event against all 3,136 recorded hash-mask replays. The labelled CRT test and all-eligible rows are retrospective diagnostics. Only the unlabelled parity benchmark supplies the Rust rank times quoted here.
