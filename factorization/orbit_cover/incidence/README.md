# Which other factor residues does a projected row detect?

An input-independent certificate finds most of the additional hits without training. Over 2,304 public cells, 116,550 of 167,040 stored class positions suffice to guarantee detection of every allowed smaller-factor residue. On 2,048 new balanced products the collector had 1,140 nonassigned row hits, of which 1,137 followed from the certificate. Moving redundant rows later cut the number of visited classes. The strongest matched timing reference remained the trained Hart method. [Finite certificates at 40 bits](cover_40.tsv) · [Complete evaluations](structural_summary.tsv)

| Balanced 40-bit panel | Method | Mean classes visited | Extraction µs | With two A4 checks, µs |
|---|---|---:|---:|---:|
| 512 products, first seed | Original mod-630 collector | 30.895 | 0.863 | 1.993 |
| same | Certified cover | 25.318 | 0.799 | 1.928 |
| same | Trained Hart with fallback | — | 0.268 | 1.393 |
| 512 products, second seed | Original mod-630 collector | 28.730 | 0.831 | 1.957 |
| same | Certified cover | 23.127 | 0.735 | 1.866 |
| same | Trained Hart with fallback | — | 0.259 | 1.379 |

At 32 bits the certified cover took 1.652 and 1.663 µs inclusive, versus 1.190 and 1.190 µs for trained Hart. These warm scalar times include recovering both factors on every input and requesting both A4 checks. They average each input's median over four passes. The final measurement used different inputs for consecutive methods, with every method visiting every input once per pass. The earlier same-input sequence included two equivalent copies of the certified policy. They produced the same paths but different times, so the table uses the deduplicated interleaving. All raw measurements, including the first sequence, are available here. [First interleaved run](struct_one_interleaved.tsv.gz) · [Second run](struct_two_interleaved.tsv.gz) · [Original seven-arm sequence](struct_one_times.tsv.gz)

## From a hidden residue to a guaranteed hit

Write $M=630$ and consider a row with coefficients $a,c$, representative $j$, known $N\equiv n_0\pmod M$ and sums in residue $z=aj+cNj^{-1}\pmod{M^2}$. At $N=pq$ write a possible sum as $S=dp+eq$ with $de=ac$. Its discriminant is $(dp-eq)^2$. The collecting kernel also requires $M\mid dp-eq$. Since $p,q$ exceed the prime divisors of $ac$, all proper-split witnesses in the tested sum interval arise by such signed redistributions. The independent audit enumerated the signed divisors and compared their hit masks to running each original row in isolation on the first 64 products at each width in every evaluation panel. It also checked the exact first productive row of every deployed order for all 4,096 products. [Rust incidence audit](learn.rs)

For the actual $p\equiv r\pmod M$, a sufficient set of congruences for the discriminant and target residue, valid for every lift of $N$ and $p$, is

$$
 d r^2\equiv e n_0\pmod M,\quad
 e r^{-1}\equiv c j^{-1}\pmod M,\quad
 dr+e n_0r^{-1}\equiv aj+c n_0j^{-1}\pmod {M^2}.
$$

The first condition makes the function $dP+eN/P$ stationary modulo $M$ on class $r$, so its reduction modulo $M^2$ can be calculated at the representative. The second and third equate its value to the row's sum for every $N=n_0+Mt$. For positive $d$, set $P'=dp/a$. Then $aP'+cN/P'=S$. The check also requires $P'$ to belong to the original row's promised interval. For the smaller prime, $d=a$ suffices and a full-range row also accepts $d>a$ if $d\sqrt{N_{max}}\le aU$. For the larger prime, a full row accepts $d=a$ or $d<a$ with $dU\sqrt{N_{max}}\ge a(N_{max}+U)$. Here $U$ is the largest allowed factor and $N_{max}$ is the top of the public size bin. The last inequality covers the rounding in $\lceil N/U\rceil$. Integer squaring certifies these conditions. The smaller and larger factor residues correspond through $r\leftrightarrow n_0/r$.

For each cell construct each row's certified set of the 144 possible smaller-factor residues. Greedily take the row covering the most previously uncovered residues, with index ties. The test with all positive redistributions and the one restricted to $d=a$ have *identical* deployed orders at both widths. The collector's other arithmetic and the guaranteed reach of the complete algorithm are unchanged. In 2,286 of 2,304 cells the distinct inclusion-maximal sets form a partition. Taking these in decreasing cardinality is exactly optimal for mean class rank with equally likely hidden residues and equal cost per row. For every other cell, the sum of the $t$ largest maximal-set cardinalities, capped at 144, bounds how many residues any $t$ rows can cover. Summing the uncovered-count lower bounds over all prefixes gives a lower bound on the rank sum. Equally weighting cells and their 144 residues, the achieved mean rank is 21.620 and the lower bound is 21.595. Actual prime distribution, individual row costs, and hits outside this sufficient certificate can differ. [Certificate code](cover.rs) · [Per-cell ranks](cover_32.tsv)

## Empirical alternative and setup

Before constructing the certificate, we trained on 262,144 generated prime products at each width. Every observation used the complete incidence matrix from the actual mod-630 rows. A cost-based order and an order using smoothed nonassigned hits were then frozen. On two 512-input 40-bit panels the learned order took 1.887 and 1.885 µs with A4, versus 1.482 and 1.373 µs for trained Hart. The low-cost ordering frequently placed overlapping rows adjacent to one another. The analytic cover uses no training examples. All four evaluation panels exclude the training cases and each other. [Empirical protocol](protocol.md) · [Empirical measurements](summary.tsv) · [Structural protocol](cover-protocol.md)

The native class table occupies 3,741,200 bytes per deployed instance, and each serialized class permutation is 167,040 bytes before compression. The permutations are applied in place during setup. The original table constructor and matched Hart reference costs are documented in the [parent benchmark](../bench/README.md). Collecting and fitting the empirical orders took 0.93 and 1.51 seconds for the two widths in one diagnostic run. Computing the structural certificates and their orders took approximately 77 ms per width. These setup costs are excluded from per-input timing. The measuring process keeps separate instances for competing arms. [Empirical setup](setup.tsv) · [Certificate setup](structural_setup.tsv)

Reproduction from this directory requires the original native dependencies. The build script reuses the mod-630 collector and the original Hart reference definition. The generated reference shim changes only its two embedded table paths.

```sh
sh build.sh
mkdir -p /tmp/orbit-incidence-reproduction
/tmp/orbit-incidence train /tmp/orbit-incidence-reproduction
/tmp/orbit-incidence cover /tmp/orbit-incidence-reproduction
/tmp/orbit-incidence balanced /tmp/orbit-incidence-reproduction/orders.bin /tmp/orbit-incidence-reproduction/structural.bin struct_one.tsv
python3 report.py | diff - summary.tsv
PYTHONDONTWRITEBYTECODE=1 python3 audit_cover.py | diff - structural_summary.tsv
```
