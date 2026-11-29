# Scalar MPQS polynomial trace for an all-position oracle

The public sample takes the first product at each width from 72 through 104 bits in the existing MPQS census, seed 105211, IDs 0–32. The native kernel completed all 33 factorizations. The export contains 2,259 polynomials, covering 8,301,056 possible sieve positions. Of 16,641 actual native survivors, the kernel retained 16,176 full or partial relations. The earlier 1-cofactor rule admitted 82,342 positions over the full intervals. On these inputs every native survivor was already in that pool. That observation applies to this public sample. [Public manifest](../results/adic104-bench-inputs.tsv) · [Actual factors, per-input counts and geometry hashes](trace_checks.tsv)

Each polynomial has the exact integer identity

$$x=i-\mathrm{disp},\qquad Q(x)=Ax^2+2Bx+C,\qquad A Q(x)=(Ax+B)^2-kn,\qquad C=(B^2-kn)/A.$$

Every index $0\le i<\mathrm{length}$ is part of the oracle's search space. Ordinals start at one for each input. Of the 2,259 coefficients $B$, 738 are negative. The most negative $C$ is $-20271529504524771627$, outside signed 64 bits. The exporter computes $C$ with GMP and verifies its residue modulo $2^{64}$ against the native word. The native observer bounds the large kernel's $A$ and $|B|$ before converting their low words to signed integers. [Shared pinned observer hooks](../adic104/oracle_build.py) · [GMP reconstruction and native answer export](trace_observer.c)

The tab-separated `trace_geometry.tsv` has one row per polynomial. Its columns are `seed id bits n_hex poly length disp a b c k pmax ordinary_count fb selected`. Coefficients are signed decimal integers. The comma-separated `fb` lists the actual ordinary base, then the full pool of candidate leading-coefficient primes, then the multiplier primes. The first `ordinary_count` entries form the ordinary base. The native largest ordinary prime is `pmax`. The physical index list `selected` preserves the evaluator's output order, including indices rejected at decomposition. An empty list is an empty field. The factor-base order and signs must be preserved when comparing hashes.

The verifier matched both returned factors against the certified input labels. For every old eligible index and every native selected index, it evaluated the signed polynomial, checked the square identity and independently removed every power of every listed prime from $|Q|$. All 82,342 distinct tested positions agreed with the earlier residual rule. Among them, 55,877 had negative $Q$. Every retained native index and cofactor also matched. The remaining positions are present via the exact geometry and are available to a new cofactor enumeration. [Exporter and direct division checks](trace_export.py) · [Previous relation census](../adic104/oracle.md)

## Independent check of the two-large-prime expansion

PARI independently factored the entire $|Q|$ and proved each distinct prime factor. We removed the actual factor base by membership and compared the sorted remaining prime endpoints, including multiplicities, against the expanded stream. Before inspecting the results we fixed eight locations per polynomial (two ends, two middle indices and four positions determined by $n$ and the polynomial ordinal) and the complete first polynomial at 72 and 104 bits. This checked 25,723 distinct positions across all 2,259 polynomials, including 7,680 positions in the two complete intervals. Nine smooth values, 284 single primes, and 1,249 products of two distinct large primes appeared as expected. The other 24,181 positions were correctly absent.

To exercise rare cases we additionally checked the first emitted smooth and repeated-large-prime square per input whenever present. After removing overlaps with the fixed positions, these contributed 31 smooth and 23 square cases. In total, 16,339 of the 25,777 checked positions had negative $Q$. There were zero endpoint disagreements, omitted eligible rows or falsely included rows among the checks. To reproduce, supply the PARI shared library, the geometry TSV and the expanded relation stream. [PARI cross-check](trace_check_atoms.py)

```sh
python3 -B factorization/allrelations104/trace_check_atoms.py "$LIBPARI" "$TRACE_DIR/trace_geometry.tsv" "$EXPANDED"
```

## Unrestricted prime factorizations through the two-large-prime stopping positions

On two public panels we removed the residual size and prime-count cutoffs. The input plans end **at the physical index of the earlier two-large-prime divisor, inclusive**. Every preceding index is present in order, including all indices of earlier polynomials. Each `U index p₁ e₁ p₂ e₂ …` row records all external prime powers remaining in $|Q|$ after division by the factor base in its `P` header. An empty suffix denotes 1. The signed $Q$, the leading coefficient $A$, and all base valuations can be recovered from the geometry. Native code proves each external atom prime, verifies multiplication by exact division, and uses FLINT's multiprecision path for cofactors wider than a word. [Prefix selection](unrestricted_prefix.py) · [Native collector](unrestricted.c)

| Public panel | Inputs | Polynomials visited | Positions | Negative $Q$ | 65-bit residuals | Positions independently factored by PARI |
|---|---:|---:|---:|---:|---:|---:|
| 105211 | 33 | 795 | 2,936,146 | 2,082,456 | 737 | 14,018 |
| 105223 | 33 | 806 | 3,059,321 | 2,181,767 | 5,396 | 14,614 |

A separate checker used Python integers to reconstruct $(Ax+B)^2-kn$ at all 5,995,467 positions. After division by $A$ and the reported external prime product, repeated gcds with the product of the listed base primes reduced every remaining value to one. It checked that each external prime was absent from the base, the exponents were positive, the labels were ordered, and every position was present. PARI independently factored the *entire* absolute polynomial at 28,632 of these positions and proved the primality of the factors. There were zero disagreements. The SHA-256 hashes of the complete streams are `9b00b0e9370e15d7993c531f4de6fe51df1a9269b68243a5872f28cf3263b908` and `a882af23231ed490e9af5a1658861bc0377b2b8201b8a9aac2f5ad199b854780`. [Independent arithmetic checks](unrestricted_check.py) · [Primary two-prime cutoffs](../results/allrelations104-oracle.tsv) · [Replication cutoffs](../results/allrelations104-oracle-replication.tsv)

Run the following for either panel with its corresponding 33-input geometry stream and ledger. The compiler needs the FLINT and GMP headers and libraries.

```sh
cd factorization/allrelations104
cc -O3 -std=gnu11 -I"$FLINT_PREFIX/include" -I"$GMP_PREFIX/include" unrestricted.c \
  -L"$FLINT_PREFIX/lib" -L"$GMP_PREFIX/lib" -lflint -lgmp -o "$TRACE_DIR/unrestricted"
python3 -B unrestricted_prefix.py "$PANEL_TRACE" "$TWO_PRIME_LEDGER" > "$TRACE_DIR/prefix.txt"
"$TRACE_DIR/unrestricted" < "$TRACE_DIR/prefix.txt" > "$TRACE_DIR/unrestricted.txt"
python3 -B unrestricted_check.py "$LIBPARI" "$TRACE_DIR/prefix.txt" "$TRACE_DIR/unrestricted.txt"
```

## Reproduce

Use the clean YAFU checkout pinned by the repository's build script, an LP64 C compiler and GMP. The script builds both scalar width variants and runs the original and extended observers through the same classical multiplier policy. The work directory holds the large outputs. The script compares regenerated per-input certificates byte-for-byte. The geometry's SHA-256 on this panel is `e892ade4ebf2e8d869c0834ca488e9eed44f22dc6cdc8e0026daf5d1019a8103`. The original 33-case stream's SHA-256 is `599db36105433e7dc8a1034ce8eee8d7b1a07b2316199fe160a1b24b44ee4291`.

```sh
sh factorization/allrelations104/trace_run.sh "$YAFU_SRC" "$TRACE_DIR" "$GMP_PREFIX"
```
