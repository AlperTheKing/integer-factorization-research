"""Check extraction word counts on the archived ordered quadratic-sieve relations."""
import csv
from collections import Counter
from itertools import repeat
from math import gcd, prod
import sys

from dependency_character import ARCHIVE, COLUMN, bit_positions, factor, gf_basis, read_cases

WORD_MAX = (1 << 64) - 1
MEASURES = ('dependencies', 'original', 'whole_blocks', 'prime_stream', 'lower_bound',
            'stream_at_bound', 'original_with_unscale', 'stream_with_unscale',
            'pairs128', 'stream128', 'lower128', 'pairs128_with_unscale',
            'x_original', 'x_paired', 'x_with_unscale', 'x_paired_with_unscale')


def pack(values, limit=WORD_MAX):
    words = []
    partial = 1
    for value in values:
        assert 1 < value <= limit
        if partial * value > limit:
            words.append(partial)
            partial = value
        else:
            partial *= value
    if partial > 1:
        words.append(partial)
    return words


def lower_bound(value, bits=64):
    word_max = (1 << bits) - 1
    if value == 1:
        return 0
    count = (value.bit_length() - 1) // bits + 1
    while word_max ** count < value:
        count += 1
    assert word_max ** (count - 1) < value <= word_max ** count
    return count


def with_unscale(count):
    return count + count.bit_length() + count.bit_count() + 1


def dependency_cost(n, rows, powers, mask):
    x, signed_product = 1, 1
    total = Counter()
    small = []
    large = []
    negative_small = 0
    for j in bit_positions(mask):
        u, v = rows[j]
        x = x * u % n
        if abs(u) <= WORD_MAX:
            small.append(abs(u))
            negative_small += u < 0
        else:
            large.append(u)
        signed_product *= v
        for prime, exponent in powers[j]:
            total[prime] += exponent
    original = []
    prime_stream = []
    for prime, exponent in sorted(total.items()):
        assert exponent % 2 == 0
        factors = repeat(prime, exponent // 2)
        blocks = pack(factors)
        original.extend(blocks)
        prime_stream.extend(repeat(prime, exponent // 2))
    y = prod(original)
    assert y * y == signed_product and (x * x - signed_product) % n == 0
    merged = pack(original)
    streamed = pack(prime_stream)
    assert max(merged + streamed + [1]) <= WORD_MAX and prod(merged) == prod(streamed) == y
    least = lower_bound(y)
    assert least <= len(streamed) <= len(merged) <= len(original)
    paired = [prod(streamed[i:i + 2]) for i in range(0, len(streamed), 2)]
    wide = pack(prime_stream, (1 << 128) - 1)
    wide_lower = lower_bound(y, 128)
    assert prod(paired) == prod(wide) == y and max(paired, default=1) < 1 << 128
    assert wide_lower <= len(wide) <= len(paired)
    small_pairs = [prod(small[i:i + 2]) for i in range(0, len(small), 2)]
    assert max(small_pairs, default=0) < 1 << 128
    x_paired = len(small_pairs) + len(large)
    reconstructed = prod(small_pairs) * prod(large) * (-1 if negative_small % 2 else 1)
    assert reconstructed % n == x
    x_original = len(small) + len(large)
    return 1 < gcd(x - y, n) < n, {
        'dependencies': 1,
        'original': len(original),
        'whole_blocks': len(merged),
        'prime_stream': len(streamed),
        'lower_bound': least,
        'stream_at_bound': int(len(streamed) == least),
        'original_with_unscale': with_unscale(len(original)),
        'stream_with_unscale': with_unscale(len(streamed)),
        'pairs128': len(paired),
        'stream128': len(wide),
        'lower128': wide_lower,
        'pairs128_with_unscale': with_unscale(len(paired)),
        'x_original': x_original,
        'x_paired': x_paired,
        'x_with_unscale': with_unscale(x_original),
        'x_paired_with_unscale': with_unscale(x_paired),
    }


def audit(n, rows):
    basis = {}
    powers = []
    first_split = Counter()
    complete = Counter()
    split = False
    for index, (_, value) in enumerate(rows):
        exponents = factor(abs(value))
        powers.append(exponents)
        parity = int(value < 0)
        for prime, exponent in exponents:
            if exponent % 2:
                parity |= 1 << COLUMN[prime]
        mask = gf_basis(parity, 1 << index, basis)
        if not mask:
            continue
        proper, event = dependency_cost(n, rows, powers, mask)
        complete.update(event)
        if not split:
            first_split.update(event)
            split = proper
    assert split
    return first_split, complete


def main():
    assert pack([2, 3, 5, 2, 2], 15) == [6, 10, 2]
    assert pack([], 15) == []
    assert [lower_bound(x) for x in (1, WORD_MAX, WORD_MAX + 1, WORD_MAX**2, WORD_MAX**2 + 1)] == [0, 1, 2, 2, 3]
    writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(['panel', 'case', 'n_hex', 'through', *MEASURES])
    for panel, index, n, rows in read_cases(ARCHIVE):
        for cut, counts in zip(('first_split', 'full_basis'), audit(n, rows), strict=True):
            writer.writerow([panel, index, f'{n:x}', cut, *(counts[k] for k in MEASURES)])


if __name__ == '__main__':
    main()
