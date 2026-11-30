"""Build and check Jason Papadopoulos's public-domain Msieve 1.53 resident reference."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

HERE=Path(__file__).resolve().parent
TAR_SHA='c5fcbaaff266a43aa8bca55239d5b087d3e3f138d1a95d75b776c04ce4d93bb4'
ORIGINAL_ARCHIVE='ba29aec78a707b316ddb32924647eb9cc6a6555a83a7f8116361bdadf9cd67d2'

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def prep(a):
    if sha(a.tar)!=TAR_SHA: raise ValueError('unexpected source tar checksum')
    flags=['-O3','-std=gnu11','-fPIC','-DNDEBUG','-fno-vectorize','-fno-slp-vectorize',
           '-I'+str(a.gmp/'include'),'-include','sys/time.h']
    make=['make','all','CC=clang','OPT_FLAGS='+' '.join(flags),'MACHINE_FLAGS=','WARN_FLAGS=',
          'LDFLAGS=-L'+str(a.gmp/'lib'),'SVN_VERSION=release153','-j'+str(a.jobs)]
    a.out.mkdir(parents=True,exist_ok=True)
    if a.existing:
        src=a.existing
        if sha(src/'libmsieve.a')!=ORIGINAL_ARCHIVE: raise ValueError('unknown pre-built object archive')
    else:
        source_dir=Path(tempfile.mkdtemp(prefix='build-',dir=a.out))
        with tarfile.open(a.tar) as archive:
            archive.extractall(source_dir,filter='data')
        src=source_dir/'msieve-1.53'
        with (source_dir/'compile.log').open('w') as log:
            subprocess.run(make,cwd=src,stdout=log,stderr=subprocess.STDOUT,check=True)
    out=a.out/'retained.dylib'
    link=['clang',*flags,'-dynamiclib','-Wl,-exported_symbol,_parallel_factor',
          '-I'+str(src/'include'),str(HERE/'msieve.c'),str(src/'libmsieve.a'),
          '-L'+str(a.gmp/'lib'),'-lgmp','-lz','-lm','-lpthread','-o',str(out)]
    subprocess.run(link,check=True)
    return dict(source_tar=TAR_SHA,static_archive=sha(src/'libmsieve.a'),source_origin='https://sourceforge.net/projects/msieve/files/msieve/Msieve%20v1.53/msieve153_src.tar.gz/download',
                adapter=sha(HERE/'msieve.c'),library=sha(out),make=make,link=link)

def check(a):
    with a.panel.open() as source:
        rows=list(csv.DictReader(source,delimiter='\t'))
    cases=[next(r for r in rows if int(r['bits'])==b and r['group']=='unconditional') for b in (132,160,192)]
    data=''.join(r['n_hex']+'\n' for r in cases)
    results=[]
    with tempfile.TemporaryDirectory() as scratch:
        env={**os.environ,'TMPDIR':scratch,'PAIRPROOF_REFERENCES':str(a.out),'A4PAIR_LIB':str(a.a4),'OMP_NUM_THREADS':'1'}
        for cap in (1,2):
            run=subprocess.run([a.runner,'retained'+str(cap)],input=data,env=env,capture_output=True,text=True,timeout=90)
            if run.returncode: raise RuntimeError(run.stderr)
            lines=run.stdout.splitlines()
            if len(lines)!=len(cases): raise ValueError(run.stdout)
            for r,line in zip(cases,lines):
                arm,n,p,q,wall,cpu,v,w=line.split()
                if [n,p,q]!=[r[c] for c in ('n_hex','p_hex','q_hex')] or (v,w)!=('2','2'):
                    raise ValueError((r,line))
                results.append(dict(workers=cap,n=n,p=p,q=q,a4=[int(v),int(w)]))
            if list(Path(scratch).iterdir()): raise ValueError('reference left scratch files after success')
    return results

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name,default in [('tar','/private/tmp/qs-reference-msieve153.tar.gz'),('out','/private/tmp/qs-mainline-msieve'),
                         ('gmp','/opt/homebrew/opt/gmp'),('runner','/private/tmp/qs-widersign-runner/runner'),
                         ('a4','/private/tmp/pairproof-a4-01/liba4pair.dylib')]:
        ap.add_argument('--'+name,type=Path,default=Path(default))
    ap.add_argument('--existing',type=Path)
    ap.add_argument('--jobs',type=int,default=1)
    ap.add_argument('--panel',type=Path,default=HERE.parent/'wider_sign/inputs.tsv')
    a=ap.parse_args()
    evidence=prep(a)
    evidence.update(smoke=check(a),runner=sha(a.runner),a4=sha(a.a4))
    (a.out/'msieve-build.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print(a.out/'retained.dylib',evidence['library'],'checked',len(evidence['smoke']),'factorizations')

if __name__=='__main__': main()
