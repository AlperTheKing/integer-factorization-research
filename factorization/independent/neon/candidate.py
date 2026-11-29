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
