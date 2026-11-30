"""Freeze, generate PARI-certified inputs and time a fixed upper-width TIFA scope check."""
import argparse
import collections
import csv
import ctypes
import hashlib
import io
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile
import time
from bench import FIELDS, ROUNDS, sha, write_table

WIDTHS = (112, 116, 120, 124, 128)
SEEDS = (112789, 112799)
PER_SEED = 4
HERE = Path(__file__).resolve().parent


def pins(build):
    frozen = json.loads((HERE/'tail-holdout2-balanced-freeze.json').read_text())['sha256']
    return dict(seeds=SEEDS, widths=WIDTHS, per_seed_and_width=PER_SEED, rounds=ROUNDS,
                earlier_services=frozen, executables={k:sha(build/k) for k in ('stock','merged','diagnostic')},
                harness=sha(Path(__file__)), builder=sha(HERE/'ext_build.py'))


def generate(pari):
    lib = ctypes.CDLL(str(pari.resolve()))
    lib.pari_init.argtypes = [ctypes.c_size_t, ctypes.c_ulong]
    lib.strtoi.argtypes = [ctypes.c_char_p]
    lib.strtoi.restype = ctypes.c_void_p
    lib.isprime.argtypes = [ctypes.c_void_p]
    lib.isprime.restype = ctypes.c_long
    lib.pari_init(32_000_000, 100_000)
    panel = []
    try:
        for seed in SEEDS:
            for bits in WIDTHS:
                for i in range(PER_SEED):
                    rng = random.Random(f'tifa-scope:{seed}:{bits}:{i}')
                    def prime():
                        while True:
                            x = (1 << (bits//2-1)) | rng.getrandbits(bits//2-1) | 1
                            if lib.isprime(lib.strtoi(str(x).encode())) == 1:
                                return x
                    while True:
                        p,q = sorted((prime(),prime()))
                        n = p*q
                        if p!=q and n.bit_length()==bits:
                            break
                    panel.append(dict(zip(FIELDS,map(str,(seed,i,bits,f'{n:x}',f'{p:x}',f'{q:x}')))))
    finally:
        lib.pari_close()
    assert len({r['n_hex'] for r in panel}) == 40
    return panel


def payload(rows):
    data = io.StringIO()
    writer = csv.DictWriter(data,fieldnames=FIELDS,delimiter='\t',lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return data.getvalue()


def call(exe, data, work):
    r = subprocess.run([exe], input=payload(data), cwd=work, env=dict(os.environ, OMP_NUM_THREADS='1',
                       TIFA_TUNING_DIR=work), text=True, capture_output=True, check=True, timeout=120)
    output = list(csv.DictReader(io.StringIO(r.stdout),delimiter='\t'))
    for row, expected in zip(output,data,strict=True):
        assert all(row[k]==expected[k] for k in FIELDS)
        assert int(row['wall_ns'])>0 and int(row['cpu_ns'])>0 and row['fallback'] in ('0','1')
    return output,r.stderr


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['freeze','generate','time','summarize','trace'])
    for k in ['build','prefix','pari']:
        p.add_argument(k,type=Path)
    a = p.parse_args()
    a.build = a.build.resolve()
    def path(suffix):
        return a.prefix.with_name(a.prefix.name+suffix)
    freeze = path('-freeze.json')
    pinned = json.loads(json.dumps(pins(a.build)))
    if a.action=='freeze':
        with freeze.open('x') as out:
            json.dump(pinned,out,indent=2)
            out.write('\n')
        print(sha(freeze))
        return
    assert pinned==json.loads(freeze.read_text())
    rows = generate(a.pari)
    panel = path('-inputs.tsv')
    if a.action=='generate':
        known = {r['n_hex'] for r in rows}
        for old in HERE.parent.glob('**/*inputs*.tsv'):
            if old.resolve()==panel.resolve():
                continue
            with old.open() as inputs:
                labels=csv.DictReader((s for s in inputs if not s.startswith('#')),delimiter='\t')
                if labels.fieldnames and 'n_hex' in labels.fieldnames:
                    assert not any(r['n_hex'].lower().removeprefix('0x') in known for r in labels), old
        with panel.open('x') as f:
            f.write(payload(rows))
        return
    assert panel.read_text()==payload(rows)
    if a.action=='time':
        cases,runs=[],[]
        with tempfile.TemporaryDirectory() as work:
            for rep in range(ROUNDS):
                seq=rows[::-1] if rep%2 else rows[:]
                shift=47*rep%len(seq)
                seq=seq[shift:]+seq[:shift]
                for slot,engine in enumerate(('merged','stock') if rep%2 else ('stock','merged')):
                    begin=time.monotonic_ns()
                    out,err=call(a.build/engine,seq,work)
                    elapsed=time.monotonic_ns()-begin
                    assert not err
                    runs.append([rep,slot,engine,len(out),sum(int(r['fallback']) for r in out),elapsed])
                    for j,r in enumerate(out):
                        cases.append([rep,slot,engine,j,*[r[k] for k in FIELDS],r['fallback'],r['wall_ns'],r['cpu_ns']])
        assert pins(a.build)['executables']==pinned['executables']
        write_table(path('-cases.tsv'),'round order engine seq '+' '.join(FIELDS)+' fallback wall_ns cpu_ns',cases)
        write_table(path('-runs.tsv'),'round order engine verified fallbacks launch_validate_ns',runs)
    if a.action=='trace':
        events=collections.defaultdict(list)
        with tempfile.TemporaryDirectory() as work:
            out,err=call(a.build/'diagnostic',rows,work)
        current=None
        for line in err.splitlines():
            tag,*vals=line.split()
            if tag=='INPUT':
                current,=vals
                assert current not in events
                events[current]=[]
            else:
                assert tag=='SIEVE' and current and len(vals)==5
                fb,ch,buck,h,selected=map(int,vals)
                assert selected==int(ch==1 and not buck and fb<=256)
                events[current].append([fb,ch,buck,h,selected])
        assert list(events)==[r['n_hex'] for r in rows]
        stats=[]
        for r,z in zip(out,rows,strict=True):
            items=events[z['n_hex']]
            for idx,item in enumerate(items):
                stats.append([z['bits'],z['n_hex'],r['fallback'],idx+1,*item])
            if not items:
                stats.append([z['bits'],z['n_hex'],r['fallback'],0,'','','','',0])
        write_table(path('-sieves.tsv'),'bits n_hex fallback sieve_number fb_length chunks buckets chunk_size rust_fill',stats)
    if a.action=='summarize':
        obs=collections.defaultdict(list)
        with path('-cases.tsv').open() as f:
            for r in csv.DictReader(f,delimiter='\t'):
                obs[r['n_hex'],r['engine']].append(int(r['wall_ns']))
        assert all(len(xs)==ROUNDS for xs in obs.values()) and len(obs)==80
        widths={b:[tuple(statistics.median(obs[r['n_hex'],e]) for e in ('stock','merged'))
                   for r in rows if int(r['bits'])==b] for b in WIDTHS}
        results=[]
        for bs in [[b] for b in WIDTHS]+[WIDTHS]:
            groups=[widths[b] for b in bs]
            pairs=sum(groups,[])
            x,y=map(statistics.mean,zip(*pairs))
            rng=random.Random(196613+sum(bs))
            ratios=[]
            for _ in range(4000):
                a0,b0=map(sum,zip(*(rng.choice(g) for g in groups for _ in g)))
                ratios.append(a0/b0)
            ratios.sort()
            results.append([str(bs[0]) if len(bs)==1 else '112-128',len(pairs),f'{x/1000:.3f}',
                            f'{y/1000:.3f}',f'{x/y:.5f}',f'{ratios[99]:.5f}',f'{ratios[3899]:.5f}',
                            sum(a0>b0 for a0,b0 in pairs)])
        write_table(path('-summary.tsv'),'bits inputs stock_us merged_us stock_div_merged ci_low ci_high merged_wins',results)


if __name__=='__main__':
    main()
