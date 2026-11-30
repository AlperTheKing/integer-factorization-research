"""Find verified square dependencies for local and global bounded large-prime rules."""
import argparse
from collections import Counter, defaultdict, deque
import csv
import ctypes
from math import gcd, isqrt, prod
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TIFA = HERE.parents[1] / 'tifa104'
sys.path.insert(0, str(TIFA))
import square_tail


def peel(rows, base):
    counts = Counter()
    owners = defaultdict(int)
    for i, (_, _, odd) in enumerate(rows):
        for p in odd:
            if p not in base:
                counts[p] += 1
                owners[p] ^= i
    queue = deque(p for p, count in counts.items() if count == 1)
    live = bytearray([1]) * len(rows)
    while queue:
        p = queue.popleft()
        if counts[p] != 1:
            continue
        i = owners[p]
        assert live[i]
        live[i] = 0
        for q in rows[i][2]:
            if q not in base:
                counts[q] -= 1
                owners[q] ^= i
                if counts[q] == 1:
                    queue.append(q)
    return [r for r, keep in zip(rows, live) if keep]


def coordinates(frames, position):
    total = 0
    for sign, width, d, a, b, c in frames:
        if position <= total + width:
            i = position - total - 1
            assert i >= 0
            x = i if sign == 1 else -1-i
            z = d*x
            return a*z+b, a*((a*z+2*b)*z+c)
        total += width
    raise ValueError('position after last frame')


def first_split(n, rows, frames):
    columns = {p: i for i, p in enumerate(sorted({p for _,_,odd in rows for p in odd}))}
    pivots = {}
    nullity = 0
    first = 0
    factor = 0
    witness = []
    for i, (pos, _, odd) in enumerate(rows):
        v = sum(1 << columns[p] for p in odd)
        support = 0 if first else 1 << i
        while v:
            col = v.bit_length()-1
            prior = pivots.get(col)
            if prior is None:
                pivots[col] = (v, support)
                break
            v ^= prior[0]
            if not first:
                support ^= prior[1]
        if v:
            continue
        nullity += 1
        if first:
            continue
        x, square = 1, 1
        chosen = []
        while support:
            low = support & -support
            slot = rows[low.bit_length()-1][0]
            u, norm = coordinates(frames,slot)
            x = x*u % n
            square *= norm
            chosen.append(slot)
            support ^= low
        assert square > 0
        y = isqrt(square)
        assert y*y == square and (x*x-y*y) % n == 0
        g = gcd(x-y,n)
        if 1 < g < n:
            factor, first, witness = g, pos, chosen
    return nullity, first, factor, witness


def prime_kernel(a, base):
    parity = set()
    for p in base:
        while a % p == 0:
            parity.symmetric_difference_update((p,))
            a //= p
    assert a == 1
    return parity


def read_rows(stream, cases):
    for line in stream:
        tag, *args = line.split()
        if tag == 'C':
            n = int(args[0],16)
            _, base, _, frames = cases[n]
            rows, seen = [], set()
            total, frame = 0, -1
        elif tag == 'H':
            if frame >= 0:
                total += frames[frame][1]
            frame += 1
            sign, width, d, a, b, c = frames[frame]
            assert all(p <= 16384 for p in base)
            a_odd = prime_kernel(a,base)
        elif tag == 'R':
            offset, local, *f_odd = map(int,args)
            assert 0 <= offset < width and local in (0,1)
            z = d*(offset if sign == 1 else -1-offset)
            u, norm = a*z+b, (a*z+2*b)*z+c
            kernel = prod(f_odd)
            remainder, rem = divmod(abs(norm),kernel)
            assert not rem and isqrt(remainder)**2 == remainder
            if abs(u) in seen:
                continue
            seen.add(abs(u))
            odd = a_odd.symmetric_difference(f_odd)
            if norm < 0:
                odd.add(-1)
            rows.append((total+offset+1, local, tuple(sorted(odd))))
        else:
            assert tag == 'E' and frame+1 == len(frames)
            yield n, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sieve', type=Path)
    parser.add_argument('a4', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    cases, labels, frames = square_tail.load()
    control = {int(r['n_hex'],16): r for r in square_tail.records(TIFA/'square_tail-caps.tsv')
               if r['max_odd']=='99' and r['bound']=='16384'}
    verdict = ctypes.CDLL(str(args.a4.resolve())).a4pair_verdict
    verdict.argtypes = (ctypes.c_uint64, ctypes.c_uint64)
    verdict.restype = ctypes.c_int
    policies = ((16384,False),(131071,False),(131071,True))
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile('w+') as stream, (args.output/'bounded.tsv').open('w') as table, (args.output/'bounded_witnesses.tsv').open('w') as proof:
        subprocess.run([args.sieve.resolve()], input=frames, stdout=stream, text=True, check=True)
        stream.seek(0)
        out = csv.writer(table,delimiter='\t',lineterminator='\n')
        cert = csv.writer(proof,delimiter='\t',lineterminator='\n')
        out.writerow('n_hex bits bound half_local positions selected core nullity first factor_hex a4_p a4_q'.split())
        cert.writerow('n_hex bound half_local positions factor_hex'.split())
        for n, rows in read_rows(stream,cases):
            _, primes, _, halves = cases[n]
            base = set(primes) | {-1}
            for bound,local in policies:
                eligible = [r for r in rows if (not local or r[1]) and max(r[2],default=0)<=bound]
                core = peel(eligible,base)
                depth, first, factor, slots = first_split(n,core,halves)
                statuses = ['-', '-']
                if first:
                    pair = sorted((factor,n//factor))
                    assert n % factor == 0 and pair == sorted(labels[n])
                    statuses = [verdict(p>>64,p & ((1<<64)-1)) for p in pair]
                    assert all(v in (1,2) for v in statuses)
                    cert.writerow([f'{n:x}',bound,int(local),','.join(map(str,slots)),f'{factor:x}'])
                if bound==16384 and n in control:
                    old=control[n]
                    assert (len(eligible),depth,first)==tuple(int(old[k]) for k in ('qualifying_positions','nullity','first_position'))
                out.writerow([f'{n:x}',n.bit_length(),bound,int(local),sum(h[1] for h in halves),
                              len(eligible),len(core),depth,first,f'{factor:x}' if first else '-',*statuses])

if __name__=='__main__':
    main()
