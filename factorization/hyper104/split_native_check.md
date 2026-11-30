# Independent checks for the bounded factor-sum search

All five compiled Rust controls returned the expected result on 896 synthetic fixtures each. PARI proved both distinct odd prime factors of every product. With these labels, the only sum that yields a proper factor is $p+q$. Its exact offset from the start of the search is $z=p+q-1-\lfloor\sqrt{4N-1}\rfloor$. For short windows the checker also enumerates every sum and tests its integer discriminant. [Native checker](split_native_check.py) · [Rust implementation](split.rs)

| Outcome | Calls across five controls |
|---|---:|
| Valid synthetic semiprime fixtures | 4,480 |
| Returned a verified proper prime factor | 2,400 |
| True offset equal to the excluded right endpoint | 480 |
| True offset at the final included position | 625 |
| Input shares a prime factor with $1440\cdot77$ | 1,400 |
| Exactly 104 bits | 200 |

There are 760 small fixtures and 136 medium or large ones. The larger inputs include both sides of power-of-two search boundaries through $2^{28}$ and seeded 104-bit products with varied low limbs under fixed high-bit masks. The source hash was `2fab01f70c5c7cf54f96c3aca98e83958fa3808bad70db681ae496be3ceae676`. The five arms also returned failure on 45 prime or malformed calls and ten calls with a null output pointer or invalid variant.

To check the table for a wheel of size 77, the harness enumerates all 5,929 ordered residue pairs, including residues divisible by 7 or 11. Let $S_n$ denote their possible sums at product $n$. For every invertible scale $s$, division of both coordinates by $s$ is a bijection, so $s^{-1}S_n=S_{n s^{-2}}$. The harness compares the actual sorted Rust offsets to a direct enumeration of $j$ with $A+sj\in S_n$, for every origin, every product and all 60 unit scales. All 355,740 lists matched, including 78,540 at products divisible by 7 or 11. A test-only accessor in a temporary copy reads the production wheel's offset lists.

The independent Python search also checks the entire admitted set, all modular collisions, and the final proper factors against individual offsets. It covers 6,388 parameter configurations and 176 additional cases where the first wheel strictly divides the stride, with both centered and uncentered baby representatives. The representations give the same admissible offsets. Centering can either improve or worsen the giant visit at which a factor is recovered. For $N=69,M=5,Q=8,L=10$, the giant index moves from −3 to +5, increasing center-out visits from one to two. For $N=33,M=5,Q=8,L=17$, visits fall from two to one. [Exact offset and collision checker](split_oracle.py)

Run from this directory with a Rust compiler and a loadable PARI shared library.

```sh
python3 -B split_oracle.py
python3 -B split_native_check.py --pari /path/to/libpari.dylib
```
