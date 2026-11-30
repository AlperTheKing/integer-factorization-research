# Integral representation in the 24 labeled canonical pencils

Of the 3,122 locally admissible ordered targets, **2,456 represent +1 over the integers**. This proves the existence of a unimodular pair of slopes with mixed signs in 22 of the 24 labeled pencils. The complete set of local targets passed this global check for 13 inputs. For the other 666 targets the original computation returned a nonzero finite ray class. Subsequent explicit Artin characters prove nonrepresentation for 472 of these, leaving 194 open unconditionally. The calculation uses the supplied primes and the divisors of their difference. It gives no empirical factoring speedup. [Local targets and pencil correspondence](projective.md) · [Counts and witness lattices](global_oracle_counts.tsv) · [Subsequent obstruction certificates](global_character.md)

## Which ideal detects +1?

Write the target as $Q(u,v)=a u^2+2suv+cv^2$, with $s=p+q$ and $ac=(q-p)^2$. The table uses the positive cross term. Replacing $v$ by $-v$ handles the other sign. Exchange variables to make $a$ odd. Exactly one diagonal coefficient is odd, and the local test ensures $a\equiv1\pmod4$ as a signed integer. This leaves 1,561 odd coefficients. Each represents two original ordered targets.

Let $K=\mathbb Q(\sqrt N)$, $N=pq$, and $O=\mathbb Z[2\sqrt N]=\mathbb Z+fO_K$. The conductor $f$ is 4 for $N\equiv1\pmod4$ and 2 for $N\equiv3\pmod4$. Put $\beta=s+2\sqrt N$ and $I=a\mathbb Z+\beta\mathbb Z$. The relation $\beta^2-2s\beta+(q-p)^2=0$ makes $I$ an $O$-ideal of index $|a|$. Its extension $J=(a,\beta)O_K$ has the same index and contracts to $I$, since $(|a|,f)=1$ and the inclusion $O\subset O_K$ induces an isomorphism modulo $|a|$.

The form represents +1 if and only if $J$ is trivial in the **finite ray class group modulo $fO_K$**. Indeed, $\operatorname{Norm}(au+\beta v)=aQ(u,v)$. A representation gives a generator of $J$ by equality of ideal norms. This generator has odd scalar residue in $O_K/fO_K$, which is $1$ or $-1$ for these conductors. Changing its overall sign makes the residue $1$. Conversely, a generator congruent to $1$ modulo $fO_K$ lies in $I$ and has norm $\pm|a|$. An element $x+2y\sqrt N$ of odd norm has norm $x^2-4Ny^2\equiv1\pmod4$, forcing the signed norm to be $a$. Its expression in the basis of $I$ gives $Q(u,v)=1$.

## What the witness proves

For each odd prime $r\mid(q-p)$ use $J_r=(r,\beta)O_K$. Only one prime ideal over $r$ divides $\beta$, because $r\nmid 2N$ and $r\nmid 2s$. Thus $J=\prod_r J_r^{v_r(|a|)}$. The checker also compares both sides as exact ideals for every odd coefficient. PARI proposes a lattice of relations from the discrete logarithms of the $J_r$ in the finite ray class group. For **each basis column** the checker constructs a product of explicit algebraic numbers with integer exponents. It adjusts the generator by units and then performs two checks using only the maximal-order arithmetic.

1. Factor each principal ideal of the compact product and sum its prime-ideal valuations with the recorded exponents. The resulting valuations must agree exactly with the proposed product of the $J_r$, at every prime ideal.
2. Compute the residue of the compact product in $(O_K/fO_K)^\times$ and verify that it is $1$.

These checks succeeded for all 85 relation columns, using 44,544 compact factor rows in total. Every integer combination of those columns therefore has an actual ray-principal generator. Membership in this explicitly verified lattice proves each of the 2,456 positive results without GRH. The per-input table supplies the ordered primes and the lattice matrix, with relations in its columns. For a chosen odd coefficient, membership is tested by solving the matrix equation for its valuation vector and checking that all solution coordinates are integers. [Witness construction and verification](global_oracle.gp) · [Panel and independent time limits](global_oracle.py)

For a valuation vector outside that lattice, a proof of nonrepresentation would also require proving completeness of the relations. PARI's class groups computed by `bnfinit` and `bnrinit` are conditional until certified. We attempted full `bnfcertify` on the 11 fields with nonzero provisional classes, using an additional three seconds per field. Every such attempt timed out. The original table records all 666 provisional negatives. The later cubic and quartic certificates identify 472 proved negatives without requiring a certified full class group. [Obstruction certificates](global_character.md) [PARI class groups and certification](https://pari.math.u-bordeaux.fr/dochtml/html/General_number_fields.html#bnfcertify) · [PARI ray class functions](https://pari.math.u-bordeaux.fr/dochtml/html/Galois_theory_and_class_field_theory.html#bnrisprincipal)

## Reproduction

PARI/GP 2.19.1 and Python 3 were used. In the project root, run the following. Set `--gp` if the executable is outside the shell search path. The final command records the certified positive counts even if the optional full-class certification times out.

~~~sh
python3 -B factorization/doublequad104/global_oracle.py --self-test
python3 -B factorization/doublequad104/global_oracle.py \
  factorization/rust104/replication_inputs.tsv --timeout 45 --certify 3
~~~

The three self-tests compare a fully certified ray-class decision with PARI's direct indefinite-form solver for $N=87,91,141$. They include a negative leading coefficient with an integral solution and a locally admissible form with no integral solution. Two additional checks deliberately alter the generator's ideal or its residue and require rejection. The computation uses exact compact generators to avoid expanding solutions whose coordinates can be very large. [Direct form solver](https://pari.math.u-bordeaux.fr/dochtml/html/Arithmetic_functions.html#qfbsolve)
