"""Compare exact square dependencies in the observed SIQS candidate prefixes."""
import argparse
import csv
import gzip
import math
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from collections import defaultdict
import statistics
import subprocess

HERE = Path(__file__).resolve().parent


@dataclass
class Row:
    root: int
    value: int
    rough: int
    base_mask: int
    batch: int


@dataclass
class Context:
    n: int
    multiplier: int
    lp: bool
    primes: tuple
    rows: list


@cache
def base_prime(p):
    return p >= 2 and all(p % d for d in range(2, math.isqrt(p) + 1))


def read_trace(path):
    cases = []
    pending = 0
    opener = gzip.open(path, 'rt') if path.suffix == '.gz' else path.open()
    with opener as f:
        for line in f:
            tag, *values = line.split()
            if tag == 'C':
                assert pending == 0
                n, k, lp, *base = values
                base = tuple(map(int,base))
                if tuple(sorted(set(base))) != base or not all(map(base_prime, base)):
                    raise ValueError('factor base must contain distinct primes in increasing order')
                ctx = Context(int(n,16),int(k),bool(int(lp)),base,[])
                cases.append(ctx)
                batch = 0
            elif tag == 'B':
                assert pending == 0
                batch += 1
                pending = int(values[1])
            elif tag == 'R':
                u, q, a = (int(v,16) for v in values)
                v = a*q
                if u*u - v != ctx.n*ctx.multiplier or not v or math.gcd(u,ctx.n)!=1:
                    raise ValueError('trace polynomial or unit assumption failed')
                mask = int(v < 0)
                r = abs(v)
                for j,p in enumerate(ctx.primes,1):
                    if r % p == 0:
                        bit = 1 << j
                        while r % p == 0:
                            r //= p
                            mask ^= bit
                if r >= 1 << 64 or pending <= 0:
                    raise ValueError('unsupported cofactor or record boundary')
                ctx.rows.append(Row(abs(u),v,r,mask,batch))
                pending -= 1
            else:
                raise ValueError(tag)
    assert pending == 0 and len({c.n for c in cases}) == len(cases)
    return cases


def basis_run(binary, streams):
    payload = ''.join(str(i)+' '+ ' '.join(f'{r.rough:x}' for r in rows)+'\n'
                      for i,rows in enumerate(streams))
    proc = subprocess.run([binary.resolve()],input=payload,text=True,capture_output=True,check=True)
    columns = [{1:()} for _ in streams]
    for line in proc.stdout.splitlines():
        i,res,*atoms = line.split()
        r = int(res,16)
        assert r not in columns[int(i)]
        columns[int(i)][r] = tuple(int(v,16) for v in atoms)
    times = {}
    for line in proc.stderr.splitlines():
        i,ns,distinct,shared = map(int,line.split())
        assert i not in times and distinct == len(columns[i])-1
        times[i] = ns
    assert len(times)==len(streams)
    for cols,rows in zip(columns,streams,strict=True):
        assert set(cols)=={1,*(r.rough for r in rows)}
    return columns,times


def prime_columns(binary, values):
    values = sorted(set(values) - {1})
    proc = subprocess.run([binary.resolve()],input=''.join(f'{v:x}\n' for v in values),
                          capture_output=True,text=True,check=True)
    primes = {1:()}
    for line in proc.stdout.splitlines():
        value,*factors = [int(v,16) for v in line.split()]
        primes[value] = tuple(factors)
    assert set(primes)=={1,*values}
    return primes


def oracle(binary, columns):
    primes = prime_columns(binary, (v for group in columns for r,atoms in group.items()
                                    for v in (r,*atoms)))
    for group in columns:
        atoms_seen = {a for atoms in group.values() for a in atoms}
        # Disjoint prime parity supports make the atom columns independent.
        total = set()
        for a in atoms_seen:
            assert primes[a] and not total.intersection(primes[a])
            total.update(primes[a])
        for value,atoms in group.items():
            parity = set()
            for a in atoms:
                parity.symmetric_difference_update(primes[a])
            assert parity == set(primes[value])
    return primes


