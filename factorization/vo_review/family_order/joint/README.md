# Reordering families with full exterior parity

For every selected position in the eight archived 200-bit VO208 streams, assume the complete prime factorization of the signed norm is available at zero cost. This gives access to the full signed-parity dependency space of the published exact candidate archive. Divide successive native families into groups of four, keeping their internal 256-sibling and physical-position order. An oracle may permute the four families independently in every group. Polynomial visits are the unit of work. [Full candidate archive and natural-order endpoints](../../wide_residual/README.md)

| Input | Stock rows, native order | Full parity, native order | Best of 24 | Worst of 24 | Local and size score |
|---:|---:|---:|---:|---:|---:|
| 0 | 17,759 | 15,947 | 15,875 | 15,969 | 15,935 |
| 1 | 20,206 | 18,360 | 18,351 | 18,363 | 18,351 |
| 2 | 15,998 | 14,685 | 14,649 | 14,706 | 14,694 |
| 3 | 19,162 | 17,411 | 17,409 | 17,418 | 17,410 |
| 4 | 17,691 | 16,178 | 16,151 | 16,187 | 16,187 |
| 5 | 22,705 | 19,940 | 19,901 | 20,017 | 19,920 |
| 6 | 25,538 | 23,101 | 23,047 | 23,101 | 23,099 |
| 7 | 19,422 | 17,414 | 17,414 | 17,427 | 17,415 |
| Total | **158,481** | **143,036** | **142,797** | **143,188** | **143,011** |

With full prime parity, the best possible quartet orders saved 239 further polynomials (0.1671%) against the natural order. The two oracle changes together saved 15,684 visits (9.8965%) compared with stock. The coefficient score saved 25 visits in total and reduced the count on five inputs. These are finite counts on the same eight archived streams.

At a boundary between groups of four, every order has collected exactly the same set of signed relations. The existence of a productive square at that boundary depends only on their binary kernel. Existence is monotone as rows are added. Thus every schedule first reaches a productive square in the same terminal group, independently of all preceding permutations. It suffices to test 24 orders in that group. All eight terminal groups contain four complete captured families. Later uncaptured siblings never enter the calculation.

For each input the replay starts from every selected row, including rejected high-bit positions. It removes rows forced to zero by repeated singleton exterior-prime constraints on the complete archive. This preserves every dependency of any subset, including every reordered prefix. It builds the ordinary parity basis, with full source-row provenance, once over the earlier groups. In each terminal order it starts from a fresh copy and tests new fundamental dependencies with the two exact gcds, stopping at the first productive one. The square-root sign class modulo the two prime factors is a homomorphism on dependencies after quotienting by simultaneous sign. Hence a productive combination cannot occur earlier if every basis dependency up to that point tested trivial. The unchanged order must reproduce both the polynomial and physical position of the independently published natural endpoint. [Earlier proof and separate norm verification](../../wide_residual/README.md) · [Replay](quartets.py)

A separate prospective score orders four available leading coefficients A by ascending centred mean of log|Q| plus Σ log(p)/(p−1) over primes p dividing A, with family index breaking ties. The second term charges the one-root loss of a prime dividing A. The score uses only the four coefficients, factor base, fixed discriminant and interval. It can be decided at group entry. The score was selected from an earlier SIQS study; it is a heuristic for yield. Any actual implementation would pay for proposal preparation, family setup, candidate reconstruction and matrix work. [Family score and local prime penalty](../../../reference104/family_yield/theory.md) · [Continuous mean](../local/verify.py)

`orders-i.tsv` records all 24 complete endpoints. `result-i.tsv` collects the extrema, the score's choice and the number of tied best orders. Coordinates in `witness-i.json.gz` use original polynomial ordinals and physical offsets. At fixed polynomial count the best certificate uses the smallest final physical position, with the lexicographically first family order resolving remaining ties. Check the selected positions, terminal endpoint and both integer gcds directly with `python3 -B verify_certificates.py`. Recomputing minimality uses `python3 -B quartets.py 0 1 2 3 4 5 6 7` after generating the [complete prime decomposition](../../wide_residual/decompose/README.md).
