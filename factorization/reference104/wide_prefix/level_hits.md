# Confirmation splits under the frozen ECM schedule

On the 144 fresh confirmation inputs, the full natural ECM sequence found 52 splits. The frozen selection retained 51 of them. In all 26 cases where both policies split an input and found their first factor in different levels, the smaller prime had one quarter of the input width. The two worker budgets returned the same factor pair and first successful global curve ID on every input. [Per-input outcomes](level_hits_calls.tsv) · [First-level transitions](level_hits_transitions.tsv)

| Width | Inputs | Full natural hits | Frozen selection hits | Common hits with changed first level |
|---:|---:|---:|---:|---:|
| 144 | 48 | 14 | 13 | 5 |
| 168 | 48 | 19 | 19 | 8 |
| 192 | 48 | 19 | 19 | 13 |

Neither policy split any of the 48 balanced inputs. Both split nine of 48 inputs with a one-third-width factor. On inputs with a one-quarter-width factor, the full sequence split 43 of 48 and the frozen selection split 42. The one omitted split appeared on a 144-bit modulus from seed 1264007. Native curve 2 at level 1 found the split. The frozen 144-bit schedule uses levels 4 and 3. An exhausted ECM prefix passes the modulus to the sieve in the complete service. [Population breakdown](level_hits_summary.tsv) · [Frozen orders](level_policy.tsv)

Each archival row records actual A4 verdicts for both factors on a successful call. Replaying both orders at both caps made 576 prefix calls, including 206 returned pairs. Every returned pair matched the two independently PARI-proven factors and both A4 calls accepted. This audit uses the frozen policy and yields no new policy parameters. [Replay](level_hits.py)
