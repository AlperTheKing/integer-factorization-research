# A lower bound across balanced assignments of every recorded family

Take the stock rows in the eight fixed balanced 200-bit archives, up to the native first split. Assign every polynomial family to one of two workers so that each gets 45–55% of the **recorded polynomial visits**. This counts the short final family at its actual length. For each input, minimize over all such family assignments and every square dependency in the captured stock matrix that produces its prime pair. The result being bounded is the number of exterior labels whose parity cannot be cleared independently on each worker for the chosen dependency. [Complete dependency spaces, square certificates and family coverage](../support/README.md)

Across all eight inputs and all **16 productive dependencies**, every allowed balanced assignment requires some cross-worker matching. The per-input certified minima range from **83 to 194 exterior labels**. We constructed balanced assignments attaining **259 to 304 labels** per input. A fixed alternating assignment reconciles 359 to 448. Summed over one split per input, the unknown optimum lies between **1,114 and 2,237** reconciled labels. The alternating-family total is 3,203. The assignments and choice of productive dependency can differ across inputs. [Certificates by input](summary.tsv)

| Input | Productive dependencies | Certified lower bound | Attained by explicit assignment | Alternating families |
|---:|---:|---:|---:|---:|
| 0 | 1 | 146 | 304 | 448 |
| 1 | 8 | 128 | 272 | 381 |
| 2 | 1 | 118 | 259 | 359 |
| 3 | 1 | 168 | 269 | 408 |
| 4 | 1 | 83 | 293 | 390 |
| 5 | 2 | 100 | 268 | 387 |
| 6 | 1 | 177 | 287 | 441 |
| 7 | 1 | 194 | 285 | 389 |

All 16 two-family graphs are connected on their full sets of 63 to 100 families. Each graph has 717–870 two-family labels and its underlying witness has zero to six exterior labels with four or more odd families. The exhibited partitions were checked directly on all these labels.

## Turning each witness into a cut

For a chosen dependency and an exterior label ℓ > 1, mark the families where ℓ occurs an odd number of times among the selected partial rows. The support Hℓ has even cardinality, since the dependency cancels the global exterior column. For a worker assigned the family subset S, its remaining parity at label ℓ is |S∩Hℓ| mod 2. The other worker has the same parity. When that bit is one, a single cross-worker same-label pairing clears the two survivors. The number of odd labels is therefore the minimum number of such pairs for this witness and assignment. Full relations introduce no exterior label.

Represent each label with exactly two marked families by an edge joining them. Parallel edges correspond to distinct labels. Its contribution to the count is one precisely when the edge crosses S. Labels with four or more marked families can add to the pair count and never reduce it. The ordinary graph cut is therefore a lower bound. For each exhibited partition we count *all* odd labels, including those with larger supports.

## Exact spectral certificate

The proof uses the classical relation between a graph Laplacian and edges crossing a partition. Here the certificate is applied to family incidences of measured exterior labels. [Alon and Milman, 1985](https://web.math.princeton.edu/~nalon/PDFS/Publications2/lambda%20%20isoperimetric%20inequalities%20for%20graphs%20and%20superconcentrators.pdf)

Let m be the number of recorded families, L the unnormalized multigraph Laplacian, J the all-ones matrix and k = |S|. For z = 1_S − (k/m)1, the cut size is zᵀLz and zᵀz = k(m−k)/m. The Rayleigh quotient on the subspace orthogonal to 1 gives cut ≥ λ₂(L)k(m−k)/m. The proof uses the actual set of k values compatible with the polynomial weights. A cardinality-indexed subset-sum computes them exactly. Bit t of table k is set precisely when k families can supply t visits.

If a small family is isolated or the graph has multiple components, we use the largest connected component of c families. Its internal cut is a lower bound for the whole cut. Each feasible k inside the component must admit some reachable internal weight and some reachable outside weight whose sum is within the balanced interval. Two subset-sum tables test that condition exactly. We apply the same inequality with c in place of m. If k can equal 0 or c, the guaranteed cut on that component is zero.

For each graph the certificate gives an integer j such that the symmetric integral matrix 8(L + J) − jI is positive definite. On the subspace perpendicular to 1 this implies λ₂(L) > j/8. Symmetric fraction-free elimination computes every unpermuted leading principal minor, checks the division remainder at each step, and requires every leading minor to be positive. This is Sylvester's criterion. The float calculation used during search merely chooses a trial j. The certificate checker never uses it. Since the cut is integral, a lower bound valid for *each* feasible partition is 1 + floor(j minₖ k(m−k)/(8m)). The last determinant in hexadecimal is included to check the reconstruction against the archive.

The upper bound is a concrete worker-1 membership mask. Its calculation starts from alternating families and seven deterministic partitions and uses strictly improving, balance-preserving one-family and two-family changes. Verification decompresses the original rows, reconstructs the graph and hyperedges, checks exact positive definiteness and counts every exterior label against the supplied mask. It also recomputes the alternating-family comparator. For each input the minimum certified lower bound across productive words bounds *every* productive word and balanced assignment. The minimum attained upper bound comes from one particular word and assignment. Other assignments may close part of the gap. [Per-word certificates, family masks and actual counts](cuts.tsv) · [Per-input bounds](summary.tsv) · [Generator and certificate verifier](cuts.py)

The earlier eight-input 130-bit study fixed a two-worker round-robin family split and found 31–54 required cross-worker pairs at its first joint step on stock rows. This experiment allows every balanced assignment at the end of a different recorded stream. Both count pairs under local same-label matching. A service can communicate compressed parity information, route rows by exterior label, assign work within a family, or continue to new polynomials. The pair count does not determine messages, bytes, memory traffic or factoring time. [130-bit fixed-assignment study](../../frontier/family_pool/README.md)

Run `python3 -B cuts.py --verify` to check every submitted certificate from the published family counts, coordinate traces and kernel basis. Run `python3 -B cuts.py` to reproduce the search and both tables.
