# What does an affine slice of two trace coordinates tell us?

For ordinary traces $T_i=A_i p+B_i q$ with $p q=N$ over a prime field in which $N$ is a unit, a linear combination of the two traces is another trace $up+vq$. Prescribing its value $w$ gives $up^2-wp+vN=0$. There are at most two possible nonzero residues of $p$ unless all three coefficients vanish. Multiples of a single trace give a fixed affine line in the coordinate plane. Its entire image still depends on just that original trace. For two independent coefficient rows the map from $(p,q)$ to $(T_1,T_2)$ is invertible, so their joint constraint is an invertible linear image of the hyperbola $pq=N$.

## Two normalized indices recover the unknown lift digit

Work modulo an odd prime $\ell\mid m$ with $N\sigma$ invertible modulo $m$. Write $p=\sigma+mk$. For a coefficient pair $(a_i,b_i)$ in the residue-known lattice fix the canonical residue $\tau_i$ of $a_iN/\sigma+b_i\sigma\pmod{m^2}$. Ignore known integer shifts by putting $I_i=(a_i q+b_i p-\tau_i)/m^2$. For two such pairs, put $D=(a_1b_2-a_2b_1)/m$, an integer. Then **over the integers**

$$a_1 I_2-a_2 I_1=Dk+C,\qquad C=\frac{mD\sigma-a_1\tau_2+a_2\tau_1}{m^2}.$$

The numerator defining $C$ vanishes modulo $m^2$ by the definition of the two residues. The identity follows by cancelling the two terms multiplying $q$. Any additional known shifts in the two indices only modify $C$. For a basis of the coefficient lattice $D=\pm1$, because projection onto the first coordinate is surjective and the lattice has index $m$. Under the weaker assumption $D\not\equiv0\pmod\ell$, the displayed linear form determines the unknown digit $k\bmod\ell$. Its numerical value cannot be obtained just by cancelling $q$.

For the normalized single-index expansion write $H_i=(b_i\sigma-a_iN/\sigma)/m$ in the localization at the primes dividing $m$. Then $I_i=A_i k^2+B_i k+C_i\pmod\ell$, where $A_i=a_iN/\sigma^3$ and $B_i=H_i/\sigma$. The determinant of the quadratic and linear coefficient vectors is $A_1B_2-A_2B_1=(N/\sigma^3)D$. Thus, when $D$ is a unit modulo $\ell$, the two coordinates are an invertible affine image of $(k^2,k)$. Every one of the $\ell$ formal digits is represented. Every affine line meets this parabola in at most two points. The distinguished direction $a_1I_2-a_2I_1=w$ gives exactly one possible value of $k$ per $w$. If that direction has $s$ allowed right-hand sides, there are exactly $s$ formal local lifts. If $D=0\pmod\ell$ the two coefficient vectors are linearly dependent, so the image lies on an affine line, possibly a point; the resulting rank-one parameterization provides one scalar polynomial. [Stănică's normalized index expansion, Lemma 3.4](https://arxiv.org/html/2611.06580v1#S3)

## Genuine side information

Let $\tau\equiv N/\sigma\pmod m$ be the known cofactor residue and write $q=\tau+mr$. The product expanded modulo $m\ell$ gives

$$r\equiv\frac{N-\sigma\tau}{m\sigma}-\frac{N}{\sigma^2}k\pmod\ell.$$

The slope is a unit. Knowledge of $q\bmod m$ gives no extra equation on $k$. Independent knowledge of $q\bmod m\ell$ is equivalent to one complete lift digit of $p$. More generally, if a numerical value of $u p+v q\pmod{m\ell}$ is supplied, normalize by subtracting $u\sigma+v\tau$ and dividing by $m$. Its dependence on $k$ has slope $u-vN/\sigma^2$. A nonzero slope determines $k$ uniquely. Zero slope makes the observation constant on all formal lifts. In a CRT product of distinct odd primes, every newly observed digit with a nonzero slope independently removes the corresponding prime's worth of formal choices. This statement concerns modular data only; true divisibility and any independently available interval or arithmetic side information can further restrict the attainable global digits.

For $N=221,m=15,\sigma=13,\ell=5$, the coefficient rows $(1,14)$ and $(2,43)$ give $I_2-2I_1=k+2\pmod5$. The five ordered pairs are $(0,2),(0,3),(1,1),(3,1),(1,3)$ as $k$ increases. Among the 30 affine lines over the field, ten contain zero points, ten contain one and ten contain two. Direct modular inversions, before using the quadratic formula, gave the same predicted line counts at primes 5, 7 and 11. [Arithmetic check](slice_check.py) · [Values and full line census](slice_check.json)
