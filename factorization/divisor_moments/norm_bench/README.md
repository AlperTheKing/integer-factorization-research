# Cost of one divisor-sum residue on ordinary balanced inputs

For a product $N=pq$ of distinct primes greater than three with $N\equiv1\pmod3$, a single residue distinguishes the two possible factor types. The answer $\sigma_1(N)\bmod3$ is 1 when $p,q\equiv1\pmod3$ and 0 when $p,q\equiv2\pmod3$. On 320 products of 20–36 bits, a scalar Rust search for a representation of $N$ by $x^2+3y^2$ took **5.203 µs** per answer. FLINT factored the same integer and computed the same residue in **1.594 µs**. Each number contributes the median of eight timings to each mean. Across eight whole passes, the ratio of norm-search time to FLINT time ranged from 3.121 to 3.370. Both methods received only $N$. [Fixed protocol](protocol.md) · [All runs](timings.tsv.gz) · [Paired summaries](summary.tsv)

| Bits | Inputs | With a representation | Norm query, µs | FLINT query, µs | Norm / FLINT |
|---:|---:|---:|---:|---:|---:|
| 20 | 64 | 31 | 0.108 | 0.082 | 1.33 |
| 24 | 64 | 42 | 0.316 | 0.258 | 1.23 |
| 28 | 64 | 29 | 1.442 | 0.803 | 1.79 |
| 32 | 64 | 33 | 5.462 | 2.597 | 2.10 |
| 36 | 64 | 35 | 18.686 | 4.230 | 4.42 |
| All | 320 | 170 | 5.203 | 1.594 | 3.26 |

The 150 negative queries exhausted the permitted coordinate range, averaging 7.225 µs against FLINT's 1.594 µs. On the 170 positive queries, stopping at the first representation cost 3.418 µs against 1.594 µs. One small subgroup, the 42 positive 24-bit cases, favored the norm query at 0.232 versus 0.260 µs. Input selection by this subgroup would itself require knowing the answer. Timing variation was conspicuous at 20 bits: in one of the eight passes the norm query led there. The table covers these two implementations on the stated panel. It gives no lower bound for other ways of evaluating a norm or a divisor sum. [All bit-length and answer subgroups](summary.tsv)

## Why the queries agree

The residue formula follows from $\sigma_1(pq)=(p+1)(q+1)$. In the Eisenstein integers an unramified prime splits exactly when it is 1 modulo 3, and the ring has class number one. For squarefree $N=pq$, a norm of $N$ exists iff both primes split, since inert primes have even exponent in every norm. The integral norm in the basis for discriminant $-3$ is $a^2+ab+b^2$. For odd $N$ an associate with even second coefficient can be chosen: interchange $a,b$ if the first coefficient is even, and replace $(a,b)$ by $(-b,a+b)$ if both are odd. With the second coefficient $2y$, the norm is $(a+y)^2+3y^2$. Conversely each representation by the latter form is an Eisenstein norm. The scan over nonnegative $y$ and any nonnegative square $x^2$ is therefore exact. [Quadratic-character and norm background](../residue_information.md)

For each input the search scans $0\le y\le\lfloor\sqrt{N/3}\rfloor$, with a fixed wheel of allowable $y$ residues for $N\bmod2240$ and a second necessary square-residue test mod 143. Surviving remainders receive an exact integer square-root check. The wheel took 3.969 ms to construct once, including the independent second table, and occupied 681,128 resident bytes for its data and descriptors, excluding allocator bookkeeping. Amortizing this setup over a single 320-input panel adds 12.402 µs per query. The reported main comparison uses resident libraries and tables. No separate cold-start or allocator-footprint measurement of FLINT was made. [Run receipt](run.txt) · [Rust source](bench.rs)

The panel selected exact input bit length, comparable prime-factor sizes and $N\equiv1\bmod3$. Its generator sampled prime factors without an additional split-type filter and froze all inputs before timing. Every one of 5,120 measurements produced the answer obtained from the independently checked manifest primes. The fixed ordinary factorization comparator was FLINT's 64-bit n_factor in proved mode, followed by computing the geometric factor sum modulo 3. The returned item in both cases was the residue. The benchmark ran as one process with one caller on an Apple M5 Max on macOS. The Rust code disabled loop and SLP vectorization, and the native FLINT build was the same 3.7.0-dev word library as the quartic comparison. Core affinity and frequency were uncontrolled. [Panel](inputs.tsv) · [Native version and build context](../../quadratic_images/structured/README.md)

## Reproduction

Use the 64-bit FLINT 3.7 word-factor structure and set FLINT_LIB to the directory containing its shared library. With Rust 1.100.1 and Python 3, run these commands in this directory. Write alternative timings in a scratch directory.

~~~sh
rustc --edition=2024 -C opt-level=3 -C target-cpu=generic \
  -C no-vectorize-loops -C no-vectorize-slp -D warnings \
  -L "native=$FLINT_LIB" -C "link-arg=-Wl,-rpath,$FLINT_LIB" \
  bench.rs -o /tmp/norm-bit-bench
mkdir -p /tmp/norm-bit-results
/tmp/norm-bit-bench manifest /tmp/norm-bit-results/inputs.tsv
cmp inputs.tsv /tmp/norm-bit-results/inputs.tsv
/tmp/norm-bit-bench bench inputs.tsv /tmp/norm-bit-results/timings.tsv
gzip -nf /tmp/norm-bit-results/timings.tsv
cp summary.py /tmp/norm-bit-results/
python3 /tmp/norm-bit-results/summary.py
~~~

The SHA-256 hashes frozen before timing were 1d1aae582cad39ca028d170bd1caac273b980905a4273e5a060fc46c51d0aa1e for the manifest, e0cbb9f1f9c7dff519a15f1477640dc66d7619a0a7279d1e16a01c66abb0d28c for the Rust source and a17ce469b4bcc43b8f63e1a76cda626c7283e30b95c99f0a5e6fd00977ef817d for the protocol.
