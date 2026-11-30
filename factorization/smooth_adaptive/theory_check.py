"""Independent integer checks for bounded-precision cofactor reconstruction."""
import csv
import gzip
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def pushed(bounds, a, precision):
    lo, hi, shift = bounds
    lo *= a
    hi *= a
    k = max(0, hi.bit_length() - precision)
    scale = 1 << k
    return lo // scale, -(-hi // scale), shift + k


def recover(n, inv, bounds, word_bits):
    lo, hi, s = bounds
    z = n >> (s + word_bits)
    if lo and z // hi == z // lo and z // lo < 1 << word_bits:
        mask = (1 << word_bits) - 1
        return (z // hi << word_bits) | ((n * inv) & mask)
    return None


def small():
    # Deliberately tiny mantissas and words make ambiguity and rounding common.
    count = Counter()
    for q in range(1, 513, 2):
        for seq in ((3, 5, 7, 11), (13, 3, 13), (5, 5, 5, 3), (3,)*12):
            d = 1
            b = 1, 1, 0
            for a in seq:
                d *= a
                b = pushed(b, a, 5)
                lo, hi, s = b
                assert (lo << s) <= d <= (hi << s)
                n = q * d
                r = recover(n, pow(d, -1, 16), b, 4)
                if r is not None:
                    assert r == q
                count['certified' if r is not None else 'ambiguous_or_outside'] += 1
    assert min(count.values()) > 500
    return count


def walk(row):
    # Give the counterfactual oracle the constructor's true valuations one
    # odd prime at a time, ascending, packed into its maximal u64 powers.
    n = int(row['n_hex'], 16)
    factors = [s.split('^') for s in row['factors'].split(',')]
    factors = sorted((int(p, 16), int(e)) for p,e in factors)
    n >>= next((e for p,e in factors if p == 2), 0)
    d = 1
    b = 1, 1, 0
    log_lower = 0
    word = 1 << 64
    inv = 1
    count = Counter()
    tail = 1
    rounded = 0
    for p, original in factors:
        if p == 2:
            continue
        if p > 997:
            tail *= p**original
            continue
        e = original
        weight = (p**256).bit_length() - 1
        while e:
            a, k = 1, 0
            while k < e and a <= (word-1)//p:
                a *= p
                k += 1
            oldshift = b[2]
            b = pushed(b, a, 63)
            rounded += (b[2] != oldshift)
            d *= a
            inv = inv * pow(a, -1, word) % word
            e -= k
            log_lower += k * weight
            lo, hi, s = b
            assert (lo << s) <= d <= (hi << s) and (hi-lo)*(1<<61) <= rounded*hi
            assert n % d == 0
            r = n // d
            got = recover(n, inv, b, 64)
            assert got is None or got == r
            count['observations'] += 1
            if got is not None:
                count['interval_certificates'] += 1
            if log_lower >= 256*(n.bit_length()-64):
                assert (n*inv) % word == r
                count['word_certificates'] += 1
    assert d * tail == n
    tail_class = '1' if tail == 1 else str(tail.bit_length())+'b'
    final_word = log_lower >= 256*(n.bit_length()-64)
    final_interval = recover(n, inv, b, 64) == tail
    return tail_class, final_word, final_interval, count


def main():
    print('Reduced precision exhaustive test', dict(small()))
    by_tail, all_counts = {}, Counter()
    for panel in ('discovery', 'confirmation'):
        with gzip.open(HERE/f'{panel}_inputs.tsv.gz', 'rt') as f:
            for row in csv.DictReader(f, delimiter='\t'):
                if row['role'] != 'formal':
                    continue
                tail, word, interval, counts = walk(row)
                group = by_tail.setdefault(tail, Counter())
                group.update({'inputs':1,'word_final':int(word),'interval_final':int(interval)})
                all_counts.update(counts)
    print('Formal-pair oracle observations', dict(all_counts))
    for tail in sorted(by_tail):
        print(tail, dict(by_tail[tail]))


if __name__ == '__main__':
    main()
