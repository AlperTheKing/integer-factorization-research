"""Run complete Rust services serially, then as bounded batches and on individual moduli."""
import argparse
import csv
import hashlib
import io
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time

SCALAR = ('direct', 'base-64', 'base-128', 'residue-64', 'residue-128', 'suyama11-64', 'suyama11-128')
WIDTHS = (1, 2, 4, 6, 8, 18)
SHIFTS = (0, 47, 89)
PER_N = ('direct', 'residue-128', 'four-serial', 'four-parallel', *(f'{s}-p{w}' for w in WIDTHS[1:] for s in ('direct','residue128')))
RUN_FIELDS = ('phase','rep','method','workers','rotation','inputs','wall_ns','process_wall_ns','process_cpu_ns',
              'peak_rss_bytes','prefix_hits','reference_calls','brent_calls','trial_calls','result_sha256')
CASE_FIELDS = ('phase','rep','method','workers','seed','id','bits','n_hex','p_hex','q_hex','prefix','brent','trial','job_ns')


def configs(phase):
    if phase == 'scalar': return [('serial',m,1) for m in SCALAR]
    if phase == 'batch': return [('batch',m,w) for w in WIDTHS for m in SCALAR]
    if phase == 'one-n': return [('serial',m,1) for m in PER_N]
    raise ValueError(phase)


def labeled(path):
    with path.open() as fp:
        data = list(csv.DictReader(fp, delimiter='\t'))
    labels = {r['n_hex']: r for r in data}
    if len(labels) != len(data): raise ValueError('duplicate inputs')
    return labels


def run(binary, manifest, mode, method, workers, rotation):
    with manifest.open('rb') as inp, tempfile.TemporaryFile() as out:
        start = time.monotonic_ns()
        with subprocess.Popen([str(binary),mode,method,str(workers),str(rotation)],stdin=inp,stdout=out) as child:
            _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
            if child.returncode: raise RuntimeError((mode,method,workers,child.returncode))
        end = time.monotonic_ns()
        out.seek(0)
        text = io.StringIO(out.read().decode())
        tag,wall = text.readline().strip().split('\t')
        if tag != 'wall_ns' or int(wall) <= 0: raise ValueError('invalid native wall time')
        rows = list(csv.DictReader(text,delimiter='\t'))
        meta = (int(wall), end-start, round((usage.ru_utime+usage.ru_stime)*1e9), usage.ru_maxrss*(1 if sys.platform=='darwin' else 1024))
        return meta, rows


def verify(labels, rows):
    seen = {r['n_hex'] for r in rows}
    if seen != labels.keys() or len(rows) != len(seen): raise ValueError('unexpected returned cases')
    for r in rows:
        truth = labels[r['n_hex']]
        if any(r[k] != truth[k] for k in truth): raise ValueError('certificate mismatch')
        n,p,q = [int(r[k],16) for k in ('n_hex','p_hex','q_hex')]
        if p*q != n or int(r['job_ns']) <= 0: raise ValueError('invalid factorization')
        if not all(r[k] in ('0','1') for k in ('prefix','brent','trial')): raise ValueError('invalid event')
        if r['trial'] > r['brent'] or (r['prefix']=='1' and r['brent']=='1'): raise ValueError('impossible fallback')
    digest = hashlib.sha256(''.join(f"{r['n_hex']} {r['p_hex']} {r['q_hex']}\n" for r in sorted(rows,key=lambda r:r['n_hex'])).encode()).hexdigest()
    return (sum(int(r['prefix']) for r in rows), sum(int(r['brent']) for r in rows), sum(int(r['trial']) for r in rows),digest)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('binary',type=Path);ap.add_argument('manifest',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('--phase',choices=('scalar','batch','one-n'), required=True)
    ap.add_argument('--check',action='store_true',help='one untimed-output verification pass per configuration')
    args=ap.parse_args();binary=args.binary.resolve();args.out.mkdir(parents=True,exist_ok=True)
    phase=args.phase;labels=labeled(args.manifest);cfg=configs(phase)
    if args.check:
        for i,(mode,m,w) in enumerate(cfg):
            _, rows=run(binary,args.manifest,mode,m,w,i)
            verify(labels,rows)
        print(f'{phase}: {len(cfg)} configurations x {len(labels)} complete labels verified')
        return
    assert len(labels)==132
    assert {(int(r['seed']),int(r['id']),int(r['bits'])) for r in labels.values()} == {(s,i,72+i%33) for s in (105911,105923) for i in range(66)}
    assert hashlib.sha256(args.manifest.read_bytes()).hexdigest()=='b7f09325ae236a5990d80906f5343e10dd2c4bc265c896a3528e1e6e1f9bbde1'
    with (args.out/f'{phase}-runs.tsv').open('x') as run_file, (args.out/f'{phase}-cases.tsv').open('x') as case_file:
        writer=csv.writer(run_file,delimiter='\t',lineterminator='\n');writer.writerow(RUN_FIELDS)
        detail=csv.DictWriter(case_file,fieldnames=CASE_FIELDS,delimiter='\t',lineterminator='\n');detail.writeheader()
        for rep,rotation in enumerate(SHIFTS):
            order=list(cfg);random.Random(f'factor104-rust:{phase}:{rep}').shuffle(order)
            for mode,m,w in order:
                meta,rows=run(binary,args.manifest,mode,m,w,rotation)
                hits,brent,trial,digest=verify(labels,rows)
                writer.writerow((phase,rep,m,w,rotation,len(labels),*meta,hits,len(labels)-hits,brent,trial,digest))
                if phase!='batch':
                    for row in rows: detail.writerow(dict(phase=phase,rep=rep,method=m,workers=w,**row))
                run_file.flush();case_file.flush()
        print(f'{phase}: {len(SHIFTS)*len(cfg)*len(labels)} complete verified factorizations')


if __name__=='__main__': main()
