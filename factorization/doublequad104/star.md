# Retaining a star of field pairs at each sieve position

Suppose a position is smooth in $k\ge 2$ fields. Keeping the $k-1$ edges of any star preserves every pair of factor gcds obtainable from all $\binom{k}{2}$ edges, up to interchanging the two gcds. This holds for exact number-field square dependencies and their evaluations. It also holds when the center differs between positions. The star must span the available fields at each separate position.

## The modular square recovered from several fields

Fix an odd integer $N$ and write $R=\mathbb Z/N\mathbb Z$. For each field slot $i$, use a genuine number field $K_i$, a subring $D_i\subset K_i$, and a fixed evaluation map $\phi_i:D_i\to R$. At position $s=(a_s,b_s)$ the available element is $u_{si}=a_s-b_s\theta_i$ with the same residue $t_s=a_s-b_sm$ under every available map. Require $t_s\in R^\times$. Enlarge $D_i$ by inverting elements with unit evaluations as necessary. Negative powers of $u_{si}$ then have well-defined images. For a nonmonic quadratic, for instance, any denominators used to express $\theta_i$ or a recovered root must be invertible in the chosen evaluation representation. A proper gcd of a denominator or $t_s$ with $N$ is itself a factor. A zero residue gives no inverse.

Take a selection of unoriented field-pair edges $E_s$ at each position. Write $d_{si}$ for the number incident to field $i$. The relevant squares are

$$U_i=\prod_s u_{si}^{d_{si}}=r_i^2\quad\text{in }K_i,$$

where every $r_i$ can be evaluated in the indicated localization. Define

$$T=\prod_s t_s^{|E_s|},\qquad S=T^{-1}\prod_i\phi_i(r_i).$$

Each edge contributes two incidences at one position. Therefore $S^2=1$ in $R$. Choosing the opposite algebraic square root in any field changes $S$ by one global sign. The resulting unordered pair $\{\gcd(N,S-1),\gcd(N,S+1)\}$ is well defined. For an odd squarefree $N$, its nontriviality means that $S$ takes different signs at different prime factors. Here the distinction between a global sign and signs chosen independently at the prime factors matters.

## Replacing the edges

At each $s$, choose a center $c$. Include star edge $ci$ precisely for the noncentral fields $i$ at which $d_{si}$ is odd. The new degrees $d'_{si}$ have the same parities as the old degrees at every field. The center also has the required parity because the total degree is even. The same construction works with any spanning tree by replacing each selected edge with its tree path and canceling repeated edges in pairs.

Set $h_{si}=(d'_{si}-d_{si})/2$ and $H_i=\prod_s u_{si}^{h_{si}}$. Then $U'_i=U_i H_i^2$. If the original exact field roots exist, choose $r'_i=r_i H_i$ in the localization. Every possible field square root of $U'_i$ is $\epsilon_i r_i H_i$ for one $\epsilon_i\in\{1,-1\}$, since $K_i$ is a field of characteristic zero. Conversely, division by $H_i$ recovers a root for the old selection. Finally,

$$
\prod_i \phi_i(H_i)=\prod_s t_s^{\sum_i h_{si}}
=\prod_s t_s^{|E'_s|-|E_s|}=T'/T .
$$

Substitution gives $S'=S\prod_i\epsilon_i$. The unordered gcd pair is unchanged. Every spanning-star dependency is already a clique dependency. This proves equality of the obtainable outputs in both directions, even for dependencies that use many positions or revisit the same field repeatedly. A single-site triangle illustrates the cancellation directly. It contributes $u_{si}^2$ at each of its three vertices and $t_s^3$ to $T$, so its signature is globally trivial.

## Implementation and scope

The construction removes cycles within the edge graph at a single position, where each incident edge uses the very same field element. A cycle through different positions can combine different elements and reveal a factor. Keep its separate rows. Likewise, norms or ideal valuations with even parity alone do not establish actual square roots. In $\mathbb Q(\sqrt3)$ the totally positive unit $2+\sqrt3$ has norm one and trivial ideal valuations, but an alleged root $x+y\sqrt3$ with rational $x,y$ would require $x^2=1/2$ or $3/2$. Characters, sign columns and unit information used in a sieve must be compatible with the field products. The final checks are exact field squaring and evaluation at the prescribed root. [Quadratic square extraction](square.py)

Multiplying an algebraic side by a normalization factor changes its contribution and needs matching denominator accounting. A product of fields requires separate slots with fixed evaluations. Within a product ring, roots of one such as $(1,-1)$ need not come from a global sign. The preservation claim concerns the set of factor outputs after full exact dependency recovery. An implementation that tries a fixed number of vectors from one basis can encounter useful outputs in a different order.

## Prior work

Coppersmith introduced multiple number fields for integer factorization to reuse smoothness computations. Barbulescu and Pierrot describe the local star explicitly for discrete logarithms. In their numerical example following equation (6.1), four smooth fields at a position supply three equations, all sharing one field. Their argument explains the redundancy at the logarithm level. The calculation above tracks the actual algebraic roots, signs and common modular denominator for the factoring variant. These sources establish a precedent for the star construction. This identity alone gives no running-time advantage over a competitive implementation. [Coppersmith, *Modifications to the Number Field Sieve*](https://doi.org/10.1007/BF00198464) · [Barbulescu and Pierrot, §6, *The multiple number field sieve for medium- and high-characteristic finite fields*](https://doi.org/10.1112/S1461157014000369)
