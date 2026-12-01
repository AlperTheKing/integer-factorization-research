"""Offline frozen-eight-exterior-anchor opportunity count on eight archived traces."""
import argparse
from collections import Counter
import csv
import ctypes
import gzip
import io
from itertools import islice
import math
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TRACE = HERE.parent / 'trace'
COLUMNS = 'polys families anchor_probes unique_positions multiple_anchors highbit visited stored smooth smooth_stored smooth_new new_highbit new_survived new_visited new_classified new_missed_highbit'.split()


def stored_labels(s):
    return [] if s == '-' else [tuple(map(int, rec.split(':'))) for rec in s.split(',')]


def positions(s):
    return set() if s == '-' else {int(x.split(':', 1)[0]) for x in s.split(',')}


def prime_table(n):
    prime = bytearray(b'\1') * (n + 1)
    prime[:2] = b'\0\0'
    for p in range(2, math.isqrt(n) + 1):
        if prime[p]:
            prime[p*p::p] = bytes((n - p*p)//p + 1)
    return prime


def factor_over(value, primes):
    powers = []
    for p in primes:
        if value % p == 0:
            e = 0
            while value % p == 0:
                value //= p
                e += 1
            powers.append((p, e))
            if value == 1:
                break
    if value != 1:
        raise ValueError(f'unexpected exterior cofactor {value}')
    return powers


def write_gzip(path, data):
    with path.open('wb') as f, gzip.GzipFile(filename='', fileobj=f, mode='wb', mtime=0) as gz:
        gz.write(data.encode())


def analyze(idx, m, base, smooth):
    disc = m['n'] * m['k']
    pmax, width, half = (m[k] for k in ('pmax', 'w', 'm'))
    assert pmax > width and max(base) == pmax
    prime = prime_table(m['l2'])
    assert len(set(base)) == len(base) and all(prime[p] for p in base)
    base_product = format(math.prod(base), 'x').encode()
    results = io.StringIO()
    wr = csv.writer(results, delimiter='\t', lineterminator='\n')
    wr.writerow(('ordinal', 'pos', 'ell', 'x', 'sign', 'factors', 'selected', 'survived', 'visited', 'classified'))
    ledger = io.StringIO()
    ledger.write('family\tordinal\tknown\tanchors\n')
    count = Counter()
    known = {}
    pending = []
    prev_family, prev_a = None, None

    def flush():
        if not pending:
            return
        packed = b''.join(row[0].to_bytes(16, 'little') for row in pending)
        out = ctypes.create_string_buffer(len(pending))
        smooth(base_product, packed, len(pending), out)
        for yes, (quot, ord_, pos, ell, u, neg, twice_a, flags) in zip(out.raw, pending):
            if not yes:
                continue
            sel, surv, seen, classified, is_stock = flags
            count['smooth'] += 1
            if is_stock:
                count['smooth_stored'] += 1
                continue
            count['smooth_new'] += 1
            for name, flag in zip(('new_highbit','new_survived','new_visited','new_classified'), flags):
                count[name] += flag
            count['new_missed_highbit'] += not sel
            factors = factor_over(quot * twice_a, base)
            assert (u*u - disc) == (-1 if neg else 1)*ell*math.prod(p**e for p,e in factors)
            wr.writerow((ord_, pos, ell, abs(u), int(neg), ','.join(f'{p}^{e}' for p,e in factors), *(int(b) for b in flags[:4])))
        pending.clear()

    with gzip.open(TRACE/f'rows-{idx}.tsv.gz','rt') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            ord_, family, a, b, c = (int(r[k]) for k in ('ordinal','family','a','b','c'))
            assert disc == b*b - 2*a*c and ord_ == count['polys']
            if family != prev_family:
                assert prev_family is None or family > prev_family
                anchors = list(islice(((p, known[p], pow(2*a,-1,p)) for p in sorted(known) if 2*a % p), 8))
                ledger.write(f"{family}\t{ord_}\t{len(known)}\t" + ','.join(str(x[0]) for x in anchors)+'\n')
                prev_family, prev_a = family, a
                count['families'] += 1
            assert a == prev_a
            count['polys'] += 1
            hits = {}
            for ell, root, inv in anchors:
                for residue in {root, -root % ell}:
                    pos = (half + (residue - b)*inv) % ell
                    if pos < width:
                        hits.setdefault(pos, []).append(ell)
                        count['anchor_probes'] += 1
            saved = stored_labels(r['stored'])
            flags = tuple(positions(r[k]) for k in ('candidates','survivors','visited','classified','stored'))
            for pos, labels in sorted(hits.items()):
                count['unique_positions'] += 1
                stage = tuple(pos in s for s in flags)
                count['highbit'] += stage[0]
                count['visited'] += stage[2]
                count['stored'] += stage[4]
                if len(labels) > 1:
                    count['multiple_anchors'] += 1
                    continue
                ell, = labels
                x = pos - half
                u = 2*a*x + b
                q = x*(u+b) + c
                quot, rem = divmod(abs(q), ell)
                assert rem == 0 and quot > 0
                pending.append((quot, ord_, pos, ell, u, q<0, 2*a, stage))
                if len(pending) == 4096:
                    flush()
            for pos, p1, p2 in saved:
                for ell in (p1,p2):
                    if ell <= pmax or not prime[ell]:
                        continue
                    root = (2*a*(pos-half)+b) % ell
                    assert (root*root-disc) % ell == 0
                    root = min(root, -root % ell)
                    assert ell not in known or known[ell] == root
                    known[ell] = root
    flush()
    assert count['smooth'] == count['smooth_new'] + count['smooth_stored']
    assert count['smooth_new'] == count['new_highbit'] + count['new_missed_highbit']
    write_gzip(HERE/f'extra-{idx}.tsv.gz', results.getvalue())
    write_gzip(HERE/f'families-{idx}.tsv.gz', ledger.getvalue())
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('indices', nargs='*', type=int, choices=range(8))
    parser.add_argument('--gmp-prefix', type=Path, default=Path('/opt/homebrew/opt/gmp'))
    args = parser.parse_args()
    with (TRACE/'meta.tsv').open() as f:
        meta = [{k:int(v) for k,v in row.items()} for row in csv.DictReader(f,delimiter='\t')]
    bases = [[] for _ in meta]
    with gzip.open(TRACE/'bases.tsv.gz','rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            if int(r['p']) >= 2:
                bases[int(r['idx'])].append(int(r['p']))
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp)/'support.so'
        subprocess.run(['cc','-O2','-fPIC','-shared',str(HERE/'support.c'),'-I'+str(args.gmp_prefix/'include'),'-L'+str(args.gmp_prefix/'lib'),'-lgmp','-o',str(lib)],check=True)
        smooth = ctypes.CDLL(str(lib)).smooth_support
        smooth.argtypes = [ctypes.c_char_p,ctypes.c_char_p,ctypes.c_size_t,ctypes.c_char_p]
        smooth.restype = None
        for i in args.indices or range(8):
            counts = analyze(i,meta[i],bases[i],smooth)
            row = '\t'.join(str(counts[k]) for k in COLUMNS)
            (HERE/f'counts-{i}.tsv').write_text('idx\t'+'\t'.join(COLUMNS)+'\n'+f'{i}\t'+row+'\n')
            print(i, dict(counts), flush=True)
    counts_files = [HERE/f'counts-{i}.tsv' for i in range(8)]
    if all(f.exists() for f in counts_files):
        rows = []
        total = Counter()
        for f in counts_files:
            with f.open() as src:
                row = next(csv.DictReader(src, delimiter='\t'))
            rows.append(row)
            total.update({k: int(row[k]) for k in COLUMNS})
        with (HERE/'counts.tsv').open('w') as out:
            w = csv.DictWriter(out, fieldnames=['idx', *COLUMNS], delimiter='\t', lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
            w.writerow(dict(idx='all', **total))

if __name__ == '__main__':
    main()
