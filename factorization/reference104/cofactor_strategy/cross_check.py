"""Independent Gaussian-integer oracle for the fixed Lucas trace collision probes."""
import argparse
import ctypes as ct
import json
import math
import random

M = math.lcm(*range(1, 97))
STAGES = ('solo65', 'twin', 'cross1', 'cross4', 'cross12')


def mul(x, y, n):
    a, b = x
    c, d = y
    return ((a*c - b*d) % n, (a*d + b*c) % n)


def traces(n, a):
    inv = pow(a*a + 1, -1, n)
    z = ((a*a - 1)*inv % n, 2*a*inv % n)
    t = (1, 0)
    for bit in bin(M)[2:]:
        t = mul(t, t, n)
        if bit == '1':
            t = mul(t, z, n)
    assert (t[0]*t[0] + t[1]*t[1]) % n == 1
    acc = (1, 0)
    out = []
    for _ in range(12):
        acc = mul(acc, t, n)
        out.append(2*acc[0] % n)
    return out


def oracle(n):
    result = {}
    def proper(d):
        return d if 1 < d < n else 0
    if n % 2 == 0:
        return {s:(proper(2), 'even') for s in STAGES}
    if n % 5 == 0:
        return {s:(proper(5), 'denominator') for s in STAGES}
    u = traces(n, 2)
    f = proper(math.gcd(n, u[0] - 2))
    if f:
        return {s:(f, 'left_endpoint') for s in STAGES}
    result['solo65'] = (0, 'miss')
    if n % 17 == 0:
        result.update((s, (proper(17), 'denominator')) for s in STAGES[1:])
        return result
    v = traces(n, 4)
    f = proper(math.gcd(n, v[0] - 2))
    if f:
        result.update((s, (f, 'right_endpoint')) for s in STAGES[1:])
        return result
    result['twin'] = (0, 'miss')
    for w in (1, 4, 12):
        # Multiplying per-entry gcds before the final gcd preserves the
        # contribution of every factor, including repeated prime powers.
        factors = [math.gcd(n, a-b) for a in u[:w] for b in v[:w]]
        batch = math.gcd(n, math.prod(factors))
        d = proper(batch)
        reason = 'batch' if d else 'miss'
        if batch == n:
            d = next((f for f in factors if proper(f)), 0)
            reason = 'replay' if d else 'saturated'
        result[f'cross{w}'] = (d, reason)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('library')
    cli.add_argument('--limit', type=int, default=4096)
    args = cli.parse_args()
    probe = ct.CDLL(args.library).cross_probe
    probe.argtypes = [ct.c_char_p, ct.c_char_p, ct.POINTER(ct.c_char)]
    probe.restype = ct.c_int
    out = ct.create_string_buffer(33)
    for stage, encoded in [(b'bad', b'77'), (b'twin', b''), (b'twin', b'0'), (b'twin', b'1'),
                           (b'twin', b'f' * 33), (b'twin', b'+3'), (b'twin', b'0x99')]:
        assert probe(stage, encoded, out) < 0
    rng = random.Random(973)
    larger = [1831*2027, 1831*6521]
    for p, local_pair in ((1831, (3, 1)), (2027, (2, 3)), (6521, (1, 3))):
        # Explicit inert and split prime fixtures with no endpoint hits.
        assert all(p % d for d in range(2, math.isqrt(p)+1))
        left, right = traces(p, 2), traces(p, 4)
        assert left[0] != 2 and right[0] != 2
        j, k = local_pair
        assert left[j-1] == right[k-1]
    assert oracle(1831*6521)['cross4'] == (6521, 'replay')
    assert oracle(1831*2027)['cross4'] == (2027, 'replay')
    for width in (63, 64, 65, 95, 96, 97, 125, 126, 127, 128):
        for _ in range(20):
            larger.append((1 << (width-1)) | rng.getrandbits(width-1) | 1)
    # The small exhaustive sweep exercises many endpoint hits; pairs with
    # nonsmooth local group orders additionally exercise cross-only events.
    primes = [p for p in range(107, 2100)
              if all(p % d for d in range(2, math.isqrt(p)+1))]
    for _ in range(600):
        larger.append(rng.choice(primes)*rng.choice(primes))
    counts = {stage:{} for stage in STAGES}
    examples = {}
    inputs = list(range(2, args.limit + 1)) + larger
    for n in inputs:
        expected = oracle(n)
        for stage, (f, reason) in expected.items():
            actual = probe(stage.encode(), format(n, 'x').encode(), out)
            value = int(out.value, 16) if out.value else 0
            assert (actual, value) == (int(f != 0), f), (n, stage, f, actual, value)
            if value:
                assert 1 < value < n and n % value == 0
            counts[stage][reason] = counts[stage].get(reason, 0) + 1
            if stage == 'cross12' and reason in ('batch', 'replay') and not expected['twin'][0]:
                examples.setdefault(reason, (n, value))
    assert set(examples) == {'batch', 'replay'}, examples
    print(json.dumps(dict(inputs=len(inputs), calls=len(inputs)*len(STAGES),
                          exhaustive_to=args.limit, counts=counts,
                          first_cross_only_examples=examples), indent=2))


if __name__ == '__main__':
    main()
