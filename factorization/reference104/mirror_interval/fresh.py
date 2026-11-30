"""Freeze/capture a new panel, replay its three prespecified parity policies, and validate splits."""
import argparse
import csv
import ctypes
import gzip
import io
from math import gcd, isqrt
import os
from pathlib import Path
import subprocess
import tempfile

from bounded import peel, first_split, read_rows
import wide_rank
import ext_study

HERE = Path(__file__).resolve().parent
SEEDS = (885307, 885311)
CAP = 131071
HALVES = 48


def records(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def prepare(out, pari, capture):
    ext_study.SEEDS = SEEDS
    panel = [r for r in ext_study.generate(pari) if int(r['bits']) == 120]
    ids = {r['n_hex'] for r in panel}
    assert len(ids) == len(panel) == 8
    for path in wide_rank.ARCHIVE.parent.rglob('*inputs*.tsv'):
        if path.name == 'fresh-inputs.tsv' and (path.resolve() == (out/'fresh-inputs.tsv').resolve()
                or path.resolve() == (HERE/'fresh-inputs.tsv').resolve()):
            continue
        with path.open() as stream:
            earlier = csv.DictReader((r for r in stream if not r.startswith('#')), delimiter='\t')
            if earlier.fieldnames and 'n_hex' in earlier.fieldnames:
                assert not any(r['n_hex'].lower().removeprefix('0x') in ids for r in earlier if r['n_hex']), path
    with tempfile.TemporaryDirectory() as work:
        env = dict(os.environ, TIFA_TUNING_DIR=work, OMP_NUM_THREADS='1')
        env.pop('COFACTOR_WINDOW_LIMITS', None)
        run = subprocess.run([capture.resolve()], input=ext_study.payload(panel), cwd=work,
                             env=env, text=True, capture_output=True, check=True)
    answers = list(csv.DictReader(io.StringIO(run.stdout), delimiter='\t'))
    for r, result in zip(panel, answers, strict=True):
        assert all(r[k] == result[k] for k in ext_study.FIELDS) and result['fallback'] == '0'
    data = []
    sizes = {}
    for line in run.stderr.splitlines():
        tag, *v = line.split()
        if tag == 'C':
            n, k, _, *primes = v
            assert n in ids and n not in sizes
            if sizes:
                data.append('E')
            sizes[n] = 0
            data.append(' '.join(['C',n,k,*primes]))
        else:
            assert tag == 'H' and int(v[0]) == sizes[n]+1
            sizes[n] += 1
            if sizes[n] <= HALVES:
                sign, width, _, q2 = map(int, v[1:5])
                a,b,c = (int(x,16) for x in v[5:])
                assert b*b-a*c == int(k)*int(n,16)
                data.append(f'H {sign} {width} {q2+1} {a} {b} {c}')
    data.append('E')
    assert set(sizes) == ids and min(sizes.values()) > 0
    (out/'fresh-inputs.tsv').write_text(ext_study.payload(panel))
    (out/'fresh-frames.txt.gz').write_bytes(gzip.compress(('\n'.join(data)+'\n').encode(),mtime=0))
    with (out/'fresh-lengths.tsv').open('w') as dest:
        dest.write('n_hex\tnative_halves\tretained_halves\n')
        for n, size in sizes.items():
            dest.write(f'{n}\t{size}\t{min(size,HALVES)}\n')


def load(source):
    frames = gzip.decompress((source/'fresh-frames.txt.gz').read_bytes()).decode()
    inputs = records(source/'fresh-inputs.tsv')
    labels = {int(r['n_hex'],16): tuple(int(r[k],16) for k in ['p_hex','q_hex']) for r in inputs}
    assert len(inputs) == len(labels) == 8
    counts = {int(r['n_hex'],16): r for r in records(source/'fresh-lengths.tsv')}
    cases = {}
    for line in frames.splitlines():
        tag, *v = line.split()
        if tag == 'C':
            n = int(v[0],16)
            k = int(v[1])
            base = tuple(map(int,v[2:]))
            assert tuple(sorted(set(base))) == base
            halves = []
            cases[n] = k, base, None, halves
        elif tag == 'H':
            sign,w,d,a,b,c=map(int,v)
            assert a*c + k*n == b*b and sign in (-1,1) and w == 30000 and d in (1,2)
            # No direct gcd at a single coordinate, including excluded rows.
            for prime in labels[n]:
                root = -b*pow(a*d,-1,prime) % prime
                assert (root if sign == 1 else prime-1-root) >= w
            rem = a
            for p in base:
                while rem % p == 0:
                    rem //= p
            assert rem == 1
            halves.append((sign,w,d,a,b,c))
        else:
            assert tag == 'E' and len(halves) == min(HALVES, int(counts[n]['native_halves']))
            assert len(halves) == int(counts[n]['retained_halves'])
    assert set(cases) == set(labels) == set(counts)
    assert all(p*q == n and p != q for n,(p,q) in labels.items())
    return labels,cases,frames


def rank(source, out, helper, sieve, a4, section):
    labels,cases,frames=load(source)
    bridge = ctypes.CDLL(str(a4.resolve())).a4pair_verdict
    bridge.argtypes = (ctypes.c_uint64, ctypes.c_uint64)
    bridge.restype = ctypes.c_int
    def checked(n,policy,core,depth,first,factor,slots):
        codes = ['-', '-']
        if first:
            pair = sorted([factor,n//factor])
            assert pair[0]*pair[1]==n and pair == sorted(labels[n])
            codes = [bridge(p >> 64,p & (2**64-1)) for p in pair]
            assert all(v in (1,2) for v in codes)
            indices = sorted(slots)
            assert indices[-1] == first and len(set(indices)) == len(indices)
            cert.writerow([f'{n:x}',policy,f'{factor:x}',','.join(map(str,indices))])
        cases_out.writerow([f'{n:x}',policy,len(cases[n][3]),sum(h[1] for h in cases[n][3]),
                            core,depth,first,f'{factor:x}' if factor else '-',*codes])
        output.flush()
        proof.flush()
    with (out/f'{section}-rank.tsv').open('w') as output,(out/f'{section}-witnesses.tsv').open('w') as proof:
        cases_out=csv.writer(output,delimiter='\t',lineterminator='\n')
        cert=csv.writer(proof,delimiter='\t',lineterminator='\n')
        cases_out.writerow('n_hex policy halves positions core nullity first_position factor_hex a4_p a4_q'.split())
        cert.writerow('n_hex policy factor_hex positions'.split())
        if section=='bounded':
            with tempfile.TemporaryFile('w+') as stream:
                subprocess.run([sieve.resolve()],input=frames,stdout=stream,text=True,check=True)
                stream.seek(0)
                for n,rows in read_rows(stream,cases):
                    _,ps,_,hs=cases[n]
                    for local in [False,True]:
                        kept=[r for r in rows if (not local or r[1]) and max(r[2],default=0)<=CAP]
                        core=peel(kept,set(ps)|{-1})
                        depth,pos,g,slots=first_split(n,core,hs)
                        checked(n,'local_131071' if local else 'global_131071',len(core),depth,pos,g,slots)
        else:
            for n,(_,ps,_,hs) in cases.items():
                _,_,res=wide_rank.census(n,ps,hs,labels[n],helper.resolve(),False,None)
                core,depth,_,pos,g,slots=res['unrestricted']
                checked(n,'unrestricted',core,depth,pos,g,slots)


def verify(source,rank_path,witness_path):
    labels,cases,_=load(source)
    targets={(r['n_hex'],r['policy']):r for r in records(rank_path) if r['factor_hex']!='-'}
    found=set()
    with gzip.open(witness_path,'rt') as stream:
        for r in csv.DictReader(stream,delimiter='\t'):
            key=r['n_hex'],r['policy']
            assert key not in found and key in targets
            t=targets[key]
            n=int(key[0],16)
            hs=cases[n][3]
            slots=list(map(int,r['positions'].split(',')))
            assert slots==sorted(set(slots)) and slots[0]>0 and slots[-1]==int(t['first_position'])
            x,y2,unique=1,1,set()
            for z in slots:
                i,j=divmod(z-1,30000)
                u,v=wide_rank.coordinate(hs[i],j)
                assert (u*u-hs[i][3]*v)%n==0 and gcd(u,n)==1 and abs(u) not in unique
                unique.add(abs(u))
                x=x*u%n
                y2*=hs[i][3]*v
            assert y2>0
            y=isqrt(y2)
            assert y*y==y2
            g=gcd(x-y,n)
            assert 1<g<n and n%g==0 and g in labels[n] and f'{g:x}'==t['factor_hex']==r['factor_hex']
            found.add(key)
    assert found==set(targets)
    print(f'{len(found)} independent factor witnesses checked')


def finish(source, sections):
    for name in ('rank','witnesses'):
        pieces = [(sections/f'{section}-{name}.tsv').read_bytes().partition(b'\n')
                  for section in ('bounded','unrestricted')]
        assert pieces[0][0] == pieces[1][0]
        data = pieces[0][0]+b'\n'+b''.join(item[2] for item in pieces)
        if name=='rank':
            (source/'fresh-rank.tsv').write_bytes(data)
        else:
            (source/'fresh-witnesses.tsv.gz').write_bytes(gzip.compress(data,mtime=0))
    cells=records(source/'fresh-rank.tsv')
    expected={(r['n_hex'],p) for r in records(source/'fresh-inputs.tsv')
              for p in ('global_131071','local_131071','unrestricted')}
    assert len(cells)==len(expected)==24 and {(r['n_hex'],r['policy']) for r in cells}==expected
    verify(source,source/'fresh-rank.tsv',source/'fresh-witnesses.tsv.gz')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    c=sub.add_parser('prepare')
    c.add_argument('out',type=Path)
    c.add_argument('pari',type=Path)
    c.add_argument('capture',type=Path)
    c=sub.add_parser('rank')
    c.add_argument('section',choices=['bounded','unrestricted'])
    for name in ['source','out','helper','sieve','a4']:
        c.add_argument(name,type=Path)
    c=sub.add_parser('finish')
    c.add_argument('source',type=Path)
    c.add_argument('sections',type=Path)
    c=sub.add_parser('verify')
    for name in ['source','rank_path','witness_path']:
        c.add_argument(name,type=Path)
    a=p.parse_args()
    if a.cmd=='prepare':
        a.out.mkdir(exist_ok=True,parents=True)
        prepare(a.out,a.pari,a.capture)
    elif a.cmd=='rank':
        a.out.mkdir(exist_ok=True,parents=True)
        rank(a.source,a.out,a.helper,a.sieve,a.a4,a.section)
    elif a.cmd=='finish':
        finish(a.source,a.sections)
    else:
        verify(a.source,a.rank_path,a.witness_path)

if __name__=='__main__':
    main()
