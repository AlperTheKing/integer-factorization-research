"""Exact dependence census for every physical position of an archived polynomial prefix."""
import argparse
import csv
from math import isqrt, prod
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parents[1] / 'tifa104'
sys.path.insert(0, str(ARCHIVE))
import square_tail as old


def coordinate(poly, pos):
    sign, width, d, a, b, c = poly
    assert 0 <= pos < width
    x = pos if sign > 0 else -1 - pos
    z = d * x
    return a*z + b, (a*z + 2*b)*z + c


def census(n, base, halves, labels, helper, sweep, bound_only):
    width = halves[0][1]
    assert all(h[1] == width for h in halves)
    count = len(halves) * width
    with tempfile.TemporaryFile(mode='w+') as data:
        data.write(f'{count} {prod(base):x}\n')
        for half in halves:
            data.writelines(f'{abs(coordinate(half, pos)[1]):x}\n' for pos in range(width))
        data.seek(0)
        output = subprocess.run([helper], stdin=data, capture_output=True, text=True, check=True)
    parity = {}
    rows = []
    seen = set()
    start = -1
    survivors = 0
    for line in output.stdout.splitlines():
        pos, raw, *atoms = line.split()
        index = int(pos)
        assert start < index < count
        start = index
        survivors += 1
        fill, offset = divmod(index, width)
        u, value = coordinate(halves[fill], offset)
        if abs(u) in seen:
            continue
        seen.add(abs(u))
        r = int(raw, 16)
        odd = tuple(int(a, 16) for a in atoms)
        kernel = prod(odd)
        assert len(set(odd)) == len(odd) and r % kernel == 0
        assert isqrt(r // kernel)**2 == r // kernel
        assert r not in parity or parity[r] == odd
        parity[r] = odd
        rows.append((fill+1, u, r, value * halves[fill][3]))
    def solve(allowed):
        selected = old.peel(allowed, parity)
        witness = []
        nullity, first, divisor, last = old.solve(n, base, selected, parity, labels, witness)
        indices = sorted(old.offset(halves, fill, u) for fill, u in witness)
        position = old.offset(halves, first, last)
        assert not indices or indices[-1] == position
        return len(selected), nullity, first, position, divisor, indices
    policies = [('unrestricted', None, None), ('two_16384', 2, 16384)]
    if sweep:
        for limit, label in [(2, 'two'), (3, 'three'), (None, 'any')]:
            for bound in [16384, 65536, 262144, 1048576, 16777216, None]:
                if (limit, bound) in [(2, 16384), (None, None)]:
                    continue
                policies.append((f'{label}_{bound or "unbounded"}', limit, bound))
    if bound_only:
        policies = [(f'any_{bound_only}', None, bound_only)]
    result = {}
    for name, limit, bound in policies:
        chosen = [row for row in rows if
                  (limit is None or len(parity[row[2]]) <= limit)
                  and (bound is None or max(parity[row[2]], default=0) <= bound)]
        res = solve(chosen)
        result[name] = res
        if 'unrestricted' in result:
            unlimited = result['unrestricted']
            assert unlimited[1] >= res[1]
            assert not res[2] or (unlimited[2] and unlimited[3] <= res[3])
    return count, survivors, result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('helper', type=Path)
    cli.add_argument('out', type=Path)
    cli.add_argument('--bits', choices=(80, 120), type=int, required=True)
    cli.add_argument('--halves', type=int, default=0, help='0 means the full archived prefix')
    cli.add_argument('--cases', type=int, default=8)
    policy = cli.add_mutually_exclusive_group()
    policy.add_argument('--sweep', action='store_true', help='count and size limits on odd exterior prime labels')
    policy.add_argument('--bound-only', type=int, help='check one common exterior-prime bound')
    args = cli.parse_args()
    assert args.halves >= 0 and args.cases > 0 and (args.bound_only is None or args.bound_only >= 2)
    cases, labels, _ = old.load()
    control = {r['n_hex']: r for r in old.records(ARCHIVE/'square_tail.tsv')}
    chosen = [n for n in cases if n.bit_length() == args.bits][:args.cases]
    assert chosen
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out/'rank.tsv').open('w') as f, (args.out/'witnesses.tsv').open('w') as g:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        cert = csv.writer(g, delimiter='\t', lineterminator='\n')
        writer.writerow('n_hex bits halves positions survivors_before_peel policy core nullity first_fill first_position factor_hex'.split())
        cert.writerow(['n_hex', 'policy', 'factor_hex', 'positions'])
        for n in chosen:
            _, base, _, frames = cases[n]
            halves = frames[:args.halves] if args.halves else frames
            count, retained, results = census(n, base, halves, labels[n], args.helper.resolve(), args.sweep, args.bound_only)
            primary = next(iter(results.values()))
            for policy, res in results.items():
                core, nullity, first, pos, divisor, indices = res
                hn = f'{n:x}'
                fd = f'{divisor:x}' if divisor else '-'
                if n.bit_length() == 80 and len(halves) == len(frames):
                    if policy == 'unrestricted':
                        r = control[hn]
                        assert (core, nullity, first, pos, fd) == (
                            int(r['remaining_full_rows']), int(r['full_nullity']), int(r['full_split_fill']),
                            int(r['full_split_position']), r['factor_hex'])
                    elif policy == 'two_16384':
                        r, = [r for r in old.records(ARCHIVE/'square_tail-caps.tsv') if
                              r['n_hex'] == hn and r['max_odd'] == '2' and r['bound'] == '16384']
                        assert (core, nullity, first, pos, fd) == (
                            int(r['remaining_rows']), int(r['nullity']), int(r['first_fill']),
                            int(r['first_position']), r['factor_hex'])
                writer.writerow([hn, n.bit_length(), len(halves), count, retained, policy,
                                 core, nullity, first, pos, fd])
                if indices:
                    cert.writerow([hn, policy, fd, ','.join(map(str, indices))])
            f.flush()
            g.flush()
            print(f'{n:x}: {count} positions, nullity {primary[1]}, first {primary[3]}', file=sys.stderr, flush=True)


if __name__ == '__main__':
    main()
