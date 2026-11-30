"""Reproduce exact accepted SIQS representatives for the odd-power relation study.

pack OLD_DEV_TRACE OLD_HOLDOUT_TRACE NEW_TRACE OUT.tsv.gz [--counts OUT.tsv]
capture052 STOCK JOINT_PACKAGE GMP FLINT MPFR OUTDIR
verify OUT.tsv.gz
The first two native logs come from tifa104/dependency_budget.py (expanded,
built-in settings). capture052 uses the official grid and the combined 0.5.2
archive. Each log records all accepted rows, including matched large primes.
A row ordinal starts at zero and spans retries. It is unrelated to the sieve
coordinate or position in the native final matrix. The signed numerator u is
used exactly as stored. For a matched large-prime pair TIFA multiplies the two
input numerators by a modular inverse of the common prime; other congruent
integer representatives can give different rational power dependencies.
The stored signed v is smooth_redgx times its native positive A. The archive
retains original occurrences. distinct() drops only h=1 and exact repeats of
the signed rational u*u/v, and keeps the first representative.
"""
import argparse
import csv
from fractions import Fraction
import gzip
import hashlib
import io
from itertools import groupby
from math import gcd
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TIFA = HERE.parent / 'tifa104'
PANELS = {
    'expanded': (HERE.parent / 'reference104/replication-inputs.tsv',
                 '97e815a1d33d31a598a565662ba4d9bc2d86e22ac727ee97c131651fb1a564b9'),
    'holdout': (TIFA / 'tail-holdout2-inputs.tsv',
                'a9fdd2d0d034175daff9a507fd4f342ef29ee3381541ed660f8fd7fd23cf84ea'),
    'combined052': (TIFA / 'root_product-inputs.tsv',
                    '45a9c35019d1e4388aba96bde8bd4c288aa2a32042fbc39df7d339ea98ceb48c'),
}
HEADER = 'panel case n_hex row u_hex v_hex'.split()
COUNTS = 'panel case n_hex native_rows distinct_nonidentity duplicates identities negative_u negative_v'.split()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(panel):
    path, sha = PANELS[panel]
    require(digest(path) == sha, f'{panel} manifest checksum')
    with path.open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    require(len(rows) == len({r['n_hex'] for r in rows}) == 132, 'manifest count')
    for row in rows:
        n, p, q = (int(row[k], 16) for k in ('n_hex', 'p_hex', 'q_hex'))
        require(p < q and p * q == n and n.bit_length() == int(row['bits']), 'bad published input')
    return rows


