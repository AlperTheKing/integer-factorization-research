# Mixed signs for two translates at a fixed gap

Across the 24 public 72–104-bit semiprimes in the rotation experiment, the selected quadratic pencils contain **no pair of irreducible members with mixed signs at any integer translates** $t<s$ satisfying $s-t\le4096$. The finite certificate below covers arbitrarily large positive and negative $t$. It uses the two known prime factors of each input. [Per-input counts](gap-counts.tsv) · [Original bounded-box search](rotations.md)

## Divisor classification

Let $N=pq$ for distinct odd primes. Take an integral quadratic pencil $F_t=F+tG$ with common root modulo $N$ and base resultant $R=\operatorname{Res}(F,G)=\eta N$, $\eta\in\{-1,1\}$. Write $D(t)=\operatorname{disc}(F_t)=D_0+Jt+Kt^2$ where $K=\operatorname{disc}(G)$. The resultant identity gives $J^2-4D_0K=16R$. In particular $K\ne0$, since $16R$ cannot be an integer square. [Definitions and resultant identity](alignment.md)

Fix a positive integer gap $h$ coprime to $N$, write $s=t+h$, and set $u=s+t$. The cross term of the discriminant of $F_s+xF_t$ is

$$
L=2D_0+Ju+K(u^2-h^2)/2.
$$

Here $u\equiv h\pmod 2$ and $L$ is even. Expanding gives

$$
L^2-4D(s)D(t)=16Rh^2,\qquad
(Ku+J)^2=16R+K^2h^2+2KL.
$$

If the two irreducible quadratics define the same field then $D(s)D(t)=Y^2>0$ for an integer $Y$. Put $X=L-2Y$ and $Z=L+2Y$. Both are divisible by four: $X/2$ and $Z/2$ have the same parity and their product $4Rh^2$ is even. Thus

$$
(X/4)(Z/4)=Rh^2.
$$

Each of $p,q$ occurs to exponent exactly one in this product. The signs are mixed precisely when the primes divide different factors, giving two proper gcds with $N$. In this case neither prime divides $Y$, so the discriminants are units modulo $N$. Choosing the sign of $Y$ to put $p$ in $X$, there exist $a,b>0$ and $\epsilon\in\{-1,1\}$ with

$$
X=4\epsilon p a,\qquad Z=4\epsilon\eta q b,\qquad ab=h^2.
$$

Hence every mixed pair yields one of the following square tests, one for each positive divisor $a$ of $h^2$ and each sign $\epsilon$:

$$
v^2=16R+K^2h^2+4\epsilon K(pa+\eta qb),\qquad b=h^2/a.
$$

For a nonnegative square, try each signed root $v$ and keep integral $u=(v-J)/K$ with $u\equiv h\pmod2$. This reconstructs $t=(u-h)/2$ and $s=(u+h)/2$. Verify that both leading coefficients are nonzero, that each discriminant is nonsquare, that their product is a positive square, and that both $\gcd(N,L\pm2Y)$ are proper. These direct checks make every returned pair sufficient, while the divisor classification proves completeness for every integer translate at that gap. The gcd calculation works directly on the integer coefficients, even if a leading coefficient is a nonunit.

## Number of candidates

At a fixed gap $h$ there are $2\tau(h^2)$ signed radicands and at most $4\tau(h^2)$ translate pairs to verify. For all unit gaps up to an integer $H\ge1$ the total number of pairs to verify is at most

$$
4\sum_{h\le H}\tau(h^2)\ \le\ 4H(1+\log H)^2 .
$$

For a prime power $r^e$, $2e+1\le (e+1)(e+2)/2$, so $\tau(h^2)\le d_3(h)$ for the ordered triple-divisor function $d_3$. Summing $d_3(h)$ counts positive triples with $abc\le H$. Summing first over $c$ bounds their number by $H(\sum_{a\le H}1/a)^2$. This bound counts candidates when $p$ and $q$ are supplied.

## Controls and finite certificate

| $R$ | $F, G$ | $(t,s)$ | $D(t),D(s)$ | $L$ | $\sqrt{D(t)D(s)}$ | gcds for $L-2Y,L+2Y$, using $Y>0$ |
|---:|---|---:|---:|---:|---:|---:|
| $-143$ | $x^2+4x+1$, $2x^2-4x-5$ | $(0,1)$ | $12,48$ | $4$ | $24$ | $11,13$ |
| $85$ | $3x^2-6x-4$, $x^2+1$ | $(-14,-6)$ | $-756,-84$ | $-584$ | $252$ | $17,5$ |

The toy checks compare the divisor classification with direct examination of every integer $-500\le t\le500$ and every unit gap $1\le h\le20$ on both pencils. Reversing the input order of the prime factors gives the same matches. [Executable controls](gap_audit.py)

The 24 larger inputs use the same pencil and modulus selection as the bounded-box study. They consist of the first 12 cases for seed 106003 and the first case at each of 12 specified widths (72, 75, 78, 81, 84, 87, 90, 93, 96, 99, 102 and 104 bits) for seed 106019. Every prime factor exceeds the gap limit. The pencil construction uses $N$ alone, while the divisor scan reads the published $p,q$ for that modulus. [Pencil construction](pencil.md) · [Input manifest](../rust104/replication_inputs.tsv)

| Panel | Pencils | Signed radicands tested | Integer squares | Mixed pairs |
|---|---:|---:|---:|---:|
| Seed 106003 | 12 | 3,012,384 | 0 | 0 |
| Seed 106019 | 12 | 3,012,384 | 0 | 0 |
| Total | 24 | 6,024,768 | 0 | 0 |

For $H=4096$, $\sum_{h\le H}\tau(h^2)=125{,}516$, giving 251,032 signed tests per input. The certificate covers only mixed signs in the chosen pencils and the specified gaps. Globally aligned pairs, larger gaps, rational slopes and other pencil choices remain outside this conclusion. The public factor labels make the classification an existence check, with no inference about factoring time. [Raw counts](gap-counts.tsv)

Run from the project root:

```sh
python3 -B factorization/doublequad104/gap_audit.py --example
python3 -B factorization/doublequad104/gap_audit.py factorization/rust104/replication_inputs.tsv --max-gap 4096
```
