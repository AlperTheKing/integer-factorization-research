# Identical surviving order, distinct real-multiplication comparisons

Take $h=71\cdot73=5183$. On two good reductions of the corrected
real-multiplication family, every pair of local points of exact order
$h$ gives opposite outcomes at $[79]P=\pm[23]\psi P$. Every ordinary
scalar comparison $[i]P=\pm[j]P$ gives the same answer at these two
points, for any choice of integer indices. Both 71 and 73 survive the
stage-one multiplier $\operatorname{lcm}(1,\ldots,47)$.

| $p$ | $s,t$ | $v$ | $\#C(\mathbb F_p)$ | $\#C(\mathbb F_{p^2})$ | $\#J(\mathbb F_p)$ | $a,\lvert b\rvert$ | $\psi$ on order $h$, up to sign |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 257 | 6, 21 | 243 | 282 | 66,114 | $72,562=14h$ | $-12,13$ | 1,574 |
| 487 | 25, 99 | 44 | 492 | 235,746 | $238,418=46h$ | $-2,29$ | 698 |

Both parameter choices are reductions of the single integral choice
$s=74536,t=29319$ by the Chinese remainder theorem. Each Jacobian has
a unique cyclic subgroup of order $h$ since each prime divides the
group order exactly once. Stage one kills the displayed cofactors and
preserves order $h$ on its generators. This statement makes no assumption
on the distribution of points produced by a particular sampler.

For discovery, select $(p,a,b)$ with
$|a|+\sqrt2|b|\le2\sqrt p$ and $(p+1-a)^2-2b^2$ divisible by $2h$,
with both prime valuations exactly one. Only curves with first count
$p+1-2a$ need the extension count. The independent verifier evaluates
the actual sextic at every extension-field element, checks every fiber
against both a square table and the norm character, includes infinity,
and verifies squarefreeness. [Verifier](equal5183.rs) · [Corrected family and correspondence](README.md)

## Recovering the action from the counts

Write $\pi$ for Frobenius and set $\tau=\pi+p/\pi$. The two counts give
the reciprocal Frobenius polynomial, with trace $2a=p+1-\#C(\mathbb F_p)$.
In both rows it factors over $\mathbb Q(\sqrt2)$ as the product of
$T^2-(a+b\sqrt2)T+p$ and its conjugate, verified by
$\#J=(p+1-a)^2-2b^2$. Thus $(\tau-a)^2=2b^2$. The polynomial is
irreducible over $\mathbb Q$. Indeed $\tau$ generates the real quadratic
field, while the roots of both quadratics are nonreal since
$|a|+|b|\sqrt2<2\sqrt p$. Any root therefore has degree four.

In the rational Tate module at any auxiliary prime distinct from $p$,
the centralizer of this separable degree-four Frobenius is its
four-dimensional polynomial algebra. The rational algebra of
endomorphisms defined over $\mathbb F_p$ embeds there after tensoring
and contains $\mathbb Q[\pi]$, so already equals the field
$\mathbb Q[\pi]$ over $\mathbb Q$. Since the correspondence is defined
over the base field and $\psi^2=2$, the two square roots of $2$ give
$\tau-a=\pm b\psi$. Frobenius acts as the identity on rational points,
hence $\psi$ acts by $\pm(p+1-a)/b\bmod h$ on the cyclic order-$h$
subgroup. This explains the simultaneous sign ambiguity in each row.
[Gaudry, Kohel and Smith, §§2.1–3 and §4.4](https://arxiv.org/pdf/1106.0661)

Modulo $(71,73)$ the representative 1,574 gives $(12,41)$, while
698 gives $(-12,41)$. A single global change of sign cannot identify
them. Indeed $79^2-2\cdot23^2=5183$ and $79+23\cdot1574=7h$,
while $79-23\cdot698$ and $79+23\cdot698$ are 4,757 and 584 modulo
$h$. The reverse example is $[89]P=\pm[37]\psi P$, which succeeds
only on the second reduction. In contrast, every ordinary scalar
comparison depends only on whether $h\mid i-j$ or $h\mid i+j$.
This is an exact distinction in stage-two coverage. No assertion on
its frequency or net implementation cost follows from the two examples.

~~~sh
rustc --edition=2021 -O -C overflow-checks=yes equal5183.rs -o /tmp/asal-rm-equal5183
/tmp/asal-rm-equal5183
~~~