def accepted(stream):
    """Yield (N, native ordered signed (u,v) list); audit each batch against its own base."""
    n = None
    remaining = 0
    for line in stream:
        tag, *data = line.split()
        if tag == 'I':
            require(n is None, 'nested input')
            n, = (int(t, 16) for t in data)
            rows = []
        elif tag == 'E':
            require(n is not None and remaining == 0, 'unfinished input')
            yield n, rows
            n = None
        elif tag == 'B':
            require(n is not None and int(data[0], 16) == n and remaining == 0, 'batch modulus')
            old, new = map(int, data[4:6])
            remaining = new - old
            base = tuple(map(int, data[6:]))
            require(0 <= old <= new and base and base[0] >= 2 and tuple(sorted(set(base))) == base,
                    'invalid native batch')
        elif tag == 'R':
            require(n is not None and remaining > 0, 'row outside active batch')
            remaining -= 1
            u, v, reduced = (int(t, 16) for t in data)
            require(v and reduced and v % reduced == 0 and v // reduced > 0, 'bad A*reduced')
            require((u*u - v) % n == 0 and gcd(u*v, n) == 1, 'nonunit or incongruent row')
            cofactor = abs(v)
            for prime in base:
                while cofactor % prime == 0:
                    cofactor //= prime
                if cofactor == 1:
                    break
            require(cofactor == 1, 'native accepted v is not smooth over its recorded base')
            rows.append((u, v))
        else:
            require(tag in ('A', 'H', 'M', 'V') and n is not None, f'unexpected event {tag}')
    require(n is None, 'truncated observation log')


def distinct(rows):
    """Yield (zero-based native ordinal, u, v, exact signed h); keep each nonidentity h once."""
    seen = set()
    for index, (u, v) in enumerate(rows):
        h = Fraction(u*u, v)
        if h != 1 and h not in seen:
            seen.add(h)
            yield index, u, v, h


def count(panel, index, n, rows):
    distinct_count = sum(1 for _ in distinct(rows))
    identities = sum(u*u == v for u, v in rows)
    return (panel, index, f'{n:x}', len(rows), distinct_count,
            len(rows)-distinct_count-identities, identities,
            sum(u < 0 for u, v in rows), sum(v < 0 for u, v in rows))


def pack(args):
    all_counts = []
    moduli = set()
    with args.output.open('wb') as dest, gzip.GzipFile(filename='', fileobj=dest, mode='wb',
                                                        mtime=0, compresslevel=9) as gz:
        gz.write(('\t'.join(HEADER)+'\n').encode('ascii'))
        for panel, observation in zip(PANELS, args.traces, strict=True):
            inputs = manifest(panel)
            published = None
            if panel != 'combined052':
                with (TIFA / f'dependency_budget-{panel}.tsv').open() as table:
                    published = list(csv.DictReader(table, delimiter='\t'))
                require(len(published) == len(inputs), 'published count length')
            with observation.open() as stream:
                for ci, (target, (n, rows)) in enumerate(zip(inputs, accepted(stream), strict=True)):
                    require(n == int(target['n_hex'], 16) and n not in moduli and rows,
                            'manifest order, duplicate input or empty SIQS input')
                    moduli.add(n)
                    if published:
                        req = published[ci]
                        require(req['n_hex'] == target['n_hex'] and int(req['total_rows']) == len(rows),
                                'mismatch to published individual accepted count')
                    all_counts.append(count(panel, ci, n, rows))
                    lines = (f'{panel}\t{ci}\t{n:x}\t{j}\t{u:x}\t{v:x}\n' for j,(u,v) in enumerate(rows))
                    gz.write(''.join(lines).encode('ascii'))
    if args.counts:
        with args.counts.open('w') as table:
            writer = csv.writer(table, delimiter='\t', lineterminator='\n')
            writer.writerow(COUNTS)
            writer.writerows(all_counts)
    return all_counts


def read_cases(path):
    """Read the gzip archive, yielding (panel, case, n, list[(signed u,signed v)])."""
    with gzip.open(path, 'rt', encoding='ascii') as stream:
        table = csv.reader(stream, delimiter='\t')
        require(next(table) == HEADER, 'archive header')
        for (panel, ci, hex_n), items in groupby(table, key=lambda r: tuple(r[:3])):
            n = int(hex_n, 16)
            rows = []
            for j, item in enumerate(items):
                require(len(item) == 6 and int(item[3]) == j, 'archive ordinal')
                u, v = int(item[4], 16), int(item[5], 16)
                require(v and (u*u-v) % n == 0 and gcd(u*v, n) == 1, 'bad archived relation')
                rows.append((u,v))
            yield panel, int(ci), n, rows


def verify(path):
    expected = ((p, i, int(row['n_hex'], 16)) for p in PANELS for i,row in enumerate(manifest(p)))
    counts = []
    for key, (p, i, n, rows) in zip(expected, read_cases(path), strict=True):
        require(key == (p, i, n), 'archive input identity/order')
        counts.append(count(p, i, n, rows))
    return counts


def capture(args):
    sys.path.insert(0, str(TIFA))
    from build_variant import compile_objects, link, source_root
    from dependency_budget import TRACE
    from tail_build import one
    require(source_root(args.stock).name == 'tifa_factor-0.5.2', 'stock version')
    source = args.package / 'siqs.c'
    archive = args.package / 'libtifa-root-product.a'
    require(digest(source) == '8f30a9670ecad1eb18534308769ed7cba9081f78e7d08d5acb4d205b5c266b8d',
            'expected root-only + weighted 0.5.2 source')
    require(subprocess.check_output(['ar','p',archive,'siqs.c.o']) ==
            (args.package / 'siqs.c.o').read_bytes(), 'SIQS source package/archive mismatch')
    grid = TIFA / 'tune-grid.tuning'
    require(digest(grid) == '1343631adb817a7999b7786723111bb188d3c6eeb0cbc17d6300ccb7ef852013',
            'unexpected tuned grid')
    out = args.out.resolve()
    out.mkdir()
    (out / 'siqs.tuning').write_bytes(grid.read_bytes())
    anchor = '        keep_relations_with_smooth_gx(context);'
    instrumented = one(source.read_text(), anchor, anchor + TRACE)
    objects = compile_objects(args.stock, out, {'siqs.c':instrumented})
    driver = (HERE.parent / 'hasse104/tifa_driver.c').read_text().replace('TIFA_FACTOR_RANDOM',
                                                                          'TIFA_FACTOR_BALANCED')
    driver = one(driver, 'int main(void)', 'unsigned long long budget_fills,budget_bytes;\nint main(void)')
    start = '        uint64_t cpu = nanos(CLOCK_THREAD_CPUTIME_ID);'
    driver = one(driver, start, '        fprintf(stderr,"I %s\\n",hex);\n' + start)
    end = '        if (p != expected_p || q != expected_q) abort();'
    driver = one(driver, end, end + '\n        fputs("E 0 0\\n",stderr);')
    bridge = out / 'driver.c'
    bridge.write_text(driver)
    link(args.stock, out/'service', bridge, objects, args.flint, args.gmp, args.mpfr, archive=archive)
    panel = manifest('combined052')
    with (out/'observations.txt').open('w') as log:
        result = subprocess.run([out/'service'], cwd=out, input=PANELS['combined052'][0].read_text(),
                                text=True, stdout=subprocess.PIPE, stderr=log, check=True,
                                env=dict(os.environ, OMP_NUM_THREADS='1', TIFA_TUNING_DIR=str(out)))
    for target, result in zip(panel, csv.DictReader(io.StringIO(result.stdout), delimiter='\t'), strict=True):
        require(all(target[k] == result[k] for k in target) and result['fallback'] == '0',
                'complete native factor labels/fallback mismatch')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    modes = parser.add_subparsers(dest='command', required=True)
    c = modes.add_parser('capture052')
    for arg in ('stock','package','gmp','flint','mpfr','out'):
        c.add_argument(arg, type=Path)
    p = modes.add_parser('pack')
    p.add_argument('traces', nargs=3, type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--counts', type=Path)
    v = modes.add_parser('verify')
    v.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.command == 'capture052':
        capture(args)
        return
    counts = pack(args) if args.command == 'pack' else verify(args.output)
    print('panel cases native distinct duplicate identity negative_u negative_v')
    for panel, group in groupby(counts, key=lambda row: row[0]):
        data = list(group)
        print(panel, len(data), *(sum(r[i] for r in data) for i in range(3, 9)))
    print('archive sha256', digest(args.output))


if __name__ == '__main__':
    main()
