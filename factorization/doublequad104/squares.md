# Exact square recovery in two or more quadratic fields

Two quadratic fields give the verified split $79{,}223=227\cdot349$. A second certificate uses three fields and three distinct sieve positions; all three positions are needed. On a separate 72-bit input the necessary rational-norm matrix has full row rank even after increasing the search box to 3,787 primitive positions. The two worked certificates show how this construction returns factors. The rank result measures its reach on one specified larger input.

## Recovering a modular square

Let $f(X)=AX^2+BX+C$ be irreducible over the rationals, $D=B^2-4AC$, and $\alpha=(-B+\sqrt D)/(2A)$. If $f(m)=0\pmod N$ and $2A$ is invertible modulo the odd integer $N$, specializing $\sqrt D$ to $2Am+B$ sends every $a-b\alpha$ to $a-bm$. The rational norm is $(Aa^2+Bab+Cb^2)/A$. An algebraic square must have square rational norm. The converse can fail even for a totally positive unit: $2+\sqrt3$ has norm one and no square root in $\mathbb Q(\sqrt3)$. [Elkenbracht-Huizing, §§2–3](https://ir.cwi.nl/pub/2175/2175D.pdf)

For each incident row, the checker multiplies $a-b\alpha$ by $(2A)^2$ to obtain integer coefficients in $\mathbb Z[\sqrt D]$. For $s$ rows it takes the square root of the scaled product and divides by $(2A)^s$. To test $x+y\sqrt D$ with $y\ne0$, first require $w^2=x^2-Dy^2$ in $\mathbb Q$. If a square root is $u+v\sqrt D$, then $u^2=(x\pm w)/2$ and $v=y/(2u)$. The checker tries both signs, tests rational squares exactly and squares the candidate back. At $y=0$ it tests both $x$ and $x/D$ for rational squares. Every denominator in the resulting root is checked for invertibility before modular evaluation. This works for nonmonic polynomials and does not require a basis of the full ring of integers. [Checker](square.py)

## Worked certificates

Use $N=79{,}223$, $m=24{,}596$, $f=10X^2+3X+1$ and $g=3X^2-2X+28$. Both polynomials vanish at $m$ modulo $N$. On the two primitive rows $(3,1)$ and $(-9,1)$, the roots of the algebraic products in the two fields are

$$
\frac{3+19\sqrt{-31}}{20},\qquad \frac{5+\sqrt{-332}}{3}.
$$

They evaluate to 71,212 and 49,193, both squaring to 5,491 modulo $N$. Taking the gcds of the difference and sum with $N$ gives 227 and 349.

For the three-field example use $G=g$, $H=f-2g$ and $L=f-g$. The edges are $G$–$L$ at $(-12,13)$, $G$–$H$ at $(2,1)$, and $H$–$L$ at $(-27,13)$. Each field contains the product of its two incident linear elements. Its exact square root specializes to 60,064 for $G$, 5,436 for $H$ and 38,349 for $L$. Their product is $X=53{,}720\pmod N$. Multiplying $a-bm$ once per edge gives $Y=375\pmod N$. Every edge contributes twice when squaring $X$, so $X^2=Y^2=61{,}402\pmod N$. The gcds again give 227 and 349. None of the six nonempty proper edge subsets has square products at every incident field. [Edge identities and the scope of same-position cycle removal](star.md)

## Finite-box obstruction

For the first 72-bit input, $N=2{,}573{,}051{,}183{,}476{,}677{,}604{,}471$, use the recorded eight-field pencil of stride one and all $(a,b)$ with $|a|\le A_{\max}$, $1\le b\le B_{\max}$ and $\gcd(a,b)=1$. All row residues and integer norms are units modulo $N$ in the larger box. The independent check completely trial-divides the rational norms' numerators and denominators. It assigns a distinct sign/prime column to each field, removes rows forced out by singleton columns, then computes the rank of the remaining matrix over $\mathbb F_2$. [Polynomial coefficients](pencil-fields.tsv)

| $A_{\max}, B_{\max}$ | Primitive positions | Star rows | Sign/prime columns | Singleton pivots | Remaining rank | Nullity |
|---|---:|---:|---:|---:|---:|---:|
| 32, 24 | 967 | 6,769 | 8,176 | 6,769 | 0 | 0 |
| 64, 48 | 3,787 | 26,509 | 28,584 | 24,814 | 1,695 | 0 |

Full rank rules out a nonempty norm-square dependency from these star rows and thus a factor from their exact field-square construction. Same-position cycles omitted from the star contribute only known squares. This exclusion covers these specific fields, positions and modulus irrespective of a smoothness threshold. Other boxes and other field choices require new certificates. The larger box was checked after the smaller-box result. [Other inputs and stride panels](oracle.md)

Run from this directory to reproduce the examples and both rank computations.

```sh
python3 -B square.py
python3 -B square.py pencil-fields.tsv 0 1 32 24
python3 -B square.py pencil-fields.tsv 0 1 64 48
```
