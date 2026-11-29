# Candidate Algorithm: HD-SIQS-1LP (Half-Discriminant, Tile-Presieved, Root-Matched SIQS with Single Large Prime)

## 1. Mathematical Rationale

For randomly generated balanced semiprimes $n = pq$ in the **72–104 bit** regime ($n \approx 10^{22}\text{–}10^{31}$, $p \approx q \approx 2^{36}\text{–}2^{52}$), generic $O(n^{1/4})$ algorithms (Pollard–Brent, Shanks' SQUFOF) scale from $\sim 3\times 10^5$ modular multiplications / form reductions at 72 bits to $\sim 8\times 10^7$ at 104 bits, while GNFS overhead is far too large until $>330$ bits. The classical optimum in this band is a **Self-Initializing Quadratic Sieve (SIQS)** with complexity $L_n[1/2, 1] = \exp\!\left((1+o(1))\sqrt{\ln n \ln\ln n}\right)$, specifically engineered for the **L1-cache / 64-bit-cofactor regime**.

HD-SIQS-1LP combines six multiplicative algorithmic and constant-factor optimizations tailored directly to 72–104 bits:

### 1.1 Half-Discriminant $kn \equiv 1 \pmod 8$ Formulation
For odd $n$, any odd squarefree multiplier $k \equiv n \pmod 8$ satisfies $N = kn \equiv 1 \pmod 8$ (since $x^2 \equiv 1 \pmod 8$ for all odd $x$). Choose $a = q_1 q_2 \cdots q_s$ as a product of $s$ distinct odd factor-base primes not dividing $k$, and choose $b \in \mathbb{Z}$ such that:
$$b^2 \equiv N \pmod a \qquad \text{and} \qquad b \equiv 1 \pmod 2.$$
Because $b$ is odd, $b^2 \equiv 1 \equiv N \pmod 8$. With $\gcd(a, 8) = 1$, we obtain $8a \mid (b^2 - N)$ unconditionally, so
$$c' = \frac{b^2 - N}{4a} \in 2\mathbb{Z}, \qquad R(y) = a y^2 + b y + c', \qquad 4 a R(y) = (2 a y + b)^2 - N.$$
This yields four simultaneous gains over standard SIQS ($Q(x) = a x^2 + 2bx + c$):
1. **Half-size polynomial values:** Choosing $a \approx \frac{\sqrt{N}}{\sqrt{2}\,M}$ balances $|R(0)|$ and $|R(\pm M)|$ at $\max_{|y|\le M} |R(y)| \approx \frac{M\sqrt{N}}{2\sqrt{2}}$, a **2× reduction** relative to $\frac{M\sqrt{N}}{\sqrt{2}}$.
2. **Guaranteed extra powers of 2:** Since $a, b$ are odd and $c'$ is even, $y(ay+b)$ is even for every $y \in \mathbb{Z}$, so $2 \mid R(y)$ identically and $\mathbb{E}[v_2(R(y))] = 2$ (saving 3 total bits of odd cofactor relative to $N \not\equiv 1 \pmod 8$).
3. **Parity-preserving Gray-code switching with simplified root step:** Starting from $b_0 \equiv \sum_{l=0}^{s-1} B_l \pmod a$ adjusted by $\pm a$ once (if needed) to make $b_0$ odd, every Gray-code step updates $b \leftarrow b + 2\epsilon B_v$ ($\epsilon \in \{\pm 1\}$, $v \in \{1,\dots,s-1\}$), which **never alters the parity of $b$**. All $2^{s-1}$ polynomials automatically preserve $8a \mid (b^2 - N)$. Moreover, for $y = j - M$, the modular roots $r_{1,2} \equiv (2a)^{-1}(\pm r_p - b) + M \pmod p$ update by
   $$r_{\text{new}} \equiv r_{\text{old}} - \epsilon\,(a^{-1} B_v \bmod p) \pmod p,$$
   canceling the factor of $2$.
4. **Near-64-bit native cofactors across the entire range:** Even at 104 bits ($M = 32768$), $\max |R(y)| \lesssim 2^{67.5}$. After stripping $2^{v_2}$ and small primes, virtually every smooth candidate fits in a single native `uint64_t`.

### 1.2 Exact Hensel-Lifted Knuth–Schroeppel Multiplier Selection
Among odd squarefree $k \le 199$ with $k \equiv n \pmod 8$ and $\gcd(k, n) = 1$, we maximize the Murphy-$\alpha$ / Knuth–Schroeppel score over odd primes $3 \le p \le 97$:
$$S(k) = -\frac{1}{2}\ln k + \sum_{3 \le p \le 97} w(p, k), \qquad w(p, k) = \begin{cases} \frac{2\ln p}{p-1} & \text{if } \left(\frac{kn}{p}\right) = +1, \\ \frac{\ln p}{p} & \text{if } p \mid k \text{ (single root, } v_p \le 1\text{)}, \\ 0 & \text{if } \left(\frac{kn}{p}\right) = -1. \end{cases}$$
This typically adds $2.5\text{–}4.5$ bits of effective smoothness, shifting the Dickman parameter $u = (\log |R| - \alpha)/\log B$ downward by $\sim 0.2\text{–}0.35$ (a $\sim 2\text{–}4\times$ yield boost).

### 1.3 L1-Cache Sieve + Periodic Tile Presieving (Including $v_2$)
Sieve widths $2M \in [16\text{ KB}, 64\text{ KB}]$ across 72–104 bits fit inside L1/L2 cache. The smallest primes ($2, 3, 5, 7, 11$) normally account for $>50\%$ of all sieve writes; skipping them blurs thresholds and inflates false positives. Instead, we pack $2\min(3, v_2(R(y)))$ (periodic mod $8$) together with the smallest odd factor-base primes whose product $P_{\text{tile}} = 8 \prod_{i=1}^{t} p_i \le \min(3500, M/2)$ into a small tile and replicate it across the sieve array via bulk memory copy. This eliminates over half of sieve writes with **zero loss of log-estimate precision**.

### 1.4 32-Chunk Valley Thresholding
Splitting $[-M, M)$ into 32 chunks computes a local threshold per chunk from the local $\max |R(y)|$. This harvests the dense smooth relations near the two roots $y \approx \pm M/\sqrt{2}$ without relaxing thresholds near the peaks $y = 0, \pm M$.

### 1.5 Exact Residual-Log, Root-Matched, Prime-Cofactor Trial Division
Logs are stored in half-bits, $\ell_p = \operatorname{round}(2\log_2 p)$. For $n \le 2^{104}$, the maximum possible sum of $\ell_p$ over distinct prime factors of $|R(y)| < 2^{68}$ plus the tile $v_2$ term is $< 155 < 255$, so `uint8` sieve cells **cannot overflow**. Because primes dividing $k$ are sieved on their single root only and primes dividing $a$ are excluded from sieving,
$$\text{rem}(j) = \text{sieve}[j] - \text{tile}[j \bmod P_{\text{tile}}]$$
is the **exact** sum of $\ell_p$ over all sieved factor-base primes dividing $R(j-M)$. For each survivor $j$:
- We test divisibility by $p \in \text{FB}_{\text{sieved}}$ using 16-bit index residues $j \bmod p \in \{r_1, r_2\}$ rather than dividing 64/68-bit `val` by every prime; multi-precision division executes only on the $\sim 5\text{–}8$ primes that actually divide `val`.
- After stripping $2$, tile primes, and $a$-primes, we reject clear false positives via $2\operatorname{bitlen}(\text{val}) > \lfloor 2\log_2 L\rfloor + \text{rem} + 18$.
- The scan exits early on three **exact** conditions: `val == 1`, `rem < fb_log[idx]` (since `fb_log` is non-decreasing, no remaining sieved prime can divide `val`), or `val <= L and p * p > val` (remaining `val` is provably prime: if `val <= B`, it is resolved via an $O(1)$ table lookup in the factor base; if `B < val <= L`, it is immediately accepted as a single large prime with no primality test).

### 1.6 Division-Free 1LP Star-Graph Combining & High-Bit-First $\mathbb{F}_2$ Elimination
With $L = \min(B^2 - 1, \alpha B)$, any cofactor $B < C \le L$ left after dividing out all primes $\le B$ in the factor base is **provably prime** (no prime $q \le B$ outside the factor base can divide $R(y)$ once $n$ has no factor $\le B$). Two partials $X_1^2 \equiv 4 L S_1$ and $X_2^2 \equiv 4 L S_2 \pmod n$ sharing $L$ combine as $(X_1 X_2)^2 \equiv (4L)^2 S_1 S_2 \pmod n$ by recording `rhs_mult = (4 * L) % n`—avoiding modular inversions completely.

Compact factor bases ($|FB| = 175\text{–}600$ for 72–104 bits) keep the $\mathbb{F}_2$ matrix tiny ($\le 620\times 601$ bits, or 10 `uint64_t` words per row). Indexing bit positions with the **largest primes at the highest bits** and pivoting on `mask.bit_length() - 1` automatically eliminates the sparsest columns first, keeping intermediate rows sparse.

---

## 2. Scope, Expected Advantage, and Limitations

### Scope
- **Primary target:** Randomly generated balanced semiprimes of **72 to 104 bits** ($n = pq$, $p \approx q$).
- **Operation-count estimates (theoretical; no timings are claimed):**
  - At **72 bits** ($|FB|=175$, $2M=16384$, $s=3$): effective cofactor $\approx 2^{45}$, $B \approx 2300$, $u \approx 4.0$, requiring roughly **3–6 polynomials** ($\sim 10^5$ sieve byte additions).
  - At **88 bits** ($|FB|=340$, $2M=32768$, $s=4$): effective cofactor $\approx 2^{53.5}$, $B \approx 5200$, $u \approx 4.3$, requiring roughly **5–10 polynomials** ($\sim 4\times 10^5$ sieve byte additions, typically 1–2 choices of $a$).
  - At **104 bits** ($|FB|=600$, $2M=65536$, $s=5$): effective cofactor $\approx 2^{62.5}$, $B \approx 10000$, $u \approx 4.7$, requiring roughly **10–18 polynomials** ($\sim 1.5\times 10^6$ sieve byte additions, typically 1–2 choices of $a$).
- **Baseline context for the 10–20× target:**
  - Relative to **$O(n^{1/4})$ algorithms** (Pollard–Brent, SQUFOF) across 80–104 bits, and relative to **single-polynomial QS or textbook MPQS** (lacking Gray-code SIQS, $kn \equiv 1 \pmod 8$, tile presieving, 1LP, and root-matched trial division) across 72–104 bits, the combined reduction in arithmetic work and memory traffic targets or exceeds **10–20×** (widening further near 104 bits against $O(n^{1/4})$).
  - **Honest caveat:** Against an already heavily optimized native SIMD SIQS engine (e.g., `msieve`, `yafu`, `FLINT`), a 10–20× advantage is **not** claimed—this candidate belongs to the same $L_n[1/2, 1]$ complexity class and competes via lower setup, L1-resident presieving, and low-overhead 1LP/trial-division tuned specifically to 72–104 bits rather than a new asymptotic barrier.
- **Degenerate inputs handled cleanly:** Even numbers, small prime factors ($\le B$), prime inputs (via deterministic Miller–Rabin), perfect powers $p^e$ (which congruence-of-squares methods cannot split directly), and small composites ($<44$ bits via a fixed-budget Pollard–Brent fallback) are all handled inside `split(n)`.

### Limitations
- **Fixed work budget:** Sieving terminates after `max_polys` polynomials and returns `None` if no nontrivial factor was extracted. For balanced 72–104 bit semiprimes the budget provides $>20\times$ headroom over expected polynomial counts, but inputs well above 115–120 bits will exhaust the budget.
- **Scaling past ~130 bits:** Dense bit-parallel elimination is $O(|FB|^3 / w)$, non-bucketed sieving loses cache locality once $2M$ exceeds L2 cache, and double large primes (2LP) plus Block Lanczos / Block Wiedemann become necessary above ~130–160 bits.
- **Unbalanced semiprimes:** Prime factors $\le B$ are caught immediately during factor-base construction; factors in $(B, n^{1/4})$ are still split in time depending only on $n$, though ECM would exploit small-factor imbalance faster.

### Notes for Native (C/C++/Rust) Translation
1. **Division-free root matching:** Precompute `inv_p = ceil(2^32 / p)` (`uint32_t`) per factor-base prime; for $j < 65536$, `rem = j - (((uint64_t)j * inv_p) >> 32) * p` replaces hardware division with a multiply-shift and vectorizes 8-wide in AVX2 / 4-wide in NEON.
2. **SIMD chunk scan:** Scan each 2 KB chunk with `vmax` / `vpmovmskb` (AVX2) or `vcge` (NEON) against `thresh` to inspect 16–32 sieve bytes per cycle.
3. **64-bit cofactor fast path:** Evaluate `raw = (a*y + b)*y + c_prime` in `__int128`, immediately shift right by `__builtin_ctzll`, and after stripping tile primes drop to `uint64_t` whenever `val <= UINT64_MAX`.
4. **Fixed-width $\mathbb{F}_2$ rows:** At 104 bits ($|FB| = 600$), each parity mask fits in `uint64_t[10]` and each combination mask in `uint64_t[11]`, avoiding heap allocations in elimination.

---

## 3. Fixed Parameters

| `n.bit_length()` | Target `\|FB\|` | Sieve half-width `M` (`2M` bytes) | 1LP cap `L = min(B^2 - 1, mult * B)` | Poly budget `max_polys` |
|---|---|---|---|---|
| `44..52` | 80 | 2048 (4 KB) | `40 * B` | 120 |
| `53..64` | 120 | 4096 (8 KB) | `50 * B` | 180 |
| `65..74` | 175 | 8192 (16 KB) | `64 * B` | 240 |
| `75..82` | 240 | 16384 (32 KB) | `64 * B` | 320 |
| `83..90` | 340 | 16384 (32 KB) | `80 * B` | 480 |
| `91..98` | 460 | 24576 (48 KB) | `90 * B` | 720 |
| `99..106` | 600 | 32768 (64 KB) | `100 * B` | 1200 |
| `> 106` | 800 | 32768 (64 KB) | `100 * B` | 2000 |

- Multiplier search: odd squarefree $k \le 199$ with $k \equiv n \pmod 8$, scored over odd primes $p \le 97$.
- Presieve tile cap: $P_{\text{tile}} \le \min(3500, M/2)$.
- Thresholding: 32 equal chunks, half-bit log scale $\operatorname{round}(2\log_2 p)$, chunk slack $= 9$ half-bits, false-positive guard slack $= 18$ half-bits.
- Extra relations before first elimination batch: `+20` (and `+16` if all nullspace vectors in a batch are trivial).

---

## 4. Standalone Python Implementation and Deterministic Smoke Cases

```python
import bisect
import itertools
import math
from typing import Iterator, List, Optional, Tuple

# Fixed parameters: (max_bits, fb_target, sieve_half_width_M, lp_mult, max_polys)
_PARAM_TABLE: Tuple[Tuple[int, int, int, int, int], ...] = (
    (52, 80, 2048, 40, 120),
    (64, 120, 4096, 50, 180),
    (74, 175, 8192, 64, 240),
    (82, 240, 16384, 64, 320),
    (90, 340, 16384, 80, 480),
    (98, 460, 24576, 90, 720),
    (106, 600, 32768, 100, 1200),
    (10**9, 800, 32768, 100, 2000),
)

_SMALL_PRIMES: Tuple[int, ...] = (
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67,
    71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127, 131, 137, 139,
    149, 151, 157, 163, 167, 173, 179, 181, 191, 193, 197, 199,
)

_MR_BASES: Tuple[int, ...] = (
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47,
)

_KS_PRIMES: Tuple[Tuple[int, float], ...] = tuple(
    (p, math.log(p)) for p in _SMALL_PRIMES if 3 <= p <= 97
)


def _is_probable_prime(n: int) -> bool:
    if n < 2:
        return False
    for p in _MR_BASES:
        if n == p:
            return True
        if n % p == 0:
            return False
    d = n - 1
    s = 0
    while (d & 1) == 0:
        d >>= 1
        s += 1
    for a in _MR_BASES:
        if a >= n:
            break
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def _perfect_power_factor(n: int) -> Optional[int]:
    r = math.isqrt(n)
    if r * r == n:
        return r
    bits = n.bit_length()
    for e in _SMALL_PRIMES[1:]:
        if (1 << e) > n:
            break
        lo = 1 << max(0, (bits - 1) // e)
        hi = 1 << ((bits + e - 1) // e)
        while lo < hi:
            mid = (lo + hi) >> 1
            if mid**e < n:
                lo = mid + 1
            else:
                hi = mid
        if lo**e == n:
            return lo
    return None


def _pollard_brent(n: int, max_steps: int = 8192) -> Optional[int]:
    steps = 0
    for c in (1, 2, 3, 5, 7):
        y = 2
        r = 1
        q = 1
        g = 1
        x = y
        ys = y
        while g == 1 and steps < max_steps:
            x = y
            for _ in range(r):
                y = (y * y + c) % n
            k = 0
            while k < r and g == 1 and steps < max_steps:
                ys = y
                m = min(64, r - k)
                for _ in range(m):
                    y = (y * y + c) % n
                    q = (q * abs(x - y)) % n
                steps += m
                g = math.gcd(q, n)
                k += m
            r <<= 1
        if g == n:
            while True:
                ys = (ys * ys + c) % n
                g = math.gcd(abs(x - ys), n)
                if g > 1:
                    break
        if 1 < g < n:
            return g
    return None


def _sieve_primes(limit: int) -> List[int]:
    if limit < 2:
        return []
    is_p = bytearray(b"\x01") * (limit + 1)
    is_p[0] = is_p[1] = 0
    for i in range(2, math.isqrt(limit) + 1):
        if is_p[i]:
            start = i * i
            is_p[start : limit + 1 : i] = bytes((limit - start) // i + 1)
    return [i for i, v in enumerate(is_p) if v]


def _tonelli_shanks(a: int, p: int) -> int:
    a %= p
    if a == 0:
        return 0
    if (p & 3) == 3:
        return pow(a, (p + 1) >> 2, p)
    q = p - 1
    s = 0
    while (q & 1) == 0:
        q >>= 1
        s += 1
    z = 2
    while pow(z, (p - 1) >> 1, p) != p - 1:
        z += 1
    m = s
    c = pow(z, q, p)
    t = pow(a, q, p)
    r = pow(a, (q + 1) >> 1, p)
    while t != 1:
        i = 1
        tt = (t * t) % p
        while tt != 1:
            tt = (tt * tt) % p
            i += 1
        b = pow(c, 1 << (m - i - 1), p)
        m = i
        c = (b * b) % p
        t = (t * c) % p
        r = (r * b) % p
    return r


def _select_multiplier(n: int) -> Tuple[int, Optional[int]]:
    n8 = n & 7
    best_k = n8
    best_score = -1e18
    for k in range(n8, 200, 8):
        if (
            k % 9 == 0
            or k % 25 == 0
            or k % 49 == 0
            or k % 121 == 0
            or k % 169 == 0
        ):
            continue
        g = math.gcd(k, n)
        if 1 < g < n:
            return k, g
        if g == n:
            continue
        kn = k * n
        score = -0.5 * math.log(k)
        for p, log_p in _KS_PRIMES:
            r = kn % p
            if r == 0:
                score += log_p / p
            elif pow(r, (p - 1) >> 1, p) == 1:
                score += (2.0 * log_p) / (p - 1)
        if score > best_score:
            best_score = score
            best_k = k
    return best_k, None


def _generate_a_sets(
    cand_indices: List[int],
    fb_p: List[int],
    a_target: int,
    s: int,
) -> Iterator[List[int]]:
    cand_primes = [fb_p[idx] for idx in cand_indices]
    m = len(cand_primes)
    q_ideal = max(cand_primes[0], int(round(a_target ** (1.0 / s))))
    center = bisect.bisect_left(cand_primes, q_ideal)
    if center >= m:
        center = m - 1
    used = set()
    windows = (
        (max(0, center - 6), min(m, center + 18)),
        (0, m),
    )
    for w_lo, w_hi in windows:
        if w_hi - w_lo < s:
            w_lo, w_hi = 0, m
        for comb in itertools.combinations(range(w_lo, w_hi), s - 1):
            prod = 1
            for c in comb:
                prod *= cand_primes[c]
            need = max(1, a_target // prod)
            pos = bisect.bisect_left(cand_primes, need)
            if pos >= m:
                pos = m - 1
            comb_set = set(comb)
            best_key = None
            for delta in range(m):
                offsets = (pos,) if delta == 0 else (pos + delta, pos - delta)
                for cand_c in offsets:
                    if 0 <= cand_c < m and cand_c not in comb_set:
                        key = tuple(sorted(comb + (cand_c,)))
                        if key not in used:
                            used.add(key)
                            best_key = key
                            break
                if best_key is not None:
                    break
            if best_key is not None:
                yield [cand_indices[c] for c in best_key]


def split(n: int) -> Optional[int]:
    """Return a nontrivial integer factor of n, or None if prime or budget exhausted."""
    if n <= 3:
        return None
    if (n & 1) == 0:
        return 2
    for p in _SMALL_PRIMES[1:]:
        if n % p == 0:
            return p if p < n else None
    pp = _perfect_power_factor(n)
    if pp is not None:
        return pp
    if _is_probable_prime(n):
        return None

    bits = n.bit_length()
    if bits < 44:
        return _pollard_brent(n, max_steps=8192)

    # 1. Fixed parameter lookup
    fb_target, M, lp_mult, max_polys = _PARAM_TABLE[-1][1:]
    for max_bits, fbt, m_val, lpm, mp in _PARAM_TABLE:
        if bits <= max_bits:
            fb_target, M, lp_mult, max_polys = fbt, m_val, lpm, mp
            break

    # 2. Multiplier selection (guarantees N = k*n == 1 mod 8)
    k, direct = _select_multiplier(n)
    if direct is not None:
        return direct
    N = k * n

    # 3. Factor base construction (includes p = 2, all p | k, and QR primes)
    p_limit = max(1000, int(fb_target * (2.6 * math.log(fb_target + 10) + 6.0)))
    while True:
        primes = _sieve_primes(p_limit)
        fb_p: List[int] = [2]
        fb_root: List[int] = [0]
        fb_log: List[int] = [2]
        for p in primes[1:]:
            if n % p == 0:
                return p
            r = N % p
            if r == 0:
                fb_p.append(p)
                fb_root.append(0)
                fb_log.append(int(round(2.0 * math.log2(p))))
            elif pow(r, (p - 1) >> 1, p) == 1:
                fb_p.append(p)
                fb_root.append(_tonelli_shanks(r, p))
                fb_log.append(int(round(2.0 * math.log2(p))))
            if len(fb_p) >= fb_target and p >= k:
                break
        if len(fb_p) >= fb_target and fb_p[-1] >= k:
            break
        p_limit <<= 1

    num_fb = len(fb_p)
    fb_max = fb_p[-1]
    fb_index = {p: idx for idx, p in enumerate(fb_p)}
    L = min(fb_max * fb_max - 1, lp_mult * fb_max)
    L_hbits = int(2.0 * math.log2(L))

    # 4. Presieve tile selection (period P_tile = 8 * prod(tile_primes))
    P_tile = 8
    tile_cap = min(3500, M >> 1)
    tile_indices: List[int] = []
    for idx in range(1, min(num_fb, 6)):
        p = fb_p[idx]
        if P_tile * p <= tile_cap:
            P_tile *= p
            tile_indices.append(idx)
        else:
            break
    tile_end = 1 + len(tile_indices)
    tile_reps_v2 = P_tile >> 3

    # 5. Choose number of factors s in leading coefficient a
    cand_indices = [idx for idx in range(tile_end, num_fb) if k % fb_p[idx] != 0]
    a_target = max(1, math.isqrt(N >> 1) // M)
    s = 2
    while s < 7 and int(round(a_target ** (1.0 / (s + 1)))) >= 120:
        s += 1
    max_cand_p = fb_p[cand_indices[-1]]
    while s < 8 and int(round(a_target ** (1.0 / s))) > (max_cand_p >> 1):
        s += 1
    if s >= len(cand_indices) - 2:
        s = max(2, len(cand_indices) - 3)

    # 6. Relation storage and incremental F_2 elimination state
    rel_x: List[int] = []
    rel_mult: List[int] = []
    rel_facs: List[List[Tuple[int, int]]] = []
    rel_masks: List[int] = []
    partials = {}
    pivots = {}
    elim_pos = 0
    target_rels = num_fb + 20

    def _try_eliminate() -> Optional[int]:
        nonlocal elim_pos
        while elim_pos < len(rel_x):
            mask = rel_masks[elim_pos]
            comb = 1 << elim_pos
            elim_pos += 1
            while mask:
                bit = mask.bit_length() - 1
                piv = pivots.get(bit)
                if piv is None:
                    pivots[bit] = (mask, comb)
                    break
                mask ^= piv[0]
                comb ^= piv[1]
            else:
                A = 1
                rhs = 1
                exp_sum = [0] * num_fb
                tmp = comb
                while tmp:
                    lsb = tmp & -tmp
                    r_idx = lsb.bit_length() - 1
                    tmp ^= lsb
                    A = (A * rel_x[r_idx]) % n
                    rhs = (rhs * rel_mult[r_idx]) % n
                    for f_idx, e in rel_facs[r_idx]:
                        exp_sum[f_idx] += e
                for f_idx, e in enumerate(exp_sum):
                    if e:
                        rhs = (rhs * pow(fb_p[f_idx], e >> 1, n)) % n
                g = math.gcd(A - rhs, n)
                if 1 < g < n:
                    return g
                g = math.gcd(A + rhs, n)
                if 1 < g < n:
                    return g
        return None

    # 7. Main SIQS loop (fixed work budget: max_polys polynomials)
    size = M << 1
    chunk_w = size >> 5  # 32 chunks
    tile_full_reps, tile_tail = divmod(size, P_tile)
    roots1 = [0] * num_fb
    roots2 = [-1] * num_fb
    deltas = [[0] * num_fb for _ in range(s)]
    polys_done = 0

    for a_indices in _generate_a_sets(cand_indices, fb_p, a_target, s):
        if polys_done >= max_polys:
            break
        a = 1
        for idx in a_indices:
            a *= fb_p[idx]
        a_set = set(a_indices)
        sieve_indices = [idx for idx in range(tile_end, num_fb) if idx not in a_set]
        active_indices = tile_indices + sieve_indices

        B_vals: List[int] = []
        for idx in a_indices:
            q = fb_p[idx]
            aq = a // q
            gamma = (fb_root[idx] * pow(aq, -1, q)) % q
            if gamma > (q >> 1):
                gamma = q - gamma
            B_vals.append(aq * gamma)

        # Center initial b in [-a, a] while keeping b mod a and forcing b odd
        b = sum(B_vals)
        two_a = a << 1
        b = ((b + a) % two_a) - a
        if (b & 1) == 0:
            b = b - a if b > 0 else b + a
        c_prime = (b * b - N) // (a << 2)

        # Initialize modular roots and Gray-code deltas once per a
        for idx in active_indices:
            p = fb_p[idx]
            ainv = pow(a % p, -1, p)
            inv2a = (ainv * ((p + 1) >> 1)) % p
            rp = fb_root[idx]
            roots1[idx] = ((rp - b) * inv2a + M) % p
            roots2[idx] = -1 if rp == 0 else ((-rp - b) * inv2a + M) % p
            for v in range(1, s):
                deltas[v][idx] = ((B_vals[v] % p) * ainv) % p

        num_gray = 1 << (s - 1)
        for poly_i in range(num_gray):
            if polys_done >= max_polys:
                break
            if poly_i > 0:
                v = (poly_i & -poly_i).bit_length()
                d_row = deltas[v]
                if (poly_i >> v) & 1:
                    b += B_vals[v] << 1
                    for idx in active_indices:
                        p = fb_p[idx]
                        d = d_row[idx]
                        r1 = roots1[idx] - d
                        roots1[idx] = r1 + p if r1 < 0 else r1
                        r2 = roots2[idx]
                        if r2 >= 0:
                            r2 -= d
                            roots2[idx] = r2 + p if r2 < 0 else r2
                else:
                    b -= B_vals[v] << 1
                    for idx in active_indices:
                        p = fb_p[idx]
                        d = d_row[idx]
                        r1 = roots1[idx] + d
                        roots1[idx] = r1 - p if r1 >= p else r1
                        r2 = roots2[idx]
                        if r2 >= 0:
                            r2 += d
                            roots2[idx] = r2 - p if r2 >= p else r2
                c_prime = (b * b - N) // (a << 2)

            polys_done += 1

            # Build exact periodic presieve tile (v2 + smallest odd FB primes)
            a8 = a & 7
            b8 = b & 7
            c8 = c_prime & 7
            v2_tab = bytearray(8)
            for r in range(8):
                y8 = (r - M) & 7
                val8 = (a8 * y8 * y8 + b8 * y8 + c8) & 7
                if val8 == 0:
                    v2_tab[r] = 6
                elif (val8 & 3) == 0:
                    v2_tab[r] = 4
                else:
                    v2_tab[r] = 2
            tile = bytearray(v2_tab * tile_reps_v2)
            for idx in tile_indices:
                p = fb_p[idx]
                lp = fb_log[idx]
                for j in range(roots1[idx], P_tile, p):
                    tile[j] += lp
                r2 = roots2[idx]
                if r2 >= 0:
                    for j in range(r2, P_tile, p):
                        tile[j] += lp

            sieve = bytearray(tile * tile_full_reps)
            if tile_tail:
                sieve.extend(tile[:tile_tail])

            # Main sieve pass over non-tile, non-a primes
            for idx in sieve_indices:
                p = fb_p[idx]
                lp = fb_log[idx]
                for j in range(roots1[idx], size, p):
                    sieve[j] += lp
                r2 = roots2[idx]
                if r2 >= 0:
                    for j in range(r2, size, p):
                        sieve[j] += lp

            # 32-chunk scan with valley thresholding and early-exit verification
            y_v = -b // two_a
            for c_idx in range(32):
                lo = c_idx * chunk_w
                hi = lo + chunk_w
                y_lo = lo - M
                y_hi = hi - 1 - M
                v_lo = abs((a * y_lo + b) * y_lo + c_prime)
                v_hi = abs((a * y_hi + b) * y_hi + c_prime)
                max_v = v_lo if v_lo > v_hi else v_hi
                if y_lo <= y_v <= y_hi:
                    v_mid = abs((a * y_v + b) * y_v + c_prime)
                    if v_mid > max_v:
                        max_v = v_mid
                if max_v < 2:
                    thresh = 1
                else:
                    thresh = int(2.0 * math.log2(max_v)) - L_hbits - 9
                    if thresh < 1:
                        thresh = 1

                for j in range(lo, hi):
                    sv = sieve[j]
                    if sv < thresh:
                        continue
                    y = j - M
                    raw = (a * y + b) * y + c_prime
                    if raw == 0:
                        continue
                    if raw < 0:
                        mask = 1
                        val = -raw
                    else:
                        mask = 0
                        val = raw

                    factors: List[Tuple[int, int]] = []

                    # Strip factor of 2 (bit 1 of mask)
                    v2 = (val & -val).bit_length() - 1
                    if v2:
                        val >>= v2
                        factors.append((0, v2))
                        if v2 & 1:
                            mask ^= 2

                    # Strip presieved tile primes
                    for idx in tile_indices:
                        p = fb_p[idx]
                        r = j % p
                        if r == roots1[idx] or r == roots2[idx]:
                            e = 0
                            while val % p == 0:
                                val //= p
                                e += 1
                            factors.append((idx, e))
                            if e & 1:
                                mask ^= 1 << (idx + 1)

                    # Strip primes dividing a (each enters with +1 from a)
                    for idx in a_indices:
                        p = fb_p[idx]
                        e = 1
                        while val % p == 0:
                            val //= p
                            e += 1
                        factors.append((idx, e))
                        if e & 1:
                            mask ^= 1 << (idx + 1)

                    # Root-matched, residual-log bounded scan over sieved primes
                    rem = sv - tile[j % P_tile]
                    if val > 1 and rem > 0:
                        if (val.bit_length() << 1) > L_hbits + rem + 18:
                            continue
                        for idx in sieve_indices:
                            lp = fb_log[idx]
                            if rem < lp:
                                break
                            p = fb_p[idx]
                            if val <= L and p * p > val:
                                break
                            r = j % p
                            if r == roots1[idx] or r == roots2[idx]:
                                rem -= lp
                                e = 0
                                while val % p == 0:
                                    val //= p
                                    e += 1
                                factors.append((idx, e))
                                if e & 1:
                                    mask ^= 1 << (idx + 1)
                                if val == 1:
                                    break

                    if 1 < val <= fb_max:
                        idx = fb_index.get(val)
                        if idx is None:
                            continue
                        factors.append((idx, 1))
                        mask ^= 1 << (idx + 1)
                        val = 1

                    if val == 1:
                        x_mod = (2 * a * y + b) % n
                        if x_mod == 0:
                            continue
                        rel_x.append(x_mod)
                        rel_mult.append(2)
                        rel_facs.append(factors)
                        rel_masks.append(mask)
                    elif val <= L:
                        if n % val == 0:
                            return val
                        x_mod = (2 * a * y + b) % n
                        if x_mod == 0:
                            continue
                        prev = partials.get(val)
                        if prev is None:
                            partials[val] = (x_mod, factors, mask)
                        else:
                            x1, facs1, mask1 = prev
                            if x_mod != x1 and (x_mod + x1) % n != 0:
                                rel_x.append((x1 * x_mod) % n)
                                rel_mult.append((val << 2) % n)
                                rel_facs.append(facs1 + factors)
                                rel_masks.append(mask1 ^ mask)

            if len(rel_x) >= target_rels:
                factor = _try_eliminate()
                if factor is not None:
                    return factor
                target_rels = len(rel_x) + 16

    return _try_eliminate()


if __name__ == "__main__":
    def _next_prime(x: int) -> int:
        x |= 1
        while not _is_probable_prime(x):
            x += 2
        return x

    # Deterministic smoke cases: split(n) receives only the integer n.
    smoke_composites = [
        # 63-bit explicit semiprime: (2^31 - 1) * (2^32 - 5)
        ("63-bit literal", 9223372021822390277),
        # 72-bit balanced semiprime
        (
            "72-bit balanced",
            _next_prime((1 << 35) + 0x123456789)
            * _next_prime((1 << 36) + 0x987654321),
        ),
        # 88-bit balanced semiprime
        (
            "88-bit balanced",
            _next_prime((1 << 43) + (1 << 41) + 12345)
            * _next_prime((1 << 44) + (1 << 42) + 67891),
        ),
        # 104-bit balanced semiprime
        (
            "104-bit balanced",
            _next_prime((1 << 51) + (1 << 49) + 314159)
            * _next_prime((1 << 52) + (1 << 50) + 271828),
        ),
        # 93-bit perfect cube edge case: (2^31 - 1)^3
        ("93-bit prime cube", (2**31 - 1) ** 3),
    ]

    for label, n in smoke_composites:
        f = split(n)
        assert f is not None and 1 < f < n and n % f == 0, f"Failed {label}: {n}"
        print(f"[PASS] {label} ({n.bit_length()} bits): {n} = {f} * {n // f}")

    # Deterministic prime negative case
    p_prime = _next_prime(1 << 80)
    assert split(p_prime) is None
    print(f"[PASS] 81-bit prime ({p_prime.bit_length()} bits): returned None")
```
