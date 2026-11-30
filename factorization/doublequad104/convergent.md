# How large must the polynomials giving a split be?

On 132 balanced semiprimes of 72–104 bits, the determinant-one construction examined here requires a leading coefficient with **at least 219,140 decimal digits** in one of its two polynomials, if a factor-producing pair exists. The same lower bound holds on the separate 24 inputs of the rational-slope experiment. It follows from an exact test on 1,048,576 continued-fraction convergents per input. The second polynomial in each test ranges over infinitely many unimodular companions. [Replication protocol](convergent-protocol.md) · [132 input results](convergent-counts.tsv) · [24 input results](convergent-original.tsv)

## Why one member must be a convergent

Let $N=pq$ with distinct odd primes $p<q\le 4p$. In the canonical family a member with leading coefficient $y$ and middle coefficient $b$ has discriminant $A=x^2-4Ny^2$, with $x=b+2my$, where $m$ is the chosen modular root. For an irreducible pair producing a mixed split from determinant-one columns, the signed discriminants satisfy $AC=(q-p)^2$. Interchange the columns so that $|A|\le |C|$, hence $|A|\le q-p$. Neither column has zero second coordinate because the discriminant would then be square. Reflect $x$ and normalize signs so that $x\ge0$ and $y>0$. The determinant condition implies $\gcd(x,y)=1$. [Integral classification](projective.md)

Put $\alpha=2\sqrt N$. Since $q/p\le4$, we have $q-p\le 3\sqrt N/2$. Also $(x/y)^2\ge 4N-(q-p)> N$, so

$$
\left|\frac xy-\alpha\right|
=\frac{|A|}{y^2(x/y+\alpha)}
<\frac{1}{2y^2}.
$$

Legendre's continued-fraction criterion implies that $x/y$ is an ordinary convergent of $\alpha$. This identifies a member of **every** eligible pair in the stated ratio range. Continued-fraction forms also appear in published algorithms such as SQUFOF. SQUFOF looks for a square form and follows a second cycle. The criterion here concerns two irreducible forms on columns of determinant one. [Legendre's criterion and its proof, Proposition 1.6](https://www.imo.universite-paris-saclay.fr/~arnaud.durand/files/topics_mnt.pdf) · [Gower and Wagstaff](https://homes.cerias.purdue.edu/~ssw/squfof.pdf)

## One exact test for all companions

Let $D=4N$. Number the convergents $v_j=(x_j,y_j)$ starting at $j=1$, the integer part, and set $v_0=(1,0)$. Set $P_0=0,Q_0=1,a_0=\lfloor\sqrt D\rfloor$ and iterate

$$
P_j=a_{j-1}Q_{j-1}-P_{j-1},\qquad
Q_j=(D-P_j^2)/Q_{j-1},\qquad
a_j=\lfloor(a_0+P_j)/Q_j\rfloor .
$$

Write $L((x,y),(u,v))=xu-Dyv$. The two exact identities are

$$
A_j=L(v_j,v_j)=(-1)^jQ_j,\qquad L(v_j,v_{j-1})=(-1)^{j+1}P_j .
$$

At $j=1$ these follow by substitution. For the induction use $v_{j+1}=a_jv_j+v_{j-1}$ in the mixed product. The signed norm then follows from $L(v_{j+1},v_j)^2-A_{j+1}A_j=D$, because neighboring convergents have determinant of absolute value one.

Every unimodular companion is $\pm v_{j-1}+kv_j$ for some integer $k$. Its mixed product with $v_j$ runs over the residue classes $\pm P_j\bmod Q_j$. Thus a companion yields the desired split **exactly** when $p+q\equiv\pm P_j\pmod {Q_j}$ and $A_j$ is negative or positive nonsquare. Indeed, choosing the corresponding $k$ realizes $L=p+q$. The other discriminant is $((p+q)^2-4N)/A_j=(p-q)^2/A_j$, in the same signed square class. The identity produces the gcds for both factors. This diagnostic reads $p,q$ to recognize a hit at constant arithmetic cost per index. [Rust implementation](convergent_reach.rs)

## Results and checks

All 132 products passed the ratio check. None hit by index 1,048,576, even when the searched convergent was allowed to have the larger absolute discriminant. No period ended early. This accounts for 138,412,032 convergents. At every preregistered horizon, granting all preliminary work zero cost and using unchanged classical MPQS on misses gave exactly **1.000×** on this panel. Class-group and sieve methods that construct representations by other means are outside this calculation. [Classical comparison measurements](../reference104/tiny.md)

The 24 earlier inputs were checked at the same full horizon after the replication. All 25,165,824 convergents missed. On both panels, the smaller-norm column of any successful pair must occur at index $j\ge1{,}048{,}577$. Convergent denominators satisfy $y_1=1$, $y_2\ge1$, and $y_{j+1}\ge y_j+y_{j-1}$. Hence $y_j\ge F_j$ with $F_1=F_2=1$. Exact fast doubling gives

$$
10^{219139}\le F_{1048577}<10^{219140},\qquad
\operatorname{bitlength}(F_{1048577})=727965 .
$$

This excludes any pair of explicitly short polynomials in **this family** on these inputs. Compact algebraic representations can encode much larger coefficients. The height result is neither a complexity lower bound for algorithms using such representations nor a claim about all integer inputs.

An independent check retained both coordinates as arbitrary-precision integers, solved the two linear equations for each companion, and verified both output factors. Across 300 small semiprimes the first 60 indices agreed with Rust, including 30 positive-norm first hits, 74 negative-norm first hits and 196 misses. The control also covered 242 complete periods. [Direct verifier and timing ceiling](check_convergent.py)

Run the scalar replication and independent checks from this directory.

~~~sh
rustc --edition=2024 -O -C overflow-checks=yes -C target-cpu=generic \
  -C no-vectorize-loops -C no-vectorize-slp convergent_reach.rs -o /tmp/convergent-reach
/tmp/convergent-reach < ../reference104/replication-inputs.tsv | diff convergent-counts.tsv -
python3 -B check_convergent.py /tmp/convergent-reach
~~~
