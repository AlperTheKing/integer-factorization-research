# Does a 32-polynomial pilot predict the next 224?

On the eight archived 200-bit products, 610 complete SIQS families supplied 305 adjacent pairs. The rule chose which family's continuation to visit first after observing 32 polynomials in both. It used only full stored rows and rows matching an exterior label known before the pair. The other 224 polynomials of each family provided the evaluation. The experiment held the dictionary fixed throughout both segments. Earlier work in this project compared leading-coefficient choices before entry using the real logarithmic norm and local prime losses. This experiment measures the predictive information in a partial run. [Frozen rule](protocol.md) · [Earlier coefficient comparisons](../../../reference104/family_yield/README.md)

| Matched work across 305 pairs | Higher pilot score first | Earlier native family first | Seeded order |
|---|---:|---:|---:|
| Score in both pilots, 19,520 polynomials | 4,768 | 4,768 | 4,768 |
| Full rows in the first continuation | 10,589 | 10,453 | 10,544 |
| Matches to earlier exterior labels in that continuation | 6,649 | 6,686 | 6,576 |
| Total score after both pilots and one continuation | **22,006** | **21,907** | **21,888** |

There were 35 ties between pilot scores, 16 ties between continuation scores, and three ties on both segments. When both comparisons were decisive the pilot correctly chose the better continuation 137 times in 257 pairs (53.3%). The continuations chosen by the pilot scored 17,238 and the other continuations 17,129. Five of eight inputs favored the pilot over always choosing the first family. Their aggregate score ratio was 1.00452. A descriptive 95% percentile interval resampling the eight whole inputs was 0.99395–1.01522, using all 8⁸ bootstrap draws with their exact weights. The score counts rows contributing to exterior-label cancellation. Linear dependencies of their base-prime columns can still be missing. [Input totals](summary.tsv) · [Every pair with pilot and later scores](pairs.tsv)

The stock, pilot, always-first and seeded schedules reached the same first productive polynomial and physical position on every fixture. This follows from the stopping convention. Every stream ends partway through a family. The rule leaves the terminal family in stock order. Before entering it, each reordered prefix consists of rows from strictly earlier stock polynomials, whose union had no productive dependency. During the terminal family the available row sets agree with the original stream at each position. Enumerating all productive dependencies from the stock kernel independently confirmed the 32 scheduled endpoints. The identical stopping points therefore give no independent evidence about this policy's live split time. [Endpoints](endpoints.tsv) · [Complete stock kernel](../support/)

Run `python3 -B predict.py` and `python3 -B check.py` from this directory to reproduce the row counts, all four schedules, bootstrap interval and exact endpoints. Each method pays for both pilots and one continuation at the score checkpoint. The archive omits the live cost of holding two family states.
