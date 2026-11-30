"""Ablate only the native TIFA threshold at 80 and 120 bits on the frozen joint panel."""
import argparse
import collections
import csv
import gzip
import io
import itertools
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile
import time

from bench import FIELDS,sha,write_table
from ext_study import payload

HERE=Path(__file__).resolve().parent
PANEL=HERE/'joint_holdout-inputs.tsv'
GRID=HERE/'tune-grid.tuning'
ARMS=(0,4,8)
WIDTHS=(80,120)


def launch(exe,mode,data,work):
    env=dict(os.environ,TIFA_TUNING_DIR=str(mode.resolve()),OMP_NUM_THREADS='1')
    return subprocess.run([exe.resolve()],input=data,text=True,capture_output=True,check=True,cwd=work,env=env)


def params(prog,d,loaded,bits):
    env=dict(os.environ,TIFA_TUNING_DIR=str(d.resolve()))
    run=subprocess.run([prog.resolve(),'table' if loaded else 'builtin'],capture_output=True,text=True,check=True,env=env)
    assert not run.stderr
    lines=[l.split() for l in run.stdout.splitlines()]
    result,=[r for r in lines if int(r[1])==bits]
    assert result[2]==str(int(loaded))
    return list(map(int,result[3:]))


def check(out,selected):
    rows=list(csv.DictReader(io.StringIO(out),delimiter='\t'))
    for r,label in zip(rows,selected,strict=True):
        assert all(r[k]==label[k] for k in FIELDS) and r['method']=='tifa' and r['fallback']=='0'
        assert min(int(r[k]) for k in ('wall_ns','cpu_ns'))>0
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','count','time'))
    for k in ('service','build','configs','prefix'):parser.add_argument(k,type=Path)
    a=parser.parse_args()
    def out(suffix):return a.prefix.with_name(a.prefix.name+'-'+suffix)
    probe=a.build/'probe';diag=a.build/'diagnostic'
    dirs={(b,d):a.configs/f'b{b}-minus{d}' for b in WIDTHS for d in ARMS}
    if a.action=='prepare':
        a.configs.mkdir()
        for path in dirs.values():path.mkdir()
        (dirs[80,0]/'siqs.tuning').write_bytes(GRID.read_bytes())
    defaults={b:params(probe,dirs[b,0],b==80,b) for b in WIDTHS}
    assert defaults[80][5]==0 and defaults[120][5]==1
    grid=GRID.read_text()
    cols=next(l for l in grid.splitlines() if l.startswith('columns: '))
    for b in WIDTHS:
        for d in ARMS:
            path=dirs[b,d];exp=defaults[b].copy();exp[2]-=d
            if d and a.action=='prepare':
                if b==80:
                    tmp=[]
                    for l in grid.splitlines():
                        if l and l[0].isdigit():
                            x=l.split();x[3]=str(int(x[3])-d);l=' '.join(x)
                        tmp.append(l)
                    body='\n'.join(tmp)+'\n'
                else:
                    body=cols+'\n'+' '.join(map(str,[b,*exp]))+'\n'
                (path/'siqs.tuning').write_text(body)
            assert params(probe,path,d!=0 or b==80,b)==exp
    pin=dict(service=sha(a.service),diagnostic=sha(diag),probe=sha(probe),panel=sha(PANEL),grid=sha(GRID),
             tables={f'{b}-{d}':sha(dirs[b,d]/'siqs.tuning') if d or b==80 else 'builtin' for b,d in dirs},
             study=sha(Path(__file__)),builder=sha(HERE/'cofactor_gate_build.py'),widths=WIDTHS,defaults=defaults,
             rounds=list(itertools.permutations(ARMS)),
             endpoint='mean per-input median over six rounds by width; paired 4000 input resamples')
    assert pin['panel']=='e7fb1f845640482d6a0c904735778459ae47b2aaff884e83cccffaaf6d2e2092'
    assert pin['service']==json.loads((HERE/'joint_holdout-freeze.json').read_text())['engine_sha256']['joint']
    assert pin['grid']=='1343631adb817a7999b7786723111bb188d3c6eeb0cbc17d6300ccb7ef852013'
    pin=json.dumps(pin,indent=2)+'\n'
    if a.action=='prepare':
        with out('freeze.json').open('x') as f:f.write(pin)
        return
    assert out('freeze.json').read_text()==pin
    with PANEL.open() as f:pan=list(csv.DictReader(f,delimiter='\t'))
    panels={b:[r for r in pan if int(r['bits'])==b] for b in WIDTHS}
    assert all(len(rs)==8 for rs in panels.values())
    if a.action=='count':
        metrics=[];contexts=[]
        with tempfile.TemporaryDirectory() as work:
            for b,selected in panels.items():
                for d in ARMS:
                    z=launch(diag,dirs[b,d],payload(selected),work)
                    check(z.stdout,selected)
                    src=iter(z.stderr.splitlines())
                    for label in selected:
                        tag,n=next(src).split();assert tag=='N' and n==label['n_hex']
                        first=True
                        for line in src:
                            tag,*xs=line.split();x=list(map(int,xs))
                            if tag=='END':
                                assert not first and 0<x[3]<=x[2] and x[0]>0
                                metrics.append([b,d,n,*x]);break
                            assert tag=='CTX' and len(x)==10 and x[2]==x[7] and x[5]==defaults[b][5] and x[9]==1
                            if first:
                                exp=defaults[b].copy();exp[2]-=d;assert x[:7]==exp
                            contexts.append([b,d,n,int(first),*x]);first=False
                        else:raise ValueError('missing diagnostic end')
                    assert next(src,None) is None
        write_table(out('counts.tsv'),'bits delta n_hex fills marked_bytes score_survivors offered_candidates batches',metrics)
        write_table(out('contexts.tsv'),'bits delta n_hex first fb_length half_width threshold trial_primes extra_relations single_lp extra_a actual_threshold linalg chunks',contexts)
        return
    records=[];runs=[]
    with tempfile.TemporaryDirectory() as work:
        for b,panel in panels.items():
            for rep,order in enumerate(itertools.permutations(ARMS)):
                seq=panel[::-1] if rep%2 else panel[:];shift=47*rep%len(seq);seq=seq[shift:]+seq[:shift]
                data=payload(seq)
                for slot,d in enumerate(order):
                    start=time.monotonic_ns();z=launch(a.service,dirs[b,d],data,work);ns=time.monotonic_ns()-start
                    assert not z.stderr;answers=check(z.stdout,seq);runs.append([b,rep,slot,d,len(answers),0,ns])
                    for r in answers:records.append([b,rep,slot,d,r['n_hex'],r['fallback'],int(r['wall_ns']),int(r['cpu_ns'])])
    assert sha(a.service)==json.loads(pin)['service']
    by=collections.defaultdict(list)
    for b,rep,slot,d,n,fb,wall,cpu in records:by[b,d,n].append(wall)
    assert len(by)==48 and all(len(v)==6 for v in by.values())
    sums=[]
    for b,panel in panels.items():
        for d in ARMS:
            pairs=[tuple(statistics.median(by[b,k,r['n_hex']]) for k in (0,d)) for r in panel]
            a0,b0=map(statistics.mean,zip(*pairs));rng=random.Random(992489+b)
            boot=[]
            for _ in range(4000):
                x,y=map(sum,zip(*(rng.choice(pairs) for _ in pairs)));boot.append(x/y)
            boot.sort()
            sums.append([b,d,len(panel),defaults[b][2]-d,f'{b0/1000:.3f}',f'{a0/b0:.5f}',
                         f'{boot[99]:.5f}',f'{boot[3899]:.5f}',sum(x>y for x,y in pairs)])
    write_table(out('summary.tsv'),'bits delta inputs threshold arm_us native_div_arm ci_low ci_high arm_wins',sums)
    write_table(out('runs.tsv'),'bits round slot delta verified fallbacks process_ns',runs)
    with gzip.open(out('cases.tsv.gz'),'xt') as f:
        writer=csv.writer(f,delimiter='\t',lineterminator='\n')
        writer.writerow('bits round slot delta n_hex fallback wall_ns cpu_ns'.split());writer.writerows(records)


if __name__=='__main__':main()
