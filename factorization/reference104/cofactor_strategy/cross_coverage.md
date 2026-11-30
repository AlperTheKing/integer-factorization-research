# How many different relations can the two-base comparison detect?

For an odd prime divisor $p$ other than 5 or 17, reduce the Gaussian rational units $u=(2+i)/(2-i)$ and $v=(4+i)/(4-i)$ in the same norm-one group. This group is cyclic of order $h=p-\left(\frac{-1}{p}\right)$. It has order $p-1$ in the split case and $p+1$ in the inert case. Write $M=\mathrm{lcm}(1,\ldots,96)$. The image of raising to $M$ is cyclic of order $s=h/\gcd(h,M)$. The test computes traces from the rational starting values 6/5 and 30/17, without knowing $p$.

Suppose $s=\ell$ is prime. Choose a generator of the image and write $x,y$ for the discrete logarithms of $u^M,v^M$ in this group. These coordinates are used only in the argument. An endpoint test detects either coordinate being zero. A comparison at indices $j,k$ detects exactly $jx=ky$ or $jx=-ky$ modulo $\ell$. Two elements with the same trace are roots of the same quadratic with constant term one, and hence agree up to inversion. This covers the split case by choosing either of the two conjugate embeddings.

For a square grid $1\le j,k\le b$ and $\ell>2b^2$, the detected pairs lie on exactly

$$
L_b=2+2\#\{(j,k):1\le j,k\le b,\;\gcd(j,k)=1\}
$$

different lines through the origin in $\mathbb F_\ell^2$. The first two are the axes. On reducing each fraction $j/k$, two signed fractions can agree modulo $\ell$ only if a sum or difference of their cross products is zero modulo $\ell$. Its absolute value is at most $2b^2$. Thus the only coincidences are repeats of the same rational fraction and sign. Each line has $\ell-1$ nonzero points, giving exactly $1+L_b(\ell-1)$ detectable pairs out of $\ell^2$.

| Grid width | Coprime positive pairs | Lines including both endpoints |
|---:|---:|---:|
| 1 | 1 | 4 |
| 4 | 11 | 24 |
| 12 | 91 | 184 |

This is an exact count over exponent pairs in the specified local group. The two fixed rational units can occupy different parts of this grid at different primes. Using the count as a hit probability for actual inputs would require a distributional argument. A local match gives a proper split only if a gcd separates the prime divisors of the input. Composite residual orders also matter. In particular, multiplying a primitive index pair by a common divisor can create a new match when the group has torsion of that order. The implementation therefore retains all index pairs.

Williams developed factorization via Lucas sequences and Montgomery studied fast continuations with residue tables and gcds. The count above explains a property of this specific bounded comparison and supplies no complexity or priority claim. [Williams (1982)](https://doi.org/10.1090/S0025-5718-1982-0658227-7) · [Montgomery (1987)](https://www.ams.org/journals/mcom/1987-48-177/S0025-5718-1987-0866113-7/S0025-5718-1987-0866113-7.pdf)
