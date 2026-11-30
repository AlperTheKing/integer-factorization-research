# Tensorization of translated two-class quadratic images

Let the auxiliary modulus be a squarefree product of distinct odd primes $\ell_1,\ldots,\ell_d$. Identify its residues with the product of their prime fields. For coordinate $j$, let $A_{j,+}$ and $A_{j,-}$ be zero together with the nonzero squares and nonsquares, respectively. Both sizes equal $h_j=(\ell_j+1)/2$. Write $u_j$ for the smallest possible size of a union of one translate of each of these two sets. Stănică's Propositions 3.5–3.6 give $u_j=\ell_j-(\ell_j-\chi_j(-1))/4$. A quadratic polynomial with nonzero leading coefficient has, up to translation, one of these two images. [Stănică, 2026 preprint, §3](https://arxiv.org/html/2611.06580v1#S3)

**Translation theorem.** Associate to every sign word $s$ in any family $C\subseteq\{+,-\}^d$ the box $B_s=\prod_j A_{j,s_j}$. Give each entire word its own arbitrary translation $t_s$ in the product group, with no coordinatewise independence requirement. Then

$$
\left|\bigcup_{s\in C}(B_s+t_s)\right|
\;\ge\;\frac{|C|}{2^d}\prod_{j=1}^d u_j.
$$

For the full family the lower bound is attained by choosing the optimal one-dimensional translations independently. This is also the minimum over all possible common retained sets, including sets of arbitrary shape. It restricts a mathematical model in which all words and all elements of each indicated box must be covered. A particular lattice candidate population may satisfy further restrictions.

**Proof.** For each last sign $e$ let $C_e$ be its family of prefix words and $S_e$ the union of the corresponding projections on the first $d-1$ coordinates. These projections satisfy the same hypotheses in one smaller dimension. In the fiber above a point $x$, every sign $e$ with $x\in S_e$ contributes at least one full translate of $A_{d,e}$. With both signs active the fiber has size at least $u_d$. With one sign active it has size at least $h_d\ge u_d/2$, because a union of the two classes has size at most $2h_d$. Thus the sum of the fiber sizes is at least $(u_d/2)(|S_+|+|S_-|)$. Apply the induction hypothesis to both terms and use $|C|=|C_+|+|C_-|$. The empty-coordinate case starts the induction. For equality on the full cube choose the Cartesian product of the one-coordinate minimizing unions.

**One global reflection or a finite action family.** Suppose a candidate can use a common table $W$ or its global reflection, alongside translations. Then $W\cup(-W)$ contains the requested translates with the original orientations, so $|W|\ge (|C|/2^d)\prod_j u_j/2$. More generally, if $k$ invertible affine maps $g$ are available then $\bigcup_g g^{-1}(W)$ contains all the original translates and $|W|\ge (|C|/2^d)\prod_j u_j/k$. Known offsets in an affine map can be absorbed into the allowed translations. A bounded menu of orientations, or a single global parity restriction on the signs, can save at most a bounded factor on the size of the common table. This calculation makes no assumption about the cost of applying such a map inside a factoring algorithm.

For one global choice between a box and its reflection, multiplication by $-1$ changes precisely the local signs for which $\chi_j(-1)=-1$. A single reflection acts on all coordinates together. In two dimensions, with both signs flipped there are two sign-word orbits. Pick one representative from each orbit. They differ in precisely one coordinate. If this is the first coordinate, the two rectangles can overlap in at most $(2h_1-u_1)h_2$ elements; equality follows from optimal translations and identical alignment in the second coordinate. The union therefore has minimum $u_1h_2$ for that choice. Allowing either coordinate to differ gives the minimum $\min(u_1h_2,h_1u_2)$. If just coordinate $j$ flips, the minimum is $h_j u_{3-j}$, attained by matching both representatives in coordinate $j$. With neither flip the ordinary product formula applies.

| Prime pair | All signs, translations only | One global reflection permitted | Relative translation choices checked without reflection |
|---|---:|---:|---:|
| 3, 5 | 8 | 8 | 3,375 |
| 5, 7 | 20 | 16 | 42,875 |
| 7, 11 | 40 | 30 | 456,533 |
| 5, 13 | 40 | 40 | 274,625 |

A common shift fixes the first box, leaving three unrestricted shift vectors modulo the product of the primes. Every relative arrangement was enumerated. The reflection checks also enumerate one representative per global sign orbit. These are counts of residue classes. No factorization time is inferred. [Enumeration](block_tensor.py) · [Counts](block_checks.json)
