# Frequency of the equal-order mechanism on unselected small fields

Across 256 seeded pairs of small prime fields and independently sampled good curve parameters, **none** permitted the extra equal-order signed comparison demonstrated on the selected pair 257·487. The particular order 5,183 was excluded even at the individual-field level in all 512 reductions. These counts are about the algebraic opportunity on this panel. They give neither an overall probability of factoring a product nor a bound on the running time of genus-two methods. [Sampling protocol](protocol.md) · [Conditional 14.76× result on the selected curve](../probability.md) · [Parameter and group counts for every draw](rows.tsv)

| Sample | Pairs | No common nontrivial order possible | Common order at most one simple prime | Unresolved by the prespecified filter | Unresolved after the rank bound |
|---|---:|---:|---:|---:|---:|
| Primary | 128 | 124 | 3 | 1 | 0 |
| Confirmation | 128 | 125 | 3 | 0 | 0 |

Each ordered pair consisted of distinct primes sampled uniformly from the primes in [101,509]. Parameters s,t were drawn independently in the two residue fields and rejected only for curve or correspondence degeneracy. The residues lift to a single integral parameter pair by CRT. Finite-field fiber counting used the corrected sextic, included infinity, and checked each quadratic-field fiber against both a square table and the norm character. For C₁ and C₂ the complete base- and quadratic-field counts, the Jacobian group order is H=(C₁²+C₂)/2−p. Recomputing the two deliberately chosen reductions recovered the previously published local counts. Sampling primes with replacement between pairs and permitting repeated parameter values define the panel distribution. [Curve and count formula](../README.md) · [Rust implementation](check.rs)

## Which opportunities can these counts exclude?

Write M=lcm(1,…,47). In a finite abelian group of order H, the size of the image under multiplication by M divides T=H/gcd(H,M). Indeed in an r-primary decomposition with cyclic exponents eᵢ, the exponent of r in the kernel size is Σ min(eᵢ,vᵣ(M)), at least min(Σeᵢ,vᵣ(M)). Thus any equal order after stage one must divide g=gcd(Tₚ,Tq). For g=1 both points would have to be the identity. When g=r is prime and r divides each of Tₚ,Tq precisely once, each surviving subgroup of order r is unique if present and is preserved by ψ. On it ψ acts as a scalar λ satisfying λ²=2 modulo r. For odd r any two solutions differ by at most a sign; in characteristic 2 only λ=0 is possible. Consequently for points of equal order r the answers to [i]Q=±[j]ψ(Q) agree in both fields for all integers i,j. In the absence of roots the nontrivial subgroup cannot occur. This argument leaves ordinary detection on unequal orders and other sources of factors open.

The prespecified filter left one pair, at p=509 and q=139. The complete orders were Hₚ=269,248 and Hq=20,736, giving Tₚ=1,202, Tq=24 and g=2. A post-run refinement resolves this case using group order alone. Each r-primary cyclic factor that survives [M] consumes at least vᵣ(M)+1 copies of r in H, so the rank of the r-part of the image is at most ⌊vᵣ(H)/(vᵣ(M)+1)⌋. Here v₂(M)=5, while the two group orders have valuations 6 and 8. Both images therefore have 2-primary rank at most one. Their unique order-two subgroup, if present, has the zero action of ψ; it cannot create a sign distinction. Nothing about the distribution at larger sizes follows from these small fields. [Exact counts and rank audit](summary.txt)

~~~sh
rustc --edition=2021 -O -C overflow-checks=yes -D warnings check.rs -o /tmp/asal-rm-frequency
/tmp/asal-rm-frequency > /tmp/field-samples.tsv 2> /tmp/field-summary.txt
cmp /tmp/field-samples.tsv rows.tsv
cmp /tmp/field-summary.txt summary.txt
~~~