def split(ctx, atoms, policy):
    cols = {}
    pivots = {}
    seen = set()
    start = len(ctx.primes)+1
    for i,row in enumerate(ctx.rows):
        if row.root in seen:
            continue
        seen.add(row.root)
        mask = row.base_mask
        if policy=='native' and row.rough!=1 and (not ctx.lp or row.rough>15_000_000):
            continue
        factors = atoms[row.rough] if policy=='all' else (() if row.rough==1 else (row.rough,))
        for a in factors:
            mask ^= 1 << cols.setdefault(a,start+len(cols))
        source = 1<<i
        while mask:
            lead = mask.bit_length()-1
            if lead not in pivots:
                pivots[lead]=(mask,source)
                break
            v,w = pivots[lead]
            mask ^= v
            source ^= w
        if mask:
            continue
        x, product = 1, 1
        for_mask = source
        while for_mask:
            bit = for_mask & -for_mask
            input_row = ctx.rows[bit.bit_length()-1]
            x = x*input_row.root % ctx.n
            product *= input_row.value
            for_mask ^= bit
        y = math.isqrt(product)
        if y*y != product or (x*x-y*y)%ctx.n:
            raise ValueError('invalid dependency')
        g = math.gcd(x-y,ctx.n)
        if 1<g<ctx.n:
            return i+1,row.batch,g
    return 0,0,0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for field in ('trace','basis','prime_oracle','output'):
        ap.add_argument(field,type=Path)
    a = ap.parse_args()
    contexts = read_trace(a.trace)
    labels = {int(r['n_hex'],16):{int(r['p_hex'],16),int(r['q_hex'],16)}
              for r in csv.DictReader((HERE/'joint_holdout-inputs.tsv').open(),delimiter='\t')}
    assert set(labels)=={c.n for c in contexts}
    streams = [c.rows for c in contexts]
    mapped,_ = basis_run(a.basis,streams)
    primes = oracle(a.prime_oracle,mapped)
    earlier = []
    results = []
    for ctx,cols in zip(contexts,mapped,strict=True):
        native = split(ctx,cols,'native')
        opaque = split(ctx,cols,'opaque')
        exact = split(ctx,cols,'all')
        check = split(ctx,primes,'all')
        assert (exact[:2] == check[:2] and 0<exact[0]<=opaque[0]<=native[0]
                and all(z[2] in labels[ctx.n] for z in [native,opaque,exact,check]))
        earlier.append(ctx.rows[:exact[0]])
        results.append([native,opaque,exact])
    calls = []
    for _ in range(6):
        cropped,ns = basis_run(a.basis,earlier)
        calls.append(ns)
    with gzip.open(HERE/'joint_holdout-cases.tsv.gz','rt') as f:
        service = defaultdict(list)
        for r in csv.DictReader(f,delimiter='\t'):
            if r['arm']=='joint':
                service[(r['seed'],r['id'],r['bits'])].append(int(r['wall_ns']))
    with (HERE/'joint_holdout-inputs.tsv').open() as f:
        wall = {int(r['n_hex'],16):statistics.median(service[(r['seed'],r['id'],r['bits'])])
                for r in csv.DictReader(f,delimiter='\t')}
    with a.output.open('x') as f:
        w = csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('n_hex bits lp offered native_first opaque_first exact_first native_batch opaque_batch exact_batch certified_factor_hex prefix_basis_ns full_joint_ns'.split())
        for i,(ctx,cols,(native,opaque,exact)) in enumerate(zip(contexts,cropped,results,strict=True)):
            truncated=Context(ctx.n,ctx.multiplier,ctx.lp,ctx.primes,earlier[i])
            assert split(truncated,cols,'all')[:2]==exact[:2]
            w.writerow([f'{ctx.n:x}',ctx.n.bit_length(),int(ctx.lp),len(ctx.rows),
                        native[0],opaque[0],exact[0],native[1],opaque[1],exact[1],f'{exact[2]:x}',
                        int(statistics.median(o[i] for o in calls)),int(wall[ctx.n])])


if __name__=='__main__':
    main()
